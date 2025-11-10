"""
Evaluation Domain Entities

Domain entities for model evaluation tasks following DDD principles.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from datetime import datetime
from enum import Enum


class EvaluationStatus(Enum):
    """Evaluation task status enumeration"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class EvaluationMode(Enum):
    """Evaluation mode enumeration"""
    FULL = "full"  # Full dataset evaluation
    FAST = "fast"  # Quick evaluation with 10% sampling


@dataclass
class EvaluationDimension:
    """Evaluation dimension configuration"""
    dimension_id: str
    name: str
    category: str  # domain_ability, preference_alignment, efficiency
    dataset: str
    description: Optional[str] = None


@dataclass
class EvaluationResults:
    """Evaluation results for all dimensions"""
    overall_score: float
    dimension_scores: Dict[str, float]  # dimension_id -> score
    detailed_results: Dict[str, Any]  # dimension_id -> detailed metrics

    def calculate_overall_score(self) -> float:
        """Calculate weighted overall score"""
        if not self.dimension_scores:
            return 0.0
        return sum(self.dimension_scores.values()) / len(self.dimension_scores)


@dataclass
class EvaluationTask:
    """Evaluation task domain entity"""
    task_name: str
    model_id: int
    model_name: str
    selected_dimensions: List[str]  # List of dimension IDs
    eval_mode: EvaluationMode
    gpu_config: str
    status: EvaluationStatus = EvaluationStatus.PENDING
    progress: int = 0

    # Optional fields
    id: Optional[int] = None
    results: Optional[EvaluationResults] = None
    mlflow_run_id: Optional[str] = None
    mlflow_experiment_id: Optional[str] = None
    logs: str = ""
    error_message: Optional[str] = None
    estimated_duration: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    def __post_init__(self):
        """Post initialization validation"""
        if not self.task_name:
            raise ValueError("Task name is required")
        if not self.model_name:
            raise ValueError("Model name is required")
        if not self.selected_dimensions:
            raise ValueError("At least one evaluation dimension is required")

    def start_task(self):
        """Start the evaluation task"""
        if self.status != EvaluationStatus.PENDING:
            raise ValueError(f"Cannot start task in {self.status.value} status")
        self.status = EvaluationStatus.RUNNING
        self.started_at = datetime.now()

    def complete_task(self, results: EvaluationResults):
        """Complete the evaluation task with results"""
        if self.status != EvaluationStatus.RUNNING:
            raise ValueError(f"Cannot complete task in {self.status.value} status")
        self.status = EvaluationStatus.COMPLETED
        self.progress = 100
        self.results = results
        self.completed_at = datetime.now()

    def fail_task(self, error_message: str):
        """Mark the task as failed"""
        if self.status not in [EvaluationStatus.PENDING, EvaluationStatus.RUNNING]:
            raise ValueError(f"Cannot fail task in {self.status.value} status")
        self.status = EvaluationStatus.FAILED
        self.error_message = error_message
        self.completed_at = datetime.now()

    def cancel_task(self):
        """Cancel the evaluation task"""
        if self.status not in [EvaluationStatus.PENDING, EvaluationStatus.RUNNING]:
            raise ValueError(f"Cannot cancel task in {self.status.value} status")
        self.status = EvaluationStatus.CANCELLED
        self.completed_at = datetime.now()

    def update_progress(self, progress: int, logs: Optional[str] = None):
        """Update task progress"""
        if self.status != EvaluationStatus.RUNNING:
            raise ValueError(f"Cannot update progress for task in {self.status.value} status")
        self.progress = max(0, min(100, progress))
        if logs:
            self.logs += logs + "\n"

    def estimate_duration(self) -> str:
        """Estimate task duration based on dimensions and mode"""
        base_time = 30  # minutes per dimension in full mode
        if self.eval_mode == EvaluationMode.FAST:
            base_time = 5  # minutes per dimension in fast mode

        total_minutes = base_time * len(self.selected_dimensions)
        hours = total_minutes // 60
        minutes = total_minutes % 60

        if hours > 0:
            return f"{hours}h {minutes}m" if minutes > 0 else f"{hours}h"
        return f"{minutes}m"


# Predefined evaluation dimensions
EVALUATION_DIMENSIONS = {
    # Domain abilities
    "gsm8k": EvaluationDimension(
        dimension_id="gsm8k",
        name="GSM8K",
        category="domain_ability",
        dataset="gsm8k",
        description="Grade school math problems"
    ),
    "math": EvaluationDimension(
        dimension_id="math",
        name="MATH",
        category="domain_ability",
        dataset="hendrycks_math",
        description="High-difficulty math competition problems"
    ),
    "theoremqa": EvaluationDimension(
        dimension_id="theoremqa",
        name="TheoremQA",
        category="domain_ability",
        dataset="theoremqa",
        description="Theorem proving"
    ),
    "mbpp": EvaluationDimension(
        dimension_id="mbpp",
        name="MBPP+",
        category="domain_ability",
        dataset="mbpp_plus",
        description="Python programming"
    ),
    "humaneval": EvaluationDimension(
        dimension_id="humaneval",
        name="HumanEval",
        category="domain_ability",
        dataset="humaneval",
        description="Code generation"
    ),
    "mmlu": EvaluationDimension(
        dimension_id="mmlu",
        name="MMLU",
        category="domain_ability",
        dataset="mmlu",
        description="Multitask language understanding"
    ),
    "bbh": EvaluationDimension(
        dimension_id="bbh",
        name="BBH",
        category="domain_ability",
        dataset="bbh",
        description="Big-Bench Hard reasoning"
    ),
    "arc": EvaluationDimension(
        dimension_id="arc",
        name="ARC-C",
        category="domain_ability",
        dataset="arc_challenge",
        description="Commonsense reasoning"
    ),

    # Preference alignment
    "mtbench": EvaluationDimension(
        dimension_id="mtbench",
        name="MT-Bench",
        category="preference_alignment",
        dataset="mt_bench",
        description="Multi-turn conversation win rate"
    ),
    "ifeval": EvaluationDimension(
        dimension_id="ifeval",
        name="IFEval",
        category="preference_alignment",
        dataset="ifeval",
        description="Instruction following accuracy"
    ),

    # Efficiency metrics
    "speed": EvaluationDimension(
        dimension_id="speed",
        name="Inference Speed",
        category="efficiency",
        dataset="speed_benchmark",
        description="Tokens per second"
    ),
    "memory": EvaluationDimension(
        dimension_id="memory",
        name="GPU Memory",
        category="efficiency",
        dataset="memory_benchmark",
        description="GPU memory usage"
    ),
}
