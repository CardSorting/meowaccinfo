#!/bin/bash
# Setup script for Supabase Storage using MCP-provided project information

set -e

# Project details from MCP
export SUPABASE_URL="https://nidnmpiyovleutjvxktq.supabase.co"
export SUPABASE_STORAGE_BUCKET="media"

echo "🚀 Setting up Supabase Storage for Nekomimi Magic Editor"
echo "=================================================="
echo ""
echo "Project: $PROJECT_NAME"
echo "Project URL: $SUPABASE_URL"
echo "Bucket name: $SUPABASE_STORAGE_BUCKET"
echo ""

# Check if service role key is provided
if [ -z "$SUPABASE_KEY" ]; then
    echo "⚠️  SUPABASE_KEY (service role key) not found in environment."
    echo ""
    echo "To get your service role key:"
    echo "1. Go to https://app.supabase.com"
    echo "2. Select your project: $PROJECT_NAME"
    echo "3. Go to Settings > API"
    echo "4. Copy the 'service_role' key (⚠️ Keep this secret!)"
    echo ""
    echo "Or set it as an environment variable:"
    echo "  export SUPABASE_KEY='your-service-role-key'"
    echo ""
    read -sp "Enter your Supabase service role key: " SUPABASE_KEY
    echo ""
    echo ""
    
    if [ -z "$SUPABASE_KEY" ]; then
        echo "❌ Service role key is required. Exiting."
        exit 1
    fi
    
    export SUPABASE_KEY
fi

echo "✅ Using Supabase project: $SUPABASE_URL"
echo ""

# Run Django management command to set up storage
echo "Creating storage bucket..."
python manage.py setup_supabase_storage --bucket-name "$SUPABASE_STORAGE_BUCKET" --public

echo ""
echo "=================================================="
echo "✅ Setup complete!"
echo ""
echo "Add these to your .env file:"
echo "USE_SUPABASE_STORAGE=True"
echo "SUPABASE_URL=$SUPABASE_URL"
echo "SUPABASE_KEY=$SUPABASE_KEY"
echo "SUPABASE_STORAGE_BUCKET=$SUPABASE_STORAGE_BUCKET"
echo ""
echo "⚠️  Remember to keep SUPABASE_KEY secret!"
echo "   Never commit it to version control."
echo "=================================================="

