# Supabase Storage Setup via MCP

This document contains the Supabase project information discovered via MCP and instructions for setting up storage.

## Project Information (from MCP)

**Project Name:** postercat  
**Project ID:** nidnmpiyovleutjvxktq  
**Project URL:** https://nidnmpiyovleutjvxktq.supabase.co  
**Region:** us-east-1  
**Status:** ACTIVE_HEALTHY  
**Database Host:** db.nidnmpiyovleutjvxktq.supabase.co  

## Quick Setup

### Option 1: Using the Setup Script (Recommended)

```bash
# Set your service role key (get it from Supabase Dashboard > Settings > API)
export SUPABASE_KEY="your-service-role-key-here"

# Run the setup script
./setup_storage.sh
```

### Option 2: Using Django Management Command

```bash
# Set environment variables
export SUPABASE_URL="https://nidnmpiyovleutjvxktq.supabase.co"
export SUPABASE_KEY="your-service-role-key-here"
export SUPABASE_STORAGE_BUCKET="media"

# Create the bucket
python manage.py setup_supabase_storage --bucket-name media --public
```

### Option 3: Using Python Script

```bash
# Set your service role key
export SUPABASE_SERVICE_ROLE_KEY="your-service-role-key-here"

# Run the Python setup script
python setup_supabase_storage_mcp.py
```

## Getting Your Service Role Key

1. Go to [Supabase Dashboard](https://app.supabase.com)
2. Select your project: **postercat**
3. Go to **Settings** > **API**
4. Find the **service_role** key in the "Project API keys" section
5. Copy the key (⚠️ **Keep this secret!** Never commit it to version control)

## Environment Variables to Add

After setup, add these to your `.env` file:

```env
USE_SUPABASE_STORAGE=True
SUPABASE_URL=https://nidnmpiyovleutjvxktq.supabase.co
SUPABASE_KEY=your-service-role-key-here
SUPABASE_STORAGE_BUCKET=media
```

## Verify Setup

After setting up, verify the bucket exists:

```bash
# List buckets
python manage.py setup_supabase_storage --list
```

You should see the `media` bucket listed.

## Next Steps

1. ✅ Get your service role key from Supabase Dashboard
2. ✅ Run one of the setup scripts above
3. ✅ Add environment variables to `.env` file
4. ✅ Restart your Django application
5. ✅ Test file uploads to verify storage is working

## Security Notes

- ⚠️ **Service Role Key**: This key has admin access to your Supabase project
- ⚠️ **Never commit** the service role key to version control
- ⚠️ **Use Secret Manager** in production (Cloud Run Secret Manager)
- ✅ The key is only needed for server-side storage operations

## Troubleshooting

### "Bucket already exists"
- This is fine! The bucket is already set up and ready to use.

### "Failed to create bucket"
- Verify your service role key is correct
- Check that your Supabase project is active
- Ensure you have storage permissions

### "Connection error"
- Verify the SUPABASE_URL is correct
- Check your internet connection
- Ensure the Supabase project is not paused

## Additional Resources

- [Supabase Storage Documentation](https://supabase.com/docs/guides/storage)
- [Project Dashboard](https://app.supabase.com/project/nidnmpiyovleutjvxktq)
- [Storage Settings](https://app.supabase.com/project/nidnmpiyovleutjvxktq/storage/buckets)

