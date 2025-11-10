"""
Evaluation Repository Interface (Port)

Defines the contract for evaluation task persistence following Hexagonal Architecture.
"""

from abc import ABC, abstractmethod
from typing import List, Optional
from .evaluation_entities import EvaluationTask, EvaluationStatus


class EvaluationRepositoryInterface(ABC):
    """Repository interface for evaluation task persistence"""

    @abstractmethod
    def create(self, task: EvaluationTask) -> EvaluationTask:
        """
        Create a new evaluation task

        Args:
            task: EvaluationTask entity to create

        Returns:
            EvaluationTask with assigned ID

        Raises:
            ValueError: If task with same name already exists
        """
        pass

    @abstractmethod
    def get_by_id(self, task_id: int) -> Optional[EvaluationTask]:
        """
        Get evaluation task by ID

        Args:
            task_id: Task ID

        Returns:
            EvaluationTask if found, None otherwise
        """
        pass

    @abstractmethod
    def get_by_task_name(self, task_name: str) -> Optional[EvaluationTask]:
        """
        Get evaluation task by task name

        Args:
            task_name: Task name

        Returns:
            EvaluationTask if found, None otherwise
        """
        pass

    @abstractmethod
    def list_all(self, skip: int = 0, limit: int = 100) -> List[EvaluationTask]:
        """
        List all evaluation tasks with pagination

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of EvaluationTask entities
        """
        pass

    @abstractmethod
    def list_by_status(self, status: EvaluationStatus, skip: int = 0, limit: int = 100) -> List[EvaluationTask]:
        """
        List evaluation tasks by status

        Args:
            status: Task status to filter by
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of EvaluationTask entities with specified status
        """
        pass

    @abstractmethod
    def list_by_model_id(self, model_id: int, skip: int = 0, limit: int = 100) -> List[EvaluationTask]:
        """
        List evaluation tasks by model ID

        Args:
            model_id: Model ID to filter by
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of EvaluationTask entities for the specified model
        """
        pass

    @abstractmethod
    def update(self, task: EvaluationTask) -> EvaluationTask:
        """
        Update an existing evaluation task

        Args:
            task: EvaluationTask entity with updated data

        Returns:
            Updated EvaluationTask

        Raises:
            ValueError: If task does not exist
        """
        pass

    @abstractmethod
    def delete(self, task_id: int) -> bool:
        """
        Delete an evaluation task

        Args:
            task_id: Task ID to delete

        Returns:
            True if deleted successfully, False if not found

        Raises:
            ValueError: If task is in running status
        """
        pass

    @abstractmethod
    def exists(self, task_name: str) -> bool:
        """
        Check if a task with given name exists

        Args:
            task_name: Task name to check

        Returns:
            True if exists, False otherwise
        """
        pass

    @abstractmethod
    def get_by_mlflow_run_id(self, mlflow_run_id: str) -> Optional[EvaluationTask]:
        """
        Get evaluation task by MLflow run ID

        Args:
            mlflow_run_id: MLflow run ID

        Returns:
            EvaluationTask if found, None otherwise
        """
        pass
