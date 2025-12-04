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
if (fileInput) {
  fileInput.addEventListener('change', (e) => {
    if (e.target.files && e.target.files.length > 0) {
      handleFile(e.target.files[0]);
    }
  });
}

// Drag and drop handlers
if (uploadArea) {
  uploadArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    e.stopPropagation();
    uploadArea.classList.add('border-brand-500', 'bg-brand-50', 'scale-105');
    uploadArea.classList.remove('border-brand-200');
  });

  uploadArea.addEventListener('dragleave', (e) => {
    e.preventDefault();
    e.stopPropagation();
    uploadArea.classList.remove('border-brand-500', 'bg-brand-50', 'scale-105');
    uploadArea.classList.add('border-brand-200');
  });

  uploadArea.addEventListener('drop', (e) => {
    e.preventDefault();
    e.stopPropagation();
    uploadArea.classList.remove('border-brand-500', 'bg-brand-50', 'scale-105');
    uploadArea.classList.add('border-brand-200');
    
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleFile(e.dataTransfer.files[0]);
    }
  });
}

if (uploadArea) {
  uploadArea.addEventListener('click', () => {
    if (fileInput) fileInput.click();
  });
}

// Handle file selection
function handleFile(file) {
  if (!file.type.startsWith('image/')) {
    showError('Please upload an image file (PNG, JPG, WEBP, etc.).');
    return;
  }
  
  // Check file size (max 10MB)
  const maxSize = 10 * 1024 * 1024; // 10MB
  if (file.size > maxSize) {
    showError('File size is too large. Please upload an image smaller than 10MB.');
    return;
  }
  
  selectedFile = file;
  
  // Create preview
  const reader = new FileReader();
  reader.onloadend = () => {
    previewUrl = reader.result;
    if (previewImage) previewImage.src = previewUrl;
    if (fileName) {
      const fileSize = (file.size / 1024 / 1024).toFixed(2);
      fileName.textContent = `${file.name} (${fileSize} MB)`;
    }
    if (selectedImageContainer) selectedImageContainer.classList.remove('hidden');
    if (uploadArea) uploadArea.classList.add('hidden');
    if (generateButtonContainer) generateButtonContainer.classList.remove('hidden');
    hideError();
    
    // Show success notification
    if (window.toast) {
      window.toast.success('Image loaded! Click "Generate Transformation" to continue.', 3000);
    }
  };
  reader.onerror = () => {
    showError('Failed to read the image file. Please try again.');
  };
  reader.readAsDataURL(file);
}

// Clear image
if (clearImageBtn) {
  clearImageBtn.addEventListener('click', (e) => {
    e.stopPropagation();
    clearImage();
  });
}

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
if (generateButton) {
  generateButton.addEventListener('click', handleGenerate);
}
if (generateVariationButton) {
  generateVariationButton.addEventListener('click', handleGenerate);
}

async function handleGenerate() {
  if (!selectedFile) return;
  
  setStep('processing');
  hideError();
  
  // Disable generate button
  if (generateButton) {
    generateButton.disabled = true;
    const originalText = generateButton.innerHTML;
    generateButton.dataset.originalText = originalText;
    generateButton.innerHTML = '<svg class="w-6 h-6 mr-2 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.01M20 4v5M4 20v-5h.01M20 20v-5M4 9h16M9 4v16M15 4v16"></path></svg>Generating...';
  }
  
  // Show preview in processing
  if (previewUrl && processingPreview) {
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
    // Restore button
    if (generateButton && generateButton.dataset.originalText) {
      generateButton.disabled = false;
      generateButton.innerHTML = generateButton.dataset.originalText;
      delete generateButton.dataset.originalText;
    }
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
      // Restore button
      if (generateButton && generateButton.dataset.originalText) {
        generateButton.disabled = false;
        generateButton.innerHTML = generateButton.dataset.originalText;
        delete generateButton.dataset.originalText;
      }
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
          
          if (resultImage) {
            resultImage.src = generatedImageUrl;
            resultImage.classList.remove('hidden');
          }
          if (resultLoading) {
            resultLoading.classList.add('hidden');
          }
          setStep('result');
          
          // Restore button
          if (generateButton && generateButton.dataset.originalText) {
            generateButton.disabled = false;
            generateButton.innerHTML = generateButton.dataset.originalText;
            delete generateButton.dataset.originalText;
          }
          
          // Show success notification
          if (window.toast) {
            window.toast.success('✨ Image generated successfully!', 3000);
          }
        } else {
          throw new Error('Image URL not found in response');
        }
      } else if (data.status === 'failed') {
        // Task failed
        showError(data.error || 'Image generation failed. Please try again.');
        setStep('upload');
        // Restore button
        if (generateButton && generateButton.dataset.originalText) {
          generateButton.disabled = false;
          generateButton.innerHTML = generateButton.dataset.originalText;
          delete generateButton.dataset.originalText;
        }
      } else {
        // Still processing, poll again
        attempts++;
        setTimeout(poll, 5000); // Poll every 5 seconds
      }
    } catch (err) {
      showError(err.message || 'Failed to check task status.');
      setStep('upload');
      // Restore button
      if (generateButton && generateButton.dataset.originalText) {
        generateButton.disabled = false;
        generateButton.innerHTML = generateButton.dataset.originalText;
        delete generateButton.dataset.originalText;
      }
    }
  };
  
  // Start polling
  poll();
}

// Download handler
if (downloadButton) {
  downloadButton.addEventListener('click', () => {
    if (!generatedImageUrl) {
      if (window.toast) {
        window.toast.warning('No image to download', 2000);
      }
      return;
    }
    
    // Show loading state
    const originalHTML = downloadButton.innerHTML;
    downloadButton.disabled = true;
    downloadButton.innerHTML = '<svg class="w-4 h-4 mr-2 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.01M20 4v5M4 20v-5h.01M20 20v-5M4 9h16M9 4v16M15 4v16"></path></svg>Downloading...';
    
    const link = document.createElement('a');
    link.href = generatedImageUrl;
    link.download = `nekomimi-magic-${Date.now()}.png`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    
    // Restore button after a short delay
    setTimeout(() => {
      downloadButton.disabled = false;
      downloadButton.innerHTML = originalHTML;
      if (window.toast) {
        window.toast.success('Download started!', 2000);
      }
    }, 500);
  });
}

// Start over handler
if (startOverButton) {
  startOverButton.addEventListener('click', () => {
    setStep('upload');
    clearImage();
    generatedImageUrl = null;
    if (resultImage) resultImage.classList.add('hidden');
    if (resultLoading) resultLoading.classList.remove('hidden');
    if (processingPreview) processingPreview.classList.add('hidden');
  });
}

// Set current step
function setStep(step) {
  currentStep = step;
  
  // Hide all steps
  if (uploadStep) uploadStep.classList.add('hidden');
  if (processingStep) processingStep.classList.add('hidden');
  if (resultStep) resultStep.classList.add('hidden');
  
  // Show current step and update indicators
  if (step === 'upload') {
    if (uploadStep) uploadStep.classList.remove('hidden');
    if (step1) {
      step1.classList.add('bg-brand-500', 'text-white');
      step1.classList.remove('text-gray-400');
    }
    if (step2) {
      step2.classList.remove('bg-brand-500', 'text-white');
      step2.classList.add('text-gray-400');
    }
    if (step3) {
      step3.classList.remove('bg-brand-500', 'text-white');
      step3.classList.add('text-gray-400');
    }
  } else if (step === 'processing') {
    if (processingStep) processingStep.classList.remove('hidden');
    if (step1) {
      step1.classList.remove('bg-brand-500', 'text-white');
      step1.classList.add('text-gray-400');
    }
    if (step2) {
      step2.classList.add('bg-brand-500', 'text-white');
      step2.classList.remove('text-gray-400');
    }
    if (step3) {
      step3.classList.remove('bg-brand-500', 'text-white');
      step3.classList.add('text-gray-400');
    }
  } else if (step === 'result') {
    if (resultStep) resultStep.classList.remove('hidden');
    if (step1) {
      step1.classList.remove('bg-brand-500', 'text-white');
      step1.classList.add('text-gray-400');
    }
    if (step2) {
      step2.classList.remove('bg-brand-500', 'text-white');
      step2.classList.add('text-gray-400');
    }
    if (step3) {
      step3.classList.add('bg-brand-500', 'text-white');
      step3.classList.remove('text-gray-400');
    }
  }
}

// Error handling
function showError(message) {
  // Use toast if available, otherwise show inline error
  if (window.toast) {
    window.toast.error(message, 5000);
  }
  if (errorText && errorMessage) {
    errorText.textContent = message;
    errorMessage.classList.remove('hidden');
  }
}

function hideError() {
  if (errorMessage) {
    errorMessage.classList.add('hidden');
  }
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

// Show success notification (using toast system if available)
function showSuccess(message, duration = 3000) {
  if (window.toast) {
    return window.toast.success(message, duration);
  }
  // Fallback for pages without toast system
  const existing = document.getElementById('success-message');
  if (existing) {
    existing.remove();
  }
  
  const successDiv = document.createElement('div');
  successDiv.id = 'success-message';
  successDiv.className = 'fixed top-20 right-4 z-50 animate-fade-in-up p-4 bg-green-50 text-green-700 rounded-xl border border-green-200 shadow-lg flex items-start gap-3 max-w-md';
  successDiv.innerHTML = `
    <svg class="w-5 h-5 shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path>
    </svg>
    <p class="text-sm font-medium">${message}</p>
  `;
  document.body.appendChild(successDiv);
  
  setTimeout(() => {
    successDiv.style.opacity = '0';
    successDiv.style.transition = 'opacity 0.3s';
    setTimeout(() => successDiv.remove(), 300);
  }, duration);
}

// Save draft function with improved feedback
async function saveDraft(showNotification = true, autoRedirect = false) {
  if (!generatedImageUrl) {
    showError('No image to save');
    return null;
  }
  
  const title = document.getElementById('post-title')?.value.trim() || '';
  const description = document.getElementById('post-description')?.value.trim() || '';
  
  // Show loading state
  const saveButtons = document.querySelectorAll('#save-draft-btn, #save-draft-quick-btn');
  saveButtons.forEach(btn => {
    if (btn) {
      btn.disabled = true;
      const originalText = btn.innerHTML;
      btn.dataset.originalText = originalText;
      btn.innerHTML = '<svg class="animate-spin w-4 h-4 inline-block mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.01M20 4v5M4 20v-5h.01M20 20v-5M4 9h16M9 4v16M15 4v16"></path></svg>Saving...';
    }
  });
  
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
    
    // Restore button state
    saveButtons.forEach(btn => {
      if (btn && btn.dataset.originalText) {
        btn.disabled = false;
        btn.innerHTML = btn.dataset.originalText;
        delete btn.dataset.originalText;
      }
    });
    
    if (showNotification) {
      if (window.toast) {
        window.toast.success('✨ Draft saved successfully!', 3000);
      } else {
        showSuccess('✨ Draft saved successfully!');
      }
    }
    
    // Close modal
    if (shareModal) {
      shareModal.classList.add('hidden');
    }
    
    // Auto-redirect if requested
    if (autoRedirect) {
      setTimeout(() => {
        window.location.href = '/my-creations/?saved=true';
      }, 1500);
    }
    
    return result;
  } catch (err) {
    // Restore button state on error
    saveButtons.forEach(btn => {
      if (btn && btn.dataset.originalText) {
        btn.disabled = false;
        btn.innerHTML = btn.dataset.originalText;
        delete btn.dataset.originalText;
      }
    });
    showError(err.message || 'Failed to save draft');
    return null;
  }
}

// Save draft button handlers
const saveDraftBtn = document.getElementById('save-draft-btn');
const saveDraftQuickBtn = document.getElementById('save-draft-quick-btn');

if (saveDraftBtn) {
  saveDraftBtn.addEventListener('click', async (e) => {
    e.preventDefault();
    await saveDraft(true, false); // Show notification, don't auto-redirect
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
      await saveDraft(true, false);
    }
  });
}

// Keyboard shortcuts
document.addEventListener('keydown', (e) => {
  // Don't trigger shortcuts when typing in inputs
  if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') {
    // Allow Escape to close modals even when in inputs
    if (e.key === 'Escape' && shareModal && !shareModal.classList.contains('hidden')) {
      shareModal.classList.add('hidden');
    }
    return;
  }
  
  // Ctrl/Cmd + S to save draft
  if ((e.ctrlKey || e.metaKey) && e.key === 's') {
    e.preventDefault();
    if (generatedImageUrl) {
      if (shareModal && !shareModal.classList.contains('hidden')) {
        // If modal is open, save from modal
        saveDraft();
      } else {
        // Quick save
        saveDraftQuickBtn?.click();
      }
    } else if (window.toast) {
      window.toast.info('No image to save. Generate an image first!', 2000);
    }
  }
  
  // Escape to close modal
  if (e.key === 'Escape' && shareModal && !shareModal.classList.contains('hidden')) {
    shareModal.classList.add('hidden');
  }
  
  // Ctrl/Cmd + Enter to generate (when on upload step)
  if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
    if (currentStep === 'upload' && selectedFile && generateButton && !generateButton.disabled) {
      e.preventDefault();
      handleGenerate();
    }
  }
  
  // Ctrl/Cmd + D to download (when on result step)
  if ((e.ctrlKey || e.metaKey) && e.key === 'd') {
    if (currentStep === 'result' && generatedImageUrl && downloadButton) {
      e.preventDefault();
      downloadButton.click();
    }
  }
  
  // Ctrl/Cmd + N to start over (when on result step)
  if ((e.ctrlKey || e.metaKey) && e.key === 'n') {
    if (currentStep === 'result' && startOverButton) {
      e.preventDefault();
      startOverButton.click();
    }
  }
});

// Share form submission - now saves as draft and redirects to My Creations
if (shareForm) {
  shareForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    if (!generatedImageUrl) {
      showError('No image to save');
      return;
    }
    
    // Save as draft and redirect to My Creations
    const result = await saveDraft(true, true);
    
    if (result) {
      // Show message about publishing
      if (window.toast) {
        window.toast.success('💾 Draft saved! You can publish it from "My Creations"', 4000);
      } else {
        showSuccess('💾 Draft saved! You can publish it from "My Creations"', 4000);
      }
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

