from django.urls import path, include
from . import views

urlpatterns = [
    # Landing page
    path('', views.landing, name='landing'),
    
    # Editor
    path('editor/', views.index, name='editor'),
    path('api/generate/', views.generate_image, name='generate_image'),
    path('api/task-status/<int:task_id>/', views.task_status, name='task_status'),
    
    # Authentication
    path('signup/', views.signup, name='signup'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # Social features
    path('feed/', views.feed, name='feed'),
    path('post/<int:pk>/', views.post_detail, name='post_detail'),
    path('user/<str:username>/', views.user_profile, name='user_profile'),
    
    # API endpoints
    path('api/post/create/', views.create_post, name='create_post'),
    path('api/post-status/<int:post_id>/', views.post_status, name='post_status'),
    path('api/post/<int:pk>/like/', views.toggle_like, name='toggle_like'),
    path('api/post/<int:pk>/comment/', views.add_comment, name='add_comment'),
    path('api/user/<str:username>/follow/', views.toggle_follow, name='toggle_follow'),
    
    # Collections and management
    path('my-creations/', views.my_creations, name='my_creations'),
    path('post/<int:pk>/edit/', views.edit_post, name='edit_post'),
    path('api/post/<int:pk>/delete/', views.delete_post, name='delete_post'),
    path('api/post/<int:pk>/publish/', views.publish_draft, name='publish_draft'),
    
    # Django-RQ admin interface
    path('django-rq/', include('django_rq.urls')),
]
