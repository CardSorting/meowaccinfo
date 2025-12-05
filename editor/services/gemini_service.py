"""
Gemini API service for image editing and generation.

This service uses:
- Gemini 3 Pro Image Preview model for image transformation (mirrors TypeScript geminiService.ts)
- Gemini 3 Pro Preview model for image analysis with thinking

Models:
- gemini-3-pro-image-preview: High quality (2K+) image generation and transformation
- gemini-3-pro-preview: Advanced analysis with thinking capabilities

Check https://ai.google.dev/models for the latest available model names.
"""
import base64
import logging
import google.generativeai as genai
from django.conf import settings
from typing import Callable, Optional, Dict, Any
import io
from PIL import Image

logger = logging.getLogger(__name__)

# Model names as per requirements (mirrors TypeScript geminiService.ts)
IMAGE_MODEL = 'gemini-3-pro-image-preview'  # High quality (2K+) image generation
ANALYSIS_MODEL = 'gemini-3-pro-preview'  # Gemini 3 Pro for Thinking

NEKOMIMI_PROMPT = """Transform this image into a professional nekomimi anime cat-girl children's educational infographic with a Y2K kawaii pastel aesthetic. Convert ALL people and characters into cute chibi nekomimi (cat-girl) style while preserving their original pose, role, and recognizability. Each character must feature fluffy expressive cat ears, optional cat tail, large sparkling anime eyes, rounded chibi facial proportions, soft blush, small nose, expressive mouth, stylized pastel or holographic hair, and kawaii fashion with frills, bows, and pastel colorways. Maintain high-detail professional anime line quality, clean shading, consistent styling, and maximum moe-moe cuteness across the entire scene.

Design the image as a Children's Educational Poster (3rd–5th grade level) using simple sentences (8–12 words max), pastel colors (pink, mint, baby blue, lavender, peach), and a bulletin-board classroom aesthetic with paper textures, rounded borders, thumbtacks, subtle sparkles, and soft gradients. Use clear readable typography, bold pastel headings, large labels, and generous white space. The layout must follow this exact learning flow from top to bottom:
Title → Introduction/Hook → Learning Objectives → Vocabulary → Main Content → Examples → Interactive Elements → Review → Summary.

Include 2–4 chibi nekomimi guides in teacher/student/guide/calculator/artist roles. Characters must actively explain concepts in speech bubbles, point at charts and labels, react emotionally to data, and act out visual metaphors (growth = plants, profits = happy characters with coins, losses = sad expressions). All data must be shown through visual storytelling, relatable analogies, and step-by-step breakdowns. Every major concept must include a chart, diagram, or illustrated example using simple bar, pie, or line charts with icon-based legends and large readable labels.

Required poster sections must appear clearly and explicitly:

Learning Objectives (3–5 goals with icons)

Vocabulary with illustrated kid-friendly definitions

Main Content with numbered sections and visual examples

Examples using step-by-step visual demonstrations

Interactive Elements ("Try This!", "Can You Find?", "Think About It!")

Review Section with quiz-style questions and visual answers (mandatory)

Summary with main takeaways and icons ("Remember These Key Points")

Use Y2K kawaii effects including holographic gradients, subtle neon accents (pink/purple/cyan), glitter particles, soft glow, shimmer, and iridescent surfaces. Keep sparkles decorative, not overwhelming. Use custom cute icons, arrows, speech bubbles, numbered steps, and pastel callout boxes ("Fun Fact!", "Remember!", "Did You Know!", "Important!"). Preserve all original information exactly, but translate it into child-friendly visual explanations with analogies and breakdowns. Add the #MEOWACC hashtag subtly. If space allows, include bilingual English/Japanese labels for key terms.

Final output must look like a world-class professional classroom educational poster suitable for print and digital display, with error-free grammar, high readability at classroom distance, friendly tone, and a cohesive pastel kawaii aesthetic throughout. The design must feel inviting, educational, non-intimidating, and immediately usable in a real elementary school environment, while maintaining premium illustration quality and consistent nekomimi chibi styling."""


def file_to_generative_part(image_file) -> Dict[str, Any]:
    """
    Converts a Django UploadedFile object to a format suitable for Gemini API.
    Mirrors the TypeScript fileToGenerativePart function.
    
    Args:
        image_file: Django UploadedFile object
        
    Returns:
        dict with 'inlineData' containing 'data' (base64) and 'mimeType'
    """
    # Read image file
    image_data = image_file.read()
    image_file.seek(0)  # Reset file pointer
    
    # Get MIME type from file
    mime_type = image_file.content_type or 'image/png'
    
    # Convert to base64
    base64_data = base64.b64encode(image_data).decode('utf-8')
    
    return {
        'inlineData': {
            'data': base64_data,
            'mimeType': mime_type
        }
    }


def edit_image_with_gemini(image_file, prompt=NEKOMIMI_PROMPT):
    """
    Edits an image using Gemini 3 Pro Image Preview based on a text prompt.
    Mirrors the TypeScript editImageWithGemini function style.
    
    Args:
        image_file: Django UploadedFile object
        prompt: Text prompt for image transformation
        
    Returns:
        dict with 'imageUrl' (data URL) and 'mimeType'
    """
    try:
        # Initialize here to ensure we pick up the latest API key
        api_key = settings.GEMINI_API_KEY
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not set in Django settings")
        
        genai.configure(api_key=api_key)
        
        # Convert file to generative part (mirrors TypeScript fileToGenerativePart)
        image_part = file_to_generative_part(image_file)
        
        # Using gemini-3-pro-image-preview for high quality (2K+) and better text rendering
        model_name = IMAGE_MODEL
        
        # Initialize model
        model = genai.GenerativeModel(model_name)
        
        # Prepare image for API (convert base64 back to PIL Image for the Python SDK)
        image_data = base64.b64decode(image_part['inlineData']['data'])
        image = Image.open(io.BytesIO(image_data))
        
        # Generate content with image size config (mirrors TypeScript imageSize: '2K')
        # Note: Python SDK may handle config differently, but we'll structure it similarly
        response = model.generate_content(
            [image, prompt],
            generation_config={
                'response_mime_type': 'image/png',  # Request image response
            }
        )
        
        if not hasattr(response, 'candidates') or not response.candidates or len(response.candidates) == 0:
            raise ValueError("No candidates returned from Gemini API.")
        
        # Extract image from response (mirrors TypeScript response extraction)
        content = response.candidates[0].content
        generated_image = None
        
        # Iterate through parts to find the image part
        if hasattr(content, 'parts') and content.parts:
            for part in content.parts:
                if hasattr(part, 'inline_data') and part.inline_data:
                    image_data_b64 = base64.b64encode(part.inline_data.data).decode('utf-8')
                    mime_type = part.inline_data.mime_type or 'image/png'
                    generated_image = {
                        'imageUrl': f'data:{mime_type};base64,{image_data_b64}',
                        'mimeType': mime_type
                    }
                    break  # Found the image, stop looking
        
        # Fallback: check response.parts directly
        if not generated_image and hasattr(response, 'parts') and response.parts:
            for part in response.parts:
                if hasattr(part, 'inline_data') and part.inline_data:
                    image_data_b64 = base64.b64encode(part.inline_data.data).decode('utf-8')
                    mime_type = part.inline_data.mime_type or 'image/png'
                    generated_image = {
                        'imageUrl': f'data:{mime_type};base64,{image_data_b64}',
                        'mimeType': mime_type
                    }
                    break
        
        if not generated_image:
            raise ValueError("The model generated a response, but it did not contain an image. Try refining your prompt.")
        
        return generated_image
        
    except Exception as error:
        logger.error(f"Error generating image: {error}")
        error_message = str(error) if hasattr(error, '__str__') else "An unexpected error occurred while generating the image."
        raise ValueError(error_message)


def analyze_image_stream(
    image_file, 
    on_chunk: Optional[Callable[[str], None]] = None,
    custom_prompt: Optional[str] = None
) -> str:
    """
    Analyzes an image using streaming to provide a real-time "thinking" log.
    
    Args:
        image_file: Django UploadedFile object or file-like object
        on_chunk: Optional callback function to handle incoming text chunks
        custom_prompt: Optional custom analysis prompt (uses default if not provided)
        
    Returns:
        The final full text response
    """
    # Configure Gemini API
    api_key = settings.GEMINI_API_KEY
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not set in Django settings")
    
    genai.configure(api_key=api_key)
    
    # Read image file
    image_data = image_file.read()
    image_file.seek(0)  # Reset file pointer
    
    # Prepare image for Gemini
    import PIL.Image
    import io
    
    image = PIL.Image.open(io.BytesIO(image_data))
    
    # Default analysis prompt (matches TypeScript version)
    default_prompt = """Analyze this image deeply to create a specific meme generation prompt. 
            
            You must verbalize your thinking process in a structured log format before providing the final prompt.
            
            Format your response exactly like this:
            
            ### [Phase Name]
            [Detailed technical and aesthetic analysis of the image content, emotion, and style]
            
            ### [Phase Name]
            [More thoughts on how to transform it...]
            
            ---FINAL_PROMPT---
            [The final, concise image generation prompt to turn this into an Anime Cat Girl or Y2K Aesthetic meme]
            
            Make your internal monologue sound like a futuristic AI system (e.g., "Scanning subject...", "Calculating kawaii coefficients...", "Aligning with Y2K directives")."""
    
    analysis_prompt = custom_prompt if custom_prompt else default_prompt
    
    # Use Gemini 3 Pro Preview for analysis with thinking
    try:
        logger.info(f"Attempting to use Gemini analysis model: {ANALYSIS_MODEL}")
        model = genai.GenerativeModel(ANALYSIS_MODEL)
        logger.info(f"Successfully initialized analysis model: {ANALYSIS_MODEL}")
    except Exception as e:
        error_msg = f"Failed to initialize Gemini 3 Pro Preview model ({ANALYSIS_MODEL}). "
        error_msg += f"Error: {str(e)}. "
        error_msg += "\n\nPlease verify:\n"
        error_msg += "1. Gemini 3 Pro Preview is available in your region\n"
        error_msg += "2. Your API key has access to this model\n"
        error_msg += "3. Check Google AI Studio (https://ai.google.dev/models) for the correct model name\n"
        error_msg += "4. Ensure your google-generativeai package is up to date: pip install --upgrade google-generativeai"
        raise ValueError(error_msg)
    
    try:
        # Generate content with streaming
        # Note: thinking_config support may vary by SDK version
        # High thinking budget for complex visual analysis (32768 as in TypeScript version)
        # The Python SDK may handle thinking config differently or automatically
        
        # Generate content stream
        response_stream = model.generate_content(
            [image, analysis_prompt],
            stream=True
        )
        
        full_text = ""
        for chunk in response_stream:
            if hasattr(chunk, 'text') and chunk.text:
                text = chunk.text
                full_text += text
                if on_chunk:
                    on_chunk(text)
            elif hasattr(chunk, 'parts'):
                for part in chunk.parts:
                    if hasattr(part, 'text') and part.text:
                        text = part.text
                        full_text += text
                        if on_chunk:
                            on_chunk(text)
        
        return full_text
        
    except Exception as e:
        logger.error(f"Gemini Analysis Error: {str(e)}")
        raise ValueError(f"Failed to analyze image: {str(e)}")


def analyze_image_for_meme(image_file) -> str:
    """
    Deprecated single-shot function for backward compatibility.
    Use analyze_image_stream instead for better functionality.
    
    Args:
        image_file: Django UploadedFile object or file-like object
        
    Returns:
        Analysis text (deprecated - returns placeholder message)
    """
    logger.warning("analyze_image_for_meme is deprecated. Use analyze_image_stream instead.")
    return "Deprecated: Use analyze_image_stream function"

