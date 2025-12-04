from django.contrib import admin
from .models import (
    Post, Like, Comment, UserProfile, Follow, ImageGenerationTask,
    ImageThumbnail, FeedCache
)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'bio', 'cached_follower_count', 'cached_following_count', 'stats_updated_at', 'created_at']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['stats_updated_at']


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ['author', 'title', 'status', 'created_at', 'like_count', 'comment_count']
    list_filter = ['status', 'created_at']
    search_fields = ['title', 'description', 'author__username']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = ['user', 'post', 'created_at']
    list_filter = ['created_at']


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ['user', 'post', 'created_at']
    list_filter = ['created_at']
    search_fields = ['text', 'user__username']


@admin.register(Follow)
class FollowAdmin(admin.ModelAdmin):
    list_display = ['follower', 'following', 'created_at']
    list_filter = ['created_at']


@admin.register(ImageGenerationTask)
class ImageGenerationTaskAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'status', 'created_at', 'completed_at']
    list_filter = ['status', 'created_at']
    search_fields = ['user__username', 'task_id']
    readonly_fields = ['created_at', 'completed_at', 'task_id']
    ordering = ['-created_at']


@admin.register(ImageThumbnail)
class ImageThumbnailAdmin(admin.ModelAdmin):
    list_display = ['id', 'original_image', 'task_image', 'size', 'created_at']
    list_filter = ['size', 'created_at']
    search_fields = ['original_image__title', 'task_image__id']


@admin.register(FeedCache)
class FeedCacheAdmin(admin.ModelAdmin):
    list_display = ['cache_key', 'created_at', 'expires_at', 'post_count']
    list_filter = ['created_at', 'expires_at']
    search_fields = ['cache_key']
    readonly_fields = ['created_at']
    ordering = ['-created_at']
    
    def post_count(self, obj):
        return len(obj.post_ids) if obj.post_ids else 0
    post_count.short_description = 'Post Count'

