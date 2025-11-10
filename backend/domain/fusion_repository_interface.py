"""
Fusion 仓储接口
定义融合任务的数据访问接口
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from domain.fusion_entities import FusionTask, FusionTaskStatus


class IFusionRepository(ABC):
    """融合任务仓储接口"""

    @abstractmethod
    def create(self, task: FusionTask) -> FusionTask:
        """创建融合任务"""
        pass

    @abstractmethod
    def get_by_id(self, task_id: int) -> Optional[FusionTask]:
        """根据ID获取融合任务"""
        pass

    @abstractmethod
    def list_all(self, skip: int = 0, limit: int = 100) -> List[FusionTask]:
        """获取所有融合任务"""
        pass

    @abstractmethod
    def list_by_status(self, status: FusionTaskStatus, skip: int = 0, limit: int = 100) -> List[FusionTask]:
        """根据状态获取融合任务"""
        pass

    @abstractmethod
    def update(self, task: FusionTask) -> FusionTask:
        """更新融合任务"""
        pass

    @abstractmethod
    def update_status(self, task_id: int, status: FusionTaskStatus) -> FusionTask:
        """更新任务状态"""
        pass

    @abstractmethod
    def update_progress(self, task_id: int, progress: float) -> FusionTask:
        """更新任务进度"""
        pass

    @abstractmethod
    def delete(self, task_id: int) -> bool:
        """删除融合任务"""
        pass

    @abstractmethod
    def exists(self, task_name: str) -> bool:
        """检查任务名称是否存在"""
        pass

    @abstractmethod
    def get_by_mlflow_run_id(self, run_id: str) -> Optional[FusionTask]:
        """根据MLflow运行ID获取任务"""
        pass
