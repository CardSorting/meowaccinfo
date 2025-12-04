# Retry Logic Implementation - Exponential Backoff

## Problem

The previous implementation relied on HTTP adapter retry strategy, which may not work because:
1. The Supabase Python SDK may not use our custom requests session
2. HTTP-level retries don't catch all Supabase API errors
3. We need application-level control over retry logic

## Solution

Implemented **application-level retry logic with exponential backoff** that:
- ✅ Works at the application level (not HTTP adapter level)
- ✅ Catches all Supabase API exceptions
- ✅ Detects retryable errors intelligently
- ✅ Uses exponential backoff: 1s, 2s, 4s, etc.
- ✅ Only retries on recoverable errors
- ✅ Configurable retry attempts

## Implementation Details

### Retry Helper Function

```python
def _is_retryable_error(exception: Exception, retryable_status_codes: tuple) -> bool:
    """
    Intelligently determines if an error is retryable by checking:
    - HTTP status codes (429, 500, 502, 503, 504)
    - Network/connection errors
    - Error message patterns
    """
```

### Retry Method

```python
def _retry_operation(self, operation: Callable, *args, **kwargs) -> Any:
    """
    Retries operations with exponential backoff:
    - Attempt 1: Immediate
    - Attempt 2: Wait 1 second (2^0)
    - Attempt 3: Wait 2 seconds (2^1)
    - Attempt 4: Wait 4 seconds (2^2)
    - Max delay: 60 seconds
    """
```

## Retry Behavior

### Retryable Errors

The system automatically retries on:

1. **HTTP Status Codes:**
   - `429` - Too Many Requests (rate limiting)
   - `500` - Internal Server Error
   - `502` - Bad Gateway
   - `503` - Service Unavailable
   - `504` - Gateway Timeout

2. **Network Errors:**
   - Connection errors
   - Timeout errors
   - Request exceptions

3. **Error Message Patterns:**
   - "timeout"
   - "connection"
   - "network"
   - "temporary"
   - "rate limit"
   - "service unavailable"
   - "bad gateway"
   - "internal server error"

### Non-Retryable Errors

The system **does NOT** retry on:

- `404` - Not Found (file doesn't exist)
- `401` - Unauthorized (authentication failure)
- `403` - Forbidden (permission denied)
- `400` - Bad Request (invalid request)
- Validation errors
- File not found errors

## Exponential Backoff

The delay between retries follows exponential backoff:

```
Attempt 1: Immediate (no delay)
Attempt 2: Wait 1 second  (2^0 = 1)
Attempt 3: Wait 2 seconds (2^1 = 2)
Attempt 4: Wait 4 seconds (2^2 = 4)
...
Max delay: 60 seconds (capped)
```

**Formula:** `delay = min(base_delay * (2 ^ attempt), max_delay)`

Where:
- `base_delay = 1.0` seconds
- `max_delay = 60.0` seconds
- `attempt = 0, 1, 2, ...` (0-indexed)

## Configuration

### Default Settings

```python
SUPABASE_STORAGE_MAX_RETRIES = 3  # Total attempts: 1 initial + 2 retries
```

### Custom Configuration

```env
# In your .env file
SUPABASE_STORAGE_MAX_RETRIES=5  # More retries for unreliable networks
```

## Usage

All storage operations automatically use retry logic:

```python
# File upload - automatically retries on failures
storage.save('image.jpg', file_content)

# File download - automatically retries on failures
file = storage.open('image.jpg')

# File existence check - automatically retries on failures
exists = storage.exists('image.jpg')

# File deletion - automatically retries on failures
storage.delete('image.jpg')
```

## Logging

The retry logic provides detailed logging:

```
WARNING: Operation failed (attempt 1/3): Connection timeout. Retrying in 1.00s...
WARNING: Operation failed (attempt 2/3): Connection timeout. Retrying in 2.00s...
ERROR: Operation failed after 3 attempts: Connection timeout
```

## Example Scenarios

### Scenario 1: Temporary Network Issue

```
Attempt 1: Connection timeout → Retry in 1s
Attempt 2: Connection timeout → Retry in 2s
Attempt 3: Success! ✅
```

### Scenario 2: Rate Limiting (429)

```
Attempt 1: HTTP 429 Too Many Requests → Retry in 1s
Attempt 2: HTTP 429 Too Many Requests → Retry in 2s
Attempt 3: Success! ✅
```

### Scenario 3: File Not Found (404)

```
Attempt 1: HTTP 404 Not Found → Raise immediately (no retry)
```

### Scenario 4: Persistent Failure

```
Attempt 1: Connection timeout → Retry in 1s
Attempt 2: Connection timeout → Retry in 2s
Attempt 3: Connection timeout → Retry in 4s
Attempt 4: Connection timeout → Raise SupabaseStorageError
```

## Testing

To test retry logic:

1. **Simulate network issues:**
   - Temporarily disable network
   - Upload a file
   - Watch logs for retry attempts

2. **Simulate rate limiting:**
   - Make many rapid requests
   - Watch for 429 errors and retries

3. **Simulate server errors:**
   - Use a test Supabase project
   - Temporarily pause the project
   - Watch for 503 errors and retries

## Benefits

1. ✅ **Automatic Recovery:** Transient failures are automatically retried
2. ✅ **Smart Retry:** Only retries on recoverable errors
3. ✅ **Exponential Backoff:** Prevents overwhelming the server
4. ✅ **Configurable:** Adjust retry attempts based on needs
5. ✅ **Transparent:** Works automatically, no code changes needed
6. ✅ **Logged:** All retry attempts are logged for debugging

## Performance Impact

- **Minimal:** Only retries on actual failures
- **Efficient:** Exponential backoff prevents excessive retries
- **Fast:** Successful operations have zero overhead
- **Configurable:** Adjust based on your network reliability

## Best Practices

1. **Production:** Use default 3 retries
2. **Unreliable Networks:** Increase to 5 retries
3. **Reliable Networks:** Keep at 3 retries
4. **Monitor Logs:** Watch for excessive retries (indicates issues)

## Troubleshooting

### Too Many Retries

If you see many retry attempts:
- Check Supabase service status
- Verify network connectivity
- Check credentials are correct
- Review error messages in logs

### Retries Not Working

If retries don't happen:
- Check that errors are retryable (see list above)
- Verify `SUPABASE_STORAGE_MAX_RETRIES` is set correctly
- Check logs for error details

### Slow Operations

If operations are slow:
- Check if retries are happening (see logs)
- Reduce `SUPABASE_STORAGE_MAX_RETRIES` if network is reliable
- Check Supabase service status

## Code Location

The retry logic is implemented in:
- `editor/storage.py` - `_retry_operation()` method
- `editor/storage.py` - `_is_retryable_error()` function

All storage operations (`_open`, `_save`, `delete`, `exists`, `url`, `size`, `listdir`) use `_retry_operation()`.

