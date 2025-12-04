"""
Custom Django storage backend for Supabase Storage.

This module provides a Django storage backend that uses Supabase Storage
for media file storage, allowing files to be stored in Supabase buckets
instead of local filesystem.
"""
import os
import logging
from django.core.files.storage import Storage
from django.core.files.base import ContentFile
from django.utils.deconstruct import deconstructible
from django.conf import settings
from supabase import create_client, Client
from typing import Optional

logger = logging.getLogger(__name__)


@deconstructible
class SupabaseStorage(Storage):
    """
    Django storage backend for Supabase Storage.
    
    Usage in settings.py:
        DEFAULT_FILE_STORAGE = 'editor.storage.SupabaseStorage'
        SUPABASE_STORAGE_BUCKET = 'media'
        SUPABASE_URL = 'https://your-project.supabase.co'
        SUPABASE_KEY = 'your-service-role-key'
    """
    
    def __init__(self, bucket_name: Optional[str] = None):
        """
        Initialize Supabase Storage backend.
        
        Args:
            bucket_name: Name of the Supabase bucket. If not provided,
                        uses SUPABASE_STORAGE_BUCKET from settings.
        """
        self.bucket_name = bucket_name or getattr(settings, 'SUPABASE_STORAGE_BUCKET', 'media')
        self.supabase_url = getattr(settings, 'SUPABASE_URL', '')
        self.supabase_key = getattr(settings, 'SUPABASE_KEY', '')
        
        if not self.supabase_url or not self.supabase_key:
            raise ValueError(
                "SUPABASE_URL and SUPABASE_KEY must be set in Django settings "
                "to use SupabaseStorage"
            )
        
        # Initialize Supabase client
        try:
            self.client: Client = create_client(self.supabase_url, self.supabase_key)
            logger.info(f"Initialized Supabase Storage with bucket: {self.bucket_name}")
        except Exception as e:
            logger.error(f"Failed to initialize Supabase client: {e}")
            raise
    
    def _open(self, name: str, mode: str = 'rb'):
        """
        Open a file from Supabase Storage.
        
        Args:
            name: Path to the file in the bucket
            mode: File mode (only 'rb' is supported for Supabase)
            
        Returns:
            ContentFile with file content
        """
        if mode != 'rb':
            raise ValueError(f"SupabaseStorage only supports 'rb' mode, got '{mode}'")
        
        try:
            # Download file from Supabase
            path = name.lstrip('/')
            response = self.client.storage.from_(self.bucket_name).download(path)
            
            # Supabase returns bytes directly
            if isinstance(response, bytes):
                return ContentFile(response, name=name)
            elif hasattr(response, 'read'):
                # If it's a file-like object
                content = response.read()
                return ContentFile(content, name=name)
            else:
                # Try to convert to bytes
                content = bytes(response) if response else b''
                return ContentFile(content, name=name)
        except Exception as e:
            logger.error(f"Failed to open file {name} from Supabase: {e}")
            raise
    
    def _save(self, name: str, content: ContentFile) -> str:
        """
        Save a file to Supabase Storage.
        
        Args:
            name: Path where the file should be saved
            content: File content (ContentFile or file-like object)
            
        Returns:
            The path where the file was saved
        """
        try:
            # Read file content
            if hasattr(content, 'read'):
                file_content = content.read()
                # Reset file pointer if possible
                if hasattr(content, 'seek'):
                    content.seek(0)
            else:
                file_content = content
            
            # Determine content type
            content_type = self._get_content_type(name)
            
            # Upload to Supabase
            # Ensure the path doesn't start with /
            path = name.lstrip('/')
            
            # Create directory structure if needed (Supabase doesn't support directories,
            # but we can use path separators in the filename)
            # Supabase Python SDK expects file as bytes or file-like object
            response = self.client.storage.from_(self.bucket_name).upload(
                path=path,
                file=file_content,
                file_options={
                    "content-type": content_type,
                    "upsert": True  # Overwrite if exists (boolean, not string)
                }
            )
            
            logger.info(f"Successfully uploaded {name} to Supabase bucket {self.bucket_name}")
            return name
            
        except Exception as e:
            logger.error(f"Failed to save file {name} to Supabase: {e}")
            raise
    
    def delete(self, name: str):
        """
        Delete a file from Supabase Storage.
        
        Args:
            name: Path to the file to delete
        """
        try:
            path = name.lstrip('/')
            self.client.storage.from_(self.bucket_name).remove([path])
            logger.info(f"Successfully deleted {name} from Supabase bucket {self.bucket_name}")
        except Exception as e:
            logger.error(f"Failed to delete file {name} from Supabase: {e}")
            # Don't raise - Django expects delete to be idempotent
            pass
    
    def exists(self, name: str) -> bool:
        """
        Check if a file exists in Supabase Storage.
        
        Args:
            name: Path to the file
            
        Returns:
            True if file exists, False otherwise
        """
        try:
            path = name.lstrip('/')
            dir_path = os.path.dirname(path) or ''
            files = self.client.storage.from_(self.bucket_name).list(path=dir_path)
            
            # Check if file exists in the list
            filename = os.path.basename(path)
            # Handle both dict and object responses
            for file_info in files:
                file_name = file_info.get('name') if isinstance(file_info, dict) else getattr(file_info, 'name', None)
                if file_name == filename:
                    return True
            return False
        except Exception as e:
            logger.error(f"Failed to check if file {name} exists in Supabase: {e}")
            return False
    
    def url(self, name: str) -> str:
        """
        Get the public URL for a file in Supabase Storage.
        
        Args:
            name: Path to the file
            
        Returns:
            Public URL to the file
        """
        try:
            path = name.lstrip('/')
            # Get public URL from Supabase
            response = self.client.storage.from_(self.bucket_name).get_public_url(path)
            return response
        except Exception as e:
            logger.error(f"Failed to get URL for file {name} from Supabase: {e}")
            # Fallback to a constructed URL
            return f"{self.supabase_url}/storage/v1/object/public/{self.bucket_name}/{name.lstrip('/')}"
    
    def size(self, name: str) -> int:
        """
        Get the size of a file in Supabase Storage.
        
        Args:
            name: Path to the file
            
        Returns:
            File size in bytes
        """
        try:
            path = name.lstrip('/')
            dir_path = os.path.dirname(path) or ''
            files = self.client.storage.from_(self.bucket_name).list(path=dir_path)
            
            filename = os.path.basename(path)
            for file_info in files:
                # Handle both dict and object responses
                file_name = file_info.get('name') if isinstance(file_info, dict) else getattr(file_info, 'name', None)
                if file_name == filename:
                    if isinstance(file_info, dict):
                        metadata = file_info.get('metadata', {})
                        return metadata.get('size', 0) if isinstance(metadata, dict) else 0
                    else:
                        # Try to get size from object attributes
                        return getattr(file_info, 'metadata', {}).get('size', 0) if hasattr(file_info, 'metadata') else 0
            return 0
        except Exception as e:
            logger.error(f"Failed to get size for file {name} from Supabase: {e}")
            return 0
    
    def _get_content_type(self, filename: str) -> str:
        """
        Get content type based on file extension.
        
        Args:
            filename: Name of the file
            
        Returns:
            MIME type string
        """
        import mimetypes
        content_type, _ = mimetypes.guess_type(filename)
        return content_type or 'application/octet-stream'
    
    def listdir(self, path: str):
        """
        List directory contents in Supabase Storage.
        
        Args:
            path: Directory path
            
        Returns:
            Tuple of (directories, files)
        """
        try:
            path = path.lstrip('/') if path else ''
            files = self.client.storage.from_(self.bucket_name).list(path=path)
            
            directories = []
            file_list = []
            
            for item in files:
                if item.get('id'):
                    # It's a file
                    file_list.append(item.get('name', ''))
                else:
                    # It's a directory (Supabase doesn't really have directories,
                    # but we can check for path separators)
                    directories.append(item.get('name', ''))
            
            return directories, file_list
        except Exception as e:
            logger.error(f"Failed to list directory {path} in Supabase: {e}")
            return [], []

