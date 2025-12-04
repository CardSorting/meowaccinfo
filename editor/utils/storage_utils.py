"""
Utility functions for Supabase Storage operations.

This module provides helper functions for managing Supabase Storage buckets
and files, including bucket creation, file management, and migration utilities.
"""
import logging
from typing import List, Optional
from supabase import create_client, Client
from django.conf import settings

logger = logging.getLogger(__name__)


def get_supabase_client() -> Optional[Client]:
    """
    Get a Supabase client instance.
    
    Returns:
        Supabase client or None if not configured
    """
    supabase_url = getattr(settings, 'SUPABASE_URL', '')
    supabase_key = getattr(settings, 'SUPABASE_KEY', '')
    
    if not supabase_url or not supabase_key:
        logger.warning("Supabase URL or KEY not configured")
        return None
    
    try:
        return create_client(supabase_url, supabase_key)
    except Exception as e:
        logger.error(f"Failed to create Supabase client: {e}")
        return None


def create_storage_bucket(bucket_name: str, public: bool = True) -> bool:
    """
    Create a Supabase Storage bucket.
    
    Args:
        bucket_name: Name of the bucket to create
        public: Whether the bucket should be publicly accessible
        
    Returns:
        True if bucket was created successfully, False otherwise
    """
    client = get_supabase_client()
    if not client:
        return False
    
    try:
        # Check if bucket already exists
        buckets = client.storage.list_buckets()
        existing_bucket = next((b for b in buckets if b.name == bucket_name), None)
        
        if existing_bucket:
            logger.info(f"Bucket {bucket_name} already exists")
            return True
        
        # Create new bucket
        response = client.storage.create_bucket(
            bucket_name,
            options={
                "public": public,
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
        
        logger.info(f"Successfully created bucket: {bucket_name}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to create bucket {bucket_name}: {e}")
        return False


def list_buckets() -> List[dict]:
    """
    List all Supabase Storage buckets.
    
    Returns:
        List of bucket dictionaries
    """
    client = get_supabase_client()
    if not client:
        return []
    
    try:
        buckets = client.storage.list_buckets()
        return [{"name": b.name, "id": b.id, "public": b.public} for b in buckets]
    except Exception as e:
        logger.error(f"Failed to list buckets: {e}")
        return []


def delete_file_from_storage(bucket_name: str, file_path: str) -> bool:
    """
    Delete a file from Supabase Storage.
    
    Args:
        bucket_name: Name of the bucket
        file_path: Path to the file in the bucket
        
    Returns:
        True if file was deleted successfully, False otherwise
    """
    client = get_supabase_client()
    if not client:
        return False
    
    try:
        client.storage.from_(bucket_name).remove([file_path.lstrip('/')])
        logger.info(f"Successfully deleted {file_path} from bucket {bucket_name}")
        return True
    except Exception as e:
        logger.error(f"Failed to delete file {file_path} from bucket {bucket_name}: {e}")
        return False


def get_file_url(bucket_name: str, file_path: str) -> Optional[str]:
    """
    Get the public URL for a file in Supabase Storage.
    
    Args:
        bucket_name: Name of the bucket
        file_path: Path to the file in the bucket
        
    Returns:
        Public URL to the file or None if error
    """
    client = get_supabase_client()
    if not client:
        return None
    
    try:
        url = client.storage.from_(bucket_name).get_public_url(file_path.lstrip('/'))
        return url
    except Exception as e:
        logger.error(f"Failed to get URL for file {file_path} in bucket {bucket_name}: {e}")
        return None


def list_files(bucket_name: str, path: str = '') -> List[dict]:
    """
    List files in a Supabase Storage bucket.
    
    Args:
        bucket_name: Name of the bucket
        path: Optional path prefix to filter files
        
    Returns:
        List of file dictionaries with name, size, etc.
    """
    client = get_supabase_client()
    if not client:
        return []
    
    try:
        files = client.storage.from_(bucket_name).list(path=path.lstrip('/'))
        return [
            {
                "name": f.get("name", ""),
                "id": f.get("id", ""),
                "size": f.get("metadata", {}).get("size", 0),
                "mimetype": f.get("metadata", {}).get("mimetype", ""),
                "created_at": f.get("created_at", ""),
            }
            for f in files
        ]
    except Exception as e:
        logger.error(f"Failed to list files in bucket {bucket_name}: {e}")
        return []

