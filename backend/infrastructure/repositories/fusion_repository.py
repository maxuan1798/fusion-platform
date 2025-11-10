"""
Fusion 仓储实现层（Adapter）
实现融合任务的数据访问
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from domain.fusion_repository_interface import IFusionRepository
from domain.fusion_entities import (
    FusionTask,
    FusionTaskStatus,
    FusionStrategy,
    SourceModelConfig,
    FusionParameters,
)
from infrastructure.database.models import (
    FusionTaskRecord,
    FusionTaskStatus as DBFusionTaskStatus,
    FusionStrategy as DBFusionStrategy,
)
from datetime import datetime
import json


class FusionRepository(IFusionRepository):
    """融合任务仓储实现"""

    def __init__(self, session: Session):
        self.session = session

    def _to_entity(self, record: FusionTaskRecord) -> FusionTask:
        """将数据库记录转换为领域实体"""
        source_models_data = json.loads(record.source_models) if record.source_models else []
        source_models = [
            SourceModelConfig(
                model_id=sm["model_id"],
                model_name=sm["model_name"],
                domain=sm["domain"],
                weight=sm["weight"],
            )
            for sm in source_models_data
        ]

        parameters_data = json.loads(record.parameters) if record.parameters else {}
        parameters = FusionParameters(
            learning_rate=parameters_data.get("learning_rate", 2e-5),
            epochs=parameters_data.get("epochs", 3),
            batch_size=parameters_data.get("batch_size", 8),
            gradient_accumulation_steps=parameters_data.get("gradient_accumulation_steps", 4),
            sample_ratio=parameters_data.get("sample_ratio", 1.0),
            max_length=parameters_data.get("max_length", 2048),
            top_k=parameters_data.get("top_k", 10),
            logits_normalize=parameters_data.get("logits_normalize", False),
            offline_teacher=parameters_data.get("offline_teacher", False),
            temperature=parameters_data.get("temperature", 1.0),
            distill_weight=parameters_data.get("distill_weight", 0.5),
        )

        metrics = json.loads(record.metrics) if record.metrics else {}

        return FusionTask(
            id=record.id,
            task_name=record.task_name,
            pivot_model_id=record.pivot_model_id,
            pivot_model_name=record.pivot_model_name,
            source_models=source_models,
            fusion_strategy=FusionStrategy(record.fusion_strategy.value),
            dataset_id=record.dataset_id,
            dataset_name=record.dataset_name,
            parameters=parameters,
            status=FusionTaskStatus(record.status.value),
            progress=record.progress,
            mlflow_run_id=record.mlflow_run_id,
            mlflow_experiment_id=record.mlflow_experiment_id,
            output_model_path=record.output_model_path,
            metrics=metrics,
            logs=record.logs or "",
            error_message=record.error_message,
            created_at=record.created_at,
            updated_at=record.updated_at,
            started_at=record.started_at,
            completed_at=record.completed_at,
            gpu_config=record.gpu_config,
            estimated_duration=record.estimated_duration,
            storage_required=record.storage_required,
        )

    def _to_record(self, task: FusionTask) -> FusionTaskRecord:
        """将领域实体转换为数据库记录"""
        source_models_json = json.dumps(
            [
                {
                    "model_id": sm.model_id,
                    "model_name": sm.model_name,
                    "domain": sm.domain,
                    "weight": sm.weight,
                }
                for sm in task.source_models
            ]
        )

        parameters_json = json.dumps(
            {
                "learning_rate": task.parameters.learning_rate,
                "epochs": task.parameters.epochs,
                "batch_size": task.parameters.batch_size,
                "gradient_accumulation_steps": task.parameters.gradient_accumulation_steps,
                "sample_ratio": task.parameters.sample_ratio,
                "max_length": task.parameters.max_length,
                "top_k": task.parameters.top_k,
                "logits_normalize": task.parameters.logits_normalize,
                "offline_teacher": task.parameters.offline_teacher,
                "temperature": task.parameters.temperature,
                "distill_weight": task.parameters.distill_weight,
            }
        )

        metrics_json = json.dumps(task.metrics) if task.metrics else None

        return FusionTaskRecord(
            id=task.id,
            task_name=task.task_name,
            pivot_model_id=task.pivot_model_id,
            pivot_model_name=task.pivot_model_name,
            source_models=source_models_json,
            fusion_strategy=DBFusionStrategy(task.fusion_strategy.value),
            dataset_id=task.dataset_id,
            dataset_name=task.dataset_name,
            parameters=parameters_json,
            status=DBFusionTaskStatus(task.status.value),
            progress=task.progress,
            mlflow_run_id=task.mlflow_run_id,
            mlflow_experiment_id=task.mlflow_experiment_id,
            output_model_path=task.output_model_path,
            metrics=metrics_json,
            logs=task.logs,
            error_message=task.error_message,
            created_at=task.created_at,
            updated_at=task.updated_at,
            started_at=task.started_at,
            completed_at=task.completed_at,
            gpu_config=task.gpu_config,
            estimated_duration=task.estimated_duration,
            storage_required=task.storage_required,
        )

    def create(self, task: FusionTask) -> FusionTask:
        """创建融合任务"""
        record = self._to_record(task)
        self.session.add(record)
        self.session.flush()
        return self._to_entity(record)

    def get_by_id(self, task_id: int) -> Optional[FusionTask]:
        """根据ID获取融合任务"""
        record = self.session.query(FusionTaskRecord).filter(FusionTaskRecord.id == task_id).first()
        return self._to_entity(record) if record else None

    def list_all(self, skip: int = 0, limit: int = 100) -> List[FusionTask]:
        """获取所有融合任务"""
        records = (
            self.session.query(FusionTaskRecord)
            .order_by(FusionTaskRecord.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
        return [self._to_entity(record) for record in records]

    def list_by_status(self, status: FusionTaskStatus, skip: int = 0, limit: int = 100) -> List[FusionTask]:
        """根据状态获取融合任务"""
        db_status = DBFusionTaskStatus(status.value)
        records = (
            self.session.query(FusionTaskRecord)
            .filter(FusionTaskRecord.status == db_status)
            .order_by(FusionTaskRecord.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
        return [self._to_entity(record) for record in records]

    def update(self, task: FusionTask) -> FusionTask:
        """更新融合任务"""
        record = self.session.query(FusionTaskRecord).filter(FusionTaskRecord.id == task.id).first()
        if not record:
            raise ValueError(f"Task with id {task.id} not found")

        # 更新字段
        updated_record = self._to_record(task)
        for key, value in updated_record.__dict__.items():
            if key not in ["_sa_instance_state", "id", "created_at"]:
                setattr(record, key, value)

        record.updated_at = datetime.utcnow()
        self.session.flush()
        return self._to_entity(record)

    def update_status(self, task_id: int, status: FusionTaskStatus) -> FusionTask:
        """更新任务状态"""
        record = self.session.query(FusionTaskRecord).filter(FusionTaskRecord.id == task_id).first()
        if not record:
            raise ValueError(f"Task with id {task_id} not found")

        record.status = DBFusionTaskStatus(status.value)
        record.updated_at = datetime.utcnow()

        if status == FusionTaskStatus.RUNNING and not record.started_at:
            record.started_at = datetime.utcnow()
        elif status in [FusionTaskStatus.COMPLETED, FusionTaskStatus.FAILED, FusionTaskStatus.CANCELLED]:
            if not record.completed_at:
                record.completed_at = datetime.utcnow()

        self.session.flush()
        return self._to_entity(record)

    def update_progress(self, task_id: int, progress: float) -> FusionTask:
        """更新任务进度"""
        record = self.session.query(FusionTaskRecord).filter(FusionTaskRecord.id == task_id).first()
        if not record:
            raise ValueError(f"Task with id {task_id} not found")

        record.progress = progress
        record.updated_at = datetime.utcnow()
        self.session.flush()
        return self._to_entity(record)

    def delete(self, task_id: int) -> bool:
        """删除融合任务"""
        record = self.session.query(FusionTaskRecord).filter(FusionTaskRecord.id == task_id).first()
        if record:
            self.session.delete(record)
            self.session.flush()
            return True
        return False

    def exists(self, task_name: str) -> bool:
        """检查任务名称是否存在"""
        return self.session.query(FusionTaskRecord).filter(FusionTaskRecord.task_name == task_name).first() is not None

    def get_by_mlflow_run_id(self, run_id: str) -> Optional[FusionTask]:
        """根据MLflow运行ID获取任务"""
        record = self.session.query(FusionTaskRecord).filter(FusionTaskRecord.mlflow_run_id == run_id).first()
        return self._to_entity(record) if record else None
