#!/bin/bash
#
# Worker Client 安装验证脚本
#

set -e

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo "========================================"
echo "  Worker Client 安装验证"
echo "========================================"
echo ""

# 1. 检查 Python
echo -n "检查 Python 3... "
if command -v python3 &> /dev/null; then
    VERSION=$(python3 --version | cut -d' ' -f2)
    echo -e "${GREEN}✓${NC} $VERSION"
else
    echo -e "${RED}✗ 未安装${NC}"
    exit 1
fi

# 2. 检查 pip
echo -n "检查 pip3... "
if command -v pip3 &> /dev/null; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${RED}✗ 未安装${NC}"
    exit 1
fi

# 3. 检查依赖
echo -n "检查 Python 依赖... "
MISSING_DEPS=0

for dep in requests psutil tenacity yaml; do
    if ! python3 -c "import $dep" 2>/dev/null; then
        echo -e "${RED}✗ $dep 未安装${NC}"
        MISSING_DEPS=1
    fi
done

if [ $MISSING_DEPS -eq 0 ]; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${YELLOW}! 部分依赖缺失,运行: pip3 install -r requirements.txt${NC}"
fi

# 4. 检查 NVIDIA GPU (可选)
echo -n "检查 NVIDIA GPU... "
if command -v nvidia-smi &> /dev/null; then
    GPU_COUNT=$(nvidia-smi --query-gpu=name --format=csv,noheader | wc -l)
    echo -e "${GREEN}✓${NC} 检测到 $GPU_COUNT 个 GPU"

    echo -n "检查 pynvml... "
    if python3 -c "import pynvml" 2>/dev/null; then
        echo -e "${GREEN}✓${NC}"
    else
        echo -e "${YELLOW}! 未安装 (运行: pip3 install nvidia-ml-py3)${NC}"
    fi
else
    echo -e "${YELLOW}! 未检测到 GPU (将使用 Mock 数据)${NC}"
fi

# 5. 检查模块
echo -n "检查 worker_client 模块... "
if python3 -c "import worker_client" 2>/dev/null; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${RED}✗ 模块导入失败${NC}"
    exit 1
fi

# 6. 测试 CLI
echo -n "检查 CLI 工具... "
if python3 -m worker_client --help &> /dev/null; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${RED}✗ CLI 不可用${NC}"
    exit 1
fi

# 7. 检查文件结构
echo -n "检查文件结构... "
FILES=(
    "config.py"
    "collector.py"
    "manager.py"
    "executor.py"
    "worker.py"
    "cli.py"
    "__init__.py"
    "__main__.py"
)

MISSING_FILES=0
for file in "${FILES[@]}"; do
    if [ ! -f "$file" ]; then
        echo -e "${RED}✗ 缺少文件: $file${NC}"
        MISSING_FILES=1
    fi
done

if [ $MISSING_FILES -eq 0 ]; then
    echo -e "${GREEN}✓${NC}"
else
    exit 1
fi

# 8. 测试状态收集
echo -n "测试状态收集... "
if python3 -m worker_client status &> /dev/null; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${RED}✗ 状态收集失败${NC}"
    exit 1
fi

# 9. 测试配置
echo -n "测试配置加载... "
if python3 -m worker_client config &> /dev/null; then
    echo -e "${GREEN}✓${NC}"
else
    echo -e "${RED}✗ 配置加载失败${NC}"
    exit 1
fi

echo ""
echo "========================================"
echo -e "${GREEN}  所有检查通过!${NC}"
echo "========================================"
echo ""
echo "下一步:"
echo "  1. 配置 Server URL:"
echo "     export WORKER_SERVER_URL=\"http://your-server:8000\""
echo ""
echo "  2. 测试服务器连接:"
echo "     python3 -m worker_client test --server http://your-server:8000"
echo ""
echo "  3. 启动 Worker:"
echo "     python3 -m worker_client start"
echo ""
