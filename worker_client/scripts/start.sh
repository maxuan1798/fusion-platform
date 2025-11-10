#!/bin/bash
#
# Quick start script for development
#

set -e

# Colors
GREEN='\033[0;32m'
NC='\033[0m'

echo -e "${GREEN}Starting Fusion Platform Worker Client...${NC}"

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
WORKER_DIR="$(dirname "$SCRIPT_DIR")"

cd "$WORKER_DIR"

# Check if in virtual environment
if [ -z "$VIRTUAL_ENV" ]; then
    echo "Warning: Not in a virtual environment"
    echo "It's recommended to use a virtual environment"
    echo ""
fi

# Check dependencies
if ! python3 -c "import requests" 2>/dev/null; then
    echo "Installing dependencies..."
    pip3 install -r requirements.txt
fi

# Start worker
echo ""
echo "Starting worker with default configuration..."
echo "Server URL: ${WORKER_SERVER_URL:-http://localhost:8000}"
echo ""
echo "Press Ctrl+C to stop"
echo ""

python3 -m worker_client start "$@"
