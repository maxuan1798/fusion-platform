FROM nvidia/cuda:12.1.0-runtime-ubuntu22.04

LABEL maintainer="Fusion Platform <support@fusion-platform.com>"
LABEL description="Fusion Platform Worker Client with CUDA support"

# Install system dependencies
RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt /app/

# Install Python dependencies
RUN pip3 install --no-cache-dir -r requirements.txt

# Copy worker client code
COPY . /app/worker_client/

# Create data directory
RUN mkdir -p /data/worker_data && \
    chmod -R 755 /data

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV WORKER_DATA_DIR=/data/worker_data

# Expose port (optional, for health checks)
EXPOSE 8001

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python3 -c "import sys; sys.path.insert(0, '/app'); from worker_client.manager import test_server_connection; import os; sys.exit(0 if test_server_connection(os.getenv('WORKER_SERVER_URL', 'http://localhost:8000')) else 1)"

# Run worker
CMD ["python3", "-m", "worker_client", "start"]
