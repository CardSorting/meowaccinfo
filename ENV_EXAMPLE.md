# Environment Variables Example

This document provides an example `.env` file with all the environment variables used by the Nekomimi Magic Editor application.

## Quick Start

1. Copy the example below to create your `.env` file
2. Replace placeholder values with your actual credentials
3. Never commit the `.env` file to version control (it should be in `.gitignore`)

## Example .env File

```env
# Django Settings
# ==============
# Secret key for Django - MUST be changed in production!
# Generate a new one with: python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
SECRET_KEY=django-insecure-change-this-in-production-please-use-a-secure-random-key

# Debug mode - set to False in production
DEBUG=True

# Allowed hosts - comma-separated list of domain names
# In production, use your actual domain: example.com,www.example.com
ALLOWED_HOSTS=localhost,127.0.0.1

# Gemini API Configuration
# =======================
# Get your API key from: https://makersuite.google.com/app/apikey
# or https://aistudio.google.com/app/apikey
GEMINI_API_KEY=your-gemini-api-key-here

# Supabase Database Configuration
# ===============================
# Get these values from your Supabase project settings:
# 1. Go to https://app.supabase.com
# 2. Select your project
# 3. Go to Settings > Database
# 4. Find "Connection string" or "Connection pooling"
# 5. Use the "URI" format or extract individual values
SUPABASE_DB_NAME=postgres
SUPABASE_DB_USER=postgres
SUPABASE_DB_PASSWORD=your-supabase-db-password
SUPABASE_DB_HOST=db.your-project-ref.supabase.co
SUPABASE_DB_PORT=5432

# Supabase Storage Configuration (for media files)
# ================================================
# Get these values from your Supabase project settings:
# 1. Go to https://app.supabase.com
# 2. Select your project
# 3. Go to Settings > API
# 4. Copy the "Project URL" (SUPABASE_URL)
# 5. Copy the "service_role" key (SUPABASE_KEY) - Keep this secret!
# 6. Go to Storage and create a bucket named "media" (or your preferred name)
USE_SUPABASE_STORAGE=False
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_KEY=your-supabase-service-role-key
SUPABASE_STORAGE_BUCKET=media

# Advanced Supabase Storage Configuration (Optional)
# ================================================
# These settings control retry behavior, timeouts, and file validation
SUPABASE_STORAGE_MAX_RETRIES=3
SUPABASE_STORAGE_TIMEOUT=30
SUPABASE_STORAGE_MAX_FILE_SIZE=52428800
SUPABASE_STORAGE_ALLOWED_EXTENSIONS=jpg,jpeg,png,gif,webp

# Redis Configuration (for Django-RQ)
# ===================================
# Default Redis connection settings
# If using a remote Redis server, update these values
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=

# For production with Redis Cloud or other services:
# REDIS_HOST=your-redis-host.redis.cloud
# REDIS_PORT=12345
# REDIS_DB=0
# REDIS_PASSWORD=your-redis-password-here
```

## Environment Variables Reference

### Django Settings

#### `SECRET_KEY`
- **Required:** Yes
- **Description:** Django secret key used for cryptographic signing
- **Example:** `django-insecure-change-this-in-production-please-use-a-secure-random-key`
- **Generate:** `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`
- **Security:** ⚠️ **CRITICAL** - Never share or commit this key!

#### `DEBUG`
- **Required:** No (defaults to `True`)
- **Description:** Enable/disable Django debug mode
- **Values:** `True` or `False`
- **Production:** Must be `False` in production
- **Example:** `DEBUG=True`

#### `ALLOWED_HOSTS`
- **Required:** No (defaults to `localhost,127.0.0.1`)
- **Description:** Comma-separated list of allowed hostnames
- **Format:** `host1,host2,host3`
- **Example:** `ALLOWED_HOSTS=localhost,127.0.0.1,example.com`
- **Production:** Must include your actual domain name(s)

### Gemini API

#### `GEMINI_API_KEY`
- **Required:** Yes (for image generation)
- **Description:** Google Gemini API key for image generation
- **Get Key:** 
  - https://makersuite.google.com/app/apikey
  - or https://aistudio.google.com/app/apikey
- **Example:** `GEMINI_API_KEY=AIzaSyAbCdEfGhIjKlMnOpQrStUvWxYz1234567`
- **Security:** ⚠️ Keep this secret - don't commit to version control

### Supabase Database Configuration

#### `SUPABASE_DB_NAME`
- **Required:** Yes
- **Description:** PostgreSQL database name (usually `postgres`)
- **Example:** `SUPABASE_DB_NAME=postgres`
- **Get Value:** Supabase Dashboard > Settings > Database > Connection string

#### `SUPABASE_DB_USER`
- **Required:** Yes
- **Description:** PostgreSQL database user (usually `postgres`)
- **Example:** `SUPABASE_DB_USER=postgres`
- **Get Value:** Supabase Dashboard > Settings > Database > Connection string

#### `SUPABASE_DB_PASSWORD`
- **Required:** Yes
- **Description:** PostgreSQL database password
- **Example:** `SUPABASE_DB_PASSWORD=your-secure-password-here`
- **Get Value:** Supabase Dashboard > Settings > Database > Database password
- **Security:** ⚠️ Keep this secret - don't commit to version control

#### `SUPABASE_DB_HOST`
- **Required:** Yes
- **Description:** Supabase database hostname
- **Format:** `db.your-project-ref.supabase.co`
- **Example:** `SUPABASE_DB_HOST=db.abcdefghijklmnop.supabase.co`
- **Get Value:** Supabase Dashboard > Settings > Database > Connection string

#### `SUPABASE_DB_PORT`
- **Required:** No (defaults to `5432`)
- **Description:** PostgreSQL database port
- **Default:** `5432`
- **Example:** `SUPABASE_DB_PORT=5432`

### Redis Configuration (Django-RQ)

#### `REDIS_HOST`
- **Required:** No (defaults to `localhost`)
- **Description:** Redis server hostname or IP address
- **Local:** `localhost`
- **Remote:** `your-redis-host.redis.cloud` or IP address
- **Example:** `REDIS_HOST=localhost`

#### `REDIS_PORT`
- **Required:** No (defaults to `6379`)
- **Description:** Redis server port number
- **Default:** `6379`
- **Example:** `REDIS_PORT=6379`

#### `REDIS_DB`
- **Required:** No (defaults to `0`)
- **Description:** Redis database number (0-15)
- **Default:** `0`
- **Example:** `REDIS_DB=0`

#### `REDIS_PASSWORD`
- **Required:** No (defaults to empty string)
- **Description:** Redis server password (if authentication is enabled)
- **Local:** Usually empty
- **Production:** Usually required for cloud Redis services
- **Example:** `REDIS_PASSWORD=your-secure-redis-password`

### Supabase Storage Configuration

#### `USE_SUPABASE_STORAGE`
- **Required:** No (defaults to `False`)
- **Description:** Enable Supabase Storage for media files
- **Values:** `True` or `False`
- **Production:** Recommended to set to `True` for Cloud Run deployment
- **Example:** `USE_SUPABASE_STORAGE=True`

#### `SUPABASE_URL`
- **Required:** Yes (if `USE_SUPABASE_STORAGE=True`)
- **Description:** Your Supabase project URL
- **Format:** `https://your-project-ref.supabase.co`
- **Get Value:** Supabase Dashboard > Settings > API > Project URL
- **Example:** `SUPABASE_URL=https://abcdefghijklmnop.supabase.co`
- **Security:** ⚠️ This is public, but keep it secure

#### `SUPABASE_KEY`
- **Required:** Yes (if `USE_SUPABASE_STORAGE=True`)
- **Description:** Supabase service role key for storage operations
- **Get Value:** Supabase Dashboard > Settings > API > service_role key
- **Example:** `SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...`
- **Security:** ⚠️ **CRITICAL** - This is a service role key with admin access. Never share or commit!

#### `SUPABASE_STORAGE_BUCKET`
- **Required:** No (defaults to `media`)
- **Description:** Name of the Supabase Storage bucket for media files
- **Example:** `SUPABASE_STORAGE_BUCKET=media`
- **Setup:** Create the bucket in Supabase Dashboard > Storage, or use: `python manage.py setup_supabase_storage`

#### `SUPABASE_STORAGE_MAX_RETRIES`
- **Required:** No (defaults to `3`)
- **Description:** Maximum number of retry attempts for failed operations
- **Example:** `SUPABASE_STORAGE_MAX_RETRIES=3`
- **Note:** Uses exponential backoff (1s, 2s, 4s, etc.)

#### `SUPABASE_STORAGE_TIMEOUT`
- **Required:** No (defaults to `30`)
- **Description:** Timeout in seconds for Supabase API operations
- **Example:** `SUPABASE_STORAGE_TIMEOUT=30`
- **Note:** Increase for slow networks or large file uploads

#### `SUPABASE_STORAGE_MAX_FILE_SIZE`
- **Required:** No (defaults to `52428800` = 50MB)
- **Description:** Maximum file size in bytes allowed for uploads
- **Example:** `SUPABASE_STORAGE_MAX_FILE_SIZE=104857600` (100MB)
- **Note:** Must match or be less than Supabase bucket file size limit

#### `SUPABASE_STORAGE_ALLOWED_EXTENSIONS`
- **Required:** No (defaults to `None` = all extensions allowed)
- **Description:** Comma-separated list of allowed file extensions
- **Example:** `SUPABASE_STORAGE_ALLOWED_EXTENSIONS=jpg,jpeg,png,gif,webp`
- **Note:** Leave empty to allow all extensions (not recommended for production)

## Setup Instructions

### 1. Create .env File

```bash
# In the project root directory
cp ENV_EXAMPLE.md .env
# Or create manually:
touch .env
```

### 2. Edit .env File

Open `.env` in your editor and fill in the values:

```bash
# Required
SECRET_KEY=your-generated-secret-key-here
GEMINI_API_KEY=your-gemini-api-key-here

# Supabase Database (Required)
SUPABASE_DB_NAME=postgres
SUPABASE_DB_USER=postgres
SUPABASE_DB_PASSWORD=your-supabase-db-password
SUPABASE_DB_HOST=db.your-project-ref.supabase.co
SUPABASE_DB_PORT=5432

# Optional (have defaults)
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=
```

### 3. Verify .env is in .gitignore

Make sure your `.gitignore` includes:

```
.env
.env.local
.env.*.local
```

### 4. Load Environment Variables

The project uses `python-dotenv` to load the `.env` file automatically. This is already configured in `settings.py`:

```python
from dotenv import load_dotenv
load_dotenv()  # Loads .env file
```

## Production Deployment

### Security Checklist

- [ ] Generate a new `SECRET_KEY` (never use the example one)
- [ ] Set `DEBUG=False`
- [ ] Update `ALLOWED_HOSTS` with your actual domain(s)
- [ ] Use secure Redis password
- [ ] Store API keys securely (use secrets management service)
- [ ] Never commit `.env` file to version control
- [ ] Use environment-specific `.env` files (`.env.production`, `.env.staging`)

### Production Example

```env
# Production .env (example)
SECRET_KEY=your-very-long-random-secret-key-generated-securely
DEBUG=False
ALLOWED_HOSTS=example.com,www.example.com,api.example.com
GEMINI_API_KEY=your-production-gemini-key

# Supabase Database
SUPABASE_DB_NAME=postgres
SUPABASE_DB_USER=postgres
SUPABASE_DB_PASSWORD=your-production-supabase-password
SUPABASE_DB_HOST=db.your-project-ref.supabase.co
SUPABASE_DB_PORT=5432

REDIS_HOST=your-redis-cloud-host.redis.cloud
REDIS_PORT=12345
REDIS_DB=0
REDIS_PASSWORD=your-secure-redis-password
```

## Testing Environment Variables

You can verify your environment variables are loaded correctly:

```python
# In Django shell: python manage.py shell
from django.conf import settings
print(f"DEBUG: {settings.DEBUG}")
print(f"ALLOWED_HOSTS: {settings.ALLOWED_HOSTS}")
print(f"GEMINI_API_KEY: {'Set' if settings.GEMINI_API_KEY else 'Not Set'}")
print(f"Redis Host: {settings.RQ_QUEUES['default']['HOST']}")
```

## Troubleshooting

### Environment Variables Not Loading

1. **Check file location:** `.env` must be in the project root (same directory as `manage.py`)
2. **Check file name:** Must be exactly `.env` (not `.env.txt` or `env`)
3. **Check python-dotenv:** Ensure `python-dotenv` is installed: `pip install python-dotenv`
4. **Restart server:** After changing `.env`, restart Django: `python manage.py runserver`

### Redis Connection Issues

1. **Check Redis is running:**
   ```bash
   # macOS
   brew services list
   brew services start redis
   
   # Linux
   sudo systemctl status redis
   sudo systemctl start redis
   ```

2. **Test Redis connection:**
   ```bash
   redis-cli ping
   # Should return: PONG
   ```

3. **Check environment variables:**
   ```bash
   echo $REDIS_HOST
   echo $REDIS_PORT
   ```

### Gemini API Issues

1. **Verify API key is set:**
   ```python
   from django.conf import settings
   print(settings.GEMINI_API_KEY)
   ```

2. **Test API key:**
   - Visit https://aistudio.google.com/
   - Check if your API key is valid
   - Ensure billing is enabled if required

## Additional Resources

- [Django Settings Documentation](https://docs.djangoproject.com/en/stable/topics/settings/)
- [python-dotenv Documentation](https://pypi.org/project/python-dotenv/)
- [Google Gemini API Documentation](https://ai.google.dev/docs)
- [Redis Documentation](https://redis.io/docs/)
- [Django-RQ Documentation](https://github.com/rq/django-rq)

## Notes

- All environment variables are optional except `SECRET_KEY` and `GEMINI_API_KEY` (if using image generation)
- Default values are provided in `settings.py` for most variables
- The `.env` file is loaded automatically when Django starts
- Environment variables take precedence over defaults in `settings.py`
- For production, consider using a secrets management service (AWS Secrets Manager, HashiCorp Vault, etc.)

