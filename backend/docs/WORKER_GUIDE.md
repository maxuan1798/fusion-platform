# GPU Worker 节点管理指南

基于 GPUStack 架构实现的分布式 GPU Worker 管理系统。

## 🏗️ 架构概览

```
┌─────────────────────────────────────────────────────┐
│              Fusion Platform Server                  │
│                                                      │
│  ┌──────────┐  ┌─────────────┐  ┌──────────────┐  │
│  │  Worker  │  │   Task      │  │   Worker     │  │
│  │  Routes  │  │  Scheduler  │  │   Monitor    │  │
│  └──────────┘  └─────────────┘  └──────────────┘  │
│         │              │                 │          │
│         └──────────────┴─────────────────┘          │
│                   Database                          │
└──────────────────────┬──────────────────────────────┘
                       │ HTTP/REST API
        ┌──────────────┼──────────────┐
        │              │              │
┌───────▼─────┐ ┌──────▼──────┐ ┌───▼──────────┐
│ Worker Node │ │ Worker Node │ │ Worker Node  │
│ (GPU A100)  │ │ (GPU H800)  │ │ (GPU V100)   │
│ 执行训练任务  │ │ 执行训练任务│ │ 执行评估任务  │
└─────────────┘ └─────────────┘ └──────────────┘
```

## 📋 核心功能

### 1. Worker 注册机制
- Worker 节点启动时向 Server 注册
- 上报 GPU 信息、系统资源
- 获取认证 Token
- 建立心跳连接

### 2. 实时状态监控
- 每 30 秒上报心跳
- 实时更新 GPU 使用率、显存、温度
- 自动检测心跳超时 (120秒)
- 自动标记离线节点

### 3. 任务调度
- 根据资源需求自动选择 Worker
- 支持标签过滤 (training, fusion, evaluation)
- 负载均衡 (优先选择负载低的节点)
- 任务完成后自动释放资源

### 4. 支持的任务类型
- **Fusion**: 模型融合训练 (需要 2+ GPU)
- **Merge**: 模型快速合并 (需要 1-2 GPU)
- **FPO**: 偏好优化训练 (需要 2 GPU)
- **Evaluation**: 模型评估 (需要 1 GPU)

## 🚀 快速开始

### 启动后端服务

```bash
cd backend

# 安装依赖
pip install -r requirements.txt

# 初始化数据库
python app.py

# 启动监控脚本 (可选,用于检查心跳超时)
python scripts/worker_monitor.py
```

### 启动 Worker 客户端

```bash
# 使用默认配置
python scripts/worker_client_example.py

# 自定义配置
python scripts/worker_client_example.py \
  --server-url http://your-server:8000 \
  --node-name gpu-node-01 \
  --host-ip 192.168.1.100 \
  --port 8000 \
  --location "北京数据中心" \
  --tags training,fusion,fpo
```

### Worker 客户端参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--server-url` | Server 地址 | `http://localhost:8000` |
| `--node-name` | Worker 名称 | 主机名 |
| `--host-ip` | Worker IP | `127.0.0.1` |
| `--port` | Worker 端口 | `8000` |
| `--location` | 物理位置 | None |
| `--tags` | 标签 (逗号分隔) | `training,fusion` |

## 📡 API 接口

### Worker 管理

#### 获取 Worker 列表
```http
GET /api/dashboard/workers
GET /api/dashboard/workers?status=online
```

#### 获取 Worker 详情
```http
GET /api/dashboard/workers/{worker_id}
```

#### 注册 Worker
```http
POST /api/dashboard/workers/register
Content-Type: application/json

{
  "node_name": "gpu-node-01",
  "host_ip": "192.168.1.100",
  "port": 8000,
  "gpu_info": [
    {
      "gpu_id": 0,
      "gpu_name": "NVIDIA A100-SXM4-80GB",
      "total_memory": 81920,
      "used_memory": 1024,
      "utilization": 5.0,
      "temperature": 35.0,
      "status": "available"
    }
  ],
  "system_info": {
    "cpu_count": 64,
    "total_memory": 524288,
    "disk_total": 1000
  },
  "location": "北京数据中心",
  "tags": ["production", "training"],
  "max_concurrent_tasks": 2
}
```

#### Worker 心跳
```http
POST /api/dashboard/workers/{worker_id}/heartbeat
Content-Type: application/json

{
  "status": "online",
  "current_tasks": 1,
  "gpu_info": [...],
  "system_resources": {...}
}
```

#### 更新 Worker 状态
```http
PATCH /api/dashboard/workers/{worker_id}/status
Content-Type: application/json

{
  "status": "maintenance"
}
```

#### 删除 Worker
```http
DELETE /api/dashboard/workers/{worker_id}
```

#### 获取统计信息
```http
GET /api/dashboard/workers/stats
```

### 任务分配

#### 分配任务到 Worker
```http
POST /api/dashboard/workers/{worker_id}/assign-task
Content-Type: application/json

{
  "task_id": 123,
  "task_type": "fusion",
  "gpu_indexes": [0, 1],
  "resource_requirements": {
    "gpus": 2,
    "memory": "60GB"
  }
}
```

#### 完成任务
```http
POST /api/dashboard/workers/{worker_id}/complete-task
Content-Type: application/json

{
  "task_id": 123,
  "task_type": "fusion"
}
```

## 🔄 工作流程

### 1. Worker 注册流程

```
Worker Client                    Fusion Platform Server
      │                                   │
      │  1. 收集 GPU/系统信息              │
      │                                   │
      │  2. POST /workers/register        │
      │ ─────────────────────────────────>│
      │                                   │
      │          3. 创建 Worker 记录       │
      │             生成 Token            │
      │                                   │
      │  4. 返回 Worker ID + Token        │
      │ <─────────────────────────────────│
      │                                   │
      │  5. 保存 Token                    │
      │                                   │
      │  6. 开始定期发送心跳               │
      │                                   │
```

### 2. 任务调度流程

```
User              Server           Scheduler        Worker
 │                  │                  │              │
 │ 1. 创建任务       │                  │              │
 │ ────────────────>│                  │              │
 │                  │                  │              │
 │             2. 触发调度             │              │
 │                  │─────────────────>│              │
 │                  │                  │              │
 │                  │      3. 查找可用 Worker         │
 │                  │      4. 分配任务 │              │
 │                  │<─────────────────│              │
 │                  │                  │              │
 │                  │  5. 通知 Worker (通过心跳)       │
 │                  │─────────────────────────────────>│
 │                  │                  │              │
 │                  │                  │     6. 执行任务
 │                  │                  │              │
 │                  │  7. 上报进度     │              │
 │                  │<─────────────────────────────────│
 │                  │                  │              │
 │                  │  8. 任务完成     │              │
 │                  │<─────────────────────────────────│
 │                  │                  │              │
 │             9. 释放资源             │              │
 │                  │─────────────────>│              │
 │                  │                  │              │
```

### 3. 心跳监控流程

```
Worker                Server              Monitor
  │                     │                    │
  │  每 30 秒发送心跳    │                    │
  │ ───────────────────>│                    │
  │                     │                    │
  │  更新 last_heartbeat│                    │
  │                     │                    │
  │                     │   每 30 秒检查超时   │
  │                     │<────────────────────│
  │                     │                    │
  │  (假设 Worker 离线)  │                    │
  │                     │                    │
  │                     │   检测到超时 (>120s)│
  │                     │   标记为 offline    │
  │                     │<────────────────────│
  │                     │                    │
```

## 🎯 任务调度策略

### 资源需求

| 任务类型 | GPU 数量 | 显存需求 | 标签要求 |
|---------|---------|---------|---------|
| Fusion  | 2+      | 60GB+   | fusion, training |
| Merge   | 1-2     | 40GB+   | merge, training |
| FPO     | 2       | 60GB+   | fpo, training |
| Evaluation | 1    | 20GB+   | evaluation |

### 选择策略

1. **资源匹配**: Worker 必须有足够的 GPU 和显存
2. **状态过滤**: 只选择 `online` 或 `busy` 状态的 Worker
3. **容量检查**: `current_tasks < max_concurrent_tasks`
4. **标签匹配**: Worker 标签包含任务所需标签
5. **负载均衡**: 优先选择 `current_tasks` 最少的 Worker
6. **GPU 可用性**: 检查是否有足够的可用 GPU (`status: available`)

## 🔧 故障处理

### 心跳超时
- 超时阈值: 120 秒
- 自动标记为 `offline`
- 不影响正在运行的任务
- Worker 重新连接后自动恢复

### 任务调度失败
- 任务保持 `pending` 状态
- 监控脚本每 60 秒尝试重新调度
- 记录错误信息到 `error_message` 字段

### Worker 异常下线
- 自动检测并标记为 `offline`
- 正在运行的任务保持原状
- 新任务不会分配到离线 Worker

## 📊 前端展示

Dashboard Workers 页面展示:

### 统计卡片
- 总节点数
- 在线节点
- 繁忙节点
- 离线节点
- 总 GPU 数
- 可用 GPU 数

### Worker 列表
- 节点名称
- 主机地址
- 状态标签
- GPU 可用数量
- GPU 利用率 (进度条)
- GPU 显存 (进度条)
- 当前任务数
- 物理位置
- 最后心跳时间
- 操作按钮 (详情/删除)

### Worker 详情弹窗
- 基本信息 (名称、地址、状态、位置、版本)
- GPU 信息列表 (每个 GPU 的详细信息)
  - 型号、UUID
  - 显存使用情况
  - 利用率、温度、功耗
- 系统资源
  - CPU (核心数、使用率)
  - 内存 (总量、使用量)
  - 磁盘 (总量、使用量)
  - 任务 (当前/最大并发)
- 标签列表

### 实时刷新
- 自动每 30 秒刷新数据
- 手动刷新按钮
- 显示最后更新时间

## 🔐 安全考虑

1. **认证 Token**: Worker 注册后获得唯一 Token
2. **心跳验证**: 每次心跳都需要验证 Worker ID
3. **IP 白名单**: 可配置允许注册的 IP 段
4. **SSL/TLS**: 生产环境应启用 HTTPS
5. **资源隔离**: 每个任务运行在独立进程

## 📝 最佳实践

### Worker 配置
- 使用有意义的节点名称 (如 `gpu-a100-node-01`)
- 合理设置 `max_concurrent_tasks` (建议 GPU 数量的 50%)
- 添加描述性标签 (如 `high-memory`, `production`)
- 填写物理位置信息 (便于管理)

### 网络配置
- 确保 Worker 可以访问 Server
- 开放 Worker 端口 (如 8000)
- 配置防火墙规则
- 使用内网 IP (性能更好)

### 监控告警
- 启动 Worker Monitor 脚本
- 监控心跳超时事件
- 监控 GPU 温度和功耗
- 设置任务失败告警

### 资源管理
- 定期清理完成的任务日志
- 监控磁盘空间使用
- 避免单个 Worker 负载过高
- 合理分配任务优先级

## 🐛 调试指南

### 查看 Worker 日志
```bash
# Worker 客户端日志
tail -f /var/log/worker_client.log

# 后端 API 日志
tail -f /var/log/fusion_platform.log
```

### 测试 Worker 连接
```bash
# 测试注册接口
curl -X POST http://localhost:8000/api/dashboard/workers/register \
  -H "Content-Type: application/json" \
  -d '{...}'

# 测试心跳接口
curl -X POST http://localhost:8000/api/dashboard/workers/1/heartbeat \
  -H "Content-Type: application/json" \
  -d '{...}'
```

### 检查数据库状态
```python
from infrastructure.database import get_session
from infrastructure.database.models import WorkerNodeRecord

session = get_session()
workers = session.query(WorkerNodeRecord).all()
for w in workers:
    print(f"{w.node_name}: {w.status}, last_heartbeat: {w.last_heartbeat}")
```

## 📚 参考资料

- [GPUStack 官方文档](https://docs.gpustack.ai)
- [GPUStack GitHub](https://github.com/gpustack/gpustack)
- Flask 文档
- SQLAlchemy 文档
- pynvml (NVIDIA GPU 监控)

## 🤝 贡献

欢迎提交 Issue 和 Pull Request!

## 📄 许可证

MIT License
