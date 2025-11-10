# 任务服务集成指南

如何将现有的 Fusion/Merge/FPO 服务集成到 Worker 调度系统。

## 📋 集成步骤

### 1. 在任务创建后触发调度

在每个任务服务的 `create_*_task` 方法后,添加调度触发器。

#### Fusion 任务集成

**文件**: `backend/api/routes/fusion_routes.py`

```python
from application.services.fusion_service_integration import on_fusion_task_created

@fusion_bp.route('', methods=['POST'])
def create_fusion_task():
    """创建融合任务"""
    try:
        data = request.get_json()

        # 原有逻辑: 创建任务
        task = FusionService.create_fusion_task(...)

        # 新增: 触发调度
        on_fusion_task_created(task.id)

        return jsonify({
            "success": True,
            "message": "Fusion task created and scheduled",
            "data": task.to_dict()
        }), 201
    except Exception as e:
        logger.error(f"Failed to create fusion task: {e}")
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500
```

#### Merge 任务集成

**文件**: `backend/api/routes/mergekit_routes.py`

```python
from application.services.fusion_service_integration import on_merge_task_created

@mergekit_bp.route('', methods=['POST'])
def create_merge_task():
    """创建合并任务"""
    try:
        data = request.get_json()

        # 原有逻辑: 创建任务
        task = MergeService.create_merge_task(...)

        # 新增: 触发调度
        on_merge_task_created(task.id)

        return jsonify({
            "success": True,
            "message": "Merge task created and scheduled",
            "data": task.to_dict()
        }), 201
    except Exception as e:
        logger.error(f"Failed to create merge task: {e}")
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500
```

#### FPO 任务集成

**文件**: `backend/api/routes/infifpo_routes.py`

```python
from application.services.fusion_service_integration import on_fpo_task_created

@infifpo_bp.route('', methods=['POST'])
def create_fpo_task():
    """创建FPO任务"""
    try:
        data = request.get_json()

        # 原有逻辑: 创建任务
        task = FPOService.create_fpo_task(...)

        # 新增: 触发调度
        on_fpo_task_created(task.id)

        return jsonify({
            "success": True,
            "message": "FPO task created and scheduled",
            "data": task.to_dict()
        }), 201
    except Exception as e:
        logger.error(f"Failed to create FPO task: {e}")
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500
```

#### Evaluation 任务集成

**文件**: `backend/api/routes/evaluation_routes.py` (如果存在)

```python
from application.services.fusion_service_integration import on_evaluation_task_created

@evaluation_bp.route('', methods=['POST'])
def create_evaluation_task():
    """创建评估任务"""
    try:
        data = request.get_json()

        # 原有逻辑: 创建任务
        task = EvaluationService.create_evaluation_task(...)

        # 新增: 触发调度
        on_evaluation_task_created(task.id)

        return jsonify({
            "success": True,
            "message": "Evaluation task created and scheduled",
            "data": task.to_dict()
        }), 201
    except Exception as e:
        logger.error(f"Failed to create evaluation task: {e}")
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500
```

### 2. 在任务完成时释放资源

在任务状态更新为 `completed` 或 `failed` 时,通知 Worker 释放资源。

#### 示例: Fusion 任务完成

**文件**: `backend/application/services/fusion_service.py`

```python
from application.services.task_scheduler_service import TaskSchedulerService
import json

def complete_fusion_task(task_id: int, success: bool = True, error_message: str = None):
    """完成融合任务"""
    session = get_session()
    try:
        task = session.query(FusionTaskRecord).filter(
            FusionTaskRecord.id == task_id
        ).first()

        if not task:
            raise ValueError(f"Task {task_id} not found")

        # 更新任务状态
        if success:
            task.status = FusionTaskStatus.COMPLETED
        else:
            task.status = FusionTaskStatus.FAILED
            task.error_message = error_message

        task.completed_at = datetime.utcnow()
        task.updated_at = datetime.utcnow()

        # 新增: 释放 Worker 资源
        metadata = json.loads(task.metadata) if task.metadata else {}
        worker_id = metadata.get('worker_id')

        if worker_id:
            if success:
                TaskSchedulerService.on_task_complete(task_id, 'fusion', worker_id)
            else:
                TaskSchedulerService.on_task_failed(task_id, 'fusion', worker_id, error_message)

        session.commit()

        return task.to_dict()

    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()
```

同样的模式应用到 Merge、FPO、Evaluation 任务。

### 3. 在任务元数据中记录 Worker 信息

确保在任务调度时,将 Worker 信息写入任务的 `metadata` 字段。

**TaskSchedulerService** 已经实现了这一点:

```python
# 在 schedule_fusion_task 中
task.metadata = json.dumps({
    'worker_id': worker['id'],
    'worker_name': worker['node_name'],
    'gpu_count': required_gpus
})
```

### 4. Worker 客户端实际执行任务

Worker 客户端需要监听任务分配,并实际执行训练。

**扩展 Worker 客户端**:

```python
# backend/scripts/worker_client_example.py

class WorkerClient:
    def __init__(self, server_url, node_name=None):
        self.server_url = server_url
        self.node_name = node_name
        self.worker_id = None
        self.token = None
        self.assigned_tasks = {}  # 新增: 追踪分配的任务

    def fetch_assigned_tasks(self):
        """获取分配给此 Worker 的任务"""
        try:
            response = requests.get(
                f"{self.server_url}/api/dashboard/workers/{self.worker_id}/tasks",
                timeout=10
            )

            if response.status_code == 200:
                data = response.json()
                if data['success']:
                    return data['data']

            return []

        except Exception as e:
            logger.error(f"Error fetching tasks: {e}")
            return []

    def execute_task(self, task):
        """执行任务"""
        task_id = task['task_id']
        task_type = task['task_type']

        logger.info(f"Executing {task_type} task {task_id}...")

        try:
            if task_type == 'fusion':
                self._execute_fusion_task(task)
            elif task_type == 'merge':
                self._execute_merge_task(task)
            elif task_type == 'fpo':
                self._execute_fpo_task(task)
            elif task_type == 'evaluation':
                self._execute_evaluation_task(task)

            # 通知服务器任务完成
            self._notify_task_complete(task_id, task_type, success=True)

        except Exception as e:
            logger.error(f"Task {task_id} failed: {e}")
            self._notify_task_complete(task_id, task_type, success=False, error=str(e))

    def _execute_fusion_task(self, task):
        """执行 Fusion 任务"""
        # TODO: 集成 fusion_client
        # 示例:
        # from fusion_client import FusionTrainer
        # trainer = FusionTrainer(task['config'])
        # trainer.run()
        pass

    def _execute_merge_task(self, task):
        """执行 Merge 任务"""
        # TODO: 集成 mergekit
        pass

    def _execute_fpo_task(self, task):
        """执行 FPO 任务"""
        # TODO: 集成 InfiFPO
        pass

    def _execute_evaluation_task(self, task):
        """执行 Evaluation 任务"""
        # TODO: 集成评估工具
        pass

    def _notify_task_complete(self, task_id, task_type, success=True, error=None):
        """通知服务器任务完成"""
        endpoint = f"{self.server_url}/api/dashboard/{task_type}/{task_id}/complete"

        payload = {
            "success": success,
            "error_message": error
        }

        try:
            response = requests.post(endpoint, json=payload, timeout=30)
            if response.status_code == 200:
                logger.info(f"Task {task_id} completion reported")
            else:
                logger.warning(f"Failed to report task completion: {response.status_code}")

        except Exception as e:
            logger.error(f"Error reporting task completion: {e}")

    def start(self, host_ip="127.0.0.1", port=8000, location=None, tags=None):
        """启动 Worker 客户端"""
        # 注册
        if not self.register(host_ip, port, location, tags):
            logger.error("Failed to register worker, exiting...")
            return

        logger.info("Worker started, entering main loop...")

        try:
            while True:
                # 发送心跳
                self.send_heartbeat()

                # 获取分配的任务
                tasks = self.fetch_assigned_tasks()

                # 执行任务
                for task in tasks:
                    if task['task_id'] not in self.assigned_tasks:
                        # 新任务,开始执行
                        self.assigned_tasks[task['task_id']] = task
                        # 在后台线程执行任务
                        import threading
                        thread = threading.Thread(target=self.execute_task, args=(task,))
                        thread.start()

                # 等待下次心跳
                time.sleep(30)

        except KeyboardInterrupt:
            logger.info("Worker stopped by user")
        except Exception as e:
            logger.error(f"Worker crashed: {e}")
            raise
```

### 5. 添加任务查询 API

为 Worker 提供查询分配任务的 API。

**文件**: `backend/api/routes/worker_routes.py`

```python
@worker_bp.route('/<int:worker_id>/tasks', methods=['GET'])
def get_worker_tasks(worker_id):
    """
    获取分配给 Worker 的任务
    返回所有 running 状态且分配给该 Worker 的任务
    """
    try:
        from infrastructure.database import get_session
        from infrastructure.database.models import (
            FusionTaskRecord, FusionTaskStatus,
            MergeTaskRecord, MergeTaskStatus,
            FPOTaskRecord, FPOTaskStatus,
            EvaluationTaskRecord, EvaluationTaskStatus
        )
        import json

        session = get_session()
        tasks = []

        # 查找分配给该 Worker 的 Fusion 任务
        fusion_tasks = session.query(FusionTaskRecord).filter(
            FusionTaskRecord.status == FusionTaskStatus.RUNNING
        ).all()

        for task in fusion_tasks:
            metadata = json.loads(task.metadata) if task.metadata else {}
            if metadata.get('worker_id') == worker_id:
                tasks.append({
                    'task_id': task.id,
                    'task_type': 'fusion',
                    'task_name': task.task_name,
                    'status': task.status.value,
                    'config': {
                        'pivot_model_id': task.pivot_model_id,
                        'source_models': json.loads(task.source_models),
                        'parameters': json.loads(task.parameters)
                    }
                })

        # 同样处理 Merge, FPO, Evaluation 任务
        # ...

        session.close()

        return jsonify({
            "success": True,
            "message": "Success",
            "data": tasks
        })

    except Exception as e:
        logger.error(f"Failed to get worker tasks: {e}")
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500
```

### 6. 添加任务完成通知 API

为任务服务添加完成通知端点。

**文件**: `backend/api/routes/fusion_routes.py`

```python
@fusion_bp.route('/<int:task_id>/complete', methods=['POST'])
def complete_fusion_task(task_id):
    """任务完成通知 (由 Worker 调用)"""
    try:
        data = request.get_json()
        success = data.get('success', True)
        error_message = data.get('error_message')

        # 调用服务层完成任务
        task = FusionService.complete_fusion_task(
            task_id=task_id,
            success=success,
            error_message=error_message
        )

        return jsonify({
            "success": True,
            "message": "Task completion recorded",
            "data": task
        })

    except Exception as e:
        logger.error(f"Failed to complete task {task_id}: {e}")
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500
```

## 🔄 完整工作流程

```
1. 用户创建任务
   ↓
2. TaskScheduler 查找可用 Worker
   ↓
3. 分配任务到 Worker (增加 current_tasks)
   ↓
4. 任务状态更新为 RUNNING
   ↓
5. Worker 心跳时获取分配的任务
   ↓
6. Worker 执行任务 (实际训练)
   ↓
7. Worker 上报任务进度 (可选)
   ↓
8. Worker 上报任务完成
   ↓
9. TaskScheduler 释放 Worker 资源 (减少 current_tasks)
   ↓
10. 任务状态更新为 COMPLETED
```

## 📝 集成检查清单

- [ ] 在 `create_*_task` 后添加 `on_*_task_created()` 调用
- [ ] 在任务服务中添加 `complete_*_task()` 方法
- [ ] 在任务完成时调用 `TaskSchedulerService.on_task_complete()`
- [ ] 在任务失败时调用 `TaskSchedulerService.on_task_failed()`
- [ ] 添加 `GET /workers/{id}/tasks` API 端点
- [ ] 添加 `POST /{task_type}/{id}/complete` API 端点
- [ ] 扩展 Worker 客户端支持任务执行
- [ ] 集成实际的训练工具 (fusion_client, mergekit, infifpo)
- [ ] 测试完整流程

## 🎓 最佳实践

### 1. 异步任务执行

使用 Celery 或类似工具异步执行耗时任务:

```python
from celery import Celery

app = Celery('fusion_platform', broker='redis://localhost:6379')

@app.task
def execute_fusion_task(task_id, worker_id):
    """异步执行 Fusion 任务"""
    try:
        # 实际训练逻辑
        result = run_fusion_training(task_id)

        # 通知完成
        TaskSchedulerService.on_task_complete(task_id, 'fusion', worker_id)

    except Exception as e:
        # 通知失败
        TaskSchedulerService.on_task_failed(task_id, 'fusion', worker_id, str(e))
```

### 2. 任务进度上报

实现进度上报机制:

```python
# Worker 客户端
def report_progress(task_id, progress, message):
    """上报任务进度"""
    requests.post(
        f"{self.server_url}/api/dashboard/fusion/{task_id}/progress",
        json={
            "progress": progress,  # 0-100
            "message": message
        }
    )

# 训练循环中
for epoch in range(epochs):
    # 训练...
    progress = (epoch + 1) / epochs * 100
    report_progress(task_id, progress, f"Epoch {epoch + 1}/{epochs}")
```

### 3. 任务日志流式传输

实现实时日志查看:

```python
# Worker 客户端
def stream_log(task_id, log_line):
    """流式传输日志"""
    requests.post(
        f"{self.server_url}/api/dashboard/fusion/{task_id}/logs",
        json={"log": log_line}
    )

# 训练代码
import sys

class LogStreamer:
    def write(self, text):
        stream_log(task_id, text)
        sys.__stdout__.write(text)

sys.stdout = LogStreamer()
```

### 4. 资源预留

支持提前预留 Worker 资源:

```python
# 创建任务时
task = FusionService.create_fusion_task(...)

# 立即预留资源 (标记为 scheduled)
result = TaskSchedulerService.schedule_fusion_task(task.id)

if not result:
    # 资源不足,延迟执行
    task.status = FusionTaskStatus.PENDING
```

## 🚀 下一步

集成完成后:

1. ✅ 测试任务创建和调度
2. ✅ 测试任务执行和完成
3. ✅ 测试资源释放
4. ✅ 测试故障恢复
5. ✅ 监控系统运行

## 📚 参考

- [WORKER_GUIDE.md](WORKER_GUIDE.md) - Worker 系统完整指南
- [QUICK_START.md](QUICK_START.md) - 快速启动指南
- [任务服务源码](application/services/)
- [Worker 服务源码](application/services/worker_service.py)

祝集成顺利! 🎉
