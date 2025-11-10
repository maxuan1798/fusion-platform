"""
Merging-EVAL 服务层
负责处理 Merging-EVAL 项目的业务逻辑
"""
from typing import List, Optional, Dict, Any
from datetime import datetime

from domain.merging_eval_entities import (
    MergingEVALTask,
    MergingEVALParameters,
    MergingEVALMethod,
    GPUSelection
)
from infrastructure.repositories.merging_eval_repository import MergingEVALRepository


class MergingEVALService:
    """Merging-EVAL 应用服务"""

    def __init__(self, repository: Optional[MergingEVALRepository] = None):
        self.repository = repository or MergingEVALRepository()

    def create_merging_eval_task(
        self,
        task_name: str,
        merge_method: str,
        base_model_path: str,
        models_to_merge: List[str],
        output_dir: str,
        scaling_coefficient: float = 0.2,
        use_gpu: bool = True,
        gpu_device: Optional[int] = None
    ) -> MergingEVALTask:
        """创建 Merging-EVAL 融合任务"""

        # 创建参数配置
        parameters = MergingEVALParameters(
            merge_method=MergingEVALMethod(merge_method),
            scaling_coefficient=scaling_coefficient,
            use_gpu=use_gpu,
            gpu_device=gpu_device,
            base_model_path=base_model_path,
            models_to_merge=models_to_merge,
            output_dir=output_dir
        )

        # 创建任务实体
        task = MergingEVALTask(
            task_name=task_name,
            parameters=parameters,
            created_at=datetime.utcnow().isoformat()
        )

        # 验证任务配置
        if not task.validate():
            raise ValueError("Invalid task configuration")

        # 保存到仓库
        return self.repository.create(task)

    def get_task(self, task_id: int) -> Optional[MergingEVALTask]:
        """获取任务详情"""
        return self.repository.get_by_id(task_id)

    def list_tasks(self, status: Optional[str] = None) -> List[MergingEVALTask]:
        """列出任务"""
        return self.repository.list_all(status=status)

    def update_task_status(
        self,
        task_id: int,
        status: str,
        progress: Optional[float] = None,
        error_message: Optional[str] = None
    ) -> Optional[MergingEVALTask]:
        """更新任务状态"""
        task = self.repository.get_by_id(task_id)
        if not task:
            return None

        task.status = status
        if progress is not None:
            task.progress = progress
        if error_message is not None:
            task.error_message = error_message

        return self.repository.update(task)

    def complete_task(
        self,
        task_id: int,
        output_path: str,
        execution_time: float
    ) -> Optional[MergingEVALTask]:
        """标记任务完成"""
        task = self.repository.get_by_id(task_id)
        if not task:
            return None

        task.complete_execution(output_path, execution_time)
        return self.repository.update(task)

    def fail_task(self, task_id: int, error_message: str) -> Optional[MergingEVALTask]:
        """标记任务失败"""
        task = self.repository.get_by_id(task_id)
        if not task:
            return None

        task.fail_execution(error_message)
        return self.repository.update(task)

    def delete_task(self, task_id: int) -> bool:
        """删除任务"""
        return self.repository.delete(task_id)