# 🚀 GPU Worker 系统快速启动指南

## 📦 已实现的文件清单

### 后端核心文件

```
backend/
├── api/routes/
│   └── worker_routes.py                    # Worker API 路由 (新增)
├── application/services/
│   ├── worker_service.py                   # Worker 服务层 (新增)
│   ├── task_scheduler_service.py           # 任务调度服务 (新增)
│   └── fusion_service_integration.py       # 任务集成服务 (新增)
├── infrastructure/database/
│   └── models.py                           # 数据库模型 (已包含 WorkerNodeRecord)
├── scripts/
│   ├── worker_client_example.py            # Worker 客户端示例 (新增)
│   ├── worker_monitor.py                   # Worker 监控脚本 (新增)
│   ├── test_worker_api.py                  # API 测试脚本 (新增)
│   ├── start_worker_system.sh              # 启动脚本 (新增)
│   └── stop_worker_system.sh               # 停止脚本 (新增)
├── app.py                                  # 主应用 (已更新,注册 worker_bp)
├── WORKER_GUIDE.md                         # 完整使用指南 (新增)
└── QUICK_START.md                          # 本文件 (新增)
```

### 前端文件

```
app/dashboard/workers/
└── page.tsx                                # Workers 页面 (已存在,无需修改)
```

## ⚡ 30秒快速启动

### 1. 启动后端服务

```bash
cd backend

# 方式1: 使用启动脚本 (推荐)
./scripts/start_worker_system.sh

# 方式2: 手动启动
python app.py
```

### 2. 启动 Worker 客户端

```bash
# 新终端窗口
cd backend
python scripts/worker_client_example.py
```

### 3. 访问前端页面

打开浏览器访问: `http://localhost:3000/dashboard/workers`

你将看到:
- ✅ 统计卡片 (6个指标)
- ✅ Worker 列表表格
- ✅ 实时 GPU 状态
- ✅ 自动刷新 (30秒)

## 🧪 验证安装

运行测试脚本验证所有 API:

```bash
cd backend
python scripts/test_worker_api.py
```

你应该看到:
```
=== 测试注册 Worker ===
Status: 201
✓ Worker 已注册, ID: 1

=== 测试获取 Worker 列表 ===
Status: 200
Worker 数量: 1

=== 测试获取 Worker 1 详情 ===
Status: 200
Worker 信息:
  节点名称: test-gpu-node-01
  主机地址: 127.0.0.1:8000
  状态: online
  GPU 数量: 2

... (更多测试输出)

✓ 所有测试完成!
```

## 📋 完整启动步骤

### 前置条件

```bash
# 1. 安装 Python 依赖
cd backend
pip install -r requirements.txt

# 2. 初始化数据库 (如果还没有)
python -c "from infrastructure.database import init_db; init_db()"

# 3. 创建日志目录
mkdir -p logs
```

### 启动服务

#### 方式1: 使用脚本 (推荐)

```bash
# 启动系统
./scripts/start_worker_system.sh

# 停止系统
./scripts/stop_worker_system.sh
```

#### 方式2: 手动启动

```bash
# 终端1: 启动后端
cd backend
python app.py

# 终端2: 启动监控 (可选)
cd backend
python scripts/worker_monitor.py

# 终端3: 启动 Worker 客户端
cd backend
python scripts/worker_client_example.py
```

### 启动前端

```bash
# 终端4: 启动前端
npm run dev
```

访问: `http://localhost:3000/dashboard/workers`

## 🎯 核心功能演示

### 1. 查看 Worker 列表

访问 Dashboard Workers 页面,你将看到:

```
统计卡片:
  总节点数: 1
  在线节点: 1
  繁忙节点: 0
  离线节点: 0
  总GPU数: 2
  可用GPU: 2

Worker列表:
  节点名称: test-gpu-node-01
  主机地址: 127.0.0.1:8000
  状态: 在线
  GPU: 2/2 可用
  GPU利用率: 5% ████░░░░░░
  GPU显存: 1% █░░░░░░░░░
  任务: 0/2
  最后心跳: 刚刚
```

### 2. 查看 Worker 详情

点击 "详情" 按钮,查看完整信息:

```
基本信息:
  节点名称: test-gpu-node-01
  主机地址: 127.0.0.1:8000
  状态: 在线
  位置: 测试数据中心
  版本: 1.0.0
  最后心跳: 2025-10-28 12:34:56

GPU 信息 (2 个):
  GPU 0: NVIDIA A100-SXM4-80GB
    显存: 1 GB / 80 GB
    利用率: 5.0%
    温度: 35.0°C
    功耗: 80.0W
    状态: 可用

  GPU 1: NVIDIA A100-SXM4-80GB
    显存: 0.5 GB / 80 GB
    利用率: 2.0%
    温度: 33.0°C
    功耗: 75.0W
    状态: 可用

系统资源:
  CPU: 64 核心, 使用率 25%
  内存: 97 GB / 512 GB
  磁盘: 200 GB / 1000 GB
  任务: 0 / 2 并发
```

### 3. 注册新 Worker

点击 "注册 Worker" 按钮,填写表单:

```
节点名称: gpu-node-02
主机IP: 192.168.1.101
端口: 8000
物理位置: 北京数据中心
最大并发任务数: 2
标签: production, training, fusion
```

点击 "注册" → Worker 自动添加到列表

### 4. 创建任务并自动调度

```python
# 在 Python 代码中创建 Fusion 任务
from application.services.fusion_service import FusionService
from application.services.fusion_service_integration import on_fusion_task_created

# 创建任务
task = FusionService.create_fusion_task(
    task_name="test-fusion-task",
    pivot_model_id=1,
    pivot_model_name="qwen-7b",
    source_models=[
        {"model_id": 2, "model_name": "llama-7b", "domain": "general"},
        {"model_id": 3, "model_name": "mistral-7b", "domain": "code"}
    ],
    fusion_strategy="unified",
    dataset_id="dataset-001",
    dataset_name="alpaca",
    parameters={
        "learning_rate": 2e-5,
        "epochs": 3,
        "batch_size": 8
    }
)

# 自动调度到 Worker
on_fusion_task_created(task.id)
```

刷新 Workers 页面,你会看到:
- Worker 的 "当前任务" 从 0 变为 1
- Worker 状态保持 "在线" (未达到最大并发)
- GPU 利用率开始上升

## 🔧 配置选项

### Worker 客户端配置

```bash
python scripts/worker_client_example.py \
  --server-url http://your-server:8000 \  # Server 地址
  --node-name gpu-node-01 \                # 节点名称
  --host-ip 192.168.1.100 \                # Worker IP
  --port 8000 \                            # Worker 端口
  --location "北京数据中心-A区" \           # 物理位置
  --tags training,fusion,fpo               # 标签 (逗号分隔)
```

### 心跳配置

在 `worker_service.py` 中修改:

```python
# 心跳超时时间 (默认 120 秒)
timeout_threshold = datetime.utcnow() - timedelta(seconds=120)
```

在 `worker_client_example.py` 中修改:

```python
# 心跳发送间隔 (默认 30 秒)
time.sleep(30)
```

### 任务调度配置

在 `task_scheduler_service.py` 中修改资源需求:

```python
# Fusion 任务 GPU 需求
required_gpus = max(len(source_models), 2)  # 至少 2 个 GPU

# Merge 任务 GPU 需求
required_gpus = min(len(selected_models), 2)  # 最多 2 个 GPU

# FPO 任务 GPU 需求
required_gpus = 2  # 固定 2 个 GPU

# Evaluation 任务 GPU 需求
required_gpus = 1  # 1 个 GPU
```

## 📊 监控和日志

### 查看日志

```bash
# 后端日志
tail -f logs/backend.log

# Worker 监控日志
tail -f logs/worker_monitor.log

# Worker 客户端日志 (如果配置了)
tail -f logs/worker_client.log
```

### 监控脚本

Worker Monitor 脚本自动执行:

1. **每 30 秒**: 检查 Worker 心跳超时
2. **每 60 秒**: 重新调度 pending 状态的任务
3. **自动标记**: 超过 120 秒未心跳的 Worker 为 offline

### 查看数据库

```python
from infrastructure.database import get_session
from infrastructure.database.models import WorkerNodeRecord

session = get_session()

# 查看所有 Worker
workers = session.query(WorkerNodeRecord).all()
for w in workers:
    print(f"{w.node_name}: {w.status}")
    print(f"  GPU: {w.gpu_count}")
    print(f"  Tasks: {w.current_tasks}/{w.max_concurrent_tasks}")
    print(f"  Last Heartbeat: {w.last_heartbeat}")
    print()
```

## 🐛 故障排查

### Worker 注册失败

**问题**: `Worker registration failed`

**解决**:
1. 检查后端是否运行: `curl http://localhost:8000/health`
2. 检查数据库连接: `python -c "from infrastructure.database import get_session; get_session()"`
3. 检查网络连接: `ping localhost`

### Worker 显示离线

**问题**: Worker 客户端运行但显示 offline

**解决**:
1. 检查心跳间隔是否正确 (30秒)
2. 检查心跳超时设置 (120秒)
3. 查看 Worker 客户端日志
4. 手动发送心跳测试: `python scripts/test_worker_api.py`

### 任务未调度

**问题**: 创建任务后未分配到 Worker

**解决**:
1. 检查 Worker 状态是否为 online
2. 检查 Worker 资源是否充足 (GPU 数量、current_tasks)
3. 检查任务标签是否匹配 Worker 标签
4. 查看任务调度日志
5. 手动触发重新调度: 运行 `worker_monitor.py`

### GPU 信息不显示

**问题**: Worker 列表不显示 GPU 信息

**解决**:
1. 检查 `gpus_info` 字段是否为有效 JSON
2. 检查 Worker 客户端是否正确收集 GPU 信息
3. 安装 pynvml: `pip install pynvml`
4. 如果没有真实 GPU,使用 mock 数据 (默认行为)

## 📚 API 文档

详细 API 文档请参考: [WORKER_GUIDE.md](WORKER_GUIDE.md#-api-接口)

快速参考:

```bash
# 注册 Worker
POST /api/dashboard/workers/register

# 获取 Worker 列表
GET /api/dashboard/workers

# 获取 Worker 详情
GET /api/dashboard/workers/{id}

# 发送心跳
POST /api/dashboard/workers/{id}/heartbeat

# 更新状态
PATCH /api/dashboard/workers/{id}/status

# 删除 Worker
DELETE /api/dashboard/workers/{id}

# 获取统计
GET /api/dashboard/workers/stats

# 分配任务
POST /api/dashboard/workers/{id}/assign-task

# 完成任务
POST /api/dashboard/workers/{id}/complete-task
```

## 🎓 学习资源

1. **完整指南**: [WORKER_GUIDE.md](WORKER_GUIDE.md)
2. **实现总结**: [WORKER_IMPLEMENTATION_SUMMARY.md](../WORKER_IMPLEMENTATION_SUMMARY.md)
3. **GPUStack 官方文档**: https://docs.gpustack.ai
4. **代码示例**: `scripts/worker_client_example.py`
5. **测试脚本**: `scripts/test_worker_api.py`

## ✅ 检查清单

启动前确认:

- [ ] Python 3.8+ 已安装
- [ ] 依赖已安装: `pip install -r requirements.txt`
- [ ] 数据库已初始化
- [ ] 后端可以访问: `http://localhost:8000/health`
- [ ] 前端可以访问: `http://localhost:3000`

功能验证:

- [ ] Worker 可以成功注册
- [ ] Worker 列表正常显示
- [ ] Worker 详情正常显示
- [ ] 心跳自动发送
- [ ] 统计信息正确
- [ ] 任务可以分配
- [ ] 自动刷新工作正常

## 🎉 下一步

系统已经可以使用! 你可以:

1. ✅ 启动多个 Worker 客户端 (不同节点名称)
2. ✅ 创建 Fusion/Merge/FPO 任务测试自动调度
3. ✅ 监控 GPU 资源使用情况
4. ✅ 查看实时统计数据
5. ✅ 集成到你的训练流程

## 💡 提示

- 使用 `--tags` 参数区分不同类型的 Worker (如 training, evaluation)
- 合理设置 `max_concurrent_tasks` (建议为 GPU 数量的 50%)
- 定期查看监控日志,确保系统运行正常
- 生产环境建议使用 systemd 管理服务
- 配置 SSL/TLS 保护 API 通信

## 🤝 获取帮助

遇到问题?

1. 查看 [WORKER_GUIDE.md](WORKER_GUIDE.md#-调试指南)
2. 运行测试脚本: `python scripts/test_worker_api.py`
3. 查看日志文件
4. 提交 Issue

祝使用愉快! 🚀
