"""
Gemini API service for image editing and generation.

This service uses:
- Gemini 2.5 Flash Image model for image transformation
- Gemini 3 Pro Preview model for image analysis with thinking

Models:
- gemini-2.5-flash-image: Fast image generation and transformation
- gemini-3-pro-preview: Advanced analysis with thinking capabilities

Check https://ai.google.dev/models for the latest available model names.
"""
import base64
import logging
import google.generativeai as genai
from django.conf import settings
from typing import Callable, Optional

logger = logging.getLogger(__name__)

# Model names as per requirements
IMAGE_MODEL = 'gemini-2.5-flash-image'  # Nano Banana - Fast image transformation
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


def edit_image_with_gemini(image_file, prompt=NEKOMIMI_PROMPT):
    """
    Edits an image using Gemini 2.5 Flash Image based on a text prompt.
    This model supports image generation and editing capabilities.
    
    Args:
        image_file: Django UploadedFile object
        prompt: Text prompt for image transformation
        
    Returns:
        dict with 'imageUrl' (data URL) and 'mimeType'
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
    
    # Use Gemini 2.5 Flash Image model for image transformation
    try:
        logger.info(f"Attempting to use Gemini model: {IMAGE_MODEL}")
        model = genai.GenerativeModel(IMAGE_MODEL)
        logger.info(f"Successfully initialized model: {IMAGE_MODEL}")
    except Exception as e:
        error_msg = f"Failed to initialize Gemini 2.5 Flash Image model ({IMAGE_MODEL}). "
        error_msg += f"Error: {str(e)}. "
        error_msg += "\n\nPlease verify:\n"
        error_msg += "1. Gemini 2.5 Flash Image is available in your region\n"
        error_msg += "2. Your API key has access to image generation models\n"
        error_msg += "3. Check Google AI Studio (https://ai.google.dev/models) for the correct model name\n"
        error_msg += "4. Ensure your google-generativeai package is up to date: pip install --upgrade google-generativeai"
        raise ValueError(error_msg)
    
    # Generate content - Gemini 2.5 Flash Image works best when asked to generate/edit specifically
    # The API will return image data in the response parts naturally
    try:
        response = model.generate_content(
            [image, prompt]
        )
    except Exception as e:
        error_msg = str(e)
        # Provide more helpful error messages
        if "response_mime_type" in error_msg:
            raise ValueError(f"API configuration error: {error_msg}. Please check the Gemini API configuration.")
        raise ValueError(f"Failed to generate image: {error_msg}")
    
    # Extract image from response
    # Check response.parts first (direct response structure)
    if hasattr(response, 'parts') and response.parts:
        for part in response.parts:
            if hasattr(part, 'inline_data') and part.inline_data:
                image_data_b64 = base64.b64encode(part.inline_data.data).decode('utf-8')
                mime_type = part.inline_data.mime_type or 'image/png'
                return {
                    'imageUrl': f'data:{mime_type};base64,{image_data_b64}',
                    'mimeType': mime_type
                }
            # Check if part has text (might indicate error or unexpected response)
            if hasattr(part, 'text') and part.text:
                # Log warning but continue checking other parts
                logger.warning(f"Gemini returned text instead of image: {part.text[:200]}")
    
    # Fallback: try to get image from response candidates
    if hasattr(response, 'candidates') and response.candidates:
        candidate = response.candidates[0]
        if hasattr(candidate, 'content') and hasattr(candidate.content, 'parts'):
            for part in candidate.content.parts:
                if hasattr(part, 'inline_data') and part.inline_data:
                    image_data_b64 = base64.b64encode(part.inline_data.data).decode('utf-8')
                    mime_type = part.inline_data.mime_type or 'image/png'
                    return {
                        'imageUrl': f'data:{mime_type};base64,{image_data_b64}',
                        'mimeType': mime_type
                    }
                # Check for text responses
                if hasattr(part, 'text') and part.text:
                    logger.warning(f"Gemini candidate returned text: {part.text[:200]}")
    
    # If we get here, no image was found in the response
    # Try to provide helpful error message
    error_details = []
    if hasattr(response, 'parts'):
        error_details.append(f"Response had {len(response.parts)} parts")
    if hasattr(response, 'candidates') and response.candidates:
        error_details.append(f"Response had {len(response.candidates)} candidates")
    
    error_msg = f"The model ({IMAGE_MODEL}) generated a response, but it did not contain an image."
    if error_details:
        error_msg += f" Response details: {', '.join(error_details)}"
    error_msg += " Please verify that the model supports image generation and check the prompt format."
    
    raise ValueError(error_msg)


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

