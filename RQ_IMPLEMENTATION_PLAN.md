# Django-RQ Implementation Plan for Additional Optimizations

## Overview
This document provides detailed implementation plans for the highest-priority optimizations identified in `RQ_OPTIMIZATION_OPPORTUNITIES.md`.

---

## 1. Post Creation with Async Image Processing

### Current Problem
The `create_post` view processes base64 images synchronously, which can:
- Block the HTTP request for several seconds
- Timeout on large images
- Provide poor user experience
- Fail without proper error handling

### Solution
Create posts immediately with a "processing" status, then process images in the background.

### Implementation Steps

#### Step 1: Update Post Model
Add status field to track image processing:

```python
# editor/models.py
class Post(models.Model):
    # ... existing fields ...
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('processing', 'Processing Image'),
        ('published', 'Published'),
        ('failed', 'Failed'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='published')
    processing_error = models.TextField(blank=True)
```

#### Step 2: Create Background Task
```python
# editor/tasks.py
def process_post_image_task(post_id):
    """
    Process post image in background
    - Convert base64 to file if needed
    - Optimize image
    - Generate thumbnails
    - Update post status
    """
    from .models import Post
    import base64
    from PIL import Image
    import io
    import os
    from django.conf import settings
    
    post = Post.objects.get(id=post_id)
    post.status = 'processing'
    post.save()
    
    try:
        image_url = post.image_url  # Store original URL temporarily
        
        # Handle base64 data URL
        if image_url.startswith('data:'):
            header, encoded = image_url.split(',', 1)
            mime_type = header.split(';')[0].split(':')[1]
            image_data = base64.b64decode(encoded)
            
            # Convert to PIL Image
            image = Image.open(io.BytesIO(image_data))
            
            # Optimize image
            # ... optimization logic ...
            
            # Save to file
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'post_{post.author.id}_{timestamp}.png'
            filepath = os.path.join(settings.MEDIA_ROOT, 'posts', filename)
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            image.save(filepath, 'PNG', optimize=True)
            
            # Update post
            post.image = f'posts/{filename}'
            post.status = 'published'
            post.save()
        else:
            # Already a file URL, just optimize
            # ... optimization logic ...
            post.status = 'published'
            post.save()
            
    except Exception as e:
        post.status = 'failed'
        post.processing_error = str(e)
        post.save()
        raise
```

#### Step 3: Update create_post View
```python
# editor/views.py
@login_required
@require_http_methods(["POST"])
def create_post(request):
    """Create a new post - queue image processing"""
    try:
        image_url = request.POST.get('imageUrl')
        title = request.POST.get('title', '')
        description = request.POST.get('description', '')
        
        if not image_url:
            return JsonResponse({'error': 'No image provided'}, status=400)
        
        # Create post immediately with processing status
        post = Post.objects.create(
            author=request.user,
            title=title,
            description=description,
            image_url=image_url,  # Temporary field to store URL
            status='processing'
        )
        
        # Queue image processing task
        queue = django_rq.get_queue('high_priority')
        job = queue.enqueue(
            process_post_image_task,
            post.id,
            job_timeout=300,
            result_ttl=3600
        )
        
        return JsonResponse({
            'success': True,
            'post_id': post.id,
            'status': 'processing',
            'post_url': post.get_absolute_url(),
            'check_status_url': f'/api/post-status/{post.id}/'
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
```

#### Step 4: Add Post Status Endpoint
```python
# editor/views.py
@require_http_methods(["GET"])
def post_status(request, post_id):
    """Get post processing status"""
    post = get_object_or_404(Post, id=post_id)
    
    response_data = {
        'post_id': post.id,
        'status': post.status,
    }
    
    if post.status == 'published':
        response_data['post_url'] = post.get_absolute_url()
    elif post.status == 'failed':
        response_data['error'] = post.processing_error
    
    return JsonResponse(response_data)
```

---

## 2. Image Thumbnail Generation

### Problem
Full-size images are served for all use cases, causing slow page loads.

### Solution
Generate multiple thumbnail sizes in background after image upload.

### Implementation Steps

#### Step 1: Create Thumbnail Model (Optional)
```python
# editor/models.py
class ImageThumbnail(models.Model):
    """Stored thumbnails for images"""
    original_image = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='thumbnails')
    size = models.CharField(max_length=20)  # 'thumbnail', 'medium', 'large'
    image = models.ImageField(upload_to='thumbnails/')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['original_image', 'size']
```

#### Step 2: Create Thumbnail Generation Task
```python
# editor/tasks.py
def generate_thumbnails_task(image_path, post_id=None):
    """
    Generate thumbnails for an image
    """
    from PIL import Image
    import os
    from django.conf import settings
    from .models import Post, ImageThumbnail
    
    # Define sizes
    sizes = {
        'thumbnail': (150, 150),
        'medium': (600, 600),
        'large': (1200, 1200),
    }
    
    full_path = os.path.join(settings.MEDIA_ROOT, image_path)
    
    if not os.path.exists(full_path):
        raise FileNotFoundError(f"Image not found: {full_path}")
    
    # Open original image
    with Image.open(full_path) as img:
        # Convert to RGB if necessary
        if img.mode in ('RGBA', 'LA', 'P'):
            background = Image.new('RGB', img.size, (255, 255, 255))
            if img.mode == 'P':
                img = img.convert('RGBA')
            background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
            img = background
        
        # Generate thumbnails
        for size_name, dimensions in sizes.items():
            # Create thumbnail maintaining aspect ratio
            img.thumbnail(dimensions, Image.Resampling.LANCZOS)
            
            # Save thumbnail
            base_name = os.path.splitext(os.path.basename(image_path))[0]
            thumb_filename = f'{base_name}_{size_name}.jpg'
            thumb_path = os.path.join(settings.MEDIA_ROOT, 'thumbnails', thumb_filename)
            os.makedirs(os.path.dirname(thumb_path), exist_ok=True)
            
            img.save(thumb_path, 'JPEG', quality=85, optimize=True)
            
            # Save to database if post_id provided
            if post_id:
                post = Post.objects.get(id=post_id)
                ImageThumbnail.objects.update_or_create(
                    original_image=post,
                    size=size_name,
                    defaults={'image': f'thumbnails/{thumb_filename}'}
                )
```

#### Step 3: Queue Thumbnail Generation
Update `process_post_image_task` to generate thumbnails:

```python
# After saving main image in process_post_image_task
# Queue thumbnail generation
queue = django_rq.get_queue('image_processing')
queue.enqueue(
    generate_thumbnails_task,
    post.image.name,
    post.id,
    job_timeout=300
)
```

---

## 3. User Profile Statistics Caching

### Problem
Follower/following counts computed on every request.

### Solution
Cache counts in model fields, update asynchronously.

### Implementation Steps

#### Step 1: Add Cached Fields to UserProfile
```python
# editor/models.py
class UserProfile(models.Model):
    # ... existing fields ...
    cached_follower_count = models.IntegerField(default=0)
    cached_following_count = models.IntegerField(default=0)
    stats_updated_at = models.DateTimeField(null=True, blank=True)
    
    @property
    def follower_count(self):
        # Return cached value, but trigger update if stale
        if not self.stats_updated_at or \
           (timezone.now() - self.stats_updated_at).seconds > 300:  # 5 minutes
            update_user_stats_task.delay(self.user.id)
        return self.cached_follower_count
    
    @property
    def following_count(self):
        return self.cached_following_count
```

#### Step 2: Create Stats Update Task
```python
# editor/tasks.py
def update_user_stats_task(user_id):
    """Update cached user statistics"""
    from .models import UserProfile, Follow
    from django.contrib.auth.models import User
    from django.utils import timezone
    
    user = User.objects.get(id=user_id)
    profile, _ = UserProfile.objects.get_or_create(user=user)
    
    # Calculate actual counts
    follower_count = Follow.objects.filter(following=user).count()
    following_count = Follow.objects.filter(follower=user).count()
    
    # Update cached values
    profile.cached_follower_count = follower_count
    profile.cached_following_count = following_count
    profile.stats_updated_at = timezone.now()
    profile.save()
```

#### Step 3: Trigger Updates on Follow/Unfollow
```python
# editor/views.py
@login_required
@require_http_methods(["POST"])
def toggle_follow(request, username):
    """Toggle follow relationship"""
    following_user = get_object_or_404(User, username=username)
    
    if request.user == following_user:
        return JsonResponse({'error': 'Cannot follow yourself'}, status=400)
    
    follow, created = Follow.objects.get_or_create(
        follower=request.user,
        following=following_user
    )
    
    if not created:
        follow.delete()
        is_following = False
    else:
        is_following = True
    
    # Queue stats update for both users
    queue = django_rq.get_queue('default')
    queue.enqueue(update_user_stats_task, request.user.id)
    queue.enqueue(update_user_stats_task, following_user.id)
    
    profile, _ = UserProfile.objects.get_or_create(user=following_user)
    
    return JsonResponse({
        'is_following': is_following,
        'follower_count': profile.cached_follower_count
    })
```

---

## 4. Feed Pre-computation & Caching

### Problem
Complex queries executed on every feed request.

### Solution
Pre-compute popular posts and cache feed results.

### Implementation Steps

#### Step 1: Create Feed Cache Model
```python
# editor/models.py
class FeedCache(models.Model):
    """Cached feed data"""
    cache_key = models.CharField(max_length=100, unique=True)
    post_ids = models.JSONField()  # List of post IDs in order
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    
    class Meta:
        indexes = [
            models.Index(fields=['cache_key', 'expires_at']),
        ]
```

#### Step 2: Create Feed Pre-computation Task
```python
# editor/tasks.py
def precompute_feed_task(feed_type='all'):
    """
    Pre-compute feed data
    feed_type: 'all', 'featured', 'following'
    """
    from .models import Post, FeedCache, Like
    from django.utils import timezone
    from datetime import timedelta
    
    if feed_type == 'featured':
        # Get top 6 posts by likes
        posts = Post.objects.select_related('author').annotate(
            like_count=Count('likes')
        ).order_by('-like_count', '-created_at')[:6]
        
        cache_key = 'feed:featured'
    elif feed_type == 'all':
        # Get recent posts with engagement
        posts = Post.objects.select_related('author').annotate(
            like_count=Count('likes'),
            comment_count=Count('comments')
        ).order_by('-created_at')[:50]
        
        cache_key = 'feed:all'
    else:
        return
    
    # Store post IDs
    post_ids = list(posts.values_list('id', flat=True))
    
    # Save to cache
    FeedCache.objects.update_or_create(
        cache_key=cache_key,
        defaults={
            'post_ids': post_ids,
            'expires_at': timezone.now() + timedelta(minutes=15)
        }
    )
```

#### Step 3: Update Feed View to Use Cache
```python
# editor/views.py
@ensure_csrf_cookie
def feed(request):
    """Feed page with caching"""
    from .models import FeedCache
    from django.utils import timezone
    
    # Try to get from cache
    cache_key = 'feed:all'
    if request.GET.get('following') == 'true' and request.user.is_authenticated:
        cache_key = f'feed:following:{request.user.id}'
    
    try:
        cache = FeedCache.objects.get(
            cache_key=cache_key,
            expires_at__gt=timezone.now()
        )
        # Get posts from cache
        posts = Post.objects.filter(id__in=cache.post_ids).select_related(
            'author'
        ).prefetch_related('likes', 'comments').annotate(
            like_count=Count('likes'),
            comment_count=Count('comments')
        )
        # Maintain order
        post_dict = {post.id: post for post in posts}
        posts = [post_dict[pid] for pid in cache.post_ids if pid in post_dict]
    except FeedCache.DoesNotExist:
        # Fallback to regular query
        posts = Post.objects.select_related('author').prefetch_related(
            'likes', 'comments'
        ).annotate(
            like_count=Count('likes'),
            comment_count=Count('comments')
        ).order_by('-created_at')
        
        # Queue cache update
        queue = django_rq.get_queue('low_priority')
        queue.enqueue(precompute_feed_task, 'all')
    
    # Filter by followed users if requested
    if request.GET.get('following') == 'true' and request.user.is_authenticated:
        following_ids = request.user.following.values_list('following_id', flat=True)
        posts = [p for p in posts if p.author_id in following_ids]
    
    paginator = Paginator(posts, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'posts': page_obj,
    }
    return render(request, 'editor/feed.html', context)
```

#### Step 4: Schedule Periodic Cache Updates
```python
# editor/tasks.py
# This would be called by a scheduler (django-rq-scheduler or cron)
def refresh_all_feeds():
    """Refresh all feed caches"""
    precompute_feed_task('all')
    precompute_feed_task('featured')
```

---

## 5. Periodic Cleanup Tasks

### Implementation

#### Step 1: Create Cleanup Task
```python
# editor/tasks.py
def cleanup_old_tasks_task(days_old=7):
    """
    Clean up old ImageGenerationTask records
    """
    from .models import ImageGenerationTask
    from django.utils import timezone
    from datetime import timedelta
    import os
    from django.conf import settings
    
    cutoff_date = timezone.now() - timedelta(days=days_old)
    
    # Get old completed/failed tasks
    old_tasks = ImageGenerationTask.objects.filter(
        created_at__lt=cutoff_date,
        status__in=['completed', 'failed']
    )
    
    deleted_count = 0
    for task in old_tasks:
        # Delete associated files
        if task.original_image:
            try:
                os.remove(task.original_image.path)
            except:
                pass
        if task.generated_image:
            try:
                os.remove(task.generated_image.path)
            except:
                pass
        
        # Delete task record
        task.delete()
        deleted_count += 1
    
    return f"Deleted {deleted_count} old tasks"
```

#### Step 2: Schedule Cleanup (using django-rq-scheduler or cron)
```python
# This would be set up with django-rq-scheduler
# Or called via cron/manage.py command
```

---

## Queue Configuration Updates

### Update settings.py
```python
# nekomimi_magic/settings.py
RQ_QUEUES = {
    'default': {
        'HOST': os.environ.get('REDIS_HOST', 'localhost'),
        'PORT': int(os.environ.get('REDIS_PORT', 6379)),
        'DB': int(os.environ.get('REDIS_DB', 0)),
        'PASSWORD': os.environ.get('REDIS_PASSWORD', ''),
        'DEFAULT_TIMEOUT': 360,
    },
    'high_priority': {
        'HOST': os.environ.get('REDIS_HOST', 'localhost'),
        'PORT': int(os.environ.get('REDIS_PORT', 6379)),
        'DB': int(os.environ.get('REDIS_DB', 0)),
        'PASSWORD': os.environ.get('REDIS_PASSWORD', ''),
        'DEFAULT_TIMEOUT': 300,
    },
    'image_processing': {
        'HOST': os.environ.get('REDIS_HOST', 'localhost'),
        'PORT': int(os.environ.get('REDIS_PORT', 6379)),
        'DB': int(os.environ.get('REDIS_DB', 0)),
        'PASSWORD': os.environ.get('REDIS_PASSWORD', ''),
        'DEFAULT_TIMEOUT': 600,  # 10 minutes for image processing
    },
    'low_priority': {
        'HOST': os.environ.get('REDIS_HOST', 'localhost'),
        'PORT': int(os.environ.get('REDIS_PORT', 6379)),
        'DB': int(os.environ.get('REDIS_DB', 0)),
        'PASSWORD': os.environ.get('REDIS_PASSWORD', ''),
        'DEFAULT_TIMEOUT': 1800,  # 30 minutes for cleanup tasks
    },
}
```

---

## Testing Checklist

- [ ] Post creation returns immediately
- [ ] Images process correctly in background
- [ ] Thumbnails generate for all image sizes
- [ ] User stats update after follow/unfollow
- [ ] Feed cache works and refreshes
- [ ] Cleanup tasks run successfully
- [ ] Error handling works for all tasks
- [ ] Queue monitoring shows correct job status
- [ ] Failed jobs can be retried
- [ ] Performance improvements measurable

---

## Deployment Notes

1. **Run migrations** after model changes
2. **Start multiple workers** for different queues
3. **Monitor queue lengths** initially
4. **Set up alerts** for failed jobs
5. **Test thoroughly** in staging first
6. **Gradual rollout** - implement one optimization at a time

---

## Next Steps

1. Review and prioritize implementations
2. Start with Post Creation Async (highest impact)
3. Test each optimization independently
4. Monitor performance improvements
5. Iterate based on metrics

