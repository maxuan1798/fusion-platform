# Fusion Platform Worker Client

基于 GPUStack 架构实现的完整 Worker 客户端,用于执行模型训练任务。

## 功能特性

- ✅ **自动注册** - 启动时自动注册到 Server,支持重试机制
- ✅ **心跳监控** - 每 30 秒发送心跳,保持在线状态
- ✅ **GPU 检测** - 自动检测 NVIDIA GPU,收集显存、利用率等信息
- ✅ **系统监控** - 实时收集 CPU、内存、磁盘使用情况
- ✅ **任务执行** - 支持 Fusion、Merge、FPO、Evaluation 四种任务类型
- ✅ **并发控制** - 可配置最大并发任务数
- ✅ **健康检查** - 定期检查各组件运行状态
- ✅ **优雅关闭** - 支持 SIGINT/SIGTERM 信号,优雅地关闭所有任务
- ✅ **Mock 模式** - 无 GPU 环境可使用 Mock 数据进行测试

## 架构设计

基于 GPUStack Worker 架构,包含以下核心组件:

```
Worker
├── StatusCollector      # 状态收集器
│   ├── 系统信息收集
│   └── GPU 信息收集
├── WorkerManager        # Worker 管理器
│   ├── 注册到 Server
│   ├── 心跳上报
│   └── 状态同步
├── TaskExecutor         # 任务执行器
│   ├── Fusion 任务
│   ├── Merge 任务
│   ├── FPO 任务
│   └── Evaluation 任务
└── HeartbeatThread      # 心跳线程
```

## 安装

### 1. 安装依赖

```bash
cd worker_client
pip install -r requirements.txt
```

### 2. 安装 NVIDIA GPU 支持 (可选)

如果您的系统有 NVIDIA GPU:

```bash
pip install nvidia-ml-py3
```

如果没有 GPU,Worker 将使用 Mock 数据运行,用于开发和测试。

## 快速开始

### 1. 基本用法

启动 Worker (使用默认配置):

```bash
python -m worker_client start
```

### 2. 自定义配置

```bash
python -m worker_client start \
  --server http://192.168.1.100:8000 \
  --name gpu-node-1 \
  --host 192.168.1.101 \
  --port 8001 \
  --max-tasks 4 \
  --location "Beijing-DataCenter-A" \
  --tags "training,fusion,gpu"
```

### 3. 使用环境变量

```bash
export WORKER_SERVER_URL="http://192.168.1.100:8000"
export WORKER_NODE_NAME="gpu-node-1"
export WORKER_MAX_CONCURRENT_TASKS="4"
export WORKER_LOCATION="Beijing-DataCenter-A"
export WORKER_TAGS="training,fusion,gpu"

python -m worker_client start
```

## CLI 命令

### start - 启动 Worker

```bash
python -m worker_client start [OPTIONS]

Options:
  --server TEXT           Server URL (default: http://localhost:8000)
  --name TEXT             Worker node name (auto-generated if not specified)
  --host TEXT             Host IP (default: 127.0.0.1)
  --port INTEGER          Port (default: 8001)
  --max-tasks INTEGER     Max concurrent tasks (default: 2)
  --heartbeat-interval    Heartbeat interval in seconds (default: 30)
  --location TEXT         Worker location (optional)
  --tags TEXT             Comma-separated tags (default: training,fusion)
  -v, --verbose           Enable verbose logging
```

### status - 显示系统状态

显示系统信息和 GPU 状态:

```bash
python -m worker_client status
```

输出示例:

```
=== System Information ===
Hostname:     gpu-node-1
Platform:     Linux
OS Version:   5.15.0-91-generic
CPU Cores:    32
CPU Usage:    25.5%
Memory:       64.2 GB / 128.0 GB (50.2%)
Disk:         450.5 GB / 1.0 TB (45.1%)

=== GPU Information (2 GPUs) ===

GPU 0: NVIDIA A100-SXM4-80GB
  Memory:       1.0 GB / 80.0 GB (1.2%)
  Utilization:  5.0%
  Temperature:  35.0°C
  Power:        80.0W
  Available:    Yes

GPU 1: NVIDIA A100-SXM4-80GB
  Memory:       0.5 GB / 80.0 GB (0.6%)
  Utilization:  2.0%
  Temperature:  33.0°C
  Power:        75.0W
  Available:    Yes
```

### test - 测试服务器连接

测试与 Server 的连接:

```bash
python -m worker_client test --server http://localhost:8000
```

### config - 显示配置

显示当前配置和环境变量:

```bash
python -m worker_client config
```

## 配置选项

### 环境变量

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `WORKER_SERVER_URL` | `http://localhost:8000` | Server URL |
| `WORKER_NODE_NAME` | 自动生成 | Worker 节点名称 |
| `WORKER_HOST_IP` | `127.0.0.1` | Worker IP 地址 |
| `WORKER_PORT` | `8001` | Worker 端口 |
| `WORKER_MAX_CONCURRENT_TASKS` | `2` | 最大并发任务数 |
| `WORKER_HEARTBEAT_INTERVAL` | `30` | 心跳间隔 (秒) |
| `WORKER_TASK_POLL_INTERVAL` | `10` | 任务轮询间隔 (秒) |
| `WORKER_HEALTH_CHECK_INTERVAL` | `5` | 健康检查间隔 (秒) |
| `WORKER_LOCATION` | `None` | Worker 位置 (可选) |
| `WORKER_TAGS` | `training,fusion` | Worker 标签 (逗号分隔) |
| `WORKER_DATA_DIR` | `./worker_data` | 数据目录 |

### 配置文件

您也可以通过代码创建配置:

```python
from worker_client import WorkerConfig, Worker

config = WorkerConfig(
    server_url="http://192.168.1.100:8000",
    node_name="gpu-node-1",
    host_ip="192.168.1.101",
    port=8001,
    max_concurrent_tasks=4,
    heartbeat_interval=30,
    location="Beijing-DataCenter-A",
    tags=["training", "fusion", "gpu"]
)

worker = Worker(config)
worker.start()
```

## 任务类型

Worker 支持以下任务类型:

### 1. Fusion 任务

模型融合任务,使用 `fusion_client`:

```python
task_data = {
    'task_id': 123,
    'task_type': 'fusion',
    'parameters': {
        'model_paths': ['/path/to/model1', '/path/to/model2'],
        'method': 'average',
        'weights': [0.5, 0.5]
    }
}
```

### 2. Merge 任务

模型合并任务,使用 `mergekit`:

```python
task_data = {
    'task_id': 124,
    'task_type': 'merge',
    'parameters': {
        'merge_config': {
            'merge_method': 'slerp',
            'slices': [...]
        }
    }
}
```

### 3. FPO 任务

InfiFPO 优化任务:

```python
task_data = {
    'task_id': 125,
    'task_type': 'fpo',
    'parameters': {
        'model_path': '/path/to/model',
        'dataset': 'alpaca',
        'epochs': 3
    }
}
```

### 4. Evaluation 任务

模型评估任务:

```python
task_data = {
    'task_id': 126,
    'task_type': 'evaluation',
    'parameters': {
        'model_path': '/path/to/model',
        'benchmark': 'mmlu'
    }
}
```

## 开发指南

### 目录结构

```
worker_client/
├── __init__.py          # 包初始化
├── __main__.py          # 模块入口
├── cli.py               # CLI 工具
├── config.py            # 配置管理
├── collector.py         # 状态收集器
├── manager.py           # Worker 管理器
├── executor.py          # 任务执行器
├── worker.py            # 主 Worker 类
├── requirements.txt     # 依赖列表
└── README.md           # 文档
```

### 扩展任务类型

要添加新的任务类型,在 `executor.py` 中:

1. 在 `TaskType` 枚举中添加新类型
2. 在 `TaskExecutor` 中实现 `_execute_xxx_task` 方法
3. 在 `_execute_task_sync` 中添加分支

示例:

```python
class TaskType(str, Enum):
    # ...
    NEW_TASK = "new_task"

class TaskExecutor:
    def _execute_task_sync(self, task_data):
        # ...
        elif task_type == TaskType.NEW_TASK:
            result = self._execute_new_task(task_data)
        # ...

    def _execute_new_task(self, task_data) -> TaskResult:
        # 实现逻辑
        pass
```

### 自定义状态收集

如果需要收集额外的系统信息,可以扩展 `StatusCollector`:

```python
from worker_client import StatusCollector

class CustomCollector(StatusCollector):
    def collect_custom_info(self):
        # 自定义收集逻辑
        return custom_data
```

## 部署

### 使用 Systemd (Linux)

创建 systemd 服务文件 `/etc/systemd/system/fusion-worker.service`:

```ini
[Unit]
Description=Fusion Platform Worker Client
After=network.target

[Service]
Type=simple
User=worker
WorkingDirectory=/opt/fusion-platform-web/worker_client
Environment="WORKER_SERVER_URL=http://192.168.1.100:8000"
Environment="WORKER_NODE_NAME=gpu-node-1"
Environment="WORKER_MAX_CONCURRENT_TASKS=4"
ExecStart=/usr/bin/python3 -m worker_client start
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

启动服务:

```bash
sudo systemctl daemon-reload
sudo systemctl enable fusion-worker
sudo systemctl start fusion-worker
sudo systemctl status fusion-worker
```

### 使用 Docker

创建 `Dockerfile`:

```dockerfile
FROM nvidia/cuda:12.1.0-runtime-ubuntu22.04

WORKDIR /app

COPY worker_client /app/worker_client
COPY requirements.txt /app/

RUN pip install -r requirements.txt

CMD ["python", "-m", "worker_client", "start"]
```

构建和运行:

```bash
docker build -t fusion-worker .
docker run -d \
  --gpus all \
  --name fusion-worker \
  -e WORKER_SERVER_URL=http://192.168.1.100:8000 \
  -e WORKER_NODE_NAME=gpu-node-1 \
  fusion-worker
```

## 监控和日志

### 日志文件

Worker 会生成以下日志:

- `worker.log` - 主日志文件
- `worker_data/logs/` - 任务执行日志

### 日志级别

使用 `--verbose` 启用详细日志:

```bash
python -m worker_client start --verbose
```

### 查看实时日志

```bash
tail -f worker.log
```

## 故障排除

### 问题: Worker 无法注册

**症状**: Worker 启动后显示 "Failed to register worker"

**解决方案**:
1. 检查 Server 是否运行: `curl http://localhost:8000/api/workers`
2. 检查防火墙设置
3. 查看详细日志: `python -m worker_client start --verbose`

### 问题: GPU 未检测到

**症状**: GPU 数量显示为 0 或使用 Mock 数据

**解决方案**:
1. 安装 NVIDIA 驱动
2. 安装 `nvidia-ml-py3`: `pip install nvidia-ml-py3`
3. 验证: `nvidia-smi`

### 问题: 任务执行失败

**症状**: 任务状态变为 "failed"

**解决方案**:
1. 查看任务日志: `worker_data/tasks/*/`
2. 确认训练工具已安装 (fusion_client, mergekit 等)
3. 检查任务参数是否正确

## API 接口

Worker 与 Server 通信使用的 API:

### 注册 Worker

```
POST /api/workers/register
Content-Type: application/json

{
  "node_name": "gpu-node-1",
  "host_ip": "192.168.1.101",
  "port": 8001,
  "gpu_count": 2,
  "gpus_info": [...],
  "system_info": {...},
  "max_concurrent_tasks": 4
}
```

### 发送心跳

```
POST /api/workers/{worker_id}/heartbeat
Content-Type: application/json

{
  "gpus_info": [...],
  "system_info": {...},
  "current_tasks": 2,
  "timestamp": "2025-10-28T10:30:00"
}
```

### 获取任务

```
GET /api/workers/{worker_id}/tasks
```

### 任务状态更新

```
POST /api/workers/{worker_id}/tasks/{task_id}/start
POST /api/workers/{worker_id}/tasks/{task_id}/complete
POST /api/workers/{worker_id}/tasks/{task_id}/fail
```

## 性能优化

### 1. 调整并发任务数

根据 GPU 显存调整:

- 80GB GPU: `--max-tasks 4`
- 40GB GPU: `--max-tasks 2`
- 24GB GPU: `--max-tasks 1`

### 2. 调整心跳间隔

生产环境建议:

```bash
--heartbeat-interval 30
```

开发环境可以更频繁:

```bash
--heartbeat-interval 10
```

### 3. 任务优先级

使用标签实现任务路由:

```bash
--tags "high-priority,a100,training"
```

## 安全建议

1. **使用 HTTPS**: 生产环境使用 HTTPS 连接 Server
2. **认证令牌**: 在请求头中添加认证令牌
3. **防火墙**: 限制 Worker 只能访问 Server
4. **最小权限**: Worker 进程使用非 root 用户运行
5. **日志审计**: 定期检查日志文件

## 贡献指南

欢迎贡献! 请遵循以下步骤:

1. Fork 仓库
2. 创建特性分支: `git checkout -b feature/new-feature`
3. 提交更改: `git commit -am 'Add new feature'`
4. 推送分支: `git push origin feature/new-feature`
5. 创建 Pull Request

## 许可证

MIT License

## 联系方式

- Issue Tracker: GitHub Issues
- 文档: `/backend/WORKER_GUIDE.md`
- 架构分析: `/GPUSTACK_CLIENT_ARCHITECTURE_ANALYSIS.md`
