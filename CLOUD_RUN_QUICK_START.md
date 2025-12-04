# Cloud Run Quick Start

## Prerequisites Checklist

- [ ] Google Cloud Project with billing enabled
- [ ] `gcloud` CLI installed and authenticated
- [ ] Docker installed
- [ ] Supabase database configured
- [ ] Redis instance available
- [ ] Gemini API key obtained

## Quick Deployment (5 minutes)

### 1. Set Environment Variables

```bash
export PROJECT_ID=your-project-id
export REGION=us-central1
gcloud config set project $PROJECT_ID
```

### 2. Build and Deploy

```bash
# Option A: Use the deployment script
./deploy.sh

# Option B: Manual deployment
docker build -t gcr.io/$PROJECT_ID/nekomimi-magic-editor:latest .
docker push gcr.io/$PROJECT_ID/nekomimi-magic-editor:latest

gcloud run deploy nekomimi-magic-editor \
    --image gcr.io/$PROJECT_ID/nekomimi-magic-editor:latest \
    --platform managed \
    --region $REGION \
    --allow-unauthenticated \
    --memory 2Gi \
    --cpu 2
```

### 3. Set Required Environment Variables

```bash
gcloud run services update nekomimi-magic-editor \
    --region $REGION \
    --update-env-vars \
        "SECRET_KEY=$(python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'),\
        DEBUG=False,\
        GEMINI_API_KEY=your-gemini-key,\
        SUPABASE_DB_HOST=db.your-project.supabase.co,\
        SUPABASE_DB_NAME=postgres,\
        SUPABASE_DB_USER=postgres,\
        SUPABASE_DB_PASSWORD=your-password,\
        SUPABASE_DB_PORT=5432,\
        REDIS_HOST=your-redis-host,\
        REDIS_PORT=6379,\
        REDIS_DB=0"
```

### 4. Run Migrations

```bash
# Create a one-time job for migrations
gcloud run jobs create django-migrate \
    --image gcr.io/$PROJECT_ID/nekomimi-magic-editor:latest \
    --region $REGION \
    --command python \
    --args manage.py,migrate \
    --set-env-vars "SECRET_KEY=...,DEBUG=False,..." \
    --max-retries 1

# Execute the job
gcloud run jobs execute django-migrate --region $REGION
```

### 5. Get Your Service URL

```bash
gcloud run services describe nekomimi-magic-editor \
    --region $REGION \
    --format 'value(status.url)'
```

## Environment Variables Quick Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `SECRET_KEY` | ✅ | Django secret key |
| `DEBUG` | ✅ | Set to `False` |
| `GEMINI_API_KEY` | ✅ | Google Gemini API key |
| `SUPABASE_DB_HOST` | ✅ | Supabase database host |
| `SUPABASE_DB_NAME` | ✅ | Database name |
| `SUPABASE_DB_USER` | ✅ | Database user |
| `SUPABASE_DB_PASSWORD` | ✅ | Database password |
| `REDIS_HOST` | ✅ | Redis host |
| `REDIS_PORT` | ✅ | Redis port (default: 6379) |
| `REDIS_DB` | ✅ | Redis DB number (default: 0) |
| `REDIS_PASSWORD` | ⚠️ | Redis password if required |
| `USE_SUPABASE_STORAGE` | ⚠️ | Enable Supabase Storage (recommended: `True`) |
| `SUPABASE_URL` | ⚠️ | Supabase project URL (if using storage) |
| `SUPABASE_KEY` | ⚠️ | Supabase service role key (if using storage) |
| `SUPABASE_STORAGE_BUCKET` | ⚠️ | Storage bucket name (default: `media`) |
| `ALLOWED_HOSTS` | ⚠️ | Comma-separated hosts (auto-set for Cloud Run) |
| `PORT` | ❌ | Auto-set by Cloud Run (8080) |

## Common Commands

```bash
# View logs
gcloud run services logs read nekomimi-magic-editor --region $REGION

# Update environment variables
gcloud run services update nekomimi-magic-editor \
    --region $REGION \
    --update-env-vars "KEY=VALUE"

# Scale service
gcloud run services update nekomimi-magic-editor \
    --region $REGION \
    --min-instances 1 \
    --max-instances 10

# Delete service
gcloud run services delete nekomimi-magic-editor --region $REGION
```

## Troubleshooting

**Service won't start?**
- Check logs: `gcloud run services logs read nekomimi-magic-editor --region $REGION`
- Verify all environment variables are set
- Check database connectivity

**Static files not loading?**
- Static files are collected during build
- WhiteNoise serves them automatically

**Database connection errors?**
- Verify Supabase credentials
- Check network connectivity
- Ensure SSL is enabled

**Redis connection errors?**
- Verify Redis host and credentials
- Check firewall rules
- Test connection from Cloud Run

## Next Steps

1. Set up Supabase Storage for media files:
   ```bash
   # Set Supabase credentials
   export SUPABASE_URL=https://your-project.supabase.co
   export SUPABASE_KEY=your-service-role-key
   
   # Create storage bucket
   python manage.py setup_supabase_storage
   
   # Enable in Cloud Run
   gcloud run services update nekomimi-magic-editor \
       --region $REGION \
       --update-env-vars "USE_SUPABASE_STORAGE=True,SUPABASE_URL=$SUPABASE_URL,SUPABASE_KEY=$SUPABASE_KEY"
   ```

2. Set up RQ worker for background tasks (see full deployment guide)
3. Set up custom domain
4. Enable monitoring and alerts
5. Set up CI/CD pipeline

For detailed instructions, see [CLOUD_RUN_DEPLOYMENT.md](./CLOUD_RUN_DEPLOYMENT.md)

