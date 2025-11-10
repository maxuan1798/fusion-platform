# 任务分发系统文档

## 概述

本系统实现了完整的端到端融合任务分发机制，将融合任务从后端分发到Worker节点执行，并实现任务状态同步。

## 系统架构

### 核心组件

1. **TaskDistributionService** - 任务分发服务
2. **Worker API Server** - Worker端API服务器
3. **TaskExecutor** - 任务执行器
4. **FusionService** - 融合任务服务
5. **WorkerManager** - Worker管理

### 数据流

```
前端 → Fusion API → TaskDistributionService → Worker API → TaskExecutor → 后端结果处理
```

## 核心功能

### 1. 任务分发机制

#### TaskDistributionService
- 查找可用Worker节点
- 检查GPU资源
- 分发任务到Worker
- 处理任务结果

#### 关键方法
- `find_available_worker()` - 查找可用Worker
- `distribute_fusion_task()` - 分发融合任务
- `handle_task_result()` - 处理任务结果

### 2. Worker端API

#### Worker API Server
- 接收任务请求
- 执行任务
- 报告任务结果

#### API端点
- `POST /api/tasks` - 接收任务
- `GET /api/health` - 健康检查
- `GET /api/status` - 获取状态
- `POST /api/tasks/{task_id}/cancel` - 取消任务

### 3. 任务执行器

#### TaskExecutor
- 支持多种任务类型
- 异步任务执行
- 任务状态管理

#### 支持的任务类型
- `fusion` - 模型融合
- `merge` - 模型合并
- `fpo` - FPO优化
- `evaluation` - 模型评估
- `merging_eval` - Merging-EVAL融合

## 使用流程

### 1. 启动Worker

```bash
# 使用启动脚本
./scripts/start_worker.sh

# 或手动启动
cd worker_client
python -m worker_client
```

### 2. 创建融合任务

```python
# 通过API创建任务
POST /api/fusion/tasks
{
    "task_name": "测试融合任务",
    "pivot_model_id": 1,
    "pivot_model_name": "Qwen-7B-Chat",
    "source_models": [
        {
            "model_name": "Mistral-7B-Instruct",
            "domain": "general",
            "weight": 0.5
        }
    ],
    "fusion_strategy": "unified",
    "dataset_id": "infifusion-mix",
    "dataset_name": "InfiFusion-Mix",
    "parameters": {
        "learning_rate": 1e-5,
        "epochs": 3,
        "batch_size": 4,
        "max_length": 2048
    }
}
```

### 3. 启动任务分发

```python
# 启动任务分发
POST /api/fusion/tasks/{task_id}/start
```

### 4. 任务执行流程

1. **任务分发**: TaskDistributionService查找可用Worker
2. **任务接收**: Worker API接收任务并执行
3. **任务执行**: TaskExecutor执行具体任务
4. **结果报告**: Worker报告任务结果到后端
5. **状态更新**: TaskDistributionService更新任务状态

## 配置说明

### Worker配置

```python
# worker_client/config.py
class WorkerConfig:
    server_url: str = "http://localhost:8001"
    node_name: Optional[str] = None
    host_ip: str = "127.0.0.1"
    port: int = 8001
    api_host: str = "0.0.0.0"
    api_port: int = 8002
    max_concurrent_tasks: int = 2
    # ... 其他配置
```

### 环境变量

```bash
FUSION_SERVER_URL=http://localhost:8001
FUSION_WORKER_NAME=test-worker-1
FUSION_WORKER_IP=127.0.0.1
FUSION_WORKER_PORT=8001
FUSION_API_PORT=8002
FUSION_MAX_TASKS=2
FUSION_DATA_DIR=/tmp/fusion_worker
```

## 测试

### 端到端测试

```bash
# 运行端到端测试
python scripts/test_task_distribution.py
```

测试流程:
1. 检查Worker注册状态
2. 测试Worker API健康状态
3. 创建融合任务
4. 启动任务分发
5. 验证任务状态

### 手动测试

1. 启动后端服务器
2. 启动Worker客户端
3. 通过前端或API创建融合任务
4. 启动任务并观察分发过程

## 故障排除

### 常见问题

1. **Worker无法注册**
   - 检查服务器URL配置
   - 验证网络连接

2. **任务分发失败**
   - 检查Worker状态
   - 验证GPU资源
   - 查看日志文件

3. **任务执行失败**
   - 检查任务参数
   - 查看Worker日志
   - 验证依赖包

### 日志文件

- 后端日志: `backend/logs/`
- Worker日志: `worker_client/worker.log`
- 任务执行日志: Worker工作目录

## 扩展性

### 添加新任务类型

1. 在TaskExecutor中添加新方法
2. 在TaskDistributionService中注册处理逻辑
3. 更新Worker API支持

### 多Worker部署

- 支持多个Worker节点
- 自动负载均衡
- 故障转移机制

## 性能优化

- Worker资源监控
- 任务队列管理
- 结果缓存机制
- 异步处理优化