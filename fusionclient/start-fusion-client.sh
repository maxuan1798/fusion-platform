#!/bin/bash
# filepath: start-fusion-client.sh

# FusionClient 启动脚本

set -e

echo "启动 FusionClient..."

# 设置环境变量
export NACOS_SERVER="150.109.44.110:22223"
export NACOS_NAMESPACE="public"
export NACOS_USERNAME="nacos_read"
export NACOS_PASSWORD="@NacosRead"
export SERVICE_NAME="fusion-client-service"
export SERVICE_IP="147.8.92.203"
# 主机端口 - 用于服务注册到 Nacos
export SERVICE_PORT="22209"
# 任务端口 - 应用实际监听的端口
export APP_PORT="22001"

# 检查依赖
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到 Python3"
    exit 1
fi

# 安装依赖
echo "安装 Python 依赖..."
pip3 install -r requirements.txt

# 启动应用
echo "启动 FusionClient 服务..."
echo "应用监听端口: $APP_PORT"
echo "服务注册端口: $SERVICE_PORT"

# 使用 nohup 在后台运行，日志输出到 fusion_client.log
python3 fusion_client.py 

