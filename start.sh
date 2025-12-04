#!/bin/bash
# Unified startup script for Django app and RQ worker
# This script starts both the Django development server and RQ worker together

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# PID files for process management
DJANGO_PID_FILE="$SCRIPT_DIR/.django.pid"
WORKER_PID_FILE="$SCRIPT_DIR/.worker.pid"
LOG_DIR="$SCRIPT_DIR/logs"
DJANGO_LOG="$LOG_DIR/django.log"
WORKER_LOG="$LOG_DIR/worker.log"

# Create logs directory
mkdir -p "$LOG_DIR"

# Function to print colored messages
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

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to check if Redis is running
check_redis() {
    print_info "Checking Redis connection..."
    if command_exists redis-cli; then
        if redis-cli ping >/dev/null 2>&1; then
            print_success "Redis is running"
            return 0
        else
            print_error "Redis is not responding. Please start Redis:"
            echo "  macOS: brew services start redis"
            echo "  Linux: sudo systemctl start redis"
            return 1
        fi
    else
        print_warning "redis-cli not found. Skipping Redis check."
        return 0
    fi
}

# Function to check Python and virtual environment
check_python() {
    print_info "Checking Python environment..."
    
    if ! command_exists python3; then
        print_error "Python 3 is not installed"
        return 1
    fi
    
    # Check if we're in a virtual environment or if venv exists
    if [ -d "venv" ]; then
        if [ -z "$VIRTUAL_ENV" ]; then
            print_info "Activating virtual environment..."
            source venv/bin/activate
            print_success "Virtual environment activated"
        fi
    else
        print_warning "Virtual environment not found. Using system Python."
    fi
    
    # Check Django installation
    if ! python -c "import django" 2>/dev/null; then
        print_error "Django is not installed. Run: pip install -r requirements.txt"
        return 1
    fi
    
    print_success "Python environment OK"
    return 0
}

# Function to check environment variables
check_env() {
    print_info "Checking environment variables..."
    
    local missing_vars=()
    
    if [ -z "$GEMINI_API_KEY" ] && [ ! -f ".env" ]; then
        missing_vars+=("GEMINI_API_KEY")
    fi
    
    if [ -z "$SECRET_KEY" ] && [ ! -f ".env" ]; then
        missing_vars+=("SECRET_KEY")
    fi
    
    if [ ${#missing_vars[@]} -gt 0 ]; then
        print_warning "Some environment variables may be missing: ${missing_vars[*]}"
        print_info "Make sure they're set in .env file or environment"
    else
        print_success "Environment variables OK"
    fi
}

# Function to check database connection
check_database() {
    print_info "Checking database connection..."
    if python manage.py check --database default >/dev/null 2>&1; then
        print_success "Database connection OK"
        return 0
    else
        print_warning "Database connection check failed. Continuing anyway..."
        return 0
    fi
}

# Function to cleanup on exit
cleanup() {
    print_info "Shutting down services..."
    
    # Kill Django if running
    if [ -f "$DJANGO_PID_FILE" ]; then
        DJANGO_PID=$(cat "$DJANGO_PID_FILE")
        if kill -0 "$DJANGO_PID" 2>/dev/null; then
            print_info "Stopping Django server (PID: $DJANGO_PID)..."
            kill "$DJANGO_PID" 2>/dev/null || true
            wait "$DJANGO_PID" 2>/dev/null || true
        fi
        rm -f "$DJANGO_PID_FILE"
    fi
    
    # Kill worker if running
    if [ -f "$WORKER_PID_FILE" ]; then
        WORKER_PID=$(cat "$WORKER_PID_FILE")
        if kill -0 "$WORKER_PID" 2>/dev/null; then
            print_info "Stopping RQ worker (PID: $WORKER_PID)..."
            kill "$WORKER_PID" 2>/dev/null || true
            wait "$WORKER_PID" 2>/dev/null || true
        fi
        rm -f "$WORKER_PID_FILE"
    fi
    
    print_success "Shutdown complete"
    exit 0
}

# Set up signal handlers
trap cleanup SIGINT SIGTERM EXIT

# Function to start Django server
start_django() {
    print_info "Starting Django development server..."
    
    if [ -f "$DJANGO_PID_FILE" ]; then
        OLD_PID=$(cat "$DJANGO_PID_FILE")
        if kill -0 "$OLD_PID" 2>/dev/null; then
            print_warning "Django server already running (PID: $OLD_PID)"
            return 0
        else
            rm -f "$DJANGO_PID_FILE"
        fi
    fi
    
    # Start Django in background
    python manage.py runserver > "$DJANGO_LOG" 2>&1 &
    DJANGO_PID=$!
    echo $DJANGO_PID > "$DJANGO_PID_FILE"
    
    # Wait a moment to check if it started successfully
    sleep 2
    if kill -0 "$DJANGO_PID" 2>/dev/null; then
        print_success "Django server started (PID: $DJANGO_PID)"
        print_info "Server logs: $DJANGO_LOG"
        return 0
    else
        print_error "Failed to start Django server. Check logs: $DJANGO_LOG"
        return 1
    fi
}

# Function to start RQ worker
start_worker() {
    print_info "Starting RQ worker..."
    
    if [ -f "$WORKER_PID_FILE" ]; then
        OLD_PID=$(cat "$WORKER_PID_FILE")
        if kill -0 "$OLD_PID" 2>/dev/null; then
            print_warning "RQ worker already running (PID: $OLD_PID)"
            return 0
        else
            rm -f "$WORKER_PID_FILE"
        fi
    fi
    
    # Start worker in background
    python manage.py rqworker default high_priority image_processing low_priority \
        --worker-class rq.worker.SimpleWorker > "$WORKER_LOG" 2>&1 &
    WORKER_PID=$!
    echo $WORKER_PID > "$WORKER_PID_FILE"
    
    # Wait a moment to check if it started successfully
    sleep 2
    if kill -0 "$WORKER_PID" 2>/dev/null; then
        print_success "RQ worker started (PID: $WORKER_PID)"
        print_info "Worker logs: $WORKER_LOG"
        return 0
    else
        print_error "Failed to start RQ worker. Check logs: $WORKER_LOG"
        return 1
    fi
}

# Main execution
main() {
    echo ""
    echo "=========================================="
    echo "🚀 Nekomimi Magic Editor - Startup"
    echo "=========================================="
    echo ""
    
    # Run checks
    check_python || exit 1
    check_redis || exit 1
    check_env
    check_database
    
    echo ""
    print_info "Starting services..."
    echo ""
    
    # Start services
    start_worker || exit 1
    sleep 1
    start_django || exit 1
    
    echo ""
    echo "=========================================="
    print_success "All services started successfully!"
    echo "=========================================="
    echo ""
    echo "📊 Service Status:"
    echo "  Django Server: http://127.0.0.1:8000/"
    echo "  Django PID: $(cat "$DJANGO_PID_FILE")"
    echo "  Worker PID: $(cat "$WORKER_PID_FILE")"
    echo ""
    echo "📝 Logs:"
    echo "  Django: tail -f $DJANGO_LOG"
    echo "  Worker: tail -f $WORKER_LOG"
    echo ""
    echo "🛑 To stop: Press Ctrl+C or run ./stop.sh"
    echo ""
    
    # Wait for processes
    wait
}

# Check if running in foreground mode
if [ "${1:-}" = "--foreground" ] || [ "${1:-}" = "-f" ]; then
    # Run in foreground (for better logging)
    main
else
    # Run main function
    main
fi

