# Worker Client-Server 集成指南

完整的 Worker Client 和 Backend Server 集成部署和测试指南。

## 快速开始

### 1. 启动 Backend Server

```bash
cd backend
python app.py
```

服务运行在 `http://localhost:8000`

### 2. 启动 Worker Client

在另一个终端:

```bash
cd worker_client
python -m worker_client start --verbose
```

或使用配置:

```bash
export WORKER_SERVER_URL="http://localhost:8000"
export WORKER_NODE_NAME="my-worker"
export WORKER_MAX_CONCURRENT_TASKS="2"

python -m worker_client start --verbose
```

### 3. 验证连接

查看 Worker Client 日志输出:

```
Worker registered successfully! ID: 1, Name: my-worker
Heartbeat sent successfully (Tasks: 0/2)
Task polling started
```

查看 Backend 日志:

```
Worker my-worker registered with ID 1
Worker my-worker heartbeat updated
```

---

## 完整测试流程

### 测试 1: Worker 注册和心跳

#### 步骤 1: 启动 Backend

```bash
cd backend
python app.py
```

#### 步骤 2: 测试注册 API

```bash
curl -X POST http://localhost:8000/api/workers/register \
  -H "Content-Type: application/json" \
  -d '{
    "node_name": "test-worker-1",
    "host_ip": "127.0.0.1",
    "port": 8001,
    "gpu_count": 2,
    "gpus_info": [
      {
        "index": 0,
        "name": "NVIDIA A100",
        "total_memory": 85899345920,
        "used_memory": 1073741824,
        "free_memory": 84825604096,
        "gpu_utilization": 5.0,
        "memory_utilization": 1.25,
        "is_available": true
      }
    ],
    "system_info": {
      "hostname": "test-worker-1",
      "platform": "Linux",
      "cpu_count": 32,
      "cpu_percent": 25.0,
      "total_memory": 137438953472,
      "memory_percent": 50.0
    },
    "max_concurrent_tasks": 2,
    "tags": ["test", "training"]
  }'
```

**预期响应**:

```json
{
  "success": true,
  "message": "Worker registered successfully",
  "data": {
    "id": 1,
    "node_name": "test-worker-1",
    "token": "worker_1_..."
  }
}
```

#### 步骤 3: 查看 Worker 列表

```bash
curl http://localhost:8000/api/workers
```

**预期响应**:

```json
{
  "success": true,
  "message": "Success",
  "data": [
    {
      "id": 1,
      "node_name": "test-worker-1",
      "host_ip": "127.0.0.1",
      "port": 8001,
      "status": "online",
      "gpu_count": 2,
      "current_tasks": 0,
      "max_concurrent_tasks": 2,
      "last_heartbeat": "2025-10-28T..."
    }
  ]
}
```

#### 步骤 4: 测试心跳

```bash
curl -X POST http://localhost:8000/api/workers/1/heartbeat \
  -H "Content-Type: application/json" \
  -d '{
    "gpus_info": [
      {
        "index": 0,
        "gpu_utilization": 10.0,
        "memory_utilization": 5.0
      }
    ],
    "system_info": {
      "cpu_percent": 30.0,
      "memory_percent": 55.0
    },
    "current_tasks": 0
  }'
```

**预期响应**:

```json
{
  "success": true,
  "message": "Heartbeat received",
  "data": {
    "id": 1,
    "status": "online"
  }
}
```

#### 步骤 5: 启动 Worker Client

```bash
python -m worker_client start --server http://localhost:8000 --name test-worker-2 --verbose
```

**预期日志**:

```
2025-10-28 10:00:00 - INFO - Worker initialized: test-worker-2 (Max tasks: 2)
2025-10-28 10:00:00 - INFO - Starting Worker...
2025-10-28 10:00:00 - INFO - Registering to server...
2025-10-28 10:00:01 - INFO - Worker registered successfully! ID: 2
2025-10-28 10:00:01 - INFO - Starting heartbeat thread...
2025-10-28 10:00:01 - INFO - HeartbeatThread started
2025-10-28 10:00:01 - INFO - Starting task poller...
2025-10-28 10:00:01 - INFO - Worker is running! Press Ctrl+C to stop.
2025-10-28 10:00:01 - DEBUG - Heartbeat sent successfully (Tasks: 0/2)
```

---

### 测试 2: 任务分配和执行

#### 前置条件: Worker Client 已启动

#### 步骤 1: 创建 Fusion 任务

```bash
curl -X POST http://localhost:8000/api/fusion/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "name": "test-fusion-1",
    "model_ids": [1, 2],
    "fusion_method": "average",
    "weights": [0.5, 0.5]
  }'
```

**响应**:

```json
{
  "success": true,
  "data": {
    "id": 123,
    "name": "test-fusion-1",
    "status": "pending"
  }
}
```

#### 步骤 2: 分配任务到 Worker

Server 端自动调度 (通过 TaskSchedulerService)，或手动分配:

```bash
curl -X POST http://localhost:8000/api/workers/2/assign-task \
  -H "Content-Type: application/json" \
  -d '{
    "task_id": 123,
    "task_type": "fusion"
  }'
```

**响应**:

```json
{
  "success": true,
  "message": "Task assigned successfully",
  "data": {
    "worker_id": 2,
    "worker_name": "test-worker-2",
    "current_tasks": 1,
    "status": "online"
  }
}
```

#### 步骤 3: Worker Client 获取任务

Worker Client 会在 10 秒内自动轮询到任务:

```bash
# 手动测试
curl http://localhost:8000/api/workers/2/tasks
```

**响应**:

```json
{
  "success": true,
  "data": [
    {
      "task_id": 123,
      "task_type": "fusion",
      "parameters": {
        "name": "test-fusion-1",
        "model_ids": [1, 2],
        "fusion_method": "average",
        "weights": [0.5, 0.5],
        "output_path": "/models/fusion_123"
      }
    }
  ]
}
```

#### 步骤 4: 观察 Worker Client 日志

```
2025-10-28 10:01:00 - INFO - Received task 123, starting execution...
2025-10-28 10:01:00 - INFO - Task 123 started
2025-10-28 10:01:00 - DEBUG - Task count incremented: 1
2025-10-28 10:01:00 - DEBUG - Heartbeat sent successfully (Tasks: 1/2)
2025-10-28 10:01:00 - INFO - Executing Fusion task 123...
2025-10-28 10:01:00 - DEBUG - Running command: python -m fusion_client --task-id 123 ...
```

#### 步骤 5: 验证任务状态

```bash
# 查看任务是否变为 running
curl http://localhost:8000/api/fusion/tasks/123
```

**响应**:

```json
{
  "success": true,
  "data": {
    "id": 123,
    "name": "test-fusion-1",
    "status": "running",
    "started_at": "2025-10-28T10:01:00",
    "worker_id": 2
  }
}
```

#### 步骤 6: 模拟任务完成

如果没有实际的 fusion_client，任务会失败。可以手动标记完成:

```bash
curl -X POST http://localhost:8000/api/workers/2/tasks/123/complete \
  -H "Content-Type: application/json" \
  -d '{
    "status": "completed",
    "output": "Task completed successfully",
    "metrics": {
      "final_loss": 0.25,
      "accuracy": 0.95
    },
    "duration": 100.0
  }'
```

#### 步骤 7: 验证任务完成

```bash
curl http://localhost:8000/api/fusion/tasks/123
```

**响应**:

```json
{
  "success": true,
  "data": {
    "id": 123,
    "name": "test-fusion-1",
    "status": "completed",
    "started_at": "2025-10-28T10:01:00",
    "completed_at": "2025-10-28T10:02:40",
    "result": "{\"final_loss\": 0.25, \"accuracy\": 0.95}",
    "worker_id": 2
  }
}
```

---

### 测试 3: Worker 离线和恢复

#### 步骤 1: 停止 Worker Client

按 Ctrl+C 停止 Worker Client

**预期日志**:

```
Received signal 2, shutting down...
Shutting down Worker...
Stopping heartbeat thread...
Stopping task executor...
Notifying server...
Worker 2 marked as offline
Worker shutdown complete
```

#### 步骤 2: 验证 Worker 状态

```bash
curl http://localhost:8000/api/workers/2
```

**响应**:

```json
{
  "success": true,
  "data": {
    "id": 2,
    "node_name": "test-worker-2",
    "status": "offline",
    "last_heartbeat": "2025-10-28T10:03:00"
  }
}
```

#### 步骤 3: 重新启动 Worker Client

```bash
python -m worker_client start --server http://localhost:8000 --name test-worker-2
```

**预期**: Worker 重新注册，状态变为 online

---

### 测试 4: 心跳超时

#### 步骤 1: 强制杀死 Worker Client

```bash
# 找到进程
ps aux | grep worker_client

# 强制杀死 (不触发优雅关闭)
kill -9 <pid>
```

#### 步骤 2: 等待 2 分钟

Server 心跳超时阈值: 120 秒

#### 步骤 3: 验证 Worker 自动标记为 offline

```bash
curl http://localhost:8000/api/workers/2
```

**响应**:

```json
{
  "success": true,
  "data": {
    "id": 2,
    "node_name": "test-worker-2",
    "status": "offline",
    "last_heartbeat": "2025-10-28T10:05:00"
  }
}
```

#### 步骤 4: 查看 Backend 日志

```
2025-10-28 10:07:00 - WARNING - Worker test-worker-2 heartbeat timeout, marking as offline
```

---

### 测试 5: 多 Worker 负载均衡

#### 步骤 1: 启动 3 个 Worker

```bash
# Terminal 1
python -m worker_client start --name worker-1 --port 8001

# Terminal 2
python -m worker_client start --name worker-2 --port 8002

# Terminal 3
python -m worker_client start --name worker-3 --port 8003
```

#### 步骤 2: 创建多个任务

```bash
for i in {1..10}; do
  curl -X POST http://localhost:8000/api/fusion/tasks \
    -H "Content-Type: application/json" \
    -d "{\"name\": \"task-$i\", \"model_ids\": [1,2]}"
  sleep 0.5
done
```

#### 步骤 3: 观察任务分配

```bash
# 查看 Worker 负载
curl http://localhost:8000/api/workers

# 查看统计
curl http://localhost:8000/api/workers/stats
```

**预期**: 任务均匀分配到 3 个 Worker

---

### 测试 6: 任务失败和重试

#### 步骤 1: 创建会失败的任务

```bash
curl -X POST http://localhost:8000/api/fusion/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "name": "failing-task",
    "model_ids": [9999, 9998]
  }'
```

#### 步骤 2: 分配到 Worker

任务会自动分配，Worker Client 会尝试执行

#### 步骤 3: 观察失败

Worker Client 日志:

```
2025-10-28 10:10:00 - ERROR - Task 124 execution error: Model 9999 not found
2025-10-28 10:10:00 - ERROR - Task 124 failed: Model 9999 not found
```

#### 步骤 4: 验证任务状态

```bash
curl http://localhost:8000/api/fusion/tasks/124
```

**响应**:

```json
{
  "success": true,
  "data": {
    "id": 124,
    "status": "failed",
    "error_message": "Model 9999 not found",
    "worker_id": 1
  }
}
```

---

## 生产部署

### 架构

```
                    ┌─────────────┐
                    │   Frontend  │
                    │  (Next.js)  │
                    └──────┬──────┘
                           │
                           ▼
                    ┌─────────────┐
                    │   Backend   │
                    │   (Flask)   │
                    │  :8000      │
                    └──────┬──────┘
                           │
            ┌──────────────┼──────────────┐
            │              │              │
            ▼              ▼              ▼
    ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
    │  Worker 1    │ │  Worker 2    │ │  Worker 3    │
    │ (2x A100)    │ │ (2x A100)    │ │ (4x V100)    │
    │ GPU Server 1 │ │ GPU Server 2 │ │ GPU Server 3 │
    └──────────────┘ └──────────────┘ └──────────────┘
```

### Backend Server 部署

#### 使用 Systemd

创建 `/etc/systemd/system/fusion-backend.service`:

```ini
[Unit]
Description=Fusion Platform Backend
After=network.target mysql.service

[Service]
Type=simple
User=fusion
WorkingDirectory=/opt/fusion-platform-web/backend
Environment="DATABASE_URL=mysql://user:pass@localhost/fusion"
ExecStart=/usr/bin/python3 app.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

启动:

```bash
sudo systemctl enable fusion-backend
sudo systemctl start fusion-backend
sudo systemctl status fusion-backend
```

#### 使用 Docker

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY backend /app/backend
COPY requirements.txt /app/

RUN pip install -r requirements.txt

EXPOSE 8000

CMD ["python", "backend/app.py"]
```

构建和运行:

```bash
docker build -t fusion-backend .
docker run -d -p 8000:8000 \
  -e DATABASE_URL=mysql://user:pass@db/fusion \
  --name fusion-backend \
  fusion-backend
```

### Worker Client 部署

#### Linux 服务器 (Systemd)

参考 [Worker Client INSTALL.md](worker_client/INSTALL.md)

```bash
cd worker_client
sudo ./scripts/install.sh
sudo nano /etc/default/fusion-worker  # 配置
sudo systemctl start fusion-worker
```

#### Docker

```bash
cd worker_client/deploy/docker
cp .env.example .env
nano .env  # 配置
docker-compose up -d
```

#### 多 GPU 服务器配置

为每个 GPU 服务器配置不同的 Worker:

**服务器 1** (2x A100):

```bash
export WORKER_SERVER_URL="http://backend.company.com:8000"
export WORKER_NODE_NAME="gpu-server-1"
export WORKER_LOCATION="Beijing-DC-A-Rack-1"
export WORKER_TAGS="training,fusion,a100,high-memory"
export WORKER_MAX_CONCURRENT_TASKS="4"

python -m worker_client start
```

**服务器 2** (4x V100):

```bash
export WORKER_SERVER_URL="http://backend.company.com:8000"
export WORKER_NODE_NAME="gpu-server-2"
export WORKER_LOCATION="Beijing-DC-B-Rack-3"
export WORKER_TAGS="training,inference,v100"
export WORKER_MAX_CONCURRENT_TASKS="2"

python -m worker_client start
```

---

## 监控和维护

### 监控 Worker 状态

#### Dashboard

访问 http://localhost:3000/dashboard/workers

显示:
- Worker 列表和状态
- GPU 使用情况
- 任务执行情况
- 实时统计

#### API 监控

```bash
# 查看所有 Worker
curl http://localhost:8000/api/workers

# 查看统计
curl http://localhost:8000/api/workers/stats

# 查看特定 Worker
curl http://localhost:8000/api/workers/1
```

#### 日志监控

```bash
# Backend 日志
tail -f backend/logs/app.log | grep Worker

# Worker Client 日志 (Systemd)
sudo journalctl -u fusion-worker -f

# Worker Client 日志 (Docker)
docker logs -f fusion-worker
```

### 健康检查

#### Backend 健康检查

```bash
curl http://localhost:8000/health
```

#### Worker 健康检查

```bash
python -m worker_client test --server http://localhost:8000
```

或通过 API:

```bash
curl http://localhost:8000/api/workers/1
```

检查 `last_heartbeat` 是否在最近 2 分钟内。

### 故障恢复

#### Worker 崩溃

**Systemd 自动重启**:

```ini
[Service]
Restart=always
RestartSec=10
```

**手动重启**:

```bash
sudo systemctl restart fusion-worker
```

#### Backend 崩溃

**检查日志**:

```bash
tail -f backend/logs/app.log
```

**重启服务**:

```bash
sudo systemctl restart fusion-backend
```

#### 数据库连接丢失

Worker 和任务状态会保存在数据库中。如果数据库重启:

1. Backend 会自动重连
2. Worker Client 会继续发送心跳
3. 正在执行的任务不受影响

---

## 性能优化

### Backend Server

#### 1. 数据库连接池

```python
# backend/config.py
DATABASE_POOL_SIZE = 20
DATABASE_MAX_OVERFLOW = 10
```

#### 2. API 并发

使用 gunicorn:

```bash
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

#### 3. 心跳批处理

如果 Worker 很多 (> 100)，考虑批处理心跳:

```python
# 每 30 秒批量更新
@scheduler.scheduled_job('interval', seconds=30)
def batch_process_heartbeats():
    # 批量更新所有 Worker 心跳
    pass
```

### Worker Client

#### 1. 调整心跳间隔

根据网络状况调整:

```bash
# 稳定网络
export WORKER_HEARTBEAT_INTERVAL="30"

# 不稳定网络
export WORKER_HEARTBEAT_INTERVAL="15"
```

#### 2. 调整并发任务数

根据 GPU 显存:

```bash
# 80GB GPU
export WORKER_MAX_CONCURRENT_TASKS="4"

# 40GB GPU
export WORKER_MAX_CONCURRENT_TASKS="2"

# 24GB GPU
export WORKER_MAX_CONCURRENT_TASKS="1"
```

#### 3. 任务轮询间隔

```bash
# 快速响应 (更多 API 调用)
export WORKER_TASK_POLL_INTERVAL="5"

# 节省带宽
export WORKER_TASK_POLL_INTERVAL="15"
```

---

## 安全建议

### 1. 使用 HTTPS

生产环境必须使用 HTTPS:

```bash
export WORKER_SERVER_URL="https://backend.company.com:8000"
```

Backend 配置 SSL:

```python
# app.py
app.run(host='0.0.0.0', port=8000,
        ssl_context=('cert.pem', 'key.pem'))
```

### 2. API 认证

启用 Worker Token 认证:

```python
# backend/api/routes/worker_routes.py
@worker_bp.before_request
def verify_worker_token():
    token = request.headers.get('Authorization')
    if not token:
        return jsonify({"error": "Unauthorized"}), 401
    # 验证 token
```

Worker Client 配置:

```bash
export WORKER_AUTH_TOKEN="worker_1_abc123..."
```

### 3. 网络隔离

使用防火墙限制访问:

```bash
# 只允许特定 IP 访问 Backend API
sudo ufw allow from 192.168.1.0/24 to any port 8000
```

### 4. 日志审计

定期检查日志:

```bash
# 检查异常注册
grep "Worker registered" backend/logs/app.log | tail -100

# 检查失败任务
grep "Task.*failed" backend/logs/app.log | tail -50
```

---

## 故障排除

### 问题 1: Worker 无法注册

**症状**: Worker Client 显示 "Failed to register worker"

**排查**:

```bash
# 1. 检查 Backend 是否运行
curl http://localhost:8000/health

# 2. 检查网络连接
curl http://localhost:8000/api/workers

# 3. 查看 Backend 日志
tail -f backend/logs/app.log

# 4. 测试注册 API
curl -X POST http://localhost:8000/api/workers/register \
  -H "Content-Type: application/json" \
  -d '{"node_name": "test", "host_ip": "127.0.0.1", "port": 8001, "gpu_count": 0, "gpus_info": [], "system_info": {}, "max_concurrent_tasks": 2}'
```

### 问题 2: 任务不执行

**症状**: 任务状态一直是 pending

**排查**:

```bash
# 1. 检查任务是否分配到 Worker
curl http://localhost:8000/api/fusion/tasks/123

# 2. 检查 Worker 是否在线
curl http://localhost:8000/api/workers

# 3. 手动分配任务
curl -X POST http://localhost:8000/api/workers/1/assign-task \
  -H "Content-Type: application/json" \
  -d '{"task_id": 123, "task_type": "fusion"}'

# 4. 查看 Worker Client 日志
tail -f worker.log
```

### 问题 3: 心跳超时

**症状**: Worker 频繁标记为 offline

**排查**:

```bash
# 1. 检查网络延迟
ping backend-server

# 2. 检查心跳间隔配置
echo $WORKER_HEARTBEAT_INTERVAL

# 3. 增加超时时间 (Backend)
# 修改 backend/application/services/worker_service.py
# timeout_threshold = datetime.utcnow() - timedelta(seconds=180)

# 4. 减少心跳间隔 (Worker)
export WORKER_HEARTBEAT_INTERVAL="15"
```

---

## 相关文档

- [Worker Server API 文档](backend/WORKER_SERVER_API.md)
- [Worker Client 实现文档](WORKER_CLIENT_IMPLEMENTATION.md)
- [Worker Client README](worker_client/README.md)
- [Backend Worker Guide](backend/WORKER_GUIDE.md)

---

**版本**: 1.0.0
**更新时间**: 2025-10-28
**维护者**: Fusion Platform Team
