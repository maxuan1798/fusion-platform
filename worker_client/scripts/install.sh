#!/bin/bash
#
# Fusion Platform Worker Client Installation Script
#
# Usage: sudo ./install.sh

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    log_error "Please run as root (use sudo)"
    exit 1
fi

log_info "Starting Fusion Platform Worker Client installation..."

# 1. Check system requirements
log_info "Checking system requirements..."

if ! command -v python3 &> /dev/null; then
    log_error "Python 3 is not installed"
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
log_info "Python version: $PYTHON_VERSION"

if ! command -v pip3 &> /dev/null; then
    log_error "pip3 is not installed"
    log_info "Installing pip3..."
    apt-get update && apt-get install -y python3-pip
fi

# 2. Check NVIDIA GPU (optional)
if command -v nvidia-smi &> /dev/null; then
    log_info "NVIDIA GPU detected:"
    nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
    HAS_GPU=true
else
    log_warn "NVIDIA GPU not detected. Worker will run in mock mode."
    HAS_GPU=false
fi

# 3. Create worker user
log_info "Creating worker user..."
if id "worker" &>/dev/null; then
    log_warn "User 'worker' already exists"
else
    useradd -r -s /bin/bash -d /opt/fusion-platform-web worker
    log_info "User 'worker' created"
fi

# 4. Create directories
log_info "Creating directories..."
mkdir -p /opt/fusion-platform-web/worker_client
mkdir -p /var/lib/fusion-worker
mkdir -p /var/log/fusion-worker

chown -R worker:worker /opt/fusion-platform-web
chown -R worker:worker /var/lib/fusion-worker
chown -R worker:worker /var/log/fusion-worker

# 5. Copy files
log_info "Copying worker client files..."
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
WORKER_DIR="$(dirname "$SCRIPT_DIR")"

cp -r "$WORKER_DIR"/* /opt/fusion-platform-web/worker_client/

# 6. Install Python dependencies
log_info "Installing Python dependencies..."
cd /opt/fusion-platform-web/worker_client

if [ "$HAS_GPU" = true ]; then
    pip3 install -r requirements.txt
else
    # Skip nvidia-ml-py3 if no GPU
    grep -v "nvidia-ml-py3" requirements.txt > /tmp/requirements-nogpu.txt
    pip3 install -r /tmp/requirements-nogpu.txt
    rm /tmp/requirements-nogpu.txt
fi

# 7. Install systemd service
log_info "Installing systemd service..."
cp deploy/systemd/fusion-worker.service /etc/systemd/system/

# 8. Configure environment
log_info "Configuring environment..."
cat > /etc/default/fusion-worker <<EOF
# Fusion Platform Worker Configuration
WORKER_SERVER_URL=http://localhost:8000
WORKER_NODE_NAME=$(hostname)-worker
WORKER_MAX_CONCURRENT_TASKS=2
WORKER_HEARTBEAT_INTERVAL=30
WORKER_DATA_DIR=/var/lib/fusion-worker
WORKER_TAGS=training,fusion
EOF

log_info "Configuration file created at /etc/default/fusion-worker"
log_warn "Please edit /etc/default/fusion-worker to set your Server URL"

# 9. Enable service
log_info "Enabling systemd service..."
systemctl daemon-reload
systemctl enable fusion-worker

# 10. Summary
echo ""
log_info "============================================"
log_info "Installation completed successfully!"
log_info "============================================"
echo ""
log_info "Next steps:"
echo "  1. Edit configuration: sudo nano /etc/default/fusion-worker"
echo "  2. Update WORKER_SERVER_URL to your Server URL"
echo "  3. Start worker: sudo systemctl start fusion-worker"
echo "  4. Check status: sudo systemctl status fusion-worker"
echo "  5. View logs: sudo journalctl -u fusion-worker -f"
echo ""
log_info "Worker data directory: /var/lib/fusion-worker"
log_info "Worker logs: /var/log/fusion-worker"
echo ""

# Optional: Ask if user wants to start now
read -p "Do you want to start the worker now? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    log_info "Starting worker..."
    systemctl start fusion-worker
    sleep 2
    systemctl status fusion-worker
fi

log_info "Done!"
