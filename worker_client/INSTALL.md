# Worker Client 安装指南

## 方法 1: pip 安装 (推荐用于开发)

### 步骤 1: 安装包

从项目根目录安装:

```bash
cd /path/to/fusion-platform-web
pip install -e ./worker_client
```

或者使用特定的 Python 版本:

```bash
/path/to/python3 -m pip install -e ./worker_client
```

### 步骤 2: 验证安装

```bash
python3 -m worker_client --help
python3 -m worker_client status
```

### 可选: 安装 GPU 支持

如果有 NVIDIA GPU:

```bash
pip install -e "./worker_client[gpu]"
```

### 可选: 安装开发依赖

```bash
pip install -e "./worker_client[dev]"
```

## 方法 2: 直接运行 (无需安装)

如果不想安装包,可以直接运行:

```bash
cd worker_client
python3 -m worker_client.cli start
```

但这种方式需要手动安装依赖:

```bash
pip install -r requirements.txt
```

## 方法 3: 使用脚本 (快速开发)

```bash
cd worker_client
./scripts/start.sh
```

这个脚本会自动检查并安装依赖。

## 方法 4: Systemd 服务 (生产部署)

对于 Linux 服务器:

```bash
cd worker_client
sudo ./scripts/install.sh
```

这会:
- 创建 worker 用户
- 复制文件到 /opt/fusion-platform-web
- 安装依赖
- 配置 systemd 服务
- 创建配置文件

然后配置和启动:

```bash
sudo nano /etc/default/fusion-worker  # 编辑配置
sudo systemctl start fusion-worker
sudo systemctl status fusion-worker
```

## 方法 5: Docker (容器化部署)

### 构建镜像

```bash
cd worker_client/deploy/docker
docker build -t fusion-worker ../.
```

### 使用 Docker Compose

```bash
cd worker_client/deploy/docker
cp .env.example .env
nano .env  # 编辑配置
docker-compose up -d
```

### 直接运行

```bash
docker run -d \
  --gpus all \
  --name fusion-worker \
  -e WORKER_SERVER_URL=http://localhost:8000 \
  -e WORKER_NODE_NAME=docker-worker \
  fusion-worker
```

## 验证安装

运行验证脚本:

```bash
cd worker_client
./scripts/verify.sh
```

或手动验证:

```bash
# 1. 检查模块导入
python3 -c "import worker_client; print('OK')"

# 2. 查看帮助
python3 -m worker_client --help

# 3. 显示系统状态
python3 -m worker_client status

# 4. 查看配置
python3 -m worker_client config

# 5. 测试服务器连接 (需要后端运行)
python3 -m worker_client test --server http://localhost:8000
```

## 卸载

### pip 安装

```bash
pip uninstall fusion-worker-client
```

### Systemd 服务

```bash
sudo systemctl stop fusion-worker
sudo systemctl disable fusion-worker
sudo rm /etc/systemd/system/fusion-worker.service
sudo rm /etc/default/fusion-worker
sudo systemctl daemon-reload
```

可选清理:

```bash
sudo rm -rf /opt/fusion-platform-web/worker_client
sudo rm -rf /var/lib/fusion-worker
sudo rm -rf /var/log/fusion-worker
sudo userdel worker
```

### Docker

```bash
docker-compose down
docker rmi fusion-worker
```

## 故障排除

### 问题: ModuleNotFoundError: No module named 'worker_client'

**解决方案**: 确保从正确的目录安装

```bash
# 错误 (在 worker_client 目录内)
cd worker_client
pip install -e .

# 正确 (从父目录)
cd fusion-platform-web
pip install -e ./worker_client
```

### 问题: 依赖缺失

```bash
cd worker_client
pip install -r requirements.txt
```

### 问题: 权限错误

```bash
# 开发环境,使用用户安装
pip install --user -e ./worker_client

# 或使用虚拟环境
python3 -m venv venv
source venv/bin/activate
pip install -e ./worker_client
```

### 问题: GPU 未检测到

```bash
# 检查驱动
nvidia-smi

# 安装 GPU 支持
pip install nvidia-ml-py3
```

## 使用虚拟环境 (推荐)

```bash
# 创建虚拟环境
python3 -m venv venv

# 激活
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows

# 安装
pip install -e ./worker_client

# 使用
python -m worker_client start

# 停用
deactivate
```

## Python 版本要求

- Python 3.8+
- 推荐 Python 3.11+

检查版本:

```bash
python3 --version
```

## 依赖列表

核心依赖:
- requests >= 2.31.0
- psutil >= 5.9.0
- tenacity >= 8.2.0
- pyyaml >= 6.0

可选 (GPU 支持):
- nvidia-ml-py3 >= 7.352.0

开发依赖:
- pytest >= 7.4.0
- pytest-cov >= 4.1.0
- black >= 23.0.0
- flake8 >= 6.0.0
- mypy >= 1.0.0

## 下一步

安装完成后,查看:
- [快速开始](QUICKSTART.md) - 5分钟快速使用
- [README](README.md) - 完整文档
- [实现文档](../WORKER_CLIENT_IMPLEMENTATION.md) - 架构详解

## 支持

遇到问题? 查看 [README.md](README.md) 中的故障排除部分。
