"""
Fusion 应用服务层
处理融合任务的业务逻辑
"""
from typing import List, Optional, Dict, Any
from domain.fusion_entities import FusionTask, FusionTaskStatus, SourceModelConfig, FusionParameters
from domain.fusion_repository_interface import IFusionRepository
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class FusionService:
    """融合任务服务"""

    def __init__(self, repository: IFusionRepository, worker_repository=None):
        self.repository = repository
        self.worker_repository = worker_repository

    def create_fusion_task(
        self,
        task_name: str,
        pivot_model_id: int,
        pivot_model_name: str,
        source_models: List[Dict[str, Any]],
        fusion_strategy: str,
        dataset_id: str,
        dataset_name: str,
        parameters: Dict[str, Any],
    ) -> FusionTask:
        """创建融合任务"""
        # 检查任务名称是否已存在
        if self.repository.exists(task_name):
            raise ValueError(f"Task name '{task_name}' already exists")

        # 转换源模型配置
        source_model_configs = [
            SourceModelConfig(
                model_id=sm["model_id"],
                model_name=sm["model_name"],
                domain=sm["domain"],
                weight=sm.get("weight", 1.0),
            )
            for sm in source_models
        ]

        # 转换融合参数
        fusion_params = FusionParameters(
            learning_rate=parameters.get("learning_rate", 2e-5),
            epochs=parameters.get("epochs", 3),
            batch_size=parameters.get("batch_size", 8),
            gradient_accumulation_steps=parameters.get("gradient_accumulation_steps", 4),
            sample_ratio=parameters.get("sample_ratio", 1.0),
            max_length=parameters.get("max_length", 2048),
            top_k=parameters.get("top_k", 10),
            logits_normalize=parameters.get("logits_normalize", False),
            offline_teacher=parameters.get("offline_teacher", False),
            temperature=parameters.get("temperature", 1.0),
            distill_weight=parameters.get("distill_weight", 0.5),
        )

        # 创建融合任务
        from domain.fusion_entities import FusionStrategy

        task = FusionTask(
            task_name=task_name,
            pivot_model_id=pivot_model_id,
            pivot_model_name=pivot_model_name,
            source_models=source_model_configs,
            fusion_strategy=FusionStrategy(fusion_strategy),
            dataset_id=dataset_id,
            dataset_name=dataset_name,
            parameters=fusion_params,
            status=FusionTaskStatus.PENDING,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )

        return self.repository.create(task)

    def get_task(self, task_id: int) -> Optional[FusionTask]:
        """获取融合任务"""
        return self.repository.get_by_id(task_id)

    def list_tasks(self, skip: int = 0, limit: int = 100) -> List[FusionTask]:
        """获取所有融合任务"""
        return self.repository.list_all(skip, limit)

    def list_tasks_by_status(self, status: str, skip: int = 0, limit: int = 100) -> List[FusionTask]:
        """根据状态获取融合任务"""
        task_status = FusionTaskStatus(status)
        return self.repository.list_by_status(task_status, skip, limit)

    def start_fusion_task(self, task_id: int) -> FusionTask:
        """
        启动融合任务

        预留接口：这里会调用 fusion_client 触发 MLflow 融合任务
        TODO: 集成 fusion_client
        """
        task = self.repository.get_by_id(task_id)
        if not task:
            raise ValueError(f"Task with id {task_id} not found")

        if task.status != FusionTaskStatus.PENDING:
            raise ValueError(f"Task {task_id} is not in pending status")

        # 更新任务状态为运行中
        task = self.repository.update_status(task_id, FusionTaskStatus.RUNNING)

        # 实际的任务分发由 TaskDistributionService 处理
        # 这里只负责状态管理

        logger.info(f"Fusion task {task_id} started (fusion_client integration pending)")
        return task

    def update_task_progress(self, task_id: int, progress: float, logs: str = "") -> FusionTask:
        """更新任务进度"""
        task = self.repository.get_by_id(task_id)
        if not task:
            raise ValueError(f"Task with id {task_id} not found")

        task = self.repository.update_progress(task_id, progress)

        if logs:
            task.logs = (task.logs or "") + "\n" + logs
            task = self.repository.update(task)

        return task

    def complete_task(self, task_id: int, output_model_path: str, metrics: Dict[str, Any]) -> FusionTask:
        """完成融合任务"""
        task = self.repository.get_by_id(task_id)
        if not task:
            raise ValueError(f"Task with id {task_id} not found")

        task.output_model_path = output_model_path
        task.metrics = metrics
        task.progress = 100.0

        task = self.repository.update(task)
        task = self.repository.update_status(task_id, FusionTaskStatus.COMPLETED)

        logger.info(f"Fusion task {task_id} completed")
        return task

    def fail_task(self, task_id: int, error_message: str) -> FusionTask:
        """标记任务为失败"""
        task = self.repository.get_by_id(task_id)
        if not task:
            raise ValueError(f"Task with id {task_id} not found")

        task.error_message = error_message
        task = self.repository.update(task)
        task = self.repository.update_status(task_id, FusionTaskStatus.FAILED)

        logger.error(f"Fusion task {task_id} failed: {error_message}")
        return task

    def cancel_task(self, task_id: int) -> FusionTask:
        """取消融合任务"""
        task = self.repository.get_by_id(task_id)
        if not task:
            raise ValueError(f"Task with id {task_id} not found")

        if task.status in [FusionTaskStatus.COMPLETED, FusionTaskStatus.FAILED]:
            raise ValueError(f"Cannot cancel task {task_id} in {task.status.value} status")

        # TODO: 调用 fusion_client 取消 MLflow 任务
        # if task.mlflow_run_id:
        #     from fusion_client import FusionClient
        #     client = FusionClient()
        #     client.cancel_run(task.mlflow_run_id)

        task = self.repository.update_status(task_id, FusionTaskStatus.CANCELLED)
        logger.info(f"Fusion task {task_id} cancelled")
        return task

    def delete_task(self, task_id: int) -> bool:
        """删除融合任务"""
        task = self.repository.get_by_id(task_id)
        if not task:
            raise ValueError(f"Task with id {task_id} not found")

        if task.status == FusionTaskStatus.RUNNING:
            raise ValueError(f"Cannot delete running task {task_id}")

        return self.repository.delete(task_id)

    def get_task_logs(self, task_id: int) -> str:
        """获取任务日志"""
        task = self.repository.get_by_id(task_id)
        if not task:
            raise ValueError(f"Task with id {task_id} not found")

        return task.logs or ""

    def get_task_metrics(self, task_id: int) -> Dict[str, Any]:
        """获取任务指标"""
        task = self.repository.get_by_id(task_id)
        if not task:
            raise ValueError(f"Task with id {task_id} not found")

        return task.metrics or {}
