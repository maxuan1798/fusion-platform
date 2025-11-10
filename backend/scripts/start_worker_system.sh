#!/bin/bash

# Fusion Platform Worker System 启动脚本
# 启动后端服务和 Worker 监控

set -e

echo "======================================"
echo "  Fusion Platform Worker System"
echo "======================================"
echo ""

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: Python 3 is not installed"
    exit 1
fi

echo "✓ Python 3 found"

# 检查依赖
echo ""
echo "Checking dependencies..."
python3 -c "import flask" 2>/dev/null || {
    echo "❌ Error: Flask is not installed"
    echo "Please run: pip install -r requirements.txt"
    exit 1
}

python3 -c "import sqlalchemy" 2>/dev/null || {
    echo "❌ Error: SQLAlchemy is not installed"
    echo "Please run: pip install -r requirements.txt"
    exit 1
}

echo "✓ Dependencies OK"

# 进入后端目录
cd "$(dirname "$0")/.."

# 启动主应用 (后台)
echo ""
echo "Starting Fusion Platform Backend..."
nohup python3 app.py > logs/backend.log 2>&1 &
BACKEND_PID=$!
echo "✓ Backend started (PID: $BACKEND_PID)"

# 等待后端启动
echo "Waiting for backend to be ready..."
sleep 3

# 检查后端是否运行
if ps -p $BACKEND_PID > /dev/null; then
    echo "✓ Backend is running"
else
    echo "❌ Backend failed to start"
    exit 1
fi

# 启动 Worker 监控 (后台)
echo ""
echo "Starting Worker Monitor..."
nohup python3 scripts/worker_monitor.py > logs/worker_monitor.log 2>&1 &
MONITOR_PID=$!
echo "✓ Worker Monitor started (PID: $MONITOR_PID)"

# 保存 PID
echo $BACKEND_PID > .backend.pid
echo $MONITOR_PID > .worker_monitor.pid

echo ""
echo "======================================"
echo "  System Started Successfully!"
echo "======================================"
echo ""
echo "Backend:        http://localhost:8000"
echo "Worker Monitor: Running in background"
echo ""
echo "Logs:"
echo "  Backend:   logs/backend.log"
echo "  Monitor:   logs/worker_monitor.log"
echo ""
echo "To stop the system, run:"
echo "  ./scripts/stop_worker_system.sh"
echo ""
echo "To start a Worker client:"
echo "  python3 scripts/worker_client_example.py"
echo ""
