"""
Evaluation Repository Implementation (Adapter)

SQLAlchemy implementation of evaluation repository interface.
"""

from typing import List, Optional
import json
from sqlalchemy.orm import Session
from sqlalchemy import desc

from ...domain.evaluation_entities import (
    EvaluationTask,
    EvaluationStatus,
    EvaluationMode,
    EvaluationResults,
)
from ...domain.evaluation_repository_interface import EvaluationRepositoryInterface
from ..database.models import EvaluationTaskRecord, EvaluationTaskStatus, EvaluationMode as DBEvaluationMode


class EvaluationRepository(EvaluationRepositoryInterface):
    """SQLAlchemy implementation of evaluation repository"""

    def __init__(self, session: Session):
        self.session = session

    def _to_domain(self, record: EvaluationTaskRecord) -> EvaluationTask:
        """Convert database record to domain entity"""
        results = None
        if record.results:
            results_data = json.loads(record.results)
            results = EvaluationResults(
                overall_score=results_data.get("overall_score", 0.0),
                dimension_scores=results_data.get("dimension_scores", {}),
                detailed_results=results_data.get("detailed_results", {})
            )

        return EvaluationTask(
            id=record.id,
            task_name=record.task_name,
            model_id=record.model_id,
            model_name=record.model_name,
            selected_dimensions=json.loads(record.selected_dimensions),
            eval_mode=EvaluationMode(record.eval_mode.value),
            gpu_config=record.gpu_config,
            status=EvaluationStatus(record.status.value),
            progress=int(record.progress),
            results=results,
            mlflow_run_id=record.mlflow_run_id,
            mlflow_experiment_id=record.mlflow_experiment_id,
            logs=record.logs or "",
            error_message=record.error_message,
            estimated_duration=record.estimated_duration,
            created_at=record.created_at,
            updated_at=record.updated_at,
            started_at=record.started_at,
            completed_at=record.completed_at,
        )

    def _to_record(self, task: EvaluationTask) -> EvaluationTaskRecord:
        """Convert domain entity to database record"""
        results_json = None
        if task.results:
            results_json = json.dumps({
                "overall_score": task.results.overall_score,
                "dimension_scores": task.results.dimension_scores,
                "detailed_results": task.results.detailed_results,
            })

        record = EvaluationTaskRecord(
            task_name=task.task_name,
            model_id=task.model_id,
            model_name=task.model_name,
            selected_dimensions=json.dumps(task.selected_dimensions),
            eval_mode=DBEvaluationMode(task.eval_mode.value),
            gpu_config=task.gpu_config,
            status=EvaluationTaskStatus(task.status.value),
            progress=task.progress,
            results=results_json,
            overall_score=task.results.overall_score if task.results else None,
            mlflow_run_id=task.mlflow_run_id,
            mlflow_experiment_id=task.mlflow_experiment_id,
            logs=task.logs,
            error_message=task.error_message,
            estimated_duration=task.estimated_duration,
        )

        if task.id:
            record.id = task.id
        if task.started_at:
            record.started_at = task.started_at
        if task.completed_at:
            record.completed_at = task.completed_at

        return record

    def create(self, task: EvaluationTask) -> EvaluationTask:
        """Create a new evaluation task"""
        if self.exists(task.task_name):
            raise ValueError(f"Evaluation task with name '{task.task_name}' already exists")

        record = self._to_record(task)
        self.session.add(record)
        self.session.commit()
        self.session.refresh(record)

        return self._to_domain(record)

    def get_by_id(self, task_id: int) -> Optional[EvaluationTask]:
        """Get evaluation task by ID"""
        record = self.session.query(EvaluationTaskRecord).filter(
            EvaluationTaskRecord.id == task_id
        ).first()

        return self._to_domain(record) if record else None

    def get_by_task_name(self, task_name: str) -> Optional[EvaluationTask]:
        """Get evaluation task by task name"""
        record = self.session.query(EvaluationTaskRecord).filter(
            EvaluationTaskRecord.task_name == task_name
        ).first()

        return self._to_domain(record) if record else None

    def list_all(self, skip: int = 0, limit: int = 100) -> List[EvaluationTask]:
        """List all evaluation tasks with pagination"""
        records = self.session.query(EvaluationTaskRecord).order_by(
            desc(EvaluationTaskRecord.created_at)
        ).offset(skip).limit(limit).all()

        return [self._to_domain(record) for record in records]

    def list_by_status(self, status: EvaluationStatus, skip: int = 0, limit: int = 100) -> List[EvaluationTask]:
        """List evaluation tasks by status"""
        db_status = EvaluationTaskStatus(status.value)
        records = self.session.query(EvaluationTaskRecord).filter(
            EvaluationTaskRecord.status == db_status
        ).order_by(desc(EvaluationTaskRecord.created_at)).offset(skip).limit(limit).all()

        return [self._to_domain(record) for record in records]

    def list_by_model_id(self, model_id: int, skip: int = 0, limit: int = 100) -> List[EvaluationTask]:
        """List evaluation tasks by model ID"""
        records = self.session.query(EvaluationTaskRecord).filter(
            EvaluationTaskRecord.model_id == model_id
        ).order_by(desc(EvaluationTaskRecord.created_at)).offset(skip).limit(limit).all()

        return [self._to_domain(record) for record in records]

    def update(self, task: EvaluationTask) -> EvaluationTask:
        """Update an existing evaluation task"""
        if not task.id:
            raise ValueError("Task ID is required for update")

        record = self.session.query(EvaluationTaskRecord).filter(
            EvaluationTaskRecord.id == task.id
        ).first()

        if not record:
            raise ValueError(f"Evaluation task with ID {task.id} not found")

        # Update fields
        record.status = EvaluationTaskStatus(task.status.value)
        record.progress = task.progress
        record.logs = task.logs
        record.error_message = task.error_message
        record.mlflow_run_id = task.mlflow_run_id
        record.mlflow_experiment_id = task.mlflow_experiment_id
        record.started_at = task.started_at
        record.completed_at = task.completed_at

        if task.results:
            record.results = json.dumps({
                "overall_score": task.results.overall_score,
                "dimension_scores": task.results.dimension_scores,
                "detailed_results": task.results.detailed_results,
            })
            record.overall_score = task.results.overall_score

        self.session.commit()
        self.session.refresh(record)

        return self._to_domain(record)

    def delete(self, task_id: int) -> bool:
        """Delete an evaluation task"""
        record = self.session.query(EvaluationTaskRecord).filter(
            EvaluationTaskRecord.id == task_id
        ).first()

        if not record:
            return False

        if record.status == EvaluationTaskStatus.RUNNING:
            raise ValueError("Cannot delete a running evaluation task")

        self.session.delete(record)
        self.session.commit()

        return True

    def exists(self, task_name: str) -> bool:
        """Check if a task with given name exists"""
        count = self.session.query(EvaluationTaskRecord).filter(
            EvaluationTaskRecord.task_name == task_name
        ).count()

        return count > 0

    def get_by_mlflow_run_id(self, mlflow_run_id: str) -> Optional[EvaluationTask]:
        """Get evaluation task by MLflow run ID"""
        record = self.session.query(EvaluationTaskRecord).filter(
            EvaluationTaskRecord.mlflow_run_id == mlflow_run_id
        ).first()

        return self._to_domain(record) if record else None
