#!/usr/bin/env python
"""
Quick setup script for Supabase Storage using MCP-provided project information.

This script helps set up the storage bucket for the postercat project.
"""
import os
import sys
from supabase import create_client, Client

# Project details from MCP
PROJECT_ID = "nidnmpiyovleutjvxktq"
PROJECT_URL = "https://nidnmpiyovleutjvxktq.supabase.co"
BUCKET_NAME = "media"

def main():
    print(f"Setting up Supabase Storage for project: {PROJECT_ID}")
    print(f"Project URL: {PROJECT_URL}")
    print(f"Bucket name: {BUCKET_NAME}\n")
    
    # Get service role key from environment or user input
    service_role_key = os.environ.get('SUPABASE_SERVICE_ROLE_KEY')
    
    if not service_role_key:
        print("⚠️  SUPABASE_SERVICE_ROLE_KEY not found in environment.")
        print("\nTo get your service role key:")
        print("1. Go to https://app.supabase.com")
        print("2. Select your project (postercat)")
        print("3. Go to Settings > API")
        print("4. Copy the 'service_role' key (⚠️ Keep this secret!)\n")
        
        service_role_key = input("Enter your Supabase service role key (or press Enter to exit): ").strip()
        if not service_role_key:
            print("Exiting. Please set SUPABASE_SERVICE_ROLE_KEY environment variable or run again.")
            sys.exit(1)
    
    try:
        # Create Supabase client
        print("Connecting to Supabase...")
        client: Client = create_client(PROJECT_URL, service_role_key)
        
        # Check if bucket already exists
        print(f"Checking if bucket '{BUCKET_NAME}' exists...")
        buckets = client.storage.list_buckets()
        existing_bucket = next((b for b in buckets if b.name == BUCKET_NAME), None)
        
        if existing_bucket:
            print(f"✅ Bucket '{BUCKET_NAME}' already exists!")
            print(f"   - ID: {existing_bucket.id}")
            print(f"   - Public: {existing_bucket.public}")
        else:
            # Create new bucket
            print(f"Creating bucket '{BUCKET_NAME}'...")
            response = client.storage.create_bucket(
                BUCKET_NAME,
                options={
                    "public": True,
                    "file_size_limit": 52428800,  # 50MB
                    "allowed_mime_types": [
                        "image/jpeg",
                        "image/png",
                        "image/gif",
                        "image/webp",
                        "image/svg+xml"
                    ]
                }
            )
            print(f"✅ Successfully created bucket '{BUCKET_NAME}'!")
        
        # List all buckets
        print("\n📦 Available buckets:")
        buckets = client.storage.list_buckets()
        for bucket in buckets:
            print(f"   - {bucket.name} (Public: {bucket.public})")
        
        # Print environment variables to add
        print("\n" + "="*60)
        print("✅ Setup complete! Add these to your .env file:")
        print("="*60)
        print(f"USE_SUPABASE_STORAGE=True")
        print(f"SUPABASE_URL={PROJECT_URL}")
        print(f"SUPABASE_KEY={service_role_key}")
        print(f"SUPABASE_STORAGE_BUCKET={BUCKET_NAME}")
        print("="*60)
        print("\n⚠️  Remember to keep SUPABASE_KEY secret!")
        print("   Never commit it to version control.\n")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print("\nTroubleshooting:")
        print("1. Verify your service role key is correct")
        print("2. Check that your Supabase project is active")
        print("3. Ensure you have storage permissions")
        sys.exit(1)

if __name__ == "__main__":
    main()

