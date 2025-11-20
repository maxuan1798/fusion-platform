"""
Worker Client 仓储接口层（Port）
定义领域层的仓储接口
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from .entities import Task, WorkerNode
from .value_objects import TaskId, WorkerId


class ITaskRepository(ABC):
    """任务仓储接口"""

    @abstractmethod
    def save(self, task: Task) -> Task:
        """保存任务"""
        pass

    @abstractmethod
    def get_by_id(self, task_id: TaskId) -> Optional[Task]:
        """根据ID获取任务"""
        pass

    @abstractmethod
    def get_pending_tasks(self) -> List[Task]:
        """获取待处理任务"""
        pass

    @abstractmethod
    def get_running_tasks(self) -> List[Task]:
        """获取运行中任务"""
        pass


class IWorkerRepository(ABC):
    """工作节点仓储接口"""

    @abstractmethod
    def save(self, worker: WorkerNode) -> WorkerNode:
        """保存工作节点"""
        pass

    @abstractmethod
    def get_by_id(self, worker_id: WorkerId) -> Optional[WorkerNode]:
        """根据ID获取工作节点"""
        pass

    @abstractmethod
    def get_by_task_id(self, task_id: TaskId) -> Optional[WorkerNode]:
        """根据任务ID获取工作节点"""
        pass

    @abstractmethod
    def get_available_workers(self) -> List[WorkerNode]:
        """获取可用工作节点"""
        pass

    @abstractmethod
    def get_all_workers(self) -> List[WorkerNode]:
        """获取所有工作节点"""
        pass