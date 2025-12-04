#!/bin/bash
# Status check script for Django app and RQ worker

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

DJANGO_PID_FILE="$SCRIPT_DIR/.django.pid"
WORKER_PID_FILE="$SCRIPT_DIR/.worker.pid"

print_info() {
    echo -e "${BLUE}ℹ${NC} $1"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

echo ""
echo "=========================================="
echo "📊 Nekomimi Magic Editor - Status"
echo "=========================================="
echo ""

# Check Django
if [ -f "$DJANGO_PID_FILE" ]; then
    DJANGO_PID=$(cat "$DJANGO_PID_FILE")
    if kill -0 "$DJANGO_PID" 2>/dev/null; then
        print_success "Django server is running (PID: $DJANGO_PID)"
        # Try to get port info
        if lsof -Pi :8000 -sTCP:LISTEN -t >/dev/null 2>&1; then
            print_info "  Server available at: http://127.0.0.1:8000/"
        fi
    else
        print_error "Django server PID file exists but process is not running"
        print_info "  Clean up with: rm $DJANGO_PID_FILE"
    fi
else
    print_warning "Django server is not running"
fi

# Check Worker
if [ -f "$WORKER_PID_FILE" ]; then
    WORKER_PID=$(cat "$WORKER_PID_FILE")
    if kill -0 "$WORKER_PID" 2>/dev/null; then
        print_success "RQ worker is running (PID: $WORKER_PID)"
    else
        print_error "RQ worker PID file exists but process is not running"
        print_info "  Clean up with: rm $WORKER_PID_FILE"
    fi
else
    print_warning "RQ worker is not running"
fi

echo ""

# Check Redis
print_info "Checking Redis..."
if command -v redis-cli >/dev/null 2>&1; then
    if redis-cli ping >/dev/null 2>&1; then
        print_success "Redis is running"
        # Get Redis info
        REDIS_INFO=$(redis-cli info server 2>/dev/null | grep "redis_version" | cut -d: -f2 | tr -d '\r')
        if [ -n "$REDIS_INFO" ]; then
            print_info "  Redis version: $REDIS_INFO"
        fi
    else
        print_error "Redis is not responding"
    fi
else
    print_warning "redis-cli not found, cannot check Redis status"
fi

echo ""

# Check logs
LOG_DIR="$SCRIPT_DIR/logs"
if [ -d "$LOG_DIR" ]; then
    print_info "Log files:"
    if [ -f "$LOG_DIR/django.log" ]; then
        DJANGO_SIZE=$(du -h "$LOG_DIR/django.log" | cut -f1)
        print_info "  Django: $LOG_DIR/django.log ($DJANGO_SIZE)"
    fi
    if [ -f "$LOG_DIR/worker.log" ]; then
        WORKER_SIZE=$(du -h "$LOG_DIR/worker.log" | cut -f1)
        print_info "  Worker: $LOG_DIR/worker.log ($WORKER_SIZE)"
    fi
fi

echo ""
echo "=========================================="
echo ""

