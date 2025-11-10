#!/bin/bash

# Worker启动脚本
# 用于快速启动Worker客户端进行测试

# 设置环境变量
export FUSION_SERVER_URL="http://localhost:8001"
export FUSION_WORKER_NAME="test-worker-1"
export FUSION_WORKER_IP="127.0.0.1"
export FUSION_WORKER_PORT="8001"
export FUSION_API_PORT="8002"
export FUSION_MAX_TASKS="2"
export FUSION_DATA_DIR="/tmp/fusion_worker"

# 创建数据目录
mkdir -p $FUSION_DATA_DIR

# 切换到worker_client目录
cd worker_client

# 启动Worker
echo "启动Worker客户端..."
echo "Server URL: $FUSION_SERVER_URL"
echo "Worker Name: $FUSION_WORKER_NAME"
echo "Worker API: 127.0.0.1:$FUSION_API_PORT"
echo ""

python -c "
import sys
import os
sys.path.insert(0, os.getcwd())
from worker_client.cli import main
main()
"