# Startup Guide

## Quick Start

The easiest way to start the application is using the unified startup script:

```bash
./start.sh
```

This single command will:
- ✅ Check Python environment and dependencies
- ✅ Verify Redis is running
- ✅ Validate environment variables
- ✅ Start both Django server and RQ worker
- ✅ Provide status information and log locations

## What Gets Started

The `start.sh` script starts two services:

1. **Django Development Server**
   - Runs on `http://127.0.0.1:8000/`
   - Handles web requests
   - Logs to `logs/django.log`

2. **RQ Worker**
   - Processes background tasks (image generation, thumbnails, etc.)
   - Handles queues: `default`, `high_priority`, `image_processing`, `low_priority`
   - Uses `SimpleWorker` class (no forking, more reliable)
   - Logs to `logs/worker.log`

## Stopping Services

To stop both services gracefully:

```bash
./stop.sh
```

Or press `Ctrl+C` in the terminal where `start.sh` is running.

## Prerequisites Check

The startup script automatically checks:

- ✅ Python 3 installation
- ✅ Virtual environment (activates if found)
- ✅ Django installation
- ✅ Redis server (must be running)
- ✅ Environment variables (warns if missing)

### Starting Redis

If Redis is not running, start it:

**macOS:**
```bash
brew services start redis
```

**Linux:**
```bash
sudo systemctl start redis
```

**Docker:**
```bash
docker run -d -p 6379:6379 --name redis redis:alpine
```

## Manual Startup (Alternative)

If you prefer to start services separately:

### Start Worker Only

```bash
./start_worker.sh
```

Or manually:
```bash
python manage.py rqworker default high_priority image_processing low_priority --worker-class rq.worker.SimpleWorker
```

### Start Django Only

```bash
python manage.py runserver
```

## Monitoring

### View Logs

**Django logs:**
```bash
tail -f logs/django.log
```

**Worker logs:**
```bash
tail -f logs/worker.log
```

### Check Service Status

**Check if services are running:**
```bash
# Check Django
ps aux | grep "manage.py runserver"

# Check Worker
ps aux | grep "rqworker"
```

### RQ Dashboard

Visit the Django-RQ admin interface to monitor queues:
```
http://127.0.0.1:8000/django-rq/
```

## Troubleshooting

### "Redis is not responding"

Make sure Redis is installed and running:
```bash
redis-cli ping  # Should return PONG
```

### "Django is not installed"

Install dependencies:
```bash
pip install -r requirements.txt
```

### "Virtual environment not found"

Create and activate virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Services won't start

Check the log files for detailed error messages:
- `logs/django.log` - Django server errors
- `logs/worker.log` - Worker errors

### Port already in use

If port 8000 is already in use:
```bash
python manage.py runserver 8001
```

Then update the startup script or use the manual method.

## Process Management

The startup script creates PID files for process management:
- `.django.pid` - Django server process ID
- `.worker.pid` - RQ worker process ID

These files are used by `stop.sh` to gracefully shut down services.

## Background Mode

To run services in the background (detached):

```bash
nohup ./start.sh > startup.log 2>&1 &
```

Then stop with:
```bash
./stop.sh
```

## Development Tips

1. **Keep logs visible**: Use `tail -f logs/*.log` in a separate terminal
2. **Monitor queues**: Visit `/django-rq/` to see queue status
3. **Check Redis**: Use `redis-cli monitor` to see queue activity
4. **Restart quickly**: Use `./stop.sh && ./start.sh` to restart

## Production Notes

For production deployment:
- Use a proper WSGI server (Gunicorn, uWSGI)
- Use a process manager (systemd, supervisor, PM2)
- Set up proper logging and monitoring
- Configure Redis persistence
- Use separate worker processes for each queue

