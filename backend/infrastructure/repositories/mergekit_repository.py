"""
MergeKit 融合任务仓储实现
"""
from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc
import json

from domain.mergekit_entities import MergeTask, SelectedModel, MergeParameters, MergeTaskStatus, MergeMethod, MergeStrategy
from infrastructure.database.models import MergeTaskRecord
from infrastructure.database.connection import SessionLocal


class MergeKitRepository:
    """MergeKit融合任务仓储"""

    def __init__(self, session: Optional[Session] = None):
        self.session = session or SessionLocal()

    def create(self, merge_task: MergeTask) -> MergeTask:
        """创建Merge任务"""
        # 序列化selected_models
        selected_models_json = json.dumps([{
            "model_id": m.model_id,
            "model_name": m.model_name,
            "architecture": m.architecture,
            "parameters": m.parameters,
            "weight": m.weight,
        } for m in merge_task.selected_models])

        # 序列化parameters
        parameters_json = json.dumps({
            "t_value": merge_task.parameters.t_value,
            "prune_threshold": merge_task.parameters.prune_threshold,
            "merge_strategy": merge_task.parameters.merge_strategy.value,
            "drop_rate": merge_task.parameters.drop_rate,
            "rescale_factor": merge_task.parameters.rescale_factor,
            "merge_attention": merge_task.parameters.merge_attention,
            "merge_mlp": merge_task.parameters.merge_mlp,
            "merge_output": merge_task.parameters.merge_output,
            "merge_embedding": merge_task.parameters.merge_embedding,
            "normalize_weights": merge_task.parameters.normalize_weights,
            "gradient_checkpointing": merge_task.parameters.gradient_checkpointing,
            "use_fp16": merge_task.parameters.use_fp16,
        })

        record = MergeTaskRecord(
            task_name=merge_task.task_name,
            selected_models=selected_models_json,
            merge_method=merge_task.merge_method,
            parameters=parameters_json,
            output_model_name=merge_task.output_model_name,
            status=merge_task.status,
            gpu_required=merge_task.gpu_required,
            estimated_duration=merge_task.estimated_duration,
            estimated_size=merge_task.estimated_size,
        )

        self.session.add(record)
        self.session.commit()
        self.session.refresh(record)

        merge_task.id = record.id
        merge_task.created_at = record.created_at
        merge_task.updated_at = record.updated_at

        return merge_task

    def get_by_id(self, task_id: int) -> Optional[MergeTask]:
        """根据ID获取Merge任务"""
        record = self.session.query(MergeTaskRecord).filter(MergeTaskRecord.id == task_id).first()
        if not record:
            return None
        return self._record_to_entity(record)

    def list_all(self, status: Optional[str] = None, limit: int = 100) -> List[MergeTask]:
        """获取Merge任务列表"""
        query = self.session.query(MergeTaskRecord)

        if status:
            query = query.filter(MergeTaskRecord.status == status)

        query = query.order_by(desc(MergeTaskRecord.created_at)).limit(limit)
        records = query.all()
        return [self._record_to_entity(record) for record in records]

    def update(self, merge_task: MergeTask) -> MergeTask:
        """更新Merge任务"""
        record = self.session.query(MergeTaskRecord).filter(MergeTaskRecord.id == merge_task.id).first()
        if not record:
            raise ValueError(f"Merge task with id {merge_task.id} not found")

        record.status = merge_task.status
        record.progress = merge_task.progress
        record.error_message = merge_task.error_message
        record.mlflow_run_id = merge_task.mlflow_run_id
        record.output_model_path = merge_task.output_model_path
        record.logs = merge_task.logs
        record.started_at = merge_task.started_at
        record.completed_at = merge_task.completed_at
        record.updated_at = datetime.utcnow()

        self.session.commit()
        self.session.refresh(record)

        return self._record_to_entity(record)

    def delete(self, task_id: int) -> bool:
        """删除Merge任务"""
        record = self.session.query(MergeTaskRecord).filter(MergeTaskRecord.id == task_id).first()
        if not record:
            return False

        self.session.delete(record)
        self.session.commit()
        return True

    def _record_to_entity(self, record: MergeTaskRecord) -> MergeTask:
        """将数据库记录转换为领域实体"""
        # 解析selected_models
        models_data = json.loads(record.selected_models) if record.selected_models else []
        selected_models = [SelectedModel(**m) for m in models_data]

        # 解析parameters
        params_dict = json.loads(record.parameters) if record.parameters else {}
        parameters = MergeParameters(
            t_value=params_dict.get("t_value", 0.5),
            prune_threshold=params_dict.get("prune_threshold", 0.2),
            merge_strategy=MergeStrategy(params_dict.get("merge_strategy", "mean")),
            drop_rate=params_dict.get("drop_rate", 0.5),
            rescale_factor=params_dict.get("rescale_factor", 1.0),
            merge_attention=params_dict.get("merge_attention", True),
            merge_mlp=params_dict.get("merge_mlp", True),
            merge_output=params_dict.get("merge_output", True),
            merge_embedding=params_dict.get("merge_embedding", True),
            normalize_weights=params_dict.get("normalize_weights", True),
            gradient_checkpointing=params_dict.get("gradient_checkpointing", False),
            use_fp16=params_dict.get("use_fp16", False),
        )

        return MergeTask(
            id=record.id,
            task_name=record.task_name,
            selected_models=selected_models,
            merge_method=MergeMethod(record.merge_method.value) if hasattr(record.merge_method, 'value') else MergeMethod(record.merge_method),
            parameters=parameters,
            output_model_name=record.output_model_name,
            output_model_path=record.output_model_path,
            status=MergeTaskStatus(record.status.value) if hasattr(record.status, 'value') else MergeTaskStatus(record.status),
            progress=record.progress,
            error_message=record.error_message,
            mlflow_run_id=record.mlflow_run_id,
            mlflow_experiment_id=record.mlflow_experiment_id,
            gpu_required=record.gpu_required,
            estimated_duration=record.estimated_duration,
            estimated_size=record.estimated_size,
            logs=record.logs,
            created_at=record.created_at,
            updated_at=record.updated_at,
            started_at=record.started_at,
            completed_at=record.completed_at,
        )
