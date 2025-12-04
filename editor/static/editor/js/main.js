// Main application JavaScript
let currentStep = 'upload';
let selectedFile = null;
let generatedImageUrl = null;
let previewUrl = null;

// DOM Elements
const uploadStep = document.getElementById('upload-step');
const processingStep = document.getElementById('processing-step');
const resultStep = document.getElementById('result-step');
const fileInput = document.getElementById('file-input');
const uploadArea = document.getElementById('upload-area');
const selectedImageContainer = document.getElementById('selected-image-container');
const previewImage = document.getElementById('preview-image');
const fileName = document.getElementById('file-name');
const clearImageBtn = document.getElementById('clear-image');
const generateButtonContainer = document.getElementById('generate-button-container');
const generateButton = document.getElementById('generate-button');
const errorMessage = document.getElementById('error-message');
const errorText = document.getElementById('error-text');
const processingPreview = document.getElementById('processing-preview');
const resultImage = document.getElementById('result-image');
const resultLoading = document.getElementById('result-loading');
const downloadButton = document.getElementById('download-button');
const startOverButton = document.getElementById('start-over-button');
const generateVariationButton = document.getElementById('generate-variation-button');
const shareButton = document.getElementById('share-button');
const shareModal = document.getElementById('share-modal');
const shareForm = document.getElementById('share-form');
const closeShareModal = document.getElementById('close-share-modal');
const cancelShare = document.getElementById('cancel-share');

// Step indicators
const step1 = document.getElementById('step-1');
const step2 = document.getElementById('step-2');
const step3 = document.getElementById('step-3');

// File input handler
fileInput.addEventListener('change', (e) => {
  if (e.target.files && e.target.files.length > 0) {
    handleFile(e.target.files[0]);
  }
});

// Drag and drop handlers
uploadArea.addEventListener('dragover', (e) => {
  e.preventDefault();
  uploadArea.classList.add('border-brand-500', 'bg-brand-50');
  uploadArea.classList.remove('border-brand-200');
});

uploadArea.addEventListener('dragleave', (e) => {
  e.preventDefault();
  uploadArea.classList.remove('border-brand-500', 'bg-brand-50');
  uploadArea.classList.add('border-brand-200');
});

uploadArea.addEventListener('drop', (e) => {
  e.preventDefault();
  uploadArea.classList.remove('border-brand-500', 'bg-brand-50');
  uploadArea.classList.add('border-brand-200');
  
  if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
    handleFile(e.dataTransfer.files[0]);
  }
});

uploadArea.addEventListener('click', () => {
  fileInput.click();
});

// Handle file selection
function handleFile(file) {
  if (!file.type.startsWith('image/')) {
    showError('Please upload an image file.');
    return;
  }
  
  selectedFile = file;
  
  // Create preview
  const reader = new FileReader();
  reader.onloadend = () => {
    previewUrl = reader.result;
    previewImage.src = previewUrl;
    fileName.textContent = file.name;
    selectedImageContainer.classList.remove('hidden');
    uploadArea.classList.add('hidden');
    generateButtonContainer.classList.remove('hidden');
    hideError();
  };
  reader.readAsDataURL(file);
}

// Clear image
clearImageBtn.addEventListener('click', (e) => {
  e.stopPropagation();
  clearImage();
});

function clearImage() {
  selectedFile = null;
  previewUrl = null;
  selectedImageContainer.classList.add('hidden');
  uploadArea.classList.remove('hidden');
  generateButtonContainer.classList.add('hidden');
  fileInput.value = '';
  hideError();
}

// Generate button handler
generateButton.addEventListener('click', handleGenerate);
generateVariationButton.addEventListener('click', handleGenerate);

async function handleGenerate() {
  if (!selectedFile) return;
  
  setStep('processing');
  hideError();
  
  // Show preview in processing
  if (previewUrl) {
    processingPreview.src = previewUrl;
    processingPreview.classList.remove('hidden');
  }
  
  try {
    const formData = new FormData();
    formData.append('image', selectedFile);
    
    const response = await fetch('/api/generate/', {
      method: 'POST',
      body: formData,
      headers: {
        'X-CSRFToken': getCsrfToken()
      }
    });
    
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.error || 'Something went wrong during generation.');
    }
    
    const result = await response.json();
    const taskId = result.task_id;
    
    // Poll for task status
    await pollTaskStatus(taskId);
  } catch (err) {
    showError(err.message || 'Something went wrong during generation.');
    setStep('upload');
  }
}

// Poll for task status
async function pollTaskStatus(taskId) {
  const maxAttempts = 60; // 5 minutes max (60 * 5 seconds)
  let attempts = 0;
  
  const poll = async () => {
    if (attempts >= maxAttempts) {
      showError('Image generation timed out. Please try again.');
      setStep('upload');
      return;
    }
    
    try {
      const response = await fetch(`/api/task-status/${taskId}/`);
      
      if (!response.ok) {
        throw new Error('Failed to check task status');
      }
      
      const data = await response.json();
      
      if (data.status === 'completed') {
        // Task completed, show result
        if (data.imageUrl) {
          // If imageUrl is a relative URL, make it absolute
          generatedImageUrl = data.imageUrl.startsWith('http') 
            ? data.imageUrl 
            : `${window.location.origin}${data.imageUrl}`;
          
          resultImage.src = generatedImageUrl;
          resultImage.classList.remove('hidden');
          resultLoading.classList.add('hidden');
          setStep('result');
        } else {
          throw new Error('Image URL not found in response');
        }
      } else if (data.status === 'failed') {
        // Task failed
        showError(data.error || 'Image generation failed. Please try again.');
        setStep('upload');
      } else {
        // Still processing, poll again
        attempts++;
        setTimeout(poll, 5000); // Poll every 5 seconds
      }
    } catch (err) {
      showError(err.message || 'Failed to check task status.');
      setStep('upload');
    }
  };
  
  // Start polling
  poll();
}

// Download handler
downloadButton.addEventListener('click', () => {
  if (!generatedImageUrl) return;
  
  const link = document.createElement('a');
  link.href = generatedImageUrl;
  link.download = `nekomimi-magic-${Date.now()}.png`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
});

// Start over handler
startOverButton.addEventListener('click', () => {
  setStep('upload');
  clearImage();
  generatedImageUrl = null;
  resultImage.classList.add('hidden');
  resultLoading.classList.remove('hidden');
  processingPreview.classList.add('hidden');
});

// Set current step
function setStep(step) {
  currentStep = step;
  
  // Hide all steps
  uploadStep.classList.add('hidden');
  processingStep.classList.add('hidden');
  resultStep.classList.add('hidden');
  
  // Show current step
  if (step === 'upload') {
    uploadStep.classList.remove('hidden');
    step1.classList.add('bg-brand-500', 'text-white');
    step1.classList.remove('text-gray-400');
    step2.classList.remove('bg-brand-500', 'text-white');
    step2.classList.add('text-gray-400');
    step3.classList.remove('bg-brand-500', 'text-white');
    step3.classList.add('text-gray-400');
  } else if (step === 'processing') {
    processingStep.classList.remove('hidden');
    step1.classList.remove('bg-brand-500', 'text-white');
    step1.classList.add('text-gray-400');
    step2.classList.add('bg-brand-500', 'text-white');
    step2.classList.remove('text-gray-400');
    step3.classList.remove('bg-brand-500', 'text-white');
    step3.classList.add('text-gray-400');
  } else if (step === 'result') {
    resultStep.classList.remove('hidden');
    step1.classList.remove('bg-brand-500', 'text-white');
    step1.classList.add('text-gray-400');
    step2.classList.remove('bg-brand-500', 'text-white');
    step2.classList.add('text-gray-400');
    step3.classList.add('bg-brand-500', 'text-white');
    step3.classList.remove('text-gray-400');
  }
}

// Error handling
function showError(message) {
  errorText.textContent = message;
  errorMessage.classList.remove('hidden');
}

function hideError() {
  errorMessage.classList.add('hidden');
}

// Share functionality
if (shareButton) {
  shareButton.addEventListener('click', () => {
    if (!generatedImageUrl) return;
    shareModal.classList.remove('hidden');
  });
}

if (closeShareModal) {
  closeShareModal.addEventListener('click', () => {
    shareModal.classList.add('hidden');
  });
}

if (cancelShare) {
  cancelShare.addEventListener('click', () => {
    shareModal.classList.add('hidden');
  });
}

// Close modal on outside click
if (shareModal) {
  shareModal.addEventListener('click', (e) => {
    if (e.target === shareModal) {
      shareModal.classList.add('hidden');
    }
  });
}

// Save draft function
async function saveDraft() {
  if (!generatedImageUrl) {
    showError('No image to save');
    return;
  }
  
  const title = document.getElementById('post-title')?.value.trim() || '';
  const description = document.getElementById('post-description')?.value.trim() || '';
  
  try {
    const formData = new FormData();
    formData.append('imageUrl', generatedImageUrl);
    formData.append('title', title);
    formData.append('description', description);
    formData.append('save_as_draft', 'true');
    
    const response = await fetch('/api/post/create/', {
      method: 'POST',
      body: formData,
      headers: {
        'X-CSRFToken': getCsrfToken()
      }
    });
    
    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.error || 'Failed to save draft');
    }
    
    const result = await response.json();
    
    // Show success message and offer to go to collections
    if (confirm('Draft saved successfully! Would you like to view your creations?')) {
      window.location.href = '/my-creations/';
    } else {
      if (shareModal) shareModal.classList.add('hidden');
    }
  } catch (err) {
    showError(err.message || 'Failed to save draft');
  }
}

// Save draft button handlers
const saveDraftBtn = document.getElementById('save-draft-btn');
const saveDraftQuickBtn = document.getElementById('save-draft-quick-btn');

if (saveDraftBtn) {
  saveDraftBtn.addEventListener('click', async (e) => {
    e.preventDefault();
    await saveDraft();
  });
}

if (saveDraftQuickBtn) {
  saveDraftQuickBtn.addEventListener('click', async () => {
    if (!generatedImageUrl) {
      showError('No image to save');
      return;
    }
    
    // Open modal to get title/description
    if (shareModal) {
      shareModal.classList.remove('hidden');
      // Focus on title input
      const titleInput = document.getElementById('post-title');
      if (titleInput) titleInput.focus();
    } else {
      // If no modal, save with empty title/description
      await saveDraft();
    }
  });
}

// Share form submission
if (shareForm) {
  shareForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    if (!generatedImageUrl) {
      showError('No image to share');
      return;
    }
    
    const title = document.getElementById('post-title').value.trim();
    const description = document.getElementById('post-description').value.trim();
    
    try {
      const formData = new FormData();
      formData.append('imageUrl', generatedImageUrl);
      formData.append('title', title);
      formData.append('description', description);
      
      const response = await fetch('/api/post/create/', {
        method: 'POST',
        body: formData,
        headers: {
          'X-CSRFToken': getCsrfToken()
        }
      });
      
      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.error || 'Failed to share post');
      }
      
      const result = await response.json();
      
      // Close modal and redirect to post
      shareModal.classList.add('hidden');
      window.location.href = result.post_url;
    } catch (err) {
      showError(err.message || 'Failed to share post');
    }
  });
}

// Get CSRF token
function getCsrfToken() {
  const cookies = document.cookie.split(';');
  for (let cookie of cookies) {
    const [name, value] = cookie.trim().split('=');
    if (name === 'csrftoken') {
      return value;
    }
  }
  return '';
}

