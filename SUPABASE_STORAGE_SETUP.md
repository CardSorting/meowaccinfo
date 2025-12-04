# Supabase Storage Setup Guide

This guide explains how to set up and use Supabase Storage for media files in the Nekomimi Magic Editor.

## Overview

Supabase Storage provides a scalable, cloud-based solution for storing media files (images, videos, etc.) that integrates seamlessly with your Supabase project. This is especially important for Cloud Run deployments where local storage is ephemeral.

## Benefits

- ✅ **Persistent Storage**: Files persist across container restarts
- ✅ **Scalable**: No storage limits (within Supabase plan)
- ✅ **CDN Integration**: Fast global delivery
- ✅ **Easy Integration**: Works with existing Supabase project
- ✅ **Public/Private Access**: Control file visibility

## Prerequisites

1. **Supabase Project**: You need an active Supabase project
2. **Service Role Key**: Required for server-side storage operations
3. **Bucket Created**: Storage bucket must exist (can be created via management command)

## Step 1: Get Supabase Credentials

1. Go to [Supabase Dashboard](https://app.supabase.com)
2. Select your project
3. Go to **Settings** > **API**
4. Copy the following:
   - **Project URL** → `SUPABASE_URL`
   - **service_role** key → `SUPABASE_KEY` (⚠️ Keep this secret!)

## Step 2: Create Storage Bucket

### Option A: Using Django Management Command (Recommended)

```bash
# Set environment variables
export SUPABASE_URL=https://your-project.supabase.co
export SUPABASE_KEY=your-service-role-key
export SUPABASE_STORAGE_BUCKET=media

# Create the bucket
python manage.py setup_supabase_storage

# Or with custom options
python manage.py setup_supabase_storage --bucket-name media --public
```

### Option B: Using Supabase Dashboard

1. Go to **Storage** in your Supabase Dashboard
2. Click **New bucket**
3. Name it `media` (or your preferred name)
4. Set it as **Public** (for public media files) or **Private** (for authenticated access)
5. Click **Create bucket**

### Option C: Using Supabase CLI

```bash
# Install Supabase CLI if needed
npm install -g supabase

# Login
supabase login

# Create bucket
supabase storage create media --public
```

## Step 3: Configure Django Settings

Add the following to your `.env` file or environment variables:

```env
# Enable Supabase Storage
USE_SUPABASE_STORAGE=True

# Supabase credentials
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-service-role-key

# Storage bucket name
SUPABASE_STORAGE_BUCKET=media
```

## Step 4: Verify Setup

### Check Bucket Exists

```bash
python manage.py setup_supabase_storage --list
```

### Test File Upload

1. Start your Django application
2. Upload a test image through your application
3. Check Supabase Dashboard > Storage > media bucket
4. Verify the file appears in the bucket

## Configuration Options

### Public vs Private Buckets

**Public Buckets:**
- Files are accessible via public URLs
- No authentication required
- Good for: User avatars, public posts, thumbnails

**Private Buckets:**
- Files require authentication to access
- Use signed URLs for temporary access
- Good for: Private documents, user-specific files

### Bucket Settings

When creating a bucket, you can configure:

- **File Size Limit**: Maximum file size (default: 50MB)
- **Allowed MIME Types**: Restrict file types (images, videos, etc.)
- **Public Access**: Whether files are publicly accessible

## Usage in Code

Once configured, Django will automatically use Supabase Storage for all `ImageField` and `FileField` uploads:

```python
# In your models.py
class Post(models.Model):
    image = models.ImageField(upload_to='posts/')
    # Files will automatically be stored in Supabase Storage
```

The storage backend handles:
- File uploads
- File downloads
- File deletion
- URL generation
- File existence checks

## File URLs

When using Supabase Storage, file URLs are automatically generated:

```python
# In templates or views
{{ post.image.url }}
# Returns: https://your-project.supabase.co/storage/v1/object/public/media/posts/image.jpg
```

## Migration from Local Storage

If you're migrating from local storage to Supabase Storage:

1. **Backup existing files**: Copy files from `media/` directory
2. **Enable Supabase Storage**: Set `USE_SUPABASE_STORAGE=True`
3. **Upload existing files**: Use a migration script or manually upload
4. **Update file references**: Ensure database records point to correct paths

### Migration Script Example

```python
# management/commands/migrate_to_supabase_storage.py
from django.core.management.base import BaseCommand
from django.core.files.storage import default_storage
from editor.models import Post, UserProfile, ImageGenerationTask
import os

class Command(BaseCommand):
    help = 'Migrate files from local storage to Supabase Storage'

    def handle(self, *args, **options):
        # This would need to be implemented based on your needs
        # Iterate through models with file fields
        # Read from local storage and save to Supabase Storage
        pass
```

## Troubleshooting

### Files Not Uploading

1. **Check credentials**: Verify `SUPABASE_URL` and `SUPABASE_KEY` are correct
2. **Check bucket exists**: Run `python manage.py setup_supabase_storage --list`
3. **Check permissions**: Ensure service role key has storage access
4. **Check logs**: Look for errors in Django logs

### Files Not Accessible

1. **Check bucket is public**: If using public URLs, bucket must be public
2. **Check file path**: Verify file path in database matches bucket structure
3. **Check CORS**: If accessing from frontend, configure CORS in Supabase

### Storage Backend Errors

1. **Check Supabase SDK**: Ensure `supabase` package is installed
2. **Check network**: Verify application can reach Supabase API
3. **Check service role key**: Must use service role key, not anon key

## Security Best Practices

1. ✅ **Use Service Role Key**: Only use service role key on server-side
2. ✅ **Never Commit Keys**: Store keys in environment variables or secret manager
3. ✅ **Use Private Buckets**: For sensitive files, use private buckets with signed URLs
4. ✅ **Set File Size Limits**: Configure maximum file size in bucket settings
5. ✅ **Restrict MIME Types**: Only allow necessary file types
6. ✅ **Enable RLS**: Use Row Level Security for fine-grained access control

## Cost Considerations

Supabase Storage pricing:
- **Free Tier**: 1 GB storage, 2 GB bandwidth/month
- **Pro Tier**: 100 GB storage, 200 GB bandwidth/month
- **Team Tier**: 500 GB storage, 1 TB bandwidth/month

Monitor usage in Supabase Dashboard > Settings > Usage

## Additional Resources

- [Supabase Storage Documentation](https://supabase.com/docs/guides/storage)
- [Supabase Python Client](https://github.com/supabase/supabase-py)
- [Django File Storage](https://docs.djangoproject.com/en/stable/topics/files/)

## Support

For issues or questions:
1. Check Django logs for error messages
2. Check Supabase Dashboard > Logs
3. Verify environment variables are set correctly
4. Test Supabase connection: `python manage.py setup_supabase_storage --list`

