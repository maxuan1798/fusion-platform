"""
Merging-EVAL 仓库实现
负责 Merging-EVAL 任务的持久化存储
"""
from typing import List, Optional
from domain.merging_eval_entities import MergingEVALTask


class MergingEVALRepository:
    """Merging-EVAL 仓库接口"""

    # 使用类变量实现单例模式，在开发环境中保持数据持久化
    _instance = None
    _tasks: dict = {}
    _next_id = 1

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        # 不需要重新初始化，使用类变量
        pass

    def create(self, task: MergingEVALTask) -> MergingEVALTask:
        """创建任务"""
        task.id = self._next_id
        self._tasks[task.id] = task
        self._next_id += 1
        return task

    def get_by_id(self, task_id: int) -> Optional[MergingEVALTask]:
        """根据ID获取任务"""
        return self._tasks.get(task_id)

    def list_all(self, status: Optional[str] = None) -> List[MergingEVALTask]:
        """列出所有任务"""
        tasks = list(self._tasks.values())
        if status:
            tasks = [t for t in tasks if t.status == status]
        return tasks

    def update(self, task: MergingEVALTask) -> MergingEVALTask:
        """更新任务"""
        if task.id not in self._tasks:
            raise ValueError(f"Task {task.id} not found")
        self._tasks[task.id] = task
        return task

    def delete(self, task_id: int) -> bool:
        """删除任务"""
        if task_id in self._tasks:
            del self._tasks[task_id]
            return True
        return False