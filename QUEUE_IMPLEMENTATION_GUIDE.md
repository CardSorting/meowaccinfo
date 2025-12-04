# Django Queue Implementation Guide for Image Generator

## Current Situation

Your image generation is currently **synchronous** - the `generate_image` view calls the Gemini API directly and blocks the HTTP request until completion. This can lead to:
- **Timeout issues** (image generation can take 10-30+ seconds)
- **Poor user experience** (users wait with no feedback)
- **Server resource blocking** (workers tied up during generation)
- **No retry mechanism** (failures require user to retry manually)

## Recommended Solutions

### 1. **Celery** (Recommended for Production)

**Pros:**
- Industry standard, battle-tested
- Excellent Django integration
- Supports distributed task processing
- Built-in retry mechanisms
- Rich monitoring tools (Flower)
- Task scheduling and periodic tasks
- Multiple broker support (Redis, RabbitMQ, etc.)

**Cons:**
- More complex setup
- Requires message broker (Redis recommended)
- Steeper learning curve

**Best for:** Production applications, high traffic, complex workflows

### 2. **Django-RQ** (Recommended for Simplicity)

**Pros:**
- Simple setup and configuration
- Uses Redis (lightweight)
- Built-in Django admin integration
- Easy to understand and debug
- Good for small to medium applications

**Cons:**
- Less feature-rich than Celery
- Limited scheduling options
- Smaller community

**Best for:** Small to medium applications, rapid development, simpler requirements

### 3. **Django-Q** (Alternative)

**Pros:**
- No external broker needed (uses Django ORM)
- Simple setup
- Good for small projects

**Cons:**
- Less performant than Redis-based solutions
- Limited scalability
- Less active development

**Best for:** Small projects, prototyping, when you can't use Redis

## Recommendation: **Django-RQ** for Your Use Case

Given your current setup and requirements, **Django-RQ** is recommended because:
1. **Simplicity**: Easier to set up and maintain than Celery
2. **Redis**: Lightweight, fast, and commonly available
3. **Django Integration**: Built-in admin interface for monitoring
4. **Sufficient Features**: Has everything needed for image generation queues
5. **Lower Overhead**: Less complex than Celery for this use case

## Implementation Architecture

### Flow Diagram

```
User Upload → View (immediate response) → Queue Task → Return Task ID
                                                          ↓
User Polls Status ← Task Status Endpoint ← Worker Processes Image
                                                          ↓
User Gets Result ← Task Complete ← Image Saved to Storage
```

### Key Components

1. **Task Model**: Track task status (pending, processing, completed, failed)
2. **Queue Service**: Enqueue image generation tasks
3. **Worker Process**: Process tasks asynchronously
4. **Status Endpoint**: Check task progress
5. **WebSocket/Polling**: Real-time updates to frontend

## Best Practices

### 1. Task Status Tracking

Create a model to track task status:

```python
class ImageGenerationTask(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    original_image = models.ImageField(upload_to='tasks/original/')
    generated_image = models.ImageField(upload_to='tasks/generated/', null=True, blank=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    task_id = models.CharField(max_length=255, unique=True)  # RQ job ID
```

### 2. Task Implementation

```python
# editor/tasks.py
import django_rq
from .services import gemini_service
from .models import ImageGenerationTask

def generate_image_task(task_id):
    """
    Background task to generate image using Gemini API
    """
    task = ImageGenerationTask.objects.get(task_id=task_id)
    task.status = 'processing'
    task.save()
    
    try:
        # Process image
        with open(task.original_image.path, 'rb') as image_file:
            result = gemini_service.edit_image_with_gemini(
                image_file,
                gemini_service.NEKOMIMI_PROMPT
            )
        
        # Save generated image
        # ... save logic ...
        
        task.status = 'completed'
        task.completed_at = timezone.now()
        task.save()
        
    except Exception as e:
        task.status = 'failed'
        task.error_message = str(e)
        task.save()
        raise  # Re-raise for RQ retry mechanism
```

### 3. View Implementation

```python
# editor/views.py
import django_rq
from .tasks import generate_image_task
from .models import ImageGenerationTask

@require_http_methods(["POST"])
def generate_image(request):
    """Queue image generation task"""
    if 'image' not in request.FILES:
        return JsonResponse({'error': 'No image file provided'}, status=400)
    
    image_file = request.FILES['image']
    
    # Create task record
    task = ImageGenerationTask.objects.create(
        user=request.user if request.user.is_authenticated else None,
        original_image=image_file,
        status='pending'
    )
    
    # Enqueue task
    queue = django_rq.get_queue('default')
    job = queue.enqueue(
        generate_image_task,
        task.id,
        job_timeout=300,  # 5 minutes timeout
        result_ttl=3600,  # Keep result for 1 hour
        failure_ttl=86400  # Keep failed jobs for 24 hours
    )
    
    # Store job ID
    task.task_id = job.id
    task.save()
    
    return JsonResponse({
        'task_id': task.id,
        'status': task.status,
        'status_url': f'/api/task-status/{task.id}/'
    })
```

### 4. Status Endpoint

```python
def task_status(request, task_id):
    """Get task status"""
    task = get_object_or_404(ImageGenerationTask, id=task_id)
    
    response_data = {
        'task_id': task.id,
        'status': task.status,
        'created_at': task.created_at.isoformat(),
    }
    
    if task.status == 'completed':
        response_data['imageUrl'] = task.generated_image.url
    elif task.status == 'failed':
        response_data['error'] = task.error_message
    
    return JsonResponse(response_data)
```

### 5. Frontend Polling

```javascript
// Poll for task status
async function pollTaskStatus(taskId) {
  const maxAttempts = 60; // 5 minutes max
  let attempts = 0;
  
  const poll = async () => {
    if (attempts >= maxAttempts) {
      showError('Task timed out');
      return;
    }
    
    const response = await fetch(`/api/task-status/${taskId}/`);
    const data = await response.json();
    
    if (data.status === 'completed') {
      // Show result
      displayResult(data.imageUrl);
    } else if (data.status === 'failed') {
      showError(data.error || 'Generation failed');
    } else {
      // Still processing, poll again
      attempts++;
      setTimeout(poll, 5000); // Poll every 5 seconds
    }
  };
  
  poll();
}
```

## Setup Instructions

### 1. Install Dependencies

```bash
pip install django-rq redis
```

### 2. Update settings.py

```python
INSTALLED_APPS = [
    # ... existing apps ...
    'django_rq',
]

# Redis configuration
RQ_QUEUES = {
    'default': {
        'HOST': 'localhost',
        'PORT': 6379,
        'DB': 0,
        'PASSWORD': '',
        'DEFAULT_TIMEOUT': 360,
        'CONNECTION_KWARGS': {
            'socket_connect_timeout': 5,
        },
    }
}

# Optional: Use Redis for caching too
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': 'redis://127.0.0.1:6379/1',
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        }
    }
}
```

### 3. Update urls.py

```python
from django.urls import path, include
from django_rq import urls as rq_urls

urlpatterns = [
    # ... existing patterns ...
    path('django-rq/', include(rq_urls)),
]
```

### 4. Run Redis

```bash
# macOS
brew install redis
brew services start redis

# Linux
sudo apt-get install redis-server
sudo systemctl start redis

# Docker
docker run -d -p 6379:6379 redis:alpine
```

### 5. Run Worker

```bash
python manage.py rqworker default
```

## File Handling in Async Tasks

### Important Considerations

When passing files to async tasks, you need to handle file storage carefully:

1. **Save Files Before Enqueueing**: Files must be saved to disk/database before passing to the queue, as the request object won't be available in the worker.

```python
@require_http_methods(["POST"])
def generate_image(request):
    image_file = request.FILES['image']
    
    # Save file to model first
    task = ImageGenerationTask.objects.create(
        user=request.user,
        original_image=image_file,  # Django saves this automatically
        status='pending'
    )
    
    # Now enqueue with task ID (not file object)
    queue = django_rq.get_queue('default')
    job = queue.enqueue(generate_image_task, task.id)
    
    task.task_id = job.id
    task.save()
    
    return JsonResponse({'task_id': task.id})
```

2. **File Paths in Tasks**: Access files via model fields, not request objects:

```python
def generate_image_task(task_id):
    task = ImageGenerationTask.objects.get(id=task_id)
    
    # Access file via model field
    with open(task.original_image.path, 'rb') as image_file:
        result = gemini_service.edit_image_with_gemini(image_file, ...)
    
    # Save result back to model
    # ... save generated image ...
```

3. **Temporary Files**: If you need temporary processing files, use Django's tempfile utilities:

```python
from django.core.files.temp import NamedTemporaryFile
import os

def generate_image_task(task_id):
    task = ImageGenerationTask.objects.get(id=task_id)
    
    # Create temporary file if needed
    with NamedTemporaryFile(delete=False, suffix='.png') as temp_file:
        # Process and write to temp file
        temp_path = temp_file.name
    
    try:
        # Use temp file
        # ... processing ...
    finally:
        # Clean up
        if os.path.exists(temp_path):
            os.unlink(temp_path)
```

4. **File Size Limits**: Set appropriate limits in settings:

```python
# settings.py
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10MB
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10MB
```

5. **Storage Backends**: For production, consider using cloud storage (S3, etc.) that workers can access directly.

## Production Considerations

### 1. Error Handling & Retries

```python
from django_rq import get_queue
from rq import Retry

queue = get_queue('default')
job = queue.enqueue(
    generate_image_task,
    task.id,
    retry=Retry(max=3, interval=[10, 30, 60])  # Retry 3 times with backoff
)
```

### 2. Task Timeouts

Set appropriate timeouts based on expected processing time:
- Image generation: 300 seconds (5 minutes)
- Image processing: 60 seconds
- API calls: 30 seconds

### 3. Monitoring

- Use Django-RQ admin interface: `/django-rq/`
- Monitor queue length and failed jobs
- Set up alerts for failed tasks
- Track average processing time

### 4. Scaling

- Run multiple workers: `python manage.py rqworker default --workers 4`
- Use separate queues for different priorities
- Consider using supervisor/systemd to manage workers

### 5. Security

- Validate file uploads (size, type, content)
- Rate limit image generation requests
- Authenticate status endpoint access
- Clean up old task records periodically

## Alternative: Celery Setup (If Needed Later)

If you outgrow Django-RQ, here's a quick Celery setup:

```python
# celery.py
from celery import Celery
import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'nekomimi_magic.settings')
app = Celery('nekomimi_magic')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

# settings.py
CELERY_BROKER_URL = 'redis://localhost:6379/0'
CELERY_RESULT_BACKEND = 'redis://localhost:6379/0'
CELERY_TASK_SERIALIZER = 'json'
CELERY_ACCEPT_CONTENT = ['json']
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = 'UTC'
```

## Migration Path

1. **Phase 1**: Set up Django-RQ and basic task queue
2. **Phase 2**: Add task status tracking model
3. **Phase 3**: Update views to use async tasks
4. **Phase 4**: Add frontend polling/WebSocket
5. **Phase 5**: Add monitoring and error handling
6. **Phase 6**: Optimize and scale

## Resources

- [Django-RQ Documentation](https://github.com/rq/django-rq)
- [Redis Documentation](https://redis.io/docs/)
- [Celery Documentation](https://docs.celeryproject.org/)
- [Django Best Practices - Background Tasks](https://docs.djangoproject.com/en/stable/topics/async/)

