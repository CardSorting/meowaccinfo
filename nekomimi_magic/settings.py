"""
Django settings for nekomimi_magic project.
"""

from pathlib import Path
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/5.0/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get('SECRET_KEY', 'django-insecure-change-this-in-production')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.environ.get('DEBUG', 'True') == 'True'

# Cloud Run sets PORT environment variable
PORT = os.environ.get('PORT', '8000')

# ALLOWED_HOSTS - handle Cloud Run and custom domains
allowed_hosts_str = os.environ.get('ALLOWED_HOSTS', 'localhost,127.0.0.1')
ALLOWED_HOSTS = [host.strip() for host in allowed_hosts_str.split(',') if host.strip()]

# For Cloud Run, add the service URL pattern
# Cloud Run services are accessible at: https://SERVICE_NAME-PROJECT_ID.REGION.run.app
# This will be set via environment variable in Cloud Run
if os.environ.get('K_SERVICE'):
    # Running on Cloud Run
    project_id = os.environ.get('GOOGLE_CLOUD_PROJECT', '')
    region = os.environ.get('GOOGLE_CLOUD_REGION', 'us-central1')
    service_name = os.environ.get('K_SERVICE', '')
    if service_name:
        # Add Cloud Run default domain
        cloud_run_host = f'{service_name}-{project_id}.{region}.run.app'
        if cloud_run_host not in ALLOWED_HOSTS:
            ALLOWED_HOSTS.append(cloud_run_host)
        # Also add without project ID (newer format)
        cloud_run_host_alt = f'{service_name}.{region}.run.app'
        if cloud_run_host_alt not in ALLOWED_HOSTS:
            ALLOWED_HOSTS.append(cloud_run_host_alt)


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django_rq',
    'whitenoise.runserver_nostatic',  # Disable static file serving in development
    'editor.apps.EditorConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # Add WhiteNoise for static files
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'nekomimi_magic.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'nekomimi_magic.wsgi.application'


# Database
# https://docs.djangoproject.com/en/5.0/ref/settings/#databases

# Use SQLite for local development (DEBUG=True), PostgreSQL/Supabase for production
if DEBUG:
    # Local development with SQLite
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
else:
    # Production with Supabase PostgreSQL
    SUPABASE_DB_HOST = os.environ.get('SUPABASE_DB_HOST', '')
    SUPABASE_DB_NAME = os.environ.get('SUPABASE_DB_NAME', '')
    SUPABASE_DB_USER = os.environ.get('SUPABASE_DB_USER', '')
    SUPABASE_DB_PASSWORD = os.environ.get('SUPABASE_DB_PASSWORD', '')
    
    if not SUPABASE_DB_HOST or not SUPABASE_DB_NAME:
        # Fallback to SQLite if Supabase credentials are missing
        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': BASE_DIR / 'db.sqlite3',
            }
        }
    else:
        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.postgresql',
                'NAME': SUPABASE_DB_NAME,
                'USER': SUPABASE_DB_USER,
                'PASSWORD': SUPABASE_DB_PASSWORD,
                'HOST': SUPABASE_DB_HOST,
                'PORT': os.environ.get('SUPABASE_DB_PORT', '5432'),
                'OPTIONS': {
                    'sslmode': 'require',
                },
                'CONN_MAX_AGE': 0,  # Close connections after each request (important for RQ workers)
            }
        }


# Password validation
# https://docs.djangoproject.com/en/5.0/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.0/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.0/howto/static-files/

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

STATICFILES_DIRS = [
    BASE_DIR / 'static',
]

# WhiteNoise configuration for static files
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

# Media files (user uploads)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# File upload settings
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10MB
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # 10MB

# Default primary key field type
# https://docs.djangoproject.com/en/5.0/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Gemini API Key
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY', '')

# Login settings
LOGIN_URL = '/login/'
LOGIN_REDIRECT_URL = '/feed/'
LOGOUT_REDIRECT_URL = '/feed/'

# Django-RQ Configuration
RQ_QUEUES = {
    'default': {
        'HOST': os.environ.get('REDIS_HOST', 'localhost'),
        'PORT': int(os.environ.get('REDIS_PORT', 6379)),
        'DB': int(os.environ.get('REDIS_DB', 0)),
        'PASSWORD': os.environ.get('REDIS_PASSWORD', ''),
        'DEFAULT_TIMEOUT': 360,  # 6 minutes timeout
        'CONNECTION_KWARGS': {
            'socket_connect_timeout': 5,
        },
    },
    'high_priority': {
        'HOST': os.environ.get('REDIS_HOST', 'localhost'),
        'PORT': int(os.environ.get('REDIS_PORT', 6379)),
        'DB': int(os.environ.get('REDIS_DB', 0)),
        'PASSWORD': os.environ.get('REDIS_PASSWORD', ''),
        'DEFAULT_TIMEOUT': 300,  # 5 minutes for critical tasks
        'CONNECTION_KWARGS': {
            'socket_connect_timeout': 5,
        },
    },
    'image_processing': {
        'HOST': os.environ.get('REDIS_HOST', 'localhost'),
        'PORT': int(os.environ.get('REDIS_PORT', 6379)),
        'DB': int(os.environ.get('REDIS_DB', 0)),
        'PASSWORD': os.environ.get('REDIS_PASSWORD', ''),
        'DEFAULT_TIMEOUT': 600,  # 10 minutes for image processing
        'CONNECTION_KWARGS': {
            'socket_connect_timeout': 5,
        },
    },
    'low_priority': {
        'HOST': os.environ.get('REDIS_HOST', 'localhost'),
        'PORT': int(os.environ.get('REDIS_PORT', 6379)),
        'DB': int(os.environ.get('REDIS_DB', 0)),
        'PASSWORD': os.environ.get('REDIS_PASSWORD', ''),
        'DEFAULT_TIMEOUT': 1800,  # 30 minutes for cleanup tasks
        'CONNECTION_KWARGS': {
            'socket_connect_timeout': 5,
        },
    },
}

# Security settings for production
if not DEBUG:
    # HTTPS settings
    SECURE_SSL_REDIRECT = os.environ.get('SECURE_SSL_REDIRECT', 'False') == 'True'
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'
    
    # HSTS settings
    SECURE_HSTS_SECONDS = 31536000  # 1 year
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

# Supabase Storage Configuration
# Use Supabase Storage for media files when configured
USE_SUPABASE_STORAGE = os.environ.get('USE_SUPABASE_STORAGE', 'False') == 'True'
SUPABASE_URL = os.environ.get('SUPABASE_URL', '')
SUPABASE_KEY = os.environ.get('SUPABASE_KEY', '')  # Service role key for storage operations
SUPABASE_STORAGE_BUCKET = os.environ.get('SUPABASE_STORAGE_BUCKET', 'media')

# Advanced Supabase Storage settings (optional)
SUPABASE_STORAGE_MAX_RETRIES = int(os.environ.get('SUPABASE_STORAGE_MAX_RETRIES', '3'))
SUPABASE_STORAGE_TIMEOUT = int(os.environ.get('SUPABASE_STORAGE_TIMEOUT', '30'))  # seconds
SUPABASE_STORAGE_MAX_FILE_SIZE = int(os.environ.get('SUPABASE_STORAGE_MAX_FILE_SIZE', str(50 * 1024 * 1024)))  # 50MB default
SUPABASE_STORAGE_ALLOWED_EXTENSIONS = os.environ.get('SUPABASE_STORAGE_ALLOWED_EXTENSIONS', '').split(',') if os.environ.get('SUPABASE_STORAGE_ALLOWED_EXTENSIONS') else None

# Configure default file storage
if USE_SUPABASE_STORAGE and SUPABASE_URL and SUPABASE_KEY:
    DEFAULT_FILE_STORAGE = 'editor.storage.SupabaseStorage'
    # Media URL will be served from Supabase
    MEDIA_URL = f'{SUPABASE_URL}/storage/v1/object/public/{SUPABASE_STORAGE_BUCKET}/'
else:
    # Use local filesystem storage (default)
    DEFAULT_FILE_STORAGE = 'django.core.files.storage.FileSystemStorage'
    MEDIA_URL = '/media/'

