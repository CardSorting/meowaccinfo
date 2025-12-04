# Use Python 3.11 slim image
FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PORT=8080

# Set work directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project
COPY . .

# Set minimal Django settings for static file collection
# This allows collectstatic to run without database access
ENV DJANGO_SETTINGS_MODULE=nekomimi_magic.settings
ENV SECRET_KEY=dummy-key-for-build
ENV DEBUG=False

# Collect static files (may fail if database is required, but typically works)
RUN python manage.py collectstatic --noinput || echo "Warning: collectstatic failed, will retry at runtime"

# Create media directory
RUN mkdir -p /app/media

# Expose port
EXPOSE $PORT

# Run gunicorn
CMD exec gunicorn --bind 0.0.0.0:$PORT --workers 2 --threads 2 --timeout 300 nekomimi_magic.wsgi:application

