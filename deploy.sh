#!/bin/bash
# Quick deployment script for Cloud Run

set -e

# Configuration
PROJECT_ID=${GOOGLE_CLOUD_PROJECT:-"your-project-id"}
REGION=${GOOGLE_CLOUD_REGION:-"us-central1"}
SERVICE_NAME="nekomimi-magic-editor"
IMAGE_NAME="gcr.io/${PROJECT_ID}/${SERVICE_NAME}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}Building Docker image...${NC}"
docker build -t ${IMAGE_NAME}:latest .

echo -e "${GREEN}Pushing to Container Registry...${NC}"
docker push ${IMAGE_NAME}:latest

echo -e "${GREEN}Deploying to Cloud Run...${NC}"
gcloud run deploy ${SERVICE_NAME} \
    --image ${IMAGE_NAME}:latest \
    --platform managed \
    --region ${REGION} \
    --allow-unauthenticated \
    --memory 2Gi \
    --cpu 2 \
    --timeout 300 \
    --max-instances 10 \
    --min-instances 0 \
    --set-env-vars "PORT=8080,DEBUG=False" \
    --project ${PROJECT_ID}

echo -e "${GREEN}Deployment complete!${NC}"
echo -e "${YELLOW}Service URL:${NC}"
gcloud run services describe ${SERVICE_NAME} \
    --region ${REGION} \
    --format 'value(status.url)' \
    --project ${PROJECT_ID}

echo -e "${YELLOW}Don't forget to:${NC}"
echo "1. Set environment variables (SECRET_KEY, GEMINI_API_KEY, etc.)"
echo "2. Run database migrations"
echo "3. Set up Redis connection"
echo "4. Configure media file storage (Cloud Storage recommended)"

