from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import ensure_csrf_cookie
from django.contrib.auth import login, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import Count, Q
import base64
import os
from PIL import Image
import io
from datetime import datetime
from .models import Post, Like, Comment, UserProfile, Follow, ImageGenerationTask, FeedCache
from .services import gemini_service
from .tasks import (
    generate_image_task, 
    process_post_image_task, 
    update_user_stats_task,
    precompute_feed_task
)
import django_rq


@ensure_csrf_cookie
def index(request):
    """Main editor page view"""
    return render(request, 'editor/index.html')


@ensure_csrf_cookie
def landing(request):
    """Landing page for new visitors"""
    from django.utils import timezone
    
    # Try to get from cache
    try:
        cache = FeedCache.objects.get(
            cache_key='feed:featured',
            expires_at__gt=timezone.now()
        )
        # Get posts from cache
        posts = Post.objects.filter(
            id__in=cache.post_ids,
            status='published'
        ).select_related('author').prefetch_related('likes').annotate(
            like_count=Count('likes')
        )
        # Maintain order
        post_dict = {post.id: post for post in posts}
        featured_posts = [post_dict[pid] for pid in cache.post_ids if pid in post_dict]
    except FeedCache.DoesNotExist:
        # Fallback to regular query
        featured_posts = Post.objects.filter(status='published').select_related('author').prefetch_related('likes').annotate(
            like_count=Count('likes')
        ).order_by('-like_count', '-created_at')[:6]
        
        # Queue cache update
        queue = django_rq.get_queue('low_priority')
        queue.enqueue(precompute_feed_task, 'featured')
    
    context = {
        'featured_posts': featured_posts,
    }
    return render(request, 'editor/landing.html', context)


@ensure_csrf_cookie
def feed(request):
    """Feed page showing all posts with caching"""
    from django.utils import timezone
    
    # Try to get from cache
    cache_key = 'feed:all'
    use_cache = False
    if request.GET.get('following') == 'true' and request.user.is_authenticated:
        cache_key = f'feed:following:{request.user.id}'
        use_cache = True
    
    posts = None
    try:
        if use_cache:
            cache = FeedCache.objects.get(
                cache_key=cache_key,
                expires_at__gt=timezone.now()
            )
            # Get posts from cache
            posts = Post.objects.filter(
                id__in=cache.post_ids,
                status='published'
            ).select_related('author').prefetch_related('likes', 'comments').annotate(
                like_count=Count('likes'),
                comment_count=Count('comments')
            )
            # Maintain order
            post_dict = {post.id: post for post in posts}
            posts = [post_dict[pid] for pid in cache.post_ids if pid in post_dict]
    except FeedCache.DoesNotExist:
        pass
    
    if posts is None:
        # Fallback to regular query
        posts = Post.objects.filter(status='published').select_related('author').prefetch_related(
            'likes', 'comments'
        ).annotate(
            like_count=Count('likes'),
            comment_count=Count('comments')
        ).order_by('-created_at')
        
        # Filter by followed users if requested
        if request.GET.get('following') == 'true' and request.user.is_authenticated:
            following_ids = request.user.following.values_list('following_id', flat=True)
            posts = posts.filter(author_id__in=following_ids)
        
        # Queue cache update
        queue = django_rq.get_queue('low_priority')
        if request.GET.get('following') == 'true' and request.user.is_authenticated:
            queue.enqueue(precompute_feed_task, 'following', request.user.id)
        else:
            queue.enqueue(precompute_feed_task, 'all')
    
    paginator = Paginator(posts, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'posts': page_obj,
    }
    return render(request, 'editor/feed.html', context)


def post_detail(request, pk):
    """Post detail page"""
    post = get_object_or_404(Post.objects.select_related('author').prefetch_related('likes', 'comments'), pk=pk)
    comments = post.comments.select_related('user').order_by('-created_at')
    is_liked = post.is_liked_by(request.user) if request.user.is_authenticated else False
    
    context = {
        'post': post,
        'comments': comments,
        'is_liked': is_liked,
    }
    return render(request, 'editor/post_detail.html', context)


def user_profile(request, username):
    """User profile page"""
    profile_user = get_object_or_404(User, username=username)
    profile, _ = UserProfile.objects.get_or_create(user=profile_user)
    
    # Show all posts to owner, only published to others
    if request.user.is_authenticated and request.user == profile_user:
        posts = Post.objects.filter(author=profile_user).order_by('-created_at')
    else:
        posts = Post.objects.filter(author=profile_user, status='published').order_by('-created_at')
    
    is_following = False
    if request.user.is_authenticated and request.user != profile_user:
        is_following = Follow.objects.filter(
            follower=request.user,
            following=profile_user
        ).exists()
    
    context = {
        'profile_user': profile_user,
        'profile': profile,
        'posts': posts,
        'is_following': is_following,
        'follower_count': profile.follower_count,
        'following_count': profile.following_count,
    }
    return render(request, 'editor/profile.html', context)


@require_http_methods(["POST"])
def generate_image(request):
    """API endpoint to queue image generation task"""
    try:
        if 'image' not in request.FILES:
            return JsonResponse({'error': 'No image file provided'}, status=400)
        
        image_file = request.FILES['image']
        
        # Validate file type
        if not image_file.content_type.startswith('image/'):
            return JsonResponse({'error': 'File must be an image'}, status=400)
        
        # Get the prompt (use default if not provided)
        prompt = request.POST.get('prompt', gemini_service.NEKOMIMI_PROMPT)
        
        # Create task record (file will be saved automatically)
        task = ImageGenerationTask.objects.create(
            user=request.user if request.user.is_authenticated else None,
            original_image=image_file,
            prompt=prompt,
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
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["GET"])
def task_status(request, task_id):
    """Get task status and result"""
    task = get_object_or_404(ImageGenerationTask, id=task_id)
    
    response_data = {
        'task_id': task.id,
        'status': task.status,
        'created_at': task.created_at.isoformat(),
    }
    
    if task.status == 'completed' and task.generated_image:
        response_data['imageUrl'] = task.generated_image.url
        response_data['mimeType'] = 'image/png'
    elif task.status == 'failed':
        response_data['error'] = task.error_message or 'Image generation failed'
    elif task.status == 'processing':
        response_data['message'] = 'Image is being generated, please wait...'
    elif task.status == 'pending':
        response_data['message'] = 'Task is queued, waiting to start...'
    
    if task.completed_at:
        response_data['completed_at'] = task.completed_at.isoformat()
    
    return JsonResponse(response_data)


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
        if post.image:
            response_data['image_url'] = post.image.url
    elif post.status == 'failed':
        response_data['error'] = post.processing_error
    
    return JsonResponse(response_data)


@login_required
@require_http_methods(["POST"])
def create_post(request):
    """Create a new post - queue image processing"""
    try:
        image_url = request.POST.get('imageUrl')
        title = request.POST.get('title', '')
        description = request.POST.get('description', '')
        save_as_draft = request.POST.get('save_as_draft', 'false') == 'true'
        
        if not image_url:
            return JsonResponse({'error': 'No image provided'}, status=400)
        
        # Create post immediately with processing status or draft
        status = 'draft' if save_as_draft else 'processing'
        post = Post.objects.create(
            author=request.user,
            title=title,
            description=description,
            image_url=image_url,  # Temporary field to store URL
            status=status
        )
        
        if not save_as_draft:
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
            'status': status,
            'post_url': post.get_absolute_url(),
            'check_status_url': f'/api/post-status/{post.id}/'
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def toggle_like(request, pk):
    """Toggle like on a post"""
    post = get_object_or_404(Post, pk=pk)
    like, created = Like.objects.get_or_create(user=request.user, post=post)
    
    if not created:
        like.delete()
        is_liked = False
    else:
        is_liked = True
    
    return JsonResponse({
        'is_liked': is_liked,
        'like_count': post.like_count
    })


@login_required
@require_http_methods(["POST"])
def add_comment(request, pk):
    """Add a comment to a post"""
    post = get_object_or_404(Post, pk=pk)
    text = request.POST.get('text', '').strip()
    
    if not text:
        return JsonResponse({'error': 'Comment text is required'}, status=400)
    
    comment = Comment.objects.create(
        user=request.user,
        post=post,
        text=text
    )
    
    return JsonResponse({
        'success': True,
        'comment': {
            'id': comment.id,
            'text': comment.text,
            'user': comment.user.username,
            'created_at': comment.created_at.isoformat(),
        }
    })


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


def signup(request):
    """User signup"""
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        password_confirm = request.POST.get('password_confirm', '')
        
        # Validation
        if not username or not email or not password:
            messages.error(request, 'All fields are required')
            return render(request, 'editor/signup.html')
        
        if password != password_confirm:
            messages.error(request, 'Passwords do not match')
            return render(request, 'editor/signup.html')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, f'Username "{username}" already exists. Please log in instead.')
            return render(request, 'editor/signup.html')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, f'Email "{email}" is already registered. Please log in instead.')
            return render(request, 'editor/signup.html')
        
        try:
            user = User.objects.create_user(username=username, email=email, password=password)
            UserProfile.objects.get_or_create(user=user)
            login(request, user)
            messages.success(request, 'Account created successfully!')
            return redirect('editor')
        except Exception as e:
            messages.error(request, f'An error occurred during signup: {str(e)}')
            return render(request, 'editor/signup.html')
    
    return render(request, 'editor/signup.html')


def login_view(request):
    """User login"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            next_url = request.GET.get('next', 'editor')
            return redirect(next_url)
        else:
            messages.error(request, 'Invalid username or password')
    
    return render(request, 'editor/login.html')


@login_required
def logout_view(request):
    """User logout"""
    from django.contrib.auth import logout
    logout(request)
    messages.success(request, 'You have been logged out')
    return redirect('landing')


@login_required
def my_creations(request):
    """User's collection of created infographics"""
    status_filter = request.GET.get('status', 'all')
    
    posts = Post.objects.filter(author=request.user)
    
    if status_filter == 'published':
        posts = posts.filter(status='published')
    elif status_filter == 'draft':
        posts = posts.filter(status='draft')
    elif status_filter == 'processing':
        posts = posts.filter(status='processing')
    
    posts = posts.order_by('-created_at')
    
    paginator = Paginator(posts, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Stats
    stats = {
        'total': Post.objects.filter(author=request.user).count(),
        'published': Post.objects.filter(author=request.user, status='published').count(),
        'draft': Post.objects.filter(author=request.user, status='draft').count(),
        'processing': Post.objects.filter(author=request.user, status='processing').count(),
    }
    
    context = {
        'page_obj': page_obj,
        'posts': page_obj,
        'status_filter': status_filter,
        'stats': stats,
    }
    return render(request, 'editor/my_creations.html', context)


@login_required
@require_http_methods(["GET", "POST"])
def edit_post(request, pk):
    """Edit a post"""
    post = get_object_or_404(Post, pk=pk, author=request.user)
    
    if request.method == 'POST':
        post.title = request.POST.get('title', '')
        post.description = request.POST.get('description', '')
        post.save()
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'post_url': post.get_absolute_url()
            })
        messages.success(request, 'Post updated successfully')
        return redirect('post_detail', pk=post.pk)
    
    context = {
        'post': post,
    }
    return render(request, 'editor/edit_post.html', context)


@login_required
@require_http_methods(["POST"])
def delete_post(request, pk):
    """Delete a post"""
    post = get_object_or_404(Post, pk=pk, author=request.user)
    post.delete()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True})
    
    messages.success(request, 'Post deleted successfully')
    return redirect('my_creations')


@login_required
@require_http_methods(["POST"])
def publish_draft(request, pk):
    """Publish a draft post"""
    post = get_object_or_404(Post, pk=pk, author=request.user)
    
    if post.status != 'draft':
        return JsonResponse({'error': 'Post is not a draft'}, status=400)
    
    if not post.image_url:
        return JsonResponse({'error': 'Post has no image'}, status=400)
    
    # Change status to processing and queue image processing
    post.status = 'processing'
    post.save()
    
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
        'status': 'processing',
        'check_status_url': f'/api/post-status/{post.id}/'
    })
