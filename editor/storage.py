"""
Custom Django storage backend for Supabase Storage with robust error handling.

This module provides a Django storage backend that uses Supabase Storage
for media file storage, allowing files to be stored in Supabase buckets
instead of local filesystem.

Features:
- Retry logic with exponential backoff
- Connection pooling and caching
- File validation
- Timeout handling
- Comprehensive error handling
- Support for large file uploads
- Signed URL support for private files
"""
import os
import time
import logging
import hashlib
from functools import wraps, lru_cache
from typing import Optional, Tuple, Callable, Any
from django.core.files.storage import Storage
from django.core.files.base import ContentFile
from django.utils.deconstruct import deconstructible
from django.conf import settings
from supabase import create_client, Client
import requests
from requests.exceptions import RequestException, HTTPError, Timeout, ConnectionError as RequestsConnectionError

# Try to import ClientOptions (may not be available in all versions)
try:
    from supabase.lib.client_options import ClientOptions
    HAS_CLIENT_OPTIONS = True
except ImportError:
    HAS_CLIENT_OPTIONS = False
    ClientOptions = None

logger = logging.getLogger(__name__)


class SupabaseStorageError(Exception):
    """Base exception for Supabase Storage errors."""
    pass


class SupabaseConnectionError(SupabaseStorageError):
    """Raised when connection to Supabase fails."""
    pass


class SupabaseFileNotFoundError(SupabaseStorageError):
    """Raised when a file is not found in Supabase Storage."""
    pass


class SupabaseUploadError(SupabaseStorageError):
    """Raised when file upload fails."""
    pass


def _is_retryable_error(exception: Exception, retryable_status_codes: tuple = (429, 500, 502, 503, 504)) -> bool:
    """
    Check if an exception is retryable.
    
    Args:
        exception: The exception to check
        retryable_status_codes: Tuple of HTTP status codes to retry on
    
    Returns:
        True if the error is retryable, False otherwise
    """
    # Check for HTTP errors with retryable status codes
    if isinstance(exception, HTTPError):
        status_code = getattr(exception.response, 'status_code', None)
        if status_code and status_code in retryable_status_codes:
            return True
    
    # Check for network/connection errors
    if isinstance(exception, (RequestException, Timeout, RequestsConnectionError)):
        return True
    
    # Check for Supabase API errors with retryable status codes
    error_str = str(exception).lower()
    
    # Try to extract status code from error message
    import re
    status_match = re.search(r'(?:status|code|http)[\s:=]+(\d{3})', error_str)
    if status_match:
        status_code = int(status_match.group(1))
        if status_code in retryable_status_codes:
            return True
    
    # Check for specific error messages that indicate retryable errors
    retryable_keywords = [
        'timeout', 'connection', 'network', 'temporary',
        'rate limit', 'too many requests', 'service unavailable',
        'bad gateway', 'gateway timeout', 'internal server error'
    ]
    if any(keyword in error_str for keyword in retryable_keywords):
        return True
    
    return False


@deconstructible
class SupabaseStorage(Storage):
    """
    Django storage backend for Supabase Storage with robust error handling.
    
    Usage in settings.py:
        DEFAULT_FILE_STORAGE = 'editor.storage.SupabaseStorage'
        SUPABASE_STORAGE_BUCKET = 'media'
        SUPABASE_URL = 'https://your-project.supabase.co'
        SUPABASE_KEY = 'your-service-role-key'
        SUPABASE_STORAGE_MAX_RETRIES = 3
        SUPABASE_STORAGE_TIMEOUT = 30
    """
    
    # Class-level client cache to avoid recreating clients
    _client_cache: Optional[Client] = None
    _client_cache_key: Optional[str] = None
    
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
        self.max_retries = getattr(settings, 'SUPABASE_STORAGE_MAX_RETRIES', 3)
        self.timeout = getattr(settings, 'SUPABASE_STORAGE_TIMEOUT', 30)
        self.max_file_size = getattr(settings, 'SUPABASE_STORAGE_MAX_FILE_SIZE', 50 * 1024 * 1024)  # 50MB default
        
        if not self.supabase_url or not self.supabase_key:
            raise ValueError(
                "SUPABASE_URL and SUPABASE_KEY must be set in Django settings "
                "to use SupabaseStorage"
            )
        
        # Initialize Supabase client with retry configuration
        self._init_client()
    
    def _init_client(self):
        """Initialize Supabase client with connection pooling and retry logic."""
        cache_key = f"{self.supabase_url}:{self.supabase_key}"
        
        # Use cached client if available
        if SupabaseStorage._client_cache and SupabaseStorage._client_cache_key == cache_key:
            self.client = SupabaseStorage._client_cache
            return
        
        try:
            # Create Supabase client with optional client options
            # Note: We handle retries at the application level, not via HTTP adapter
            # because the Supabase SDK may not use our custom session
            if HAS_CLIENT_OPTIONS:
                # Configure client options if available
                client_options = ClientOptions(
                    postgrest_client_timeout=self.timeout,
                    storage_client_timeout=self.timeout,
                )
                self.client: Client = create_client(
                    self.supabase_url,
                    self.supabase_key,
                    options=client_options
                )
            else:
                # Fallback: create client without options
                self.client: Client = create_client(
                    self.supabase_url,
                    self.supabase_key
                )
            
            # Cache the client
            SupabaseStorage._client_cache = self.client
            SupabaseStorage._client_cache_key = cache_key
            
            logger.info(f"Initialized Supabase Storage with bucket: {self.bucket_name}")
            
            # Verify bucket exists
            self._verify_bucket()
            
        except Exception as e:
            logger.error(f"Failed to initialize Supabase client: {e}", exc_info=True)
            raise SupabaseConnectionError(f"Failed to connect to Supabase: {e}") from e
    
    def _verify_bucket(self):
        """Verify that the bucket exists and is accessible."""
        try:
            buckets = self.client.storage.list_buckets()
            bucket_exists = any(b.name == self.bucket_name for b in buckets)
            
            if not bucket_exists:
                logger.warning(
                    f"Bucket '{self.bucket_name}' does not exist. "
                    f"Create it using: python manage.py setup_supabase_storage"
                )
            else:
                logger.debug(f"Verified bucket '{self.bucket_name}' exists")
        except Exception as e:
            logger.warning(f"Could not verify bucket existence: {e}")
    
    
    def _sanitize_path(self, path: str) -> str:
        """
        Sanitize file path for Supabase Storage.
        
        Args:
            path: Original path
            
        Returns:
            Sanitized path
        """
        # Remove leading/trailing slashes
        path = path.strip('/')
        
        # Normalize path separators
        path = path.replace('\\', '/')
        
        # Remove any double slashes
        while '//' in path:
            path = path.replace('//', '/')
        
        # Remove any dangerous characters
        dangerous_chars = ['..', '\x00']
        for char in dangerous_chars:
            if char in path:
                raise ValueError(f"Invalid path character detected: {char}")
        
        return path
    
    def _validate_file(self, content, filename: str):
        """
        Validate file before upload.
        
        Args:
            content: File content
            filename: Name of the file
            
        Raises:
            ValueError: If file is invalid
        """
        # Check file size
        if hasattr(content, 'size'):
            file_size = content.size
        elif hasattr(content, 'read'):
            # Read content to check size
            pos = content.tell()
            content.seek(0, os.SEEK_END)
            file_size = content.tell()
            content.seek(pos)
        else:
            file_size = len(content) if isinstance(content, (bytes, bytearray)) else 0
        
        if file_size > self.max_file_size:
            raise ValueError(
                f"File size ({file_size} bytes) exceeds maximum allowed size "
                f"({self.max_file_size} bytes)"
            )
        
        if file_size == 0:
            raise ValueError("Cannot upload empty file")
        
        # Validate file extension
        allowed_extensions = getattr(settings, 'SUPABASE_STORAGE_ALLOWED_EXTENSIONS', None)
        if allowed_extensions:
            ext = os.path.splitext(filename)[1].lower().lstrip('.')
            if ext and ext not in allowed_extensions:
                raise ValueError(f"File extension '.{ext}' is not allowed")
    
    def _retry_operation(self, operation: Callable, *args, **kwargs) -> Any:
        """
        Retry an operation with exponential backoff.
        
        Args:
            operation: Callable to retry
            *args: Arguments to pass to operation
            **kwargs: Keyword arguments to pass to operation
            
        Returns:
            Result of the operation
            
        Raises:
            SupabaseStorageError: If operation fails after all retries
        """
        retryable_status_codes = (429, 500, 502, 503, 504)
        base_delay = 1.0
        max_delay = 60.0
        last_exception = None
        
        for attempt in range(self.max_retries):
            try:
                return operation(*args, **kwargs)
                
            except Exception as e:
                last_exception = e
                
                # Check if it's a "not found" error - don't retry these
                error_str = str(e).lower()
                if 'not found' in error_str or '404' in error_str:
                    raise SupabaseFileNotFoundError(f"File not found: {e}") from e
                
                # Check if error is retryable
                if not _is_retryable_error(e, retryable_status_codes):
                    # Not a retryable error, raise immediately
                    logger.error(f"Non-retryable error: {e}")
                    raise
                
                # Check if we should retry
                if attempt < self.max_retries - 1:
                    # Calculate exponential backoff delay: 1s, 2s, 4s, etc.
                    delay = min(base_delay * (2 ** attempt), max_delay)
                    
                    logger.warning(
                        f"Operation failed (attempt {attempt + 1}/{self.max_retries}): {e}. "
                        f"Retrying in {delay:.2f}s..."
                    )
                    time.sleep(delay)
                else:
                    # Last attempt failed
                    logger.error(
                        f"Operation failed after {self.max_retries} attempts: {e}",
                        exc_info=True
                    )
                    raise SupabaseStorageError(
                        f"Operation failed after {self.max_retries} retries"
                    ) from e
        
        # If we get here, all retries exhausted
        if last_exception:
            raise SupabaseStorageError(
                f"Operation failed after {self.max_retries} retries"
            ) from last_exception
        raise SupabaseStorageError("Operation failed")
    
    def _open(self, name: str, mode: str = 'rb'):
        """
        Open a file from Supabase Storage.
        
        Args:
            name: Path to the file in the bucket
            mode: File mode (only 'rb' is supported for Supabase)
            
        Returns:
            ContentFile with file content
            
        Raises:
            SupabaseFileNotFoundError: If file doesn't exist
            SupabaseStorageError: If operation fails
        """
        if mode != 'rb':
            raise ValueError(f"SupabaseStorage only supports 'rb' mode, got '{mode}'")
        
        def _download():
            path = self._sanitize_path(name)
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
                if not content:
                    raise SupabaseFileNotFoundError(f"File {name} not found or is empty")
                return ContentFile(content, name=name)
        
        try:
            return self._retry_operation(_download)
        except SupabaseFileNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Failed to open file {name} from Supabase: {e}", exc_info=True)
            raise
    
    def _save(self, name: str, content: ContentFile) -> str:
        """
        Save a file to Supabase Storage.
        
        Args:
            name: Path where the file should be saved
            content: File content (ContentFile or file-like object)
            
        Returns:
            The path where the file was saved
            
        Raises:
            SupabaseUploadError: If upload fails
        """
        # Validate file
        self._validate_file(content, name)
        
        def _upload():
            try:
                # Read file content
                if hasattr(content, 'read'):
                    file_content = content.read()
                    # Reset file pointer if possible
                    if hasattr(content, 'seek'):
                        content.seek(0)
                else:
                    file_content = content
                
                # Ensure we have bytes
                if not isinstance(file_content, bytes):
                    file_content = bytes(file_content)
                
                # Determine content type
                content_type = self._get_content_type(name)
                
                # Sanitize path
                path = self._sanitize_path(name)
                
                # Upload to Supabase
                # For large files, we might want to use chunked upload in the future
                response = self.client.storage.from_(self.bucket_name).upload(
                    path=path,
                    file=file_content,
                    file_options={
                        "content-type": content_type,
                        "upsert": True,  # Overwrite if exists
                        "cache-control": "3600",  # Cache for 1 hour
                    }
                )
                
                logger.info(f"Successfully uploaded {name} ({len(file_content)} bytes) to Supabase bucket {self.bucket_name}")
                return name
                
            except Exception as e:
                error_msg = f"Failed to upload file {name} to Supabase: {e}"
                logger.error(error_msg, exc_info=True)
                raise SupabaseUploadError(error_msg) from e
        
        return self._retry_operation(_upload)
    
    def delete(self, name: str):
        """
        Delete a file from Supabase Storage.
        
        Args:
            name: Path to the file to delete
        """
        def _delete():
            try:
                path = self._sanitize_path(name)
                self.client.storage.from_(self.bucket_name).remove([path])
                logger.info(f"Successfully deleted {name} from Supabase bucket {self.bucket_name}")
                return True
            except Exception as e:
                # Check if it's a "not found" error - that's okay for idempotent delete
                if 'not found' in str(e).lower() or '404' in str(e):
                    logger.debug(f"File {name} not found (already deleted)")
                    return True
                logger.warning(f"Failed to delete file {name} from Supabase: {e}")
                # Don't raise - Django expects delete to be idempotent
                return False
        
        try:
            self._retry_operation(_delete)
        except Exception:
            # Silently fail - Django expects delete to be idempotent
            pass
    
    def exists(self, name: str) -> bool:
        """
        Check if a file exists in Supabase Storage.
        
        Args:
            name: Path to the file
            
        Returns:
            True if file exists, False otherwise
        """
        def _check_exists():
            path = self._sanitize_path(name)
            # Try to get file info directly (more efficient than listing)
            try:
                # Use list with specific path to check existence
                dir_path = os.path.dirname(path) or ''
                filename = os.path.basename(path)
                files = self.client.storage.from_(self.bucket_name).list(path=dir_path)
                
                # Check if file exists in the list
                for file_info in files:
                    file_name = file_info.get('name') if isinstance(file_info, dict) else getattr(file_info, 'name', None)
                    if file_name == filename:
                        return True
                return False
            except Exception:
                # Fallback: try to download (will fail if doesn't exist)
                try:
                    self.client.storage.from_(self.bucket_name).download(path)
                    return True
                except Exception:
                    return False
        
        try:
            return self._retry_operation(_check_exists)
        except Exception:
            return False
    
    def url(self, name: str) -> str:
        """
        Get the public URL for a file in Supabase Storage.
        
        Args:
            name: Path to the file
            
        Returns:
            Public URL to the file
        """
        def _get_url():
            path = self._sanitize_path(name)
            # Get public URL from Supabase
            response = self.client.storage.from_(self.bucket_name).get_public_url(path)
            return response
        
        try:
            return self._retry_operation(_get_url)
        except Exception as e:
            logger.warning(f"Failed to get URL for file {name} from Supabase: {e}")
            # Fallback to a constructed URL
            return f"{self.supabase_url}/storage/v1/object/public/{self.bucket_name}/{self._sanitize_path(name)}"
    
    def get_signed_url(self, name: str, expires_in: int = 3600) -> str:
        """
        Get a signed URL for a file (useful for private buckets).
        
        Args:
            name: Path to the file
            expires_in: URL expiration time in seconds (default: 1 hour)
            
        Returns:
            Signed URL to the file
        """
        def _get_signed_url():
            path = self._sanitize_path(name)
            response = self.client.storage.from_(self.bucket_name).create_signed_url(
                path=path,
                expires_in=expires_in
            )
            return response.get('signedURL') if isinstance(response, dict) else str(response)
        
        return self._retry_operation(_get_signed_url)
    
    def size(self, name: str) -> int:
        """
        Get the size of a file in Supabase Storage.
        
        Args:
            name: Path to the file
            
        Returns:
            File size in bytes
        """
        def _get_size():
            path = self._sanitize_path(name)
            dir_path = os.path.dirname(path) or ''
            filename = os.path.basename(path)
            files = self.client.storage.from_(self.bucket_name).list(path=dir_path)
            
            for file_info in files:
                # Handle both dict and object responses
                file_name = file_info.get('name') if isinstance(file_info, dict) else getattr(file_info, 'name', None)
                if file_name == filename:
                    if isinstance(file_info, dict):
                        metadata = file_info.get('metadata', {})
                        return metadata.get('size', 0) if isinstance(metadata, dict) else 0
                    else:
                        # Try to get size from object attributes
                        metadata = getattr(file_info, 'metadata', {})
                        return metadata.get('size', 0) if isinstance(metadata, dict) else 0
            return 0
        
        try:
            return self._retry_operation(_get_size)
        except Exception:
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
    
    def listdir(self, path: str) -> Tuple[list, list]:
        """
        List directory contents in Supabase Storage.
        
        Args:
            path: Directory path
            
        Returns:
            Tuple of (directories, files)
        """
        def _listdir():
            sanitized_path = self._sanitize_path(path) if path else ''
            files = self.client.storage.from_(self.bucket_name).list(path=sanitized_path)
            
            directories = []
            file_list = []
            
            for item in files:
                if isinstance(item, dict):
                    item_name = item.get('name', '')
                    item_id = item.get('id')
                else:
                    item_name = getattr(item, 'name', '')
                    item_id = getattr(item, 'id', None)
                
                if item_id:
                    # It's a file
                    file_list.append(item_name)
                else:
                    # It's a directory (Supabase doesn't really have directories,
                    # but we can check for path separators)
                    directories.append(item_name)
            
            return directories, file_list
        
        try:
            return self._retry_operation(_listdir)
        except Exception as e:
            logger.error(f"Failed to list directory {path} in Supabase: {e}")
            return [], []
    
    def get_available_name(self, name: str, max_length: Optional[int] = None) -> str:
        """
        Return a filename that's free on the storage target.
        
        Args:
            name: Desired filename
            max_length: Maximum length for the filename
            
        Returns:
            Available filename
        """
        # Check if file exists
        if not self.exists(name):
            return name
        
        # If exists, append a number
        name_root, name_ext = os.path.splitext(name)
        counter = 1
        
        while True:
            new_name = f"{name_root}_{counter}{name_ext}"
            if max_length and len(new_name) > max_length:
                # Truncate if needed
                available_length = max_length - len(f"_{counter}{name_ext}")
                name_root = name_root[:available_length]
                new_name = f"{name_root}_{counter}{name_ext}"
            
            if not self.exists(new_name):
                return new_name
            
            counter += 1
            
            # Safety limit
            if counter > 1000:
                # Use hash as fallback
                import hashlib
                hash_suffix = hashlib.md5(name.encode()).hexdigest()[:8]
                new_name = f"{name_root}_{hash_suffix}{name_ext}"
                if not self.exists(new_name):
                    return new_name
                break
