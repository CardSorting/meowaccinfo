#!/bin/bash
# Stop script for Django app and RQ worker

set -e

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
echo "🛑 Nekomimi Magic Editor - Shutdown"
echo "=========================================="
echo ""

# Stop Django
if [ -f "$DJANGO_PID_FILE" ]; then
    DJANGO_PID=$(cat "$DJANGO_PID_FILE")
    if kill -0 "$DJANGO_PID" 2>/dev/null; then
        print_info "Stopping Django server (PID: $DJANGO_PID)..."
        kill "$DJANGO_PID" 2>/dev/null || true
        # Wait for graceful shutdown
        for i in {1..5}; do
            if ! kill -0 "$DJANGO_PID" 2>/dev/null; then
                break
            fi
            sleep 1
        done
        # Force kill if still running
        if kill -0 "$DJANGO_PID" 2>/dev/null; then
            kill -9 "$DJANGO_PID" 2>/dev/null || true
        fi
        print_success "Django server stopped"
    else
        print_warning "Django server not running"
    fi
    rm -f "$DJANGO_PID_FILE"
else
    print_warning "Django PID file not found"
fi

# Stop Worker
if [ -f "$WORKER_PID_FILE" ]; then
    WORKER_PID=$(cat "$WORKER_PID_FILE")
    if kill -0 "$WORKER_PID" 2>/dev/null; then
        print_info "Stopping RQ worker (PID: $WORKER_PID)..."
        kill "$WORKER_PID" 2>/dev/null || true
        # Wait for graceful shutdown
        for i in {1..5}; do
            if ! kill -0 "$WORKER_PID" 2>/dev/null; then
                break
            fi
            sleep 1
        done
        # Force kill if still running
        if kill -0 "$WORKER_PID" 2>/dev/null; then
            kill -9 "$WORKER_PID" 2>/dev/null || true
        fi
        print_success "RQ worker stopped"
    else
        print_warning "RQ worker not running"
    fi
    rm -f "$WORKER_PID_FILE"
else
    print_warning "Worker PID file not found"
fi

echo ""
print_success "Shutdown complete!"
echo ""

