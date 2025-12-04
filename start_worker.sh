#!/bin/bash
# Start RQ Worker with SimpleWorker class
# This script starts a worker for all queues using SimpleWorker to avoid forking issues

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Get script directory
cd "$(dirname "$0")"

print_info() {
    echo -e "${BLUE}ℹ${NC} $1"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

# Check Redis
print_info "Checking Redis connection..."
if command -v redis-cli >/dev/null 2>&1; then
    if redis-cli ping >/dev/null 2>&1; then
        print_success "Redis is running"
    else
        print_error "Redis is not responding. Please start Redis:"
        echo "  macOS: brew services start redis"
        echo "  Linux: sudo systemctl start redis"
        exit 1
    fi
fi

# Check virtual environment
if [ -d "venv" ] && [ -z "$VIRTUAL_ENV" ]; then
    print_info "Activating virtual environment..."
    source venv/bin/activate
fi

# Check Django installation
if ! python -c "import django" 2>/dev/null; then
    print_error "Django is not installed. Run: pip install -r requirements.txt"
    exit 1
fi

print_info "Starting RQ worker..."
print_info "Queues: default, high_priority, image_processing, low_priority"
echo ""

python manage.py rqworker default high_priority image_processing low_priority --worker-class rq.worker.SimpleWorker

