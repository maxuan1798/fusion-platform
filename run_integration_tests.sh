#!/bin/bash

# Fusion Platform Integration Test Runner
# This script runs all integration tests for the complete system

set -e

echo "🚀 Starting Fusion Platform Integration Tests"
echo "============================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    print_error "Python 3 is required but not installed"
    exit 1
fi

# Check if Node.js is available
if ! command -v node &> /dev/null; then
    print_warning "Node.js is not installed - skipping frontend tests"
    SKIP_FRONTEND=true
fi

# Check if required Python packages are installed
print_status "Checking Python dependencies..."

if ! python3 -c "import pytest" &> /dev/null; then
    print_error "pytest is not installed. Please install it with: pip install pytest"
    exit 1
fi

if ! python3 -c "import requests" &> /dev/null; then
    print_error "requests is not installed. Please install it with: pip install requests"
    exit 1
fi

# Create test directories if they don't exist
mkdir -p backend/tests/integration
mkdir -p worker_client/tests
mkdir -p tests/e2e

# Run backend integration tests
print_status "Running backend API integration tests..."
cd backend
if python3 -m pytest tests/integration/ -v --tb=short; then
    print_success "Backend integration tests passed"
else
    print_error "Backend integration tests failed"
    exit 1
fi
cd ..

# Run worker client integration tests
print_status "Running worker client integration tests..."
cd worker_client
if python3 -m pytest tests/ -v --tb=short; then
    print_success "Worker client integration tests passed"
else
    print_error "Worker client integration tests failed"
    exit 1
fi
cd ..

# Run end-to-end integration tests
print_status "Running end-to-end integration tests..."
if python3 -m pytest tests/e2e/ -v --tb=short; then
    print_success "End-to-end integration tests passed"
else
    print_error "End-to-end integration tests failed"
    exit 1
fi

# Run frontend integration tests if Node.js is available
if [ -z "$SKIP_FRONTEND" ]; then
    print_status "Running frontend component integration tests..."

    # Check if npm dependencies are installed
    if [ ! -d "node_modules" ]; then
        print_status "Installing npm dependencies..."
        npm install
    fi

    if npm test -- --coverage --watchAll=false; then
        print_success "Frontend integration tests passed"
    else
        print_error "Frontend integration tests failed"
        exit 1
    fi
else
    print_warning "Skipping frontend tests (Node.js not available)"
fi

# Generate coverage report
print_status "Generating coverage report..."
cd backend
python3 -m pytest tests/ --cov-report=html --cov-report=term-missing --no-cov-on-fail
cd ..

cd worker_client
python3 -m pytest tests/ --cov-report=html --cov-report=term-missing --no-cov-on-fail
cd ..

print_success "🎉 All integration tests completed successfully!"
print_status "Coverage reports generated in:"
print_status "  - backend/htmlcov/index.html"
print_status "  - worker_client/htmlcov/index.html"
print_status "  - coverage/lcov-report/index.html (frontend)"

echo ""
echo "📊 Test Summary:"
echo "  ✅ Backend API Integration Tests"
echo "  ✅ Worker Client Integration Tests"
echo "  ✅ End-to-End Integration Tests"
if [ -z "$SKIP_FRONTEND" ]; then
    echo "  ✅ Frontend Component Integration Tests"
else
    echo "  ⚠️  Frontend Component Integration Tests (skipped)"
fi