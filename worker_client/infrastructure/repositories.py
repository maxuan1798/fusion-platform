"""
Worker Client 仓储实现层（Adapter）
实现领域层的仓储接口
"""
from typing import List, Optional
import json
import os
from pathlib import Path
from domain.repository_interface import ITaskRepository, IWorkerRepository
from domain.entities import Task, WorkerNode, TaskStatus, WorkerStatus
from domain.value_objects import TaskId, WorkerId


class FileTaskRepository(ITaskRepository):
    """文件系统任务仓储实现"""

    def __init__(self, data_dir: str = "data/tasks"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def _get_task_path(self, task_id: TaskId) -> Path:
        """获取任务文件路径"""
        return self.data_dir / f"{task_id.value}.json"

    def _task_to_dict(self, task: Task) -> dict:
        """任务转换为字典"""
        return {
            "id": task.id,
            "type": task.type.value,
            "status": task.status.value,
            "config": task.config,
            "created_at": task.created_at.isoformat(),
            "started_at": task.started_at.isoformat() if task.started_at else None,
            "completed_at": task.completed_at.isoformat() if task.completed_at else None,
            "output": task.output,
            "error": task.error,
            "progress": task.progress,
        }

    def _dict_to_task(self, data: dict) -> Task:
        """字典转换为任务"""
        from datetime import datetime
        from domain.entities import TaskType, TaskStatus

        return Task(
            id=data["id"],
            type=TaskType(data["type"]),
            status=TaskStatus(data["status"]),
            config=data["config"],
            created_at=datetime.fromisoformat(data["created_at"]),
            started_at=datetime.fromisoformat(data["started_at"]) if data["started_at"] else None,
            completed_at=datetime.fromisoformat(data["completed_at"]) if data["completed_at"] else None,
            output=data["output"],
            error=data["error"],
            progress=data["progress"],
        )

    def save(self, task: Task) -> Task:
        """保存任务"""
        task_path = self._get_task_path(TaskId(task.id))
        with open(task_path, 'w', encoding='utf-8') as f:
            json.dump(self._task_to_dict(task), f, indent=2, ensure_ascii=False)
        return task

    def get_by_id(self, task_id: TaskId) -> Optional[Task]:
        """根据ID获取任务"""
        task_path = self._get_task_path(task_id)
        if not task_path.exists():
            return None

        with open(task_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return self._dict_to_task(data)

    def get_pending_tasks(self) -> List[Task]:
        """获取待处理任务"""
        tasks = []
        for task_file in self.data_dir.glob("*.json"):
            with open(task_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            task = self._dict_to_task(data)
            if task.status == TaskStatus.PENDING:
                tasks.append(task)
        return tasks

    def get_running_tasks(self) -> List[Task]:
        """获取运行中任务"""
        tasks = []
        for task_file in self.data_dir.glob("*.json"):
            with open(task_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            task = self._dict_to_task(data)
            if task.status == TaskStatus.RUNNING:
                tasks.append(task)
        return tasks


class FileWorkerRepository(IWorkerRepository):
    """文件系统工作节点仓储实现"""

    def __init__(self, data_dir: str = "data/workers"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def _get_worker_path(self, worker_id: WorkerId) -> Path:
        """获取工作节点文件路径"""
        return self.data_dir / f"{worker_id.value}.json"

    def _worker_to_dict(self, worker: WorkerNode) -> dict:
        """工作节点转换为字典"""
        return {
            "id": worker.id,
            "name": worker.name,
            "status": worker.status.value,
            "gpu_type": worker.gpu_type,
            "vram_gb": worker.vram_gb,
            "capabilities": worker.capabilities,
            "current_task": worker.current_task.id if worker.current_task else None,
            "last_heartbeat": worker.last_heartbeat.isoformat(),
            "created_at": worker.created_at.isoformat(),
        }

    def _dict_to_worker(self, data: dict, task_repository: ITaskRepository) -> WorkerNode:
        """字典转换为工作节点"""
        from datetime import datetime
        from domain.entities import WorkerStatus

        current_task = None
        if data["current_task"]:
            current_task = task_repository.get_by_id(TaskId(data["current_task"]))

        return WorkerNode(
            id=data["id"],
            name=data["name"],
            status=WorkerStatus(data["status"]),
            gpu_type=data["gpu_type"],
            vram_gb=data["vram_gb"],
            capabilities=data["capabilities"],
            current_task=current_task,
            last_heartbeat=datetime.fromisoformat(data["last_heartbeat"]),
            created_at=datetime.fromisoformat(data["created_at"]),
        )

    def __init__(self, data_dir: str = "data/workers", task_repository: ITaskRepository = None):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.task_repository = task_repository

    def save(self, worker: WorkerNode) -> WorkerNode:
        """保存工作节点"""
        worker_path = self._get_worker_path(WorkerId(worker.id))
        with open(worker_path, 'w', encoding='utf-8') as f:
            json.dump(self._worker_to_dict(worker), f, indent=2, ensure_ascii=False)
        return worker

    def get_by_id(self, worker_id: WorkerId) -> Optional[WorkerNode]:
        """根据ID获取工作节点"""
        worker_path = self._get_worker_path(worker_id)
        if not worker_path.exists():
            return None

        with open(worker_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return self._dict_to_worker(data, self.task_repository)

    def get_by_task_id(self, task_id: TaskId) -> Optional[WorkerNode]:
        """根据任务ID获取工作节点"""
        for worker_file in self.data_dir.glob("*.json"):
            with open(worker_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if data["current_task"] == task_id.value:
                return self._dict_to_worker(data, self.task_repository)
        return None

    def get_available_workers(self) -> List[WorkerNode]:
        """获取可用工作节点"""
        workers = []
        for worker_file in self.data_dir.glob("*.json"):
            with open(worker_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            worker = self._dict_to_worker(data, self.task_repository)
            if worker.status == WorkerStatus.IDLE:
                workers.append(worker)
        return workers

    def get_all_workers(self) -> List[WorkerNode]:
        """获取所有工作节点"""
        workers = []
        for worker_file in self.data_dir.glob("*.json"):
            with open(worker_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            workers.append(self._dict_to_worker(data, self.task_repository))
        return workers