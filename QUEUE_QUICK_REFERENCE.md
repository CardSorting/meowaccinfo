# Queue Implementation Quick Reference

## TL;DR

**Recommended Solution**: Django-RQ with Redis
- Simple setup
- Good Django integration
- Sufficient for image generation tasks
- Built-in admin monitoring

## Quick Setup Checklist

- [ ] Install: `pip install django-rq redis`
- [ ] Install Redis: `brew install redis && brew services start redis`
- [ ] Add `'django_rq'` to `INSTALLED_APPS`
- [ ] Configure `RQ_QUEUES` in settings.py
- [ ] Create `ImageGenerationTask` model
- [ ] Create `tasks.py` with background task function
- [ ] Update `generate_image` view to enqueue tasks
- [ ] Create `task_status` endpoint
- [ ] Update frontend to poll for status
- [ ] Run worker: `python manage.py rqworker default --worker-class rq.worker.SimpleWorker`

## Key Code Patterns

### Enqueue Task
```python
import django_rq
queue = django_rq.get_queue('default')
job = queue.enqueue(generate_image_task, task_id, job_timeout=300)
```

### Task Function
```python
def generate_image_task(task_id):
    task = ImageGenerationTask.objects.get(id=task_id)
    task.status = 'processing'
    task.save()
    # ... do work ...
    task.status = 'completed'
    task.save()
```

### Status Check
```python
def task_status(request, task_id):
    task = ImageGenerationTask.objects.get(id=task_id)
    return JsonResponse({'status': task.status, ...})
```

## Settings Configuration

```python
RQ_QUEUES = {
    'default': {
        'HOST': 'localhost',
        'PORT': 6379,
        'DB': 0,
        'DEFAULT_TIMEOUT': 360,
    }
}
```

## Worker Commands

```bash
# Single queue with SimpleWorker (recommended)
python manage.py rqworker default --worker-class rq.worker.SimpleWorker

# All queues with SimpleWorker (recommended for development)
python manage.py rqworker default high_priority image_processing low_priority --worker-class rq.worker.SimpleWorker

# With logging
python manage.py rqworker default --worker-class rq.worker.SimpleWorker --verbosity 2
```

**Note:** SimpleWorker is recommended to avoid database connection issues. It runs tasks in the same process without forking.

## Monitoring

- Admin interface: `http://localhost:8000/django-rq/`
- View queues, jobs, and workers
- Retry failed jobs
- Clear queues

## Common Issues

**Redis not running**: `brew services start redis` or `sudo systemctl start redis`

**Task not processing**: Check worker is running with `python manage.py rqworker default --worker-class rq.worker.SimpleWorker`

**Worker crashes with signal 6**: Use `--worker-class rq.worker.SimpleWorker` to avoid forking issues

**Tasks failing**: Check worker logs, verify task function imports correctly

**Timeout errors**: Increase `job_timeout` parameter

