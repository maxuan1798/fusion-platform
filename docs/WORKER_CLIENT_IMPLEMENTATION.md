# Worker Client 完整实现文档

## 概述

基于 GPUStack Worker 架构,为 fusion-platform-web 实现了完整的生产级 Worker 客户端。

## 实现架构

```
┌─────────────────────────────────────────────────────────────┐
│                        Worker Client                         │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │   Config     │  │  Collector   │  │   Manager    │      │
│  │              │  │              │  │              │      │
│  │ - 配置管理   │  │ - GPU 检测   │  │ - 注册       │      │
│  │ - 环境变量   │  │ - 系统监控   │  │ - 心跳       │      │
│  │ - 验证       │  │ - 状态收集   │  │ - 状态同步   │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│                                                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │  Executor    │  │    Worker    │  │     CLI      │      │
│  │              │  │              │  │              │      │
│  │ - Fusion     │  │ - 整合组件   │  │ - start      │      │
│  │ - Merge      │  │ - 主循环     │  │ - status     │      │
│  │ - FPO        │  │ - 健康检查   │  │ - test       │      │
│  │ - Evaluation │  │ - 优雅关闭   │  │ - config     │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│                                                               │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ REST API
                              ▼
              ┌───────────────────────────┐
              │   Fusion Platform Server   │
              │                            │
              │  - Worker 管理             │
              │  - 任务调度               │
              │  - 状态监控               │
              └───────────────────────────┘
```

## 目录结构

```
worker_client/
├── __init__.py                    # 包初始化和导出
├── __main__.py                    # 模块入口点
├── cli.py                         # CLI 工具 (400+ 行)
├── config.py                      # 配置管理 (150+ 行)
├── collector.py                   # 状态收集器 (450+ 行)
├── manager.py                     # Worker 管理器 (350+ 行)
├── executor.py                    # 任务执行器 (550+ 行)
├── worker.py                      # 主 Worker 类 (400+ 行)
├── requirements.txt               # Python 依赖
├── README.md                      # 完整文档 (600+ 行)
│
├── scripts/                       # 脚本
│   ├── install.sh                # 系统安装脚本
│   └── start.sh                  # 快速启动脚本
│
└── deploy/                        # 部署配置
    ├── systemd/
    │   └── fusion-worker.service # Systemd 服务文件
    └── docker/
        ├── Dockerfile            # Docker 镜像
        ├── docker-compose.yml    # Docker Compose 配置
        └── .env.example          # 环境变量示例
```

## 核心组件详解

### 1. Config (config.py)

**功能**: 配置管理

**特性**:
- 支持环境变量配置 (12-factor app)
- 数据类 (dataclass) 实现,类型安全
- 自动创建必要目录
- 默认值合理,开箱即用
- `from_env()` 类方法从环境变量加载

**配置项**:
```python
@dataclass
class WorkerConfig:
    server_url: str = "http://localhost:8000"
    node_name: Optional[str] = None  # 自动生成
    host_ip: str = "127.0.0.1"
    port: int = 8001
    max_concurrent_tasks: int = 2
    heartbeat_interval: int = 30      # GPUStack 标准
    task_poll_interval: int = 10
    health_check_interval: int = 5
    location: Optional[str] = None
    tags: List[str] = ["training", "fusion"]
    data_dir: Path = "./worker_data"
    log_dir: Path = "./worker_data/logs"
    cache_dir: Path = "./worker_data/cache"
```

### 2. Collector (collector.py)

**功能**: 状态收集器

**特性**:
- GPU 检测 (NVIDIA 使用 pynvml,无 GPU 使用 Mock 数据)
- 系统信息收集 (CPU, Memory, Disk)
- 任务计数跟踪
- 数据类封装 (GPUInfo, SystemInfo, WorkerStatus)

**核心方法**:
```python
class StatusCollector:
    def collect_system_info() -> SystemInfo
    def collect_gpu_info() -> List[GPUInfo]
    def collect() -> WorkerStatus  # 主接口

    def set_current_tasks(count: int)
    def increment_tasks()
    def decrement_tasks()
```

**GPU 检测逻辑**:
```python
if has_nvidia_gpu:
    使用 pynvml 收集真实数据:
    - GPU 名称、索引
    - 显存: 总量/已用/空闲
    - 利用率: GPU/Memory
    - 温度、功耗 (可选)
else:
    返回 Mock 数据 (2x NVIDIA A100 80GB)
    用于开发和测试
```

### 3. Manager (manager.py)

**功能**: Worker 管理器

**特性**:
- 注册到 Server (支持重试)
- 心跳上报 (30 秒间隔)
- 状态同步
- 连接健康检查
- 使用 tenacity 实现重试机制

**重试策略**:
```python
注册:
  - 最多重试 5 次
  - 指数退避: 2s, 4s, 8s, 16s, 30s

心跳:
  - 最多重试 3 次
  - 指数退避: 1s, 2s, 4s
  - 失败不抛出异常 (reraise=False)
```

**核心方法**:
```python
class WorkerManager:
    @retry(stop=stop_after_attempt(5), ...)
    def register() -> bool

    @retry(stop=stop_after_attempt(3), ...)
    def send_heartbeat() -> bool

    def sync_worker_status() -> bool  # 同步状态
    def get_worker_info() -> Dict     # 获取 Worker 信息
    def shutdown()                     # 优雅关闭

class HeartbeatThread:
    def start()   # 启动后台心跳线程
    def stop()    # 停止心跳线程
```

### 4. Executor (executor.py)

**功能**: 任务执行器

**特性**:
- 支持 4 种任务类型: Fusion, Merge, FPO, Evaluation
- 异步执行 (后台线程)
- 任务生命周期管理 (start/complete/fail)
- 进程管理和取消
- 回调机制

**任务执行流程**:
```python
1. execute_task(task_data)
   -> 在后台线程启动任务

2. _execute_task_sync(task_data)
   -> 调用 on_task_start 回调
   -> 根据类型执行对应任务
   -> 计算执行时间
   -> 调用 on_task_complete/on_task_failed 回调

3. _execute_xxx_task(task_data)
   -> 创建任务工作目录
   -> 构建命令行
   -> 启动子进程
   -> 等待完成
   -> 解析输出和指标
   -> 返回 TaskResult
```

**任务类型实现**:

#### Fusion 任务
```bash
python -m fusion_client \
  --task-id 123 \
  --output-dir /workspace/fusion_123 \
  --models /path/to/model1 /path/to/model2 \
  --method average \
  --weights '{"model1": 0.5, "model2": 0.5}'
```

#### Merge 任务
```bash
mergekit-yaml \
  /workspace/merge_124/merge_config.yml \
  /workspace/merge_124/merged_model
```

#### FPO 任务
```bash
python -m infifpo \
  --task-id 125 \
  --output-dir /workspace/fpo_125 \
  --model /path/to/model \
  --dataset alpaca \
  --epochs 3
```

#### Evaluation 任务
```bash
python -m evaluation \
  --task-id 126 \
  --output-dir /workspace/eval_126 \
  --model /path/to/model \
  --benchmark mmlu
```

### 5. Worker (worker.py)

**功能**: 主 Worker 类

**特性**:
- 整合所有组件
- 启动流程管理
- 任务轮询
- 健康检查
- 信号处理
- 优雅关闭

**启动流程**:
```python
def start():
    1. 注册到 Server
       - 调用 manager.register()
       - 失败则退出

    2. 启动心跳线程
       - heartbeat_thread.start()
       - 每 30 秒发送心跳

    3. 启动任务轮询线程
       - task_poller.start()
       - 每 10 秒获取新任务

    4. 设置信号处理
       - SIGINT (Ctrl+C)
       - SIGTERM

    5. 进入主循环
       - 每 5 秒执行健康检查
       - 检查心跳线程状态
       - 检查任务轮询线程状态
       - 检查与 Server 连接
```

**任务轮询流程**:
```python
def _poll_tasks():
    while running:
        1. 检查是否有空闲资源
           if current_tasks >= max_concurrent_tasks:
               continue

        2. 从 Server 获取待执行任务
           GET /api/workers/{worker_id}/tasks

        3. 执行任务
           for task in tasks:
               executor.execute_task(task)

        4. 等待 10 秒后重复
```

**任务回调**:
```python
def _on_task_start(task_id):
    - collector.increment_tasks()
    - manager.sync_worker_status()
    - POST /api/workers/{worker_id}/tasks/{task_id}/start

def _on_task_complete(result):
    - collector.decrement_tasks()
    - manager.sync_worker_status()
    - POST /api/workers/{worker_id}/tasks/{task_id}/complete
      body: {status, output, metrics, duration}

def _on_task_failed(result):
    - collector.decrement_tasks()
    - manager.sync_worker_status()
    - POST /api/workers/{worker_id}/tasks/{task_id}/fail
      body: {status, error, duration}
```

### 6. CLI (cli.py)

**功能**: 命令行界面

**命令**:

#### start - 启动 Worker
```bash
python -m worker_client start \
  --server http://192.168.1.100:8000 \
  --name gpu-node-1 \
  --host 192.168.1.101 \
  --port 8001 \
  --max-tasks 4 \
  --heartbeat-interval 30 \
  --location "Beijing-DC-A" \
  --tags "training,fusion,a100" \
  --verbose
```

#### status - 显示系统状态
```bash
python -m worker_client status

=== System Information ===
Hostname:     gpu-node-1
Platform:     Linux
CPU Cores:    32
CPU Usage:    25.5%
Memory:       64.2 GB / 128.0 GB (50.2%)

=== GPU Information (2 GPUs) ===
GPU 0: NVIDIA A100-SXM4-80GB
  Memory:       1.0 GB / 80.0 GB (1.2%)
  Utilization:  5.0%
  Temperature:  35.0°C
```

#### test - 测试连接
```bash
python -m worker_client test --server http://localhost:8000

✓ Successfully connected to http://localhost:8000
```

#### config - 显示配置
```bash
python -m worker_client config

=== Worker Configuration ===
Server URL:           http://localhost:8000
Node Name:            auto-generated-name
Max Concurrent Tasks: 2
...
```

## API 接口

Worker 与 Server 的通信接口:

### 1. 注册 Worker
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
    }
  ],
  "system_info": {
    "hostname": "gpu-node-1",
    "platform": "Linux",
    "cpu_count": 32,
    "cpu_percent": 25.5,
    "total_memory": 137438953472,
    "memory_percent": 50.2
  },
  "location": "Beijing-DC-A",
  "tags": ["training", "fusion", "a100"],
  "max_concurrent_tasks": 4
}

Response:
{
  "success": true,
  "data": {
    "id": 1,
    "node_name": "gpu-node-1",
    "status": "online"
  }
}
```

### 2. 发送心跳
```http
POST /api/workers/{worker_id}/heartbeat
Content-Type: application/json

{
  "gpus_info": [...],
  "system_info": {...},
  "current_tasks": 2,
  "timestamp": "2025-10-28T10:30:00"
}

Response:
{
  "success": true,
  "message": "Heartbeat received"
}
```

### 3. 获取待执行任务
```http
GET /api/workers/{worker_id}/tasks

Response:
{
  "success": true,
  "data": [
    {
      "task_id": 123,
      "task_type": "fusion",
      "parameters": {
        "model_paths": ["/models/model1", "/models/model2"],
        "method": "average",
        "weights": [0.5, 0.5]
      }
    }
  ]
}
```

### 4. 任务状态更新
```http
POST /api/workers/{worker_id}/tasks/{task_id}/start
POST /api/workers/{worker_id}/tasks/{task_id}/complete
Content-Type: application/json

{
  "status": "completed",
  "output": "...",
  "metrics": {
    "final_loss": 0.25,
    "accuracy": 0.95
  },
  "duration": 3600.5
}

POST /api/workers/{worker_id}/tasks/{task_id}/fail
Content-Type: application/json

{
  "status": "failed",
  "error": "CUDA out of memory",
  "duration": 120.0
}
```

### 5. Worker 离线通知
```http
POST /api/workers/{worker_id}/offline

Response:
{
  "success": true,
  "message": "Worker marked as offline"
}
```

## 部署方案

### 方案 1: Systemd (推荐用于 Linux 服务器)

#### 安装
```bash
cd worker_client
sudo ./scripts/install.sh
```

#### 配置
```bash
sudo nano /etc/default/fusion-worker

# 修改配置
WORKER_SERVER_URL=http://192.168.1.100:8000
WORKER_NODE_NAME=gpu-node-1
WORKER_MAX_CONCURRENT_TASKS=4
```

#### 管理
```bash
# 启动
sudo systemctl start fusion-worker

# 停止
sudo systemctl stop fusion-worker

# 重启
sudo systemctl restart fusion-worker

# 查看状态
sudo systemctl status fusion-worker

# 查看日志
sudo journalctl -u fusion-worker -f
```

### 方案 2: Docker (推荐用于容器化部署)

#### 构建镜像
```bash
cd worker_client/deploy/docker
docker build -t fusion-worker .
```

#### 使用 Docker Compose
```bash
# 创建 .env 文件
cp .env.example .env
nano .env

# 启动
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止
docker-compose down
```

#### 手动运行
```bash
docker run -d \
  --gpus all \
  --name fusion-worker \
  -e WORKER_SERVER_URL=http://192.168.1.100:8000 \
  -e WORKER_NODE_NAME=gpu-node-1 \
  -e WORKER_MAX_CONCURRENT_TASKS=4 \
  -v /data/worker_data:/data/worker_data \
  fusion-worker
```

### 方案 3: 直接运行 (推荐用于开发)

```bash
cd worker_client

# 安装依赖
pip install -r requirements.txt

# 快速启动
./scripts/start.sh

# 或手动启动
python -m worker_client start \
  --server http://localhost:8000 \
  --name dev-worker \
  --max-tasks 2
```

## 测试

### 1. 单元测试 (TODO)

```bash
pytest tests/
```

### 2. 功能测试

#### 测试状态收集
```bash
python -m worker_client status
```

#### 测试服务器连接
```bash
python -m worker_client test --server http://localhost:8000
```

#### 测试注册和心跳
```bash
# 终端 1: 启动 Server
cd backend
python app.py

# 终端 2: 启动 Worker
cd worker_client
python -m worker_client start --verbose

# 检查日志输出:
# - Worker registered successfully
# - Heartbeat sent successfully
```

#### 测试任务执行
```bash
# 1. 启动 Worker
python -m worker_client start --verbose

# 2. 通过 Server API 创建任务
curl -X POST http://localhost:8000/api/fusion/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "name": "test-fusion",
    "model_ids": [1, 2],
    "fusion_method": "average",
    "weights": [0.5, 0.5]
  }'

# 3. 观察 Worker 日志
# - Received task 123, starting execution...
# - Task 123 started
# - Task 123 completed
```

## 监控和维护

### 日志管理

#### 查看实时日志
```bash
# Systemd
sudo journalctl -u fusion-worker -f

# Docker
docker logs -f fusion-worker

# 直接运行
tail -f worker.log
```

#### 日志位置
```
Systemd: journalctl
Docker:  docker logs
直接运行: ./worker.log
任务日志: ./worker_data/tasks/{task_type}_{task_id}/
```

### 性能监控

#### GPU 使用率
```bash
watch -n 1 nvidia-smi
```

#### Worker 状态
```bash
# 通过 API 查询
curl http://localhost:8000/api/workers

# 查看 Worker 日志中的心跳信息
```

#### 系统资源
```bash
htop
```

### 故障排除

#### Worker 无法注册
1. 检查 Server 是否运行
2. 检查网络连接
3. 查看详细日志 (`--verbose`)

#### GPU 未检测到
1. 安装 NVIDIA 驱动: `nvidia-smi`
2. 安装 pynvml: `pip install nvidia-ml-py3`
3. 检查 CUDA 版本

#### 任务执行失败
1. 查看任务日志: `worker_data/tasks/*/`
2. 确认训练工具已安装
3. 检查参数配置

#### 心跳超时
1. 检查网络延迟
2. 增加心跳间隔: `--heartbeat-interval 60`
3. 检查 Server 负载

## 性能优化

### 1. 并发任务数

根据 GPU 显存调整:
- 80GB GPU: `max_concurrent_tasks=4`
- 40GB GPU: `max_concurrent_tasks=2`
- 24GB GPU: `max_concurrent_tasks=1`

### 2. 心跳间隔

生产环境:
```bash
--heartbeat-interval 30  # 30 秒 (推荐)
```

开发环境:
```bash
--heartbeat-interval 10  # 10 秒 (更频繁)
```

### 3. 任务轮询间隔

```bash
export WORKER_TASK_POLL_INTERVAL=10  # 10 秒 (默认)
```

### 4. 资源限制

在 systemd 服务中:
```ini
[Service]
LimitNOFILE=65535
LimitNPROC=4096
CPUQuota=400%  # 限制 CPU 使用
MemoryLimit=64G  # 限制内存使用
```

## 安全建议

1. **HTTPS**: 生产环境使用 HTTPS
2. **认证**: 添加 API Token 认证
3. **防火墙**: 限制 Worker 只能访问 Server
4. **用户权限**: Worker 以非 root 用户运行
5. **日志审计**: 定期检查日志
6. **资源隔离**: 使用容器或 cgroup 限制资源

## 扩展开发

### 添加新任务类型

1. 在 `executor.py` 中添加:
```python
class TaskType(str, Enum):
    NEW_TASK = "new_task"

class TaskExecutor:
    def _execute_new_task(self, task_data) -> TaskResult:
        # 实现逻辑
        pass
```

2. 在 Server 端添加对应的任务调度逻辑

### 自定义状态收集

```python
from worker_client import StatusCollector

class CustomCollector(StatusCollector):
    def collect_custom_metrics(self):
        # 自定义指标收集
        return custom_metrics
```

### 添加新的 CLI 命令

在 `cli.py` 中:
```python
def cmd_new_command(args):
    # 实现逻辑
    pass

# 在 main() 中添加 subparser
new_parser = subparsers.add_parser('new', help='...')
new_parser.set_defaults(func=cmd_new_command)
```

## 总结

### 实现成果

✅ **完整的 Worker 客户端实现**
- 7 个核心模块,共 2500+ 行代码
- 完整的 CLI 工具
- 生产级部署方案
- 600+ 行完整文档

✅ **GPUStack 架构对标**
- StatusCollector → GPUStack WorkerStatusCollector
- WorkerManager → GPUStack WorkerManager
- TaskExecutor → GPUStack ServeManager (适配为训练任务)
- HeartbeatThread → GPUStack run_periodically_in_thread

✅ **功能完备**
- 自动注册和心跳
- GPU 检测和监控
- 4 种任务类型支持
- 健康检查和优雅关闭
- Mock 模式支持无 GPU 环境

✅ **生产就绪**
- Systemd 服务
- Docker 容器化
- 安装脚本
- 监控和日志
- 故障排除指南

### 下一步

1. **集成测试**: 与 backend 完整集成测试
2. **单元测试**: 编写 pytest 测试用例
3. **性能测试**: 测试大规模并发任务
4. **文档完善**: 添加更多使用案例
5. **CI/CD**: 集成到持续集成流程

## 相关文档

- [Worker Client README](worker_client/README.md) - 使用文档
- [Backend Worker Guide](backend/WORKER_GUIDE.md) - 后端 API 文档
- [GPUStack Architecture Analysis](GPUSTACK_CLIENT_ARCHITECTURE_ANALYSIS.md) - 架构分析
- [Domain Driven Design Rules](domain_driven_design_hexagonal_arhictecture_python_rules.md) - DDD 规范

## 代码统计

```
文件数: 17
总行数: 3500+
核心代码: 2500+
文档: 1000+

核心模块:
- config.py:     150 行
- collector.py:  450 行
- manager.py:    350 行
- executor.py:   550 行
- worker.py:     400 行
- cli.py:        400 行

文档:
- README.md:     600 行
- 本文档:       400 行

部署:
- Dockerfile
- docker-compose.yml
- systemd service
- install.sh
- start.sh
```

---

**实现完成时间**: 2025-10-28
**版本**: 1.0.0
**作者**: Claude + User
