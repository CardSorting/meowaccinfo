# Cloud Run Deployment Guide

This guide will help you deploy the Nekomimi Magic Editor to Google Cloud Run.

## Prerequisites

1. **Google Cloud Account** with billing enabled
2. **Google Cloud SDK (gcloud)** installed and configured
3. **Docker** installed (for local testing)
4. **Supabase PostgreSQL database** set up
5. **Redis instance** (Cloud Memorystore or Redis Cloud)
6. **Google Gemini API key**

## Step 1: Set Up Google Cloud Project

```bash
# Set your project ID
export PROJECT_ID=your-project-id
gcloud config set project $PROJECT_ID

# Enable required APIs
gcloud services enable \
    cloudbuild.googleapis.com \
    run.googleapis.com \
    containerregistry.googleapis.com \
    secretmanager.googleapis.com
```

## Step 2: Set Up Secrets (Recommended)

Store sensitive environment variables in Google Secret Manager:

```bash
# Create secrets
echo -n "your-secret-key" | gcloud secrets create django-secret-key --data-file=-
echo -n "your-gemini-api-key" | gcloud secrets create gemini-api-key --data-file=-
echo -n "your-supabase-db-password" | gcloud secrets create supabase-db-password --data-file=-
echo -n "your-redis-password" | gcloud secrets create redis-password --data-file=-

# Grant Cloud Run service account access
export PROJECT_NUMBER=$(gcloud projects describe $PROJECT_ID --format="value(projectNumber)")
gcloud secrets add-iam-policy-binding django-secret-key \
    --member="serviceAccount:$PROJECT_NUMBER-compute@developer.gserviceaccount.com" \
    --role="roles/secretmanager.secretAccessor"
gcloud secrets add-iam-policy-binding gemini-api-key \
    --member="serviceAccount:$PROJECT_NUMBER-compute@developer.gserviceaccount.com" \
    --role="roles/secretmanager.secretAccessor"
gcloud secrets add-iam-policy-binding supabase-db-password \
    --member="serviceAccount:$PROJECT_NUMBER-compute@developer.gserviceaccount.com" \
    --role="roles/secretmanager.secretAccessor"
gcloud secrets add-iam-policy-binding redis-password \
    --member="serviceAccount:$PROJECT_NUMBER-compute@developer.gserviceaccount.com" \
    --role="roles/secretmanager.secretAccessor"
```

## Step 3: Build and Deploy

### Option A: Using Cloud Build (Recommended)

```bash
# Submit build to Cloud Build
gcloud builds submit --config cloudbuild.yaml

# Or trigger from GitHub (set up Cloud Build trigger)
```

### Option B: Manual Deployment

```bash
# Build the image
docker build -t gcr.io/$PROJECT_ID/nekomimi-magic-editor:latest .

# Push to Container Registry
docker push gcr.io/$PROJECT_ID/nekomimi-magic-editor:latest

# Deploy to Cloud Run
gcloud run deploy nekomimi-magic-editor \
    --image gcr.io/$PROJECT_ID/nekomimi-magic-editor:latest \
    --platform managed \
    --region us-central1 \
    --allow-unauthenticated \
    --memory 2Gi \
    --cpu 2 \
    --timeout 300 \
    --max-instances 10 \
    --min-instances 0 \
    --set-env-vars "PORT=8080,DEBUG=False" \
    --set-secrets "SECRET_KEY=django-secret-key:latest,GEMINI_API_KEY=gemini-api-key:latest,SUPABASE_DB_PASSWORD=supabase-db-password:latest,REDIS_PASSWORD=redis-password:latest" \
    --update-env-vars "SUPABASE_DB_HOST=db.your-project.supabase.co,SUPABASE_DB_NAME=postgres,SUPABASE_DB_USER=postgres,SUPABASE_DB_PORT=5432,REDIS_HOST=your-redis-host,REDIS_PORT=6379,REDIS_DB=0"
```

## Step 4: Set Environment Variables

If not using Secret Manager, set environment variables directly:

```bash
gcloud run services update nekomimi-magic-editor \
    --region us-central1 \
    --update-env-vars \
        "SECRET_KEY=your-secret-key,\
        DEBUG=False,\
        ALLOWED_HOSTS=your-service-url.run.app,\
        GEMINI_API_KEY=your-gemini-api-key,\
        SUPABASE_DB_HOST=db.your-project.supabase.co,\
        SUPABASE_DB_NAME=postgres,\
        SUPABASE_DB_USER=postgres,\
        SUPABASE_DB_PASSWORD=your-db-password,\
        SUPABASE_DB_PORT=5432,\
        REDIS_HOST=your-redis-host,\
        REDIS_PORT=6379,\
        REDIS_DB=0,\
        REDIS_PASSWORD=your-redis-password"
```

## Step 5: Run Database Migrations

```bash
# Get the service URL
export SERVICE_URL=$(gcloud run services describe nekomimi-magic-editor \
    --region us-central1 \
    --format 'value(status.url)')

# Run migrations using Cloud Run Jobs or Cloud Build
gcloud run jobs create django-migrate \
    --image gcr.io/$PROJECT_ID/nekomimi-magic-editor:latest \
    --region us-central1 \
    --set-env-vars "PORT=8080,DEBUG=False" \
    --command python \
    --args manage.py,migrate \
    --max-retries 1

# Execute the job
gcloud run jobs execute django-migrate --region us-central1
```

Or run migrations manually:

```bash
# Create a temporary Cloud Run service for migrations
gcloud run deploy django-migrate \
    --image gcr.io/$PROJECT_ID/nekomimi-magic-editor:latest \
    --platform managed \
    --region us-central1 \
    --no-allow-unauthenticated \
    --memory 1Gi \
    --cpu 1 \
    --timeout 300 \
    --command python \
    --args manage.py,migrate

# Execute migration
gcloud run services update-traffic django-migrate \
    --to-latest \
    --region us-central1
```

## Step 6: Set Up Redis

### Option A: Cloud Memorystore (Recommended for GCP)

```bash
# Create Redis instance
gcloud redis instances create nekomimi-redis \
    --size=1 \
    --region=us-central1 \
    --redis-version=redis_6_x

# Get Redis host
export REDIS_HOST=$(gcloud redis instances describe nekomimi-redis \
    --region=us-central1 \
    --format='value(host)')
```

### Option B: Redis Cloud or External Redis

Use your Redis Cloud connection details in environment variables.

## Step 7: Set Up Supabase Storage for Media Files

Cloud Run has ephemeral storage, so media files should be stored in Supabase Storage for persistence.

### 7.1: Create Supabase Storage Bucket

```bash
# Option A: Using Django management command (recommended)
# First, set environment variables temporarily
export SUPABASE_URL=https://your-project.supabase.co
export SUPABASE_KEY=your-service-role-key
export SUPABASE_STORAGE_BUCKET=media

# Run the setup command
python manage.py setup_supabase_storage

# Or with custom bucket name
python manage.py setup_supabase_storage --bucket-name media --public
```

### 7.2: Configure Supabase Storage in Cloud Run

Add Supabase Storage environment variables to your Cloud Run service:

```bash
# Add to Secret Manager (recommended)
echo -n "https://your-project.supabase.co" | gcloud secrets create supabase-url --data-file=-
echo -n "your-service-role-key" | gcloud secrets create supabase-key --data-file=-

# Grant access
export PROJECT_NUMBER=$(gcloud projects describe $PROJECT_ID --format="value(projectNumber)")
gcloud secrets add-iam-policy-binding supabase-url \
    --member="serviceAccount:$PROJECT_NUMBER-compute@developer.gserviceaccount.com" \
    --role="roles/secretmanager.secretAccessor"
gcloud secrets add-iam-policy-binding supabase-key \
    --member="serviceAccount:$PROJECT_NUMBER-compute@developer.gserviceaccount.com" \
    --role="roles/secretmanager.secretAccessor"

# Update Cloud Run service
gcloud run services update nekomimi-magic-editor \
    --region us-central1 \
    --set-secrets "SUPABASE_URL=supabase-url:latest,SUPABASE_KEY=supabase-key:latest" \
    --update-env-vars "USE_SUPABASE_STORAGE=True,SUPABASE_STORAGE_BUCKET=media"
```

Or set directly (less secure):

```bash
gcloud run services update nekomimi-magic-editor \
    --region us-central1 \
    --update-env-vars \
        "USE_SUPABASE_STORAGE=True,\
        SUPABASE_URL=https://your-project.supabase.co,\
        SUPABASE_KEY=your-service-role-key,\
        SUPABASE_STORAGE_BUCKET=media"
```

### 7.3: Verify Storage Setup

After deployment, verify that files are being uploaded to Supabase:

1. Go to Supabase Dashboard > Storage
2. Check that the `media` bucket exists
3. Upload a test file through your application
4. Verify it appears in the Supabase Storage bucket

## Step 8: Set Up RQ Worker (Optional but Recommended)

For background tasks, deploy a separate Cloud Run service for the RQ worker:

```bash
# Create a worker service
gcloud run deploy nekomimi-magic-worker \
    --image gcr.io/$PROJECT_ID/nekomimi-magic-editor:latest \
    --platform managed \
    --region us-central1 \
    --no-allow-unauthenticated \
    --memory 2Gi \
    --cpu 2 \
    --timeout 3600 \
    --max-instances 5 \
    --min-instances 0 \
    --command python \
    --args manage.py,rqworker,default,high_priority,image_processing,low_priority \
    --set-env-vars "PORT=8080,DEBUG=False" \
    --set-secrets "SECRET_KEY=django-secret-key:latest,GEMINI_API_KEY=gemini-api-key:latest,SUPABASE_DB_PASSWORD=supabase-db-password:latest,REDIS_PASSWORD=redis-password:latest" \
    --update-env-vars "SUPABASE_DB_HOST=db.your-project.supabase.co,SUPABASE_DB_NAME=postgres,SUPABASE_DB_USER=postgres,SUPABASE_DB_PORT=5432,REDIS_HOST=$REDIS_HOST,REDIS_PORT=6379,REDIS_DB=0"
```

## Step 9: Configure Custom Domain (Optional)

```bash
# Map a custom domain
gcloud run domain-mappings create \
    --service nekomimi-magic-editor \
    --domain yourdomain.com \
    --region us-central1

# Follow the DNS verification steps
```

## Step 10: Monitor and Logs

```bash
# View logs
gcloud run services logs read nekomimi-magic-editor --region us-central1

# View metrics in Cloud Console
# https://console.cloud.google.com/run
```

## Environment Variables Reference

### Required Variables

- `SECRET_KEY`: Django secret key
- `DEBUG`: Set to `False` in production
- `ALLOWED_HOSTS`: Comma-separated list of allowed hosts
- `GEMINI_API_KEY`: Google Gemini API key
- `SUPABASE_DB_HOST`: Supabase database host
- `SUPABASE_DB_NAME`: Database name (usually `postgres`)
- `SUPABASE_DB_USER`: Database user (usually `postgres`)
- `SUPABASE_DB_PASSWORD`: Database password
- `REDIS_HOST`: Redis host address
- `REDIS_PORT`: Redis port (usually `6379`)
- `REDIS_DB`: Redis database number (usually `0`)
- `REDIS_PASSWORD`: Redis password (if required)
- `USE_SUPABASE_STORAGE`: Enable Supabase Storage (set to `True` for production)
- `SUPABASE_URL`: Supabase project URL
- `SUPABASE_KEY`: Supabase service role key (for storage operations)
- `SUPABASE_STORAGE_BUCKET`: Name of the storage bucket (default: `media`)

### Optional Variables

- `PORT`: Port to listen on (default: `8080`, set automatically by Cloud Run)
- `SUPABASE_DB_PORT`: Database port (default: `5432`)
- `SECURE_SSL_REDIRECT`: Force HTTPS redirect (default: `False`)

## Troubleshooting

### Common Issues

1. **Database Connection Errors**
   - Verify Supabase credentials
   - Check network connectivity (Cloud Run can connect to Supabase)
   - Ensure SSL mode is set correctly

2. **Redis Connection Errors**
   - Verify Redis host and credentials
   - Check firewall rules if using Cloud Memorystore
   - Ensure Redis is accessible from Cloud Run

3. **Static Files Not Loading**
   - Run `collectstatic` during build (already in Dockerfile)
   - Check WhiteNoise configuration
   - Verify `STATIC_ROOT` is set correctly

4. **Media Files Not Persisting**
   - Cloud Run has ephemeral storage
   - Enable Supabase Storage: `USE_SUPABASE_STORAGE=True`
   - Verify bucket exists: `python manage.py setup_supabase_storage --list`
   - Check Supabase Storage bucket permissions

5. **Timeout Errors**
   - Increase timeout: `--timeout 300`
   - Optimize long-running tasks (use background workers)

### Debugging Commands

```bash
# Check service status
gcloud run services describe nekomimi-magic-editor --region us-central1

# View recent logs
gcloud run services logs read nekomimi-magic-editor --region us-central1 --limit 50

# Test locally with Docker
docker run -p 8080:8080 \
    -e SECRET_KEY=test \
    -e DEBUG=True \
    -e ALLOWED_HOSTS=localhost \
    gcr.io/$PROJECT_ID/nekomimi-magic-editor:latest
```

## Cost Optimization

1. **Set min-instances to 0** to avoid charges when idle
2. **Use appropriate memory/CPU** based on your workload
3. **Enable request concurrency** (Cloud Run default is 80)
4. **Use Cloud Storage** for media files instead of container storage
5. **Monitor usage** in Cloud Console

## Security Best Practices

1. ✅ Use Secret Manager for sensitive data
2. ✅ Set `DEBUG=False` in production
3. ✅ Enable HTTPS (automatic with Cloud Run)
4. ✅ Configure proper `ALLOWED_HOSTS`
5. ✅ Use least-privilege IAM roles
6. ✅ Enable Cloud Armor for DDoS protection (if needed)
7. ✅ Regularly update dependencies
8. ✅ Enable Cloud Run VPC connector if accessing private resources

## Next Steps

- Set up CI/CD pipeline with Cloud Build
- Configure monitoring and alerting
- Set up backup strategy for database
- Implement Cloud Storage for media files
- Set up custom domain with SSL
- Configure Cloud CDN for static assets

## Additional Resources

- [Cloud Run Documentation](https://cloud.google.com/run/docs)
- [Django on Cloud Run](https://cloud.google.com/python/django/run)
- [Cloud Build Documentation](https://cloud.google.com/build/docs)
- [Secret Manager Documentation](https://cloud.google.com/secret-manager/docs)

