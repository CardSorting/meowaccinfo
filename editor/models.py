from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone


class UserProfile(models.Model):
    """Extended user profile with additional information"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    bio = models.TextField(max_length=500, blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Cached statistics (updated asynchronously)
    cached_follower_count = models.IntegerField(default=0)
    cached_following_count = models.IntegerField(default=0)
    stats_updated_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"{self.user.username}'s Profile"
    
    @property
    def follower_count(self):
        # Return cached value, trigger update if stale (older than 5 minutes)
        from django.utils import timezone
        from datetime import timedelta
        if not self.stats_updated_at or \
           (timezone.now() - self.stats_updated_at) > timedelta(minutes=5):
            # Queue async update (non-blocking)
            try:
                import django_rq
                from .tasks import update_user_stats_task
                queue = django_rq.get_queue('default')
                queue.enqueue(update_user_stats_task, self.user.id)
            except:
                # Fallback to direct calculation if queue unavailable
                return self.user.followers.count()
        return self.cached_follower_count
    
    @property
    def following_count(self):
        # Return cached value
        return self.cached_following_count


class Post(models.Model):
    """Infographic post created by users"""
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('processing', 'Processing Image'),
        ('published', 'Published'),
        ('failed', 'Failed'),
    ]
    
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posts')
    title = models.CharField(max_length=200, blank=True)
    image = models.ImageField(upload_to='posts/', null=True, blank=True)
    description = models.TextField(max_length=1000, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='published')
    processing_error = models.TextField(blank=True)
    image_url = models.URLField(blank=True, help_text='Temporary storage for image URL during processing')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Post by {self.author.username} - {self.created_at.strftime('%Y-%m-%d')}"
    
    def get_absolute_url(self):
        return reverse('post_detail', kwargs={'pk': self.pk})
    
    @property
    def like_count(self):
        return self.likes.count()
    
    @property
    def comment_count(self):
        return self.comments.count()
    
    def is_liked_by(self, user):
        if not user.is_authenticated:
            return False
        return self.likes.filter(user=user).exists()


class Like(models.Model):
    """Like on a post"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='likes')
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='likes')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'post']
    
    def __str__(self):
        return f"{self.user.username} likes {self.post.id}"


class Comment(models.Model):
    """Comment on a post"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comments')
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments')
    text = models.TextField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} commented on {self.post.id}"


class Follow(models.Model):
    """Follow relationship between users"""
    follower = models.ForeignKey(User, on_delete=models.CASCADE, related_name='following')
    following = models.ForeignKey(User, on_delete=models.CASCADE, related_name='followers')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['follower', 'following']
    
    def __str__(self):
        return f"{self.follower.username} follows {self.following.username}"


class ImageGenerationTask(models.Model):
    """Track image generation tasks in the queue"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='image_tasks')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    original_image = models.ImageField(upload_to='tasks/original/')
    generated_image = models.ImageField(upload_to='tasks/generated/', null=True, blank=True)
    prompt = models.TextField(blank=True, default='')
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    task_id = models.CharField(max_length=255, unique=True, blank=True, null=True)  # RQ job ID
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Image Task {self.id} - {self.status} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"


class ImageThumbnail(models.Model):
    """Stored thumbnails for images"""
    original_image = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='thumbnails', null=True, blank=True)
    task_image = models.ForeignKey(ImageGenerationTask, on_delete=models.CASCADE, related_name='thumbnails', null=True, blank=True)
    size = models.CharField(max_length=20)  # 'thumbnail', 'medium', 'large'
    image = models.ImageField(upload_to='thumbnails/')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = [['original_image', 'size'], ['task_image', 'size']]
    
    def __str__(self):
        source = self.original_image or self.task_image
        return f"Thumbnail {self.size} for {source}"


class FeedCache(models.Model):
    """Cached feed data"""
    cache_key = models.CharField(max_length=100, unique=True)
    post_ids = models.JSONField()  # List of post IDs in order
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['cache_key', 'expires_at']),
        ]
    
    def __str__(self):
        return f"FeedCache: {self.cache_key} (expires: {self.expires_at})"

