"""
Background tasks for image generation using Django-RQ
"""
import base64
import os
from io import BytesIO
from PIL import Image
from django.core.files.base import ContentFile
from django.utils import timezone
from datetime import datetime, timedelta
from django.conf import settings
from django.db.models import Count
from django.db import connection, transaction, close_old_connections
from .models import ImageGenerationTask, Post, UserProfile, Follow, ImageThumbnail, FeedCache
from .services import gemini_service


def generate_image_task(task_id):
    """
    Background task to generate image using Gemini API
    
    Args:
        task_id: ID of the ImageGenerationTask model instance
    """
    # Close old connections and ensure fresh connection
    close_old_connections()
    connection.ensure_connection()
    task = ImageGenerationTask.objects.get(id=task_id)
    task.status = 'processing'
    task.save()
    
    try:
        # Read the original image file
        with open(task.original_image.path, 'rb') as image_file:
            # Get the prompt (use default if not provided)
            prompt = task.prompt if task.prompt else gemini_service.NEKOMIMI_PROMPT
            
            # Process image with Gemini
            result = gemini_service.edit_image_with_gemini(image_file, prompt)
        
        # Parse the data URL to extract image data
        # Format: data:image/png;base64,<base64_data>
        image_data_url = result['imageUrl']
        header, encoded = image_data_url.split(',', 1)
        mime_type = header.split(';')[0].split(':')[1]
        image_data = base64.b64decode(encoded)
        
        # Convert to PIL Image
        image = Image.open(BytesIO(image_data))
        
        # Generate filename
        from datetime import datetime
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'generated_{task.id}_{timestamp}.png'
        
        # Save to model field
        # Create a ContentFile from the image data
        image_buffer = BytesIO()
        image.save(image_buffer, format='PNG')
        image_buffer.seek(0)
        
        task.generated_image.save(
            filename,
            ContentFile(image_buffer.read()),
            save=False
        )
        
        task.status = 'completed'
        task.completed_at = timezone.now()
        task.save()
        
        # Queue thumbnail generation for generated image
        if task.generated_image:
            import django_rq
            queue = django_rq.get_queue('image_processing')
            queue.enqueue(
                generate_thumbnails_task,
                task.generated_image.name,
                task_id=task.id,
                job_timeout=300
            )
        
    except Exception as e:
        task.status = 'failed'
        task.error_message = str(e)
        task.completed_at = timezone.now()
        task.save()
        # Re-raise to allow RQ to track the failure
        raise


def process_post_image_task(post_id):
    """
    Process post image in background
    - Convert base64 to file if needed
    - Optimize image
    - Generate thumbnails
    - Update post status
    """
    # Close old connections and ensure fresh connection
    close_old_connections()
    connection.ensure_connection()
    post = Post.objects.get(id=post_id)
    post.status = 'processing'
    post.save()
    
    try:
        image_url = post.image_url
        
        if not image_url:
            raise ValueError("No image URL provided")
        
        # Handle base64 data URL
        if image_url.startswith('data:'):
            header, encoded = image_url.split(',', 1)
            mime_type = header.split(';')[0].split(':')[1]
            image_data = base64.b64decode(encoded)
            
            # Convert to PIL Image
            image = Image.open(BytesIO(image_data))
            
            # Convert to RGB if necessary
            if image.mode in ('RGBA', 'LA', 'P'):
                background = Image.new('RGB', image.size, (255, 255, 255))
                if image.mode == 'P':
                    image = image.convert('RGBA')
                background.paste(image, mask=image.split()[-1] if image.mode == 'RGBA' else None)
                image = background
            
            # Optimize and save image
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'post_{post.author.id}_{timestamp}.png'
            filepath = os.path.join(settings.MEDIA_ROOT, 'posts', filename)
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            
            # Save optimized image
            image.save(filepath, 'PNG', optimize=True)
            
            # Update post
            post.image = f'posts/{filename}'
            post.image_url = ''  # Clear temporary URL
            post.status = 'published'
            post.save()
            
            # Queue thumbnail generation
            import django_rq
            queue = django_rq.get_queue('image_processing')
            queue.enqueue(
                generate_thumbnails_task,
                post.image.name,
                post_id=post.id,
                job_timeout=300
            )
            
        else:
            # Handle file URL (from task result)
            # Extract path from URL
            if settings.MEDIA_URL in image_url:
                image_path = image_url.split(settings.MEDIA_URL)[1]
                full_path = os.path.join(settings.MEDIA_ROOT, image_path)
                
                if os.path.exists(full_path):
                    post.image = image_path
                    post.image_url = ''
                    post.status = 'published'
                    post.save()
                    
                    # Queue thumbnail generation
                    import django_rq
                    queue = django_rq.get_queue('image_processing')
                    queue.enqueue(
                        generate_thumbnails_task,
                        post.image.name,
                        post_id=post.id,
                        job_timeout=300
                    )
                else:
                    raise FileNotFoundError(f"Image file not found: {full_path}")
            else:
                raise ValueError(f"Invalid image URL format: {image_url}")
            
    except Exception as e:
        post.status = 'failed'
        post.processing_error = str(e)
        post.save()
        raise


def generate_thumbnails_task(image_path, post_id=None, task_id=None):
    """
    Generate thumbnails for an image
    """
    # Close old connections and ensure fresh connection
    close_old_connections()
    connection.ensure_connection()
    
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
            # Create a copy for each size
            thumb_img = img.copy()
            # Create thumbnail maintaining aspect ratio
            thumb_img.thumbnail(dimensions, Image.Resampling.LANCZOS)
            
            # Save thumbnail
            base_name = os.path.splitext(os.path.basename(image_path))[0]
            thumb_filename = f'{base_name}_{size_name}.jpg'
            thumb_path = os.path.join(settings.MEDIA_ROOT, 'thumbnails', thumb_filename)
            os.makedirs(os.path.dirname(thumb_path), exist_ok=True)
            
            thumb_img.save(thumb_path, 'JPEG', quality=85, optimize=True)
            
            # Save to database if post_id or task_id provided
            if post_id:
                post = Post.objects.get(id=post_id)
                ImageThumbnail.objects.update_or_create(
                    original_image=post,
                    size=size_name,
                    defaults={'image': f'thumbnails/{thumb_filename}'}
                )
            elif task_id:
                task = ImageGenerationTask.objects.get(id=task_id)
                ImageThumbnail.objects.update_or_create(
                    task_image=task,
                    size=size_name,
                    defaults={'image': f'thumbnails/{thumb_filename}'}
                )


def update_user_stats_task(user_id):
    """Update cached user statistics"""
    from django.contrib.auth.models import User
    
    # Close old connections and ensure fresh connection
    close_old_connections()
    connection.ensure_connection()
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


def precompute_feed_task(feed_type='all', user_id=None):
    """
    Pre-compute feed data
    feed_type: 'all', 'featured', 'following'
    """
    from django.utils import timezone
    
    # Close old connections and ensure fresh connection
    close_old_connections()
    connection.ensure_connection()
    
    if feed_type == 'featured':
        # Get top 6 posts by likes
        posts = Post.objects.filter(status='published').select_related('author').annotate(
            like_count=Count('likes')
        ).order_by('-like_count', '-created_at')[:6]
        
        cache_key = 'feed:featured'
    elif feed_type == 'following' and user_id:
        # Get posts from followed users
        from django.contrib.auth.models import User
        user = User.objects.get(id=user_id)
        following_ids = user.following.values_list('following_id', flat=True)
        posts = Post.objects.filter(
            status='published',
            author_id__in=following_ids
        ).select_related('author').annotate(
            like_count=Count('likes'),
            comment_count=Count('comments')
        ).order_by('-created_at')[:50]
        
        cache_key = f'feed:following:{user_id}'
    else:  # 'all'
        # Get recent posts with engagement
        posts = Post.objects.filter(status='published').select_related('author').annotate(
            like_count=Count('likes'),
            comment_count=Count('comments')
        ).order_by('-created_at')[:50]
        
        cache_key = 'feed:all'
    
    # Store post IDs
    post_ids = list(posts.values_list('id', flat=True))
    
    # Save to cache (expires in 15 minutes)
    FeedCache.objects.update_or_create(
        cache_key=cache_key,
        defaults={
            'post_ids': post_ids,
            'expires_at': timezone.now() + timedelta(minutes=15)
        }
    )


def cleanup_old_tasks_task(days_old=7):
    """
    Clean up old ImageGenerationTask records
    """
    # Close old connections and ensure fresh connection
    close_old_connections()
    connection.ensure_connection()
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
                if os.path.exists(task.original_image.path):
                    os.remove(task.original_image.path)
            except:
                pass
        if task.generated_image:
            try:
                if os.path.exists(task.generated_image.path):
                    os.remove(task.generated_image.path)
            except:
                pass
        
        # Delete task record
        task.delete()
        deleted_count += 1
    
    return f"Deleted {deleted_count} old tasks"

