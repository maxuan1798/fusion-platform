#!/bin/bash

# Fusion Platform Worker System 停止脚本

echo "======================================"
echo "  Stopping Worker System"
echo "======================================"
echo ""

cd "$(dirname "$0")/.."

# 停止后端
if [ -f .backend.pid ]; then
    BACKEND_PID=$(cat .backend.pid)
    if ps -p $BACKEND_PID > /dev/null; then
        echo "Stopping Backend (PID: $BACKEND_PID)..."
        kill $BACKEND_PID
        sleep 2
        if ps -p $BACKEND_PID > /dev/null; then
            echo "Force killing Backend..."
            kill -9 $BACKEND_PID
        fi
        echo "✓ Backend stopped"
    else
        echo "Backend is not running"
    fi
    rm .backend.pid
else
    echo "No backend PID file found"
fi

# 停止 Worker 监控
if [ -f .worker_monitor.pid ]; then
    MONITOR_PID=$(cat .worker_monitor.pid)
    if ps -p $MONITOR_PID > /dev/null; then
        echo "Stopping Worker Monitor (PID: $MONITOR_PID)..."
        kill $MONITOR_PID
        sleep 2
        if ps -p $MONITOR_PID > /dev/null; then
            echo "Force killing Worker Monitor..."
            kill -9 $MONITOR_PID
        fi
        echo "✓ Worker Monitor stopped"
    else
        echo "Worker Monitor is not running"
    fi
    rm .worker_monitor.pid
else
    echo "No worker monitor PID file found"
fi

echo ""
echo "======================================"
echo "  System Stopped"
echo "======================================"
echo ""
