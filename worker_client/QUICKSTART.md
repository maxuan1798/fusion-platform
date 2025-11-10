# Worker Client 快速开始

## 5 分钟快速部署

### 前置条件

- Python 3.8+
- pip3
- (可选) NVIDIA GPU + 驱动

### 步骤 1: 安装依赖

```bash
cd worker_client
pip3 install -r requirements.txt
```

### 步骤 2: 配置

设置环境变量:

```bash
export WORKER_SERVER_URL="http://localhost:8000"
export WORKER_NODE_NAME="my-worker"
export WORKER_MAX_CONCURRENT_TASKS="2"
```

### 步骤 3: 启动

```bash
python3 -m worker_client start
```

就这么简单! Worker 现在正在运行并等待任务。

---

## 常用命令

### 查看系统状态

```bash
python3 -m worker_client status
```

### 测试服务器连接

```bash
python3 -m worker_client test --server http://localhost:8000
```

### 查看配置

```bash
python3 -m worker_client config
```

### 自定义启动

```bash
python3 -m worker_client start \
  --server http://192.168.1.100:8000 \
  --name gpu-node-1 \
  --max-tasks 4 \
  --verbose
```

---

## Docker 快速启动

### 使用 Docker Compose (推荐)

```bash
cd worker_client/deploy/docker
cp .env.example .env
nano .env  # 编辑配置

docker-compose up -d
docker-compose logs -f
```

### 使用 Docker 命令

```bash
docker run -d \
  --gpus all \
  --name fusion-worker \
  -e WORKER_SERVER_URL=http://host.docker.internal:8000 \
  -e WORKER_NODE_NAME=docker-worker \
  fusion-worker:latest
```

---

## 生产部署 (Linux Systemd)

### 自动安装

```bash
cd worker_client
sudo ./scripts/install.sh
```

### 配置

```bash
sudo nano /etc/default/fusion-worker
```

### 启动服务

```bash
sudo systemctl start fusion-worker
sudo systemctl enable fusion-worker
sudo systemctl status fusion-worker
```

### 查看日志

```bash
sudo journalctl -u fusion-worker -f
```

---

## 故障排除

### 问题: 连接失败

```bash
# 检查 Server 是否运行
curl http://localhost:8000/api/workers

# 测试连接
python3 -m worker_client test --server http://localhost:8000
```

### 问题: GPU 未检测

```bash
# 检查 NVIDIA 驱动
nvidia-smi

# 安装 pynvml
pip3 install nvidia-ml-py3
```

### 问题: 权限错误

```bash
# 确保数据目录可写
mkdir -p worker_data
chmod 755 worker_data
```

---

## 环境变量参考

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `WORKER_SERVER_URL` | `http://localhost:8000` | Server 地址 |
| `WORKER_NODE_NAME` | 自动生成 | Worker 名称 |
| `WORKER_MAX_CONCURRENT_TASKS` | `2` | 最大并发任务 |
| `WORKER_HEARTBEAT_INTERVAL` | `30` | 心跳间隔(秒) |
| `WORKER_TAGS` | `training,fusion` | Worker 标签 |
| `WORKER_DATA_DIR` | `./worker_data` | 数据目录 |

---

## 下一步

- 阅读完整文档: [README.md](README.md)
- 了解架构: [WORKER_CLIENT_IMPLEMENTATION.md](../WORKER_CLIENT_IMPLEMENTATION.md)
- 查看 API: [WORKER_GUIDE.md](../backend/WORKER_GUIDE.md)

---

**需要帮助?** 查看 [README.md](README.md) 中的故障排除部分
