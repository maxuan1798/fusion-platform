# Worker Server API 文档

完整的 GPU Worker Server 端 API 文档，与 Worker Client 完全对接。

## API 概览

**Base URL**: `http://localhost:8000/api/workers`

### API 端点分类

1. **Worker 管理** - Worker 节点的注册、查询、删除
2. **心跳监控** - Worker 心跳上报和状态更新
3. **任务分配** - 任务分配和调度
4. **任务状态** - 任务状态回调 (start/complete/fail)
5. **统计信息** - Worker 和 GPU 统计

---

## 1. Worker 管理 API

### 1.1 注册 Worker

**Worker Client 启动时调用此接口注册到 Server**

```http
POST /api/workers/register
Content-Type: application/json

{
  "node_name": "gpu-node-1",
  "host_ip": "192.168.1.101",
  "port": 8001,
  "gpu_count": 2,
  "gpus_info": [
    {
      "index": 0,
      "name": "NVIDIA A100-SXM4-80GB",
      "total_memory": 85899345920,
      "used_memory": 1073741824,
      "free_memory": 84825604096,
      "gpu_utilization": 5.0,
      "memory_utilization": 1.25,
      "temperature": 35.0,
      "power_usage": 80.0,
      "is_available": true
    },
    {
      "index": 1,
      "name": "NVIDIA A100-SXM4-80GB",
      "total_memory": 85899345920,
      "used_memory": 536870912,
      "free_memory": 85362475008,
      "gpu_utilization": 2.0,
      "memory_utilization": 0.625,
      "temperature": 33.0,
      "power_usage": 75.0,
      "is_available": true
    }
  ],
  "system_info": {
    "hostname": "gpu-node-1",
    "platform": "Linux",
    "os_version": "5.15.0-91-generic",
    "cpu_count": 32,
    "cpu_percent": 25.5,
    "total_memory": 137438953472,
    "used_memory": 68719476736,
    "free_memory": 68719476736,
    "memory_percent": 50.0,
    "total_disk": 1099511627776,
    "used_disk": 549755813888,
    "free_disk": 549755813888,
    "disk_percent": 50.0
  },
  "location": "Beijing-DataCenter-A",
  "tags": ["training", "fusion", "a100"],
  "max_concurrent_tasks": 4
}
```

**Response** (201 Created):
```json
{
  "success": true,
  "message": "Worker registered successfully",
  "data": {
    "id": 1,
    "node_name": "gpu-node-1",
    "token": "worker_1_abc123..."
  }
}
```

**说明**:
- 如果 `node_name` 已存在，会更新现有 Worker 信息并重新激活
- `token` 可用于后续认证 (当前版本未强制)
- 注册成功后 Worker 状态为 `online`

---

### 1.2 获取 Worker 列表

```http
GET /api/workers?status=online
```

**Query Parameters**:
- `status` (可选): 按状态筛选 (online, busy, offline, maintenance, error)

**Response** (200 OK):
```json
{
  "success": true,
  "message": "Success",
  "data": [
    {
      "id": 1,
      "node_name": "gpu-node-1",
      "host_ip": "192.168.1.101",
      "port": 8001,
      "status": "online",
      "gpu_count": 2,
      "current_tasks": 1,
      "max_concurrent_tasks": 4,
      "location": "Beijing-DataCenter-A",
      "tags": "training,fusion,a100",
      "last_heartbeat": "2025-10-28T10:30:00",
      "registered_at": "2025-10-28T08:00:00"
    }
  ]
}
```

---

### 1.3 获取 Worker 详情

```http
GET /api/workers/{worker_id}
```

**Response** (200 OK):
```json
{
  "success": true,
  "message": "Success",
  "data": {
    "id": 1,
    "node_name": "gpu-node-1",
    "host_ip": "192.168.1.101",
    "port": 8001,
    "status": "online",
    "gpu_count": 2,
    "gpus_info": [...],
    "resources_info": {...},
    "current_tasks": 1,
    "max_concurrent_tasks": 4,
    "location": "Beijing-DataCenter-A",
    "tags": "training,fusion,a100",
    "version": "1.0.0",
    "last_heartbeat": "2025-10-28T10:30:00",
    "registered_at": "2025-10-28T08:00:00",
    "updated_at": "2025-10-28T10:30:00"
  }
}
```

---

### 1.4 删除 Worker

```http
DELETE /api/workers/{worker_id}
```

**Response** (200 OK):
```json
{
  "success": true,
  "message": "Worker deleted successfully",
  "data": null
}
```

**错误** (400 Bad Request):
```json
{
  "success": false,
  "message": "Worker gpu-node-1 has 2 running tasks",
  "data": null
}
```

---

## 2. 心跳监控 API

### 2.1 发送心跳

**Worker Client 每 30 秒调用一次**

```http
POST /api/workers/{worker_id}/heartbeat
Content-Type: application/json

{
  "gpus_info": [
    {
      "index": 0,
      "name": "NVIDIA A100-SXM4-80GB",
      "total_memory": 85899345920,
      "used_memory": 10737418240,
      "free_memory": 75161927680,
      "gpu_utilization": 45.0,
      "memory_utilization": 12.5,
      "temperature": 68.0,
      "power_usage": 250.0,
      "is_available": true
    }
  ],
  "system_info": {
    "cpu_percent": 55.2,
    "memory_percent": 62.5,
    "disk_percent": 50.1
  },
  "current_tasks": 2,
  "timestamp": "2025-10-28T10:30:00"
}
```

**Response** (200 OK):
```json
{
  "success": true,
  "message": "Heartbeat received",
  "data": {
    "id": 1,
    "status": "busy"
  }
}
```

**说明**:
- Server 根据 `current_tasks` 和 `max_concurrent_tasks` 自动更新 Worker 状态
- 如果 `current_tasks >= max_concurrent_tasks`，状态变为 `busy`
- 超过 120 秒未收到心跳，Worker 自动标记为 `offline`

---

### 2.2 更新 Worker 状态

**手动更新 Worker 状态 (维护、错误等)**

```http
PATCH /api/workers/{worker_id}/status
Content-Type: application/json

{
  "status": "maintenance"
}
```

**Response** (200 OK):
```json
{
  "success": true,
  "message": "Status updated successfully",
  "data": {
    "id": 1,
    "status": "maintenance"
  }
}
```

**有效状态**:
- `online` - 在线可用
- `busy` - 繁忙 (任务已满)
- `offline` - 离线
- `maintenance` - 维护中
- `error` - 错误状态

---

### 2.3 Worker 离线通知

**Worker Client 优雅关闭时调用**

```http
POST /api/workers/{worker_id}/offline
Content-Type: application/json

{
  "reason": "shutdown"
}
```

**Response** (200 OK):
```json
{
  "success": true,
  "message": "Worker marked as offline",
  "data": {
    "worker_id": 1,
    "status": "offline"
  }
}
```

---

## 3. 任务分配 API

### 3.1 分配任务到 Worker

**Server 端调用，将任务分配给 Worker**

```http
POST /api/workers/{worker_id}/assign-task
Content-Type: application/json

{
  "task_id": 123,
  "task_type": "fusion",
  "gpu_indexes": [0, 1],
  "resource_requirements": {
    "gpu_memory": 40000000000,
    "cpu_cores": 8
  }
}
```

**Response** (200 OK):
```json
{
  "success": true,
  "message": "Task assigned successfully",
  "data": {
    "worker_id": 1,
    "worker_name": "gpu-node-1",
    "current_tasks": 2,
    "status": "online"
  }
}
```

**说明**:
- 分配成功后，Worker 的 `current_tasks` 自动 +1
- 当 `current_tasks >= max_concurrent_tasks` 时，状态变为 `busy`
- 如果 Worker 不可用或已满，返回 400 错误

---

### 3.2 完成任务

**Server 端调用，任务完成时释放 Worker 资源**

```http
POST /api/workers/{worker_id}/complete-task
Content-Type: application/json

{
  "task_id": 123,
  "task_type": "fusion"
}
```

**Response** (200 OK):
```json
{
  "success": true,
  "message": "Task completed",
  "data": {
    "worker_id": 1,
    "worker_name": "gpu-node-1",
    "current_tasks": 1,
    "status": "online"
  }
}
```

**说明**:
- Worker 的 `current_tasks` 自动 -1
- 如果 `current_tasks < max_concurrent_tasks`，状态从 `busy` 变为 `online`

---

## 4. 任务状态回调 API

**Worker Client 专用 API，用于报告任务执行状态**

### 4.1 获取待执行任务

**Worker Client 每 10 秒轮询一次**

```http
GET /api/workers/{worker_id}/tasks
```

**Response** (200 OK):
```json
{
  "success": true,
  "message": "Success",
  "data": [
    {
      "task_id": 123,
      "task_type": "fusion",
      "parameters": {
        "name": "fusion-task-1",
        "model_ids": [1, 2],
        "fusion_method": "average",
        "weights": [0.5, 0.5],
        "output_path": "/models/fusion_123"
      }
    },
    {
      "task_id": 124,
      "task_type": "merge",
      "parameters": {
        "name": "merge-task-1",
        "merge_config": {
          "merge_method": "slerp",
          "slices": [...]
        },
        "output_path": "/models/merge_124"
      }
    }
  ]
}
```

**说明**:
- 返回分配给该 Worker 的所有 `pending` 状态任务
- Worker Client 轮询此接口获取新任务
- 支持 4 种任务类型: fusion, merge, fpo, evaluation

---

### 4.2 任务开始通知

**Worker Client 开始执行任务时调用**

```http
POST /api/workers/{worker_id}/tasks/{task_id}/start
Content-Type: application/json

{
  "timestamp": "2025-10-28T10:30:00"
}
```

**Response** (200 OK):
```json
{
  "success": true,
  "message": "Task started",
  "data": {
    "task_id": 123,
    "status": "running",
    "worker_id": 1
  }
}
```

**说明**:
- 任务状态从 `pending` 变为 `running`
- 记录任务开始时间 `started_at`

---

### 4.3 任务完成通知

**Worker Client 任务成功完成时调用**

```http
POST /api/workers/{worker_id}/tasks/{task_id}/complete
Content-Type: application/json

{
  "status": "completed",
  "output": "Task completed successfully\nModel saved to /models/fusion_123",
  "metrics": {
    "final_loss": 0.25,
    "accuracy": 0.95,
    "training_time": 3600
  },
  "duration": 3600.5
}
```

**Response** (200 OK):
```json
{
  "success": true,
  "message": "Task completed",
  "data": {
    "task_id": 123,
    "status": "completed",
    "worker_id": 1,
    "duration": 3600.5
  }
}
```

**说明**:
- 任务状态变为 `completed`
- Worker 的 `current_tasks` 自动 -1
- 记录任务完成时间 `completed_at`
- 保存任务指标 `metrics`

---

### 4.4 任务失败通知

**Worker Client 任务执行失败时调用**

```http
POST /api/workers/{worker_id}/tasks/{task_id}/fail
Content-Type: application/json

{
  "status": "failed",
  "error": "CUDA out of memory: Tried to allocate 10.00 GiB",
  "duration": 120.0
}
```

**Response** (200 OK):
```json
{
  "success": true,
  "message": "Task failure recorded",
  "data": {
    "task_id": 123,
    "status": "failed",
    "worker_id": 1,
    "error": "CUDA out of memory: Tried to allocate 10.00 GiB",
    "duration": 120.0
  }
}
```

**说明**:
- 任务状态变为 `failed`
- Worker 的 `current_tasks` 自动 -1
- 记录错误信息 `error_message`

---

## 5. 统计信息 API

### 5.1 获取 Worker 统计

```http
GET /api/workers/stats
```

**Response** (200 OK):
```json
{
  "success": true,
  "message": "Success",
  "data": {
    "total": 5,
    "online": 3,
    "busy": 1,
    "offline": 1,
    "total_gpus": 10,
    "available_gpus": 7
  }
}
```

**说明**:
- `total`: Worker 总数
- `online`: 在线可用
- `busy`: 繁忙 (任务已满)
- `offline`: 离线
- `total_gpus`: GPU 总数
- `available_gpus`: 可用 GPU 数 (状态为 available 的)

---

## 数据模型

### WorkerNodeRecord

```python
{
  "id": 1,
  "node_name": "gpu-node-1",
  "host_ip": "192.168.1.101",
  "port": 8001,
  "status": "online",  # online, busy, offline, maintenance, error
  "gpu_count": 2,
  "gpus_info": [...],  # JSON array
  "resources_info": {...},  # JSON object
  "current_tasks": 1,
  "max_concurrent_tasks": 4,
  "location": "Beijing-DataCenter-A",
  "tags": "training,fusion,a100",
  "version": "1.0.0",
  "last_heartbeat": "2025-10-28T10:30:00",
  "registered_at": "2025-10-28T08:00:00",
  "updated_at": "2025-10-28T10:30:00"
}
```

### GPUInfo

```python
{
  "index": 0,
  "name": "NVIDIA A100-SXM4-80GB",
  "total_memory": 85899345920,  # bytes
  "used_memory": 1073741824,
  "free_memory": 84825604096,
  "gpu_utilization": 5.0,  # percentage
  "memory_utilization": 1.25,
  "temperature": 35.0,  # celsius
  "power_usage": 80.0,  # watts
  "is_available": true
}
```

### SystemInfo

```python
{
  "hostname": "gpu-node-1",
  "platform": "Linux",
  "os_version": "5.15.0-91-generic",
  "cpu_count": 32,
  "cpu_percent": 25.5,
  "total_memory": 137438953472,  # bytes
  "used_memory": 68719476736,
  "free_memory": 68719476736,
  "memory_percent": 50.0,
  "total_disk": 1099511627776,  # bytes
  "used_disk": 549755813888,
  "free_disk": 549755813888,
  "disk_percent": 50.0
}
```

---

## 错误响应

所有 API 错误响应格式:

```json
{
  "success": false,
  "message": "Error message describing what went wrong",
  "data": null
}
```

**HTTP 状态码**:
- `400 Bad Request` - 请求参数错误
- `404 Not Found` - Worker 或任务不存在
- `500 Internal Server Error` - 服务器内部错误

---

## 完整流程示例

### Worker 注册和心跳流程

```
1. Worker Client 启动
   POST /api/workers/register
   -> Worker ID: 1

2. 启动心跳线程 (每 30 秒)
   POST /api/workers/1/heartbeat
   -> Status: online

3. 继续发送心跳
   POST /api/workers/1/heartbeat
   -> Status: online

4. Worker Client 关闭
   POST /api/workers/1/offline
   -> Status: offline
```

### 任务执行流程

```
1. Server 分配任务
   POST /api/workers/1/assign-task
   {task_id: 123, task_type: "fusion"}
   -> current_tasks: 1

2. Worker Client 轮询任务
   GET /api/workers/1/tasks
   -> [{task_id: 123, task_type: "fusion", ...}]

3. Worker Client 开始执行
   POST /api/workers/1/tasks/123/start
   -> status: "running"

4a. 任务成功完成
    POST /api/workers/1/tasks/123/complete
    {status: "completed", metrics: {...}}
    -> current_tasks: 0

4b. 或任务失败
    POST /api/workers/1/tasks/123/fail
    {status: "failed", error: "..."}
    -> current_tasks: 0
```

---

## 测试 API

### 使用 curl

```bash
# 1. 注册 Worker
curl -X POST http://localhost:8000/api/workers/register \
  -H "Content-Type: application/json" \
  -d '{
    "node_name": "test-worker",
    "host_ip": "127.0.0.1",
    "port": 8001,
    "gpu_count": 1,
    "gpus_info": [],
    "system_info": {},
    "max_concurrent_tasks": 2
  }'

# 2. 获取 Worker 列表
curl http://localhost:8000/api/workers

# 3. 发送心跳
curl -X POST http://localhost:8000/api/workers/1/heartbeat \
  -H "Content-Type: application/json" \
  -d '{
    "current_tasks": 0,
    "gpus_info": [],
    "system_info": {}
  }'

# 4. 获取待执行任务
curl http://localhost:8000/api/workers/1/tasks

# 5. 标记任务开始
curl -X POST http://localhost:8000/api/workers/1/tasks/123/start

# 6. 标记任务完成
curl -X POST http://localhost:8000/api/workers/1/tasks/123/complete \
  -H "Content-Type: application/json" \
  -d '{
    "status": "completed",
    "metrics": {"accuracy": 0.95},
    "duration": 3600
  }'
```

### 使用 Python requests

```python
import requests

BASE_URL = "http://localhost:8000/api/workers"

# 注册 Worker
response = requests.post(f"{BASE_URL}/register", json={
    "node_name": "test-worker",
    "host_ip": "127.0.0.1",
    "port": 8001,
    "gpu_count": 1,
    "gpus_info": [],
    "system_info": {},
    "max_concurrent_tasks": 2
})
worker_id = response.json()["data"]["id"]

# 发送心跳
requests.post(f"{BASE_URL}/{worker_id}/heartbeat", json={
    "current_tasks": 0,
    "gpus_info": [],
    "system_info": {}
})

# 获取任务
tasks = requests.get(f"{BASE_URL}/{worker_id}/tasks").json()["data"]

# 执行任务
for task in tasks:
    task_id = task["task_id"]

    # 开始
    requests.post(f"{BASE_URL}/{worker_id}/tasks/{task_id}/start")

    # ... 执行任务 ...

    # 完成
    requests.post(f"{BASE_URL}/{worker_id}/tasks/{task_id}/complete", json={
        "status": "completed",
        "metrics": {},
        "duration": 100
    })
```

---

## 配置说明

### Server 配置

**backend/config.py** 或环境变量:

```python
# Worker 配置
WORKER_HEARTBEAT_TIMEOUT = 120  # 心跳超时时间 (秒)
WORKER_MAX_CONCURRENT_TASKS = 2  # 默认最大并发任务数
```

### Worker Client 配置

```bash
export WORKER_SERVER_URL="http://localhost:8000"
export WORKER_HEARTBEAT_INTERVAL="30"  # 心跳间隔 (秒)
export WORKER_TASK_POLL_INTERVAL="10"  # 任务轮询间隔 (秒)
export WORKER_MAX_CONCURRENT_TASKS="2"
```

---

## 监控和日志

### Server 端日志

```python
# 注册
logger.info(f"Worker {worker.node_name} registered with ID {worker.id}")

# 心跳
logger.debug(f"Worker {worker.node_name} heartbeat updated")

# 心跳超时
logger.warning(f"Worker {worker.node_name} heartbeat timeout, marking as offline")

# 任务分配
logger.info(f"Task {task_id} assigned to Worker {worker.node_name}")

# 任务完成
logger.info(f"Task {task_id} marked as completed on Worker {worker_id}")

# 任务失败
logger.error(f"Task {task_id} marked as failed on Worker {worker_id}: {error}")
```

### 查看日志

```bash
# Backend 日志
tail -f backend/logs/app.log

# 过滤 Worker 相关日志
tail -f backend/logs/app.log | grep Worker

# 过滤任务相关日志
tail -f backend/logs/app.log | grep Task
```

---

## 相关文档

- [Worker Client 实现文档](../WORKER_CLIENT_IMPLEMENTATION.md)
- [Worker Client README](../worker_client/README.md)
- [Worker Client 快速开始](../worker_client/QUICKSTART.md)
- [Backend Worker Guide](WORKER_GUIDE.md)
- [GPUStack 架构分析](../GPUSTACK_CLIENT_ARCHITECTURE_ANALYSIS.md)

---

**版本**: 1.0.0
**更新时间**: 2025-10-28
**维护者**: Fusion Platform Team
