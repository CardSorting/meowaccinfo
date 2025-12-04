# Queue System Setup Instructions

## Quick Start

Follow these steps to set up the async queue system for image generation:

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

This will install:
- `django-rq` - Django integration for Redis Queue
- `redis` - Python Redis client

### 2. Install and Start Redis

**macOS:**
```bash
brew install redis
brew services start redis
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get update
sudo apt-get install redis-server
sudo systemctl start redis
sudo systemctl enable redis  # Start on boot
```

**Docker:**
```bash
docker run -d -p 6379:6379 --name redis redis:alpine
```

**Windows:**
Download and install from: https://github.com/microsoftarchive/redis/releases

### 3. Run Database Migrations

Create and apply migrations for the new `ImageGenerationTask` model:

```bash
python manage.py makemigrations
python manage.py migrate
```

### 4. Start the RQ Worker

In a **separate terminal**, start the background worker:

```bash
python manage.py rqworker default high_priority image_processing low_priority --worker-class rq.worker.SimpleWorker
```

**Important:** 
- The worker must be running for image generation to work. Keep this terminal open.
- We use `SimpleWorker` instead of the default forking worker to avoid database connection issues on macOS and ensure reliable task processing.

For all queues at once:
```bash
python manage.py rqworker default high_priority image_processing low_priority --worker-class rq.worker.SimpleWorker
```

**Note:** SimpleWorker runs tasks in the same process (no forking), which is more reliable for development and works well for most use cases.

### 5. Start Django Development Server

In your main terminal:

```bash
python manage.py runserver
```

## Testing the Setup

1. Visit `http://localhost:8000/editor/`
2. Upload an image
3. Click "Generate"
4. The image should be queued and processed in the background
5. The result will appear automatically when ready

## Monitoring

### Django-RQ Admin Interface

Visit `http://localhost:8000/django-rq/` to:
- View queue status
- See running jobs
- Monitor failed tasks
- Retry failed jobs

### Django Admin

Visit `http://localhost:8000/admin/` and check:
- **Image Generation Tasks** - See all tasks and their status

## Troubleshooting

### Redis Connection Error

**Error:** `ConnectionError: Error connecting to Redis`

**Solution:**
1. Check if Redis is running: `redis-cli ping` (should return `PONG`)
2. Verify Redis is on port 6379: `redis-cli -p 6379 ping`
3. Check settings.py has correct Redis configuration

### Worker Not Processing Tasks

**Symptoms:** Tasks stay in "pending" status

**Solution:**
1. Make sure the worker is running with SimpleWorker: `python manage.py rqworker default --worker-class rq.worker.SimpleWorker`
2. Check worker terminal for error messages
3. Verify Redis connection from worker
4. If tasks are failing with signal 6 errors, ensure you're using `--worker-class rq.worker.SimpleWorker`

### Tasks Failing

**Check:**
1. Worker terminal logs for error details
2. Django admin → Image Generation Tasks → Check error_message field
3. Verify GEMINI_API_KEY is set in environment

### Timeout Errors

**Solution:**
- Increase timeout in `settings.py`:
  ```python
  RQ_QUEUES = {
      'default': {
          'DEFAULT_TIMEOUT': 600,  # 10 minutes
      }
  }
  ```

## Production Deployment

### Using Supervisor (Linux)

Create `/etc/supervisor/conf.d/rqworker.conf`:

```ini
[program:rqworker]
command=/path/to/venv/bin/python /path/to/project/manage.py rqworker default high_priority image_processing low_priority --worker-class rq.worker.SimpleWorker
directory=/path/to/project
user=www-data
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/var/log/rqworker.log
```

Then:
```bash
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start rqworker
```

### Using systemd (Linux)

Create `/etc/systemd/system/rqworker.service`:

```ini
[Unit]
Description=RQ Worker
After=network.target redis.service

[Service]
Type=simple
User=www-data
WorkingDirectory=/path/to/project
ExecStart=/path/to/venv/bin/python manage.py rqworker default high_priority image_processing low_priority --worker-class rq.worker.SimpleWorker
Restart=always

[Install]
WantedBy=multi-user.target
```

Then:
```bash
sudo systemctl daemon-reload
sudo systemctl enable rqworker
sudo systemctl start rqworker
```

## Environment Variables

Make sure these are set in your `.env` file or environment:

```bash
GEMINI_API_KEY=your_api_key_here
REDIS_HOST=localhost  # Optional, defaults to localhost
REDIS_PORT=6379       # Optional, defaults to 6379
REDIS_DB=0            # Optional, defaults to 0
REDIS_PASSWORD=       # Optional, leave empty if no password
```

## Next Steps

- Review `QUEUE_IMPLEMENTATION_GUIDE.md` for detailed architecture
- Check `QUEUE_QUICK_REFERENCE.md` for quick commands
- Monitor tasks via Django admin or RQ dashboard

