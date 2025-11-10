"""
InfiFPO 偏好优化任务仓储实现
"""
from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc
import json

from domain.infifpo_entities import FPOTask, FPOParameters, FPOTaskStatus, ReferenceMode, PreferenceDatasetType
from infrastructure.database.models import FPOTaskRecord
from infrastructure.database.connection import SessionLocal


class InfiFPORepository:
    """InfiFPO偏好优化任务仓储"""

    def __init__(self, session: Optional[Session] = None):
        self.session = session or SessionLocal()

    def create(self, fpo_task: FPOTask) -> FPOTask:
        """创建FPO任务"""
        # 序列化参数
        parameters_json = json.dumps({
            "beta": fpo_task.parameters.beta,
            "learning_rate": fpo_task.parameters.learning_rate,
            "epochs": fpo_task.parameters.epochs,
            "batch_size": fpo_task.parameters.batch_size,
            "length_normalize": fpo_task.parameters.length_normalize,
            "prob_clipping": fpo_task.parameters.prob_clipping,
            "max_margin_fusion": fpo_task.parameters.max_margin_fusion,
            "val_ratio": fpo_task.parameters.val_ratio,
            "patience": fpo_task.parameters.patience,
            "data_size": fpo_task.parameters.data_size,
            "task_filters": fpo_task.parameters.task_filters,
        })

        # 序列化参考模型配置
        reference_config_json = json.dumps(fpo_task.reference_model_config) if fpo_task.reference_model_config else None

        # 序列化预期效果
        expected_improvement_json = json.dumps(fpo_task.expected_improvement) if fpo_task.expected_improvement else None

        record = FPOTaskRecord(
            task_name=fpo_task.task_name,
            sft_model_id=fpo_task.sft_model_id,
            sft_model_name=fpo_task.sft_model_name,
            reference_mode=fpo_task.reference_mode,
            reference_model_config=reference_config_json,
            preference_dataset=fpo_task.preference_dataset,
            dataset_name=fpo_task.dataset_name,
            dataset_size=fpo_task.dataset_size,
            custom_dataset_path=fpo_task.custom_dataset_path,
            parameters=parameters_json,
            status=fpo_task.status,
            progress=fpo_task.progress,
            gpu_config=fpo_task.gpu_config,
            estimated_duration=fpo_task.estimated_duration,
            expected_improvement=expected_improvement_json,
        )

        self.session.add(record)
        self.session.commit()
        self.session.refresh(record)

        fpo_task.id = record.id
        fpo_task.created_at = record.created_at
        fpo_task.updated_at = record.updated_at

        return fpo_task

    def get_by_id(self, task_id: int) -> Optional[FPOTask]:
        """根据ID获取FPO任务"""
        record = self.session.query(FPOTaskRecord).filter(FPOTaskRecord.id == task_id).first()
        if not record:
            return None
        return self._record_to_entity(record)

    def get_by_name(self, task_name: str) -> Optional[FPOTask]:
        """根据名称获取FPO任务"""
        record = self.session.query(FPOTaskRecord).filter(FPOTaskRecord.task_name == task_name).first()
        if not record:
            return None
        return self._record_to_entity(record)

    def list_all(self, status: Optional[str] = None, limit: int = 100, offset: int = 0) -> List[FPOTask]:
        """获取FPO任务列表"""
        query = self.session.query(FPOTaskRecord)

        if status:
            query = query.filter(FPOTaskRecord.status == status)

        query = query.order_by(desc(FPOTaskRecord.created_at)).limit(limit).offset(offset)

        records = query.all()
        return [self._record_to_entity(record) for record in records]

    def update(self, fpo_task: FPOTask) -> FPOTask:
        """更新FPO任务"""
        record = self.session.query(FPOTaskRecord).filter(FPOTaskRecord.id == fpo_task.id).first()
        if not record:
            raise ValueError(f"FPO task with id {fpo_task.id} not found")

        # 更新字段
        record.task_name = fpo_task.task_name
        record.status = fpo_task.status
        record.progress = fpo_task.progress
        record.error_message = fpo_task.error_message
        record.mlflow_run_id = fpo_task.mlflow_run_id
        record.mlflow_experiment_id = fpo_task.mlflow_experiment_id
        record.output_model_name = fpo_task.output_model_name
        record.output_model_path = fpo_task.output_model_path
        record.logs = fpo_task.logs
        record.started_at = fpo_task.started_at
        record.completed_at = fpo_task.completed_at
        record.updated_at = datetime.utcnow()

        # 更新metrics
        if fpo_task.metrics:
            record.metrics = json.dumps(fpo_task.metrics)

        self.session.commit()
        self.session.refresh(record)

        return self._record_to_entity(record)

    def delete(self, task_id: int) -> bool:
        """删除FPO任务"""
        record = self.session.query(FPOTaskRecord).filter(FPOTaskRecord.id == task_id).first()
        if not record:
            return False

        self.session.delete(record)
        self.session.commit()
        return True

    def _record_to_entity(self, record: FPOTaskRecord) -> FPOTask:
        """将数据库记录转换为领域实体"""
        # 解析参数
        params_dict = json.loads(record.parameters) if record.parameters else {}
        parameters = FPOParameters(
            beta=params_dict.get("beta", 2.5),
            learning_rate=params_dict.get("learning_rate", 1e-7),
            epochs=params_dict.get("epochs", 1),
            batch_size=params_dict.get("batch_size", 4),
            length_normalize=params_dict.get("length_normalize", False),
            prob_clipping=params_dict.get("prob_clipping", False),
            max_margin_fusion=params_dict.get("max_margin_fusion", False),
            val_ratio=params_dict.get("val_ratio", 0.1),
            patience=params_dict.get("patience", 3),
            data_size=params_dict.get("data_size", 1.0),
            task_filters=params_dict.get("task_filters", []),
        )

        # 解析reference_model_config
        reference_config = json.loads(record.reference_model_config) if record.reference_model_config else None

        # 解析metrics
        metrics = json.loads(record.metrics) if record.metrics else {}

        # 解析expected_improvement
        expected_improvement = json.loads(record.expected_improvement) if record.expected_improvement else {}

        return FPOTask(
            id=record.id,
            task_name=record.task_name,
            sft_model_id=record.sft_model_id,
            sft_model_name=record.sft_model_name,
            reference_mode=ReferenceMode(record.reference_mode.value) if hasattr(record.reference_mode, 'value') else ReferenceMode(record.reference_mode),
            reference_model_config=reference_config,
            preference_dataset=PreferenceDatasetType(record.preference_dataset.value) if hasattr(record.preference_dataset, 'value') else PreferenceDatasetType(record.preference_dataset),
            dataset_name=record.dataset_name,
            dataset_size=record.dataset_size,
            custom_dataset_path=record.custom_dataset_path,
            parameters=parameters,
            status=FPOTaskStatus(record.status.value) if hasattr(record.status, 'value') else FPOTaskStatus(record.status),
            progress=record.progress,
            error_message=record.error_message,
            mlflow_run_id=record.mlflow_run_id,
            mlflow_experiment_id=record.mlflow_experiment_id,
            output_model_name=record.output_model_name,
            output_model_path=record.output_model_path,
            metrics=metrics,
            expected_improvement=expected_improvement,
            gpu_config=record.gpu_config,
            estimated_duration=record.estimated_duration,
            logs=record.logs,
            created_at=record.created_at,
            updated_at=record.updated_at,
            started_at=record.started_at,
            completed_at=record.completed_at,
        )
