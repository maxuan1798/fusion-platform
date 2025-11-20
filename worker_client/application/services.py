"""
Worker Client 应用服务层
处理业务逻辑和用例编排
"""
from typing import Optional, Dict, Any, List
from worker_client.domain.entities import Task, WorkerNode, TaskType, TaskStatus, WorkerStatus
from worker_client.domain.value_objects import TaskId, WorkerId, GPUType, VRAMSize, TaskProgress
import uuid
from datetime import datetime


class TaskService:
    """任务服务"""

    def __init__(self, task_repository, worker_repository):
        self.task_repository = task_repository
        self.worker_repository = worker_repository

    def create_task(self, task_type: TaskType, config: Dict[str, Any]) -> Task:
        """创建任务用例"""
        task_id = TaskId(str(uuid.uuid4()))

        task = Task(
            id=task_id.value,
            type=task_type,
            status=TaskStatus.PENDING,
            config=config,
            created_at=datetime.now()
        )

        created_task = self.task_repository.save(task)
        return created_task

    def start_task(self, task_id: TaskId, worker_id: WorkerId) -> Task:
        """开始任务用例"""
        task = self.task_repository.get_by_id(task_id)
        if not task:
            raise ValueError(f"Task with id {task_id.value} not found")

        worker = self.worker_repository.get_by_id(worker_id)
        if not worker:
            raise ValueError(f"Worker with id {worker_id.value} not found")

        # 分配任务给工作节点
        worker.assign_task(task)
        task.start()

        self.worker_repository.save(worker)
        updated_task = self.task_repository.save(task)

        return updated_task

    def update_task_progress(self, task_id: TaskId, progress: float) -> Task:
        """更新任务进度用例"""
        task = self.task_repository.get_by_id(task_id)
        if not task:
            raise ValueError(f"Task with id {task_id.value} not found")

        task.update_progress(progress)
        updated_task = self.task_repository.save(task)

        return updated_task

    def complete_task(self, task_id: TaskId, output: str = None) -> Task:
        """完成任务用例"""
        task = self.task_repository.get_by_id(task_id)
        if not task:
            raise ValueError(f"Task with id {task_id.value} not found")

        # 找到执行此任务的工作节点
        worker = self.worker_repository.get_by_task_id(task_id)
        if worker:
            worker.complete_task()
            self.worker_repository.save(worker)

        task.complete(output)
        updated_task = self.task_repository.save(task)

        return updated_task

    def fail_task(self, task_id: TaskId, error: str) -> Task:
        """任务失败用例"""
        task = self.task_repository.get_by_id(task_id)
        if not task:
            raise ValueError(f"Task with id {task_id.value} not found")

        # 找到执行此任务的工作节点
        worker = self.worker_repository.get_by_task_id(task_id)
        if worker:
            worker.complete_task()
            self.worker_repository.save(worker)

        task.fail(error)
        updated_task = self.task_repository.save(task)

        return updated_task


class WorkerService:
    """工作节点服务"""

    def __init__(self, worker_repository):
        self.worker_repository = worker_repository

    def register_worker(self, name: str, gpu_type: str, vram_gb: int, capabilities: List[str]) -> WorkerNode:
        """注册工作节点用例"""
        worker_id = WorkerId(str(uuid.uuid4()))

        worker = WorkerNode(
            id=worker_id.value,
            name=name,
            status=WorkerStatus.IDLE,
            gpu_type=gpu_type,
            vram_gb=vram_gb,
            capabilities=capabilities,
            created_at=datetime.now(),
            last_heartbeat=datetime.now()
        )

        created_worker = self.worker_repository.save(worker)
        return created_worker

    def update_heartbeat(self, worker_id: WorkerId) -> WorkerNode:
        """更新心跳用例"""
        worker = self.worker_repository.get_by_id(worker_id)
        if not worker:
            raise ValueError(f"Worker with id {worker_id.value} not found")

        worker.update_heartbeat()
        updated_worker = self.worker_repository.save(worker)

        return updated_worker

    def find_available_worker(self, required_capabilities: List[str], min_vram_gb: int) -> Optional[WorkerNode]:
        """查找可用工作节点用例"""
        workers = self.worker_repository.get_available_workers()

        for worker in workers:
            # 检查能力
            has_capabilities = all(
                worker.has_capability(capability) for capability in required_capabilities
            )

            # 检查VRAM
            has_vram = worker.get_available_vram() >= min_vram_gb

            if has_capabilities and has_vram:
                return worker

        return None

    def mark_worker_offline(self, worker_id: WorkerId) -> WorkerNode:
        """标记工作节点离线用例"""
        worker = self.worker_repository.get_by_id(worker_id)
        if not worker:
            raise ValueError(f"Worker with id {worker_id.value} not found")

        worker.mark_offline()
        updated_worker = self.worker_repository.save(worker)

        return updated_worker

    def mark_worker_error(self, worker_id: WorkerId) -> WorkerNode:
        """标记工作节点错误用例"""
        worker = self.worker_repository.get_by_id(worker_id)
        if not worker:
            raise ValueError(f"Worker with id {worker_id.value} not found")

        worker.mark_error()
        updated_worker = self.worker_repository.save(worker)

        return updated_worker