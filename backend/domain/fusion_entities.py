"""
Fusion 领域实体
定义融合任务相关的核心领域模型
"""
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class FusionStrategy(str, Enum):
    """融合策略"""

    UNIFIED = "unified"  # 统一蒸馏
    PAIRWISE = "pairwise"  # 逐个蒸馏


class FusionTaskStatus(str, Enum):
    """融合任务状态"""

    PENDING = "pending"  # 等待执行
    RUNNING = "running"  # 执行中
    COMPLETED = "completed"  # 已完成
    FAILED = "failed"  # 失败
    CANCELLED = "cancelled"  # 已取消


@dataclass
class SourceModelConfig:
    """源模型配置"""

    model_id: int
    model_name: str
    domain: str
    weight: float = 1.0  # 贡献权重 (γ)


@dataclass
class FusionParameters:
    """融合参数配置"""

    # 基础参数
    learning_rate: float = 2e-5
    epochs: int = 3
    batch_size: int = 8
    gradient_accumulation_steps: int = 4

    # 数据集参数
    sample_ratio: float = 1.0  # 数据采样比例
    max_length: int = 2048  # 最大序列长度

    # 增强技术
    top_k: int = 10  # Top-K 过滤
    logits_normalize: bool = False  # Logits 标准化
    offline_teacher: bool = False  # 离线教师加载
    temperature: float = 1.0  # 温度系数
    distill_weight: float = 0.5  # 蒸馏损失权重


@dataclass
class FusionTask:
    """融合任务实体"""

    id: Optional[int] = None
    task_name: str = ""

    # 模型配置
    pivot_model_id: int = 0
    pivot_model_name: str = ""
    source_models: List[SourceModelConfig] = field(default_factory=list)

    # 融合配置
    fusion_strategy: FusionStrategy = FusionStrategy.UNIFIED
    dataset_id: str = ""
    dataset_name: str = ""

    # 融合参数
    parameters: FusionParameters = field(default_factory=FusionParameters)

    # 任务状态
    status: FusionTaskStatus = FusionTaskStatus.PENDING
    progress: float = 0.0  # 进度百分比

    # MLflow 相关
    mlflow_run_id: Optional[str] = None
    mlflow_experiment_id: Optional[str] = None

    # 结果
    output_model_path: Optional[str] = None
    metrics: Dict[str, Any] = field(default_factory=dict)
    logs: str = ""
    error_message: Optional[str] = None

    # 时间戳
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # 资源需求
    gpu_config: str = "4x A100 (80GB)"
    estimated_duration: str = "8-12 hours"
    storage_required: str = "60 GB"

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "task_name": self.task_name,
            "pivot_model_id": self.pivot_model_id,
            "pivot_model_name": self.pivot_model_name,
            "source_models": [
                {
                    "model_id": sm.model_id,
                    "model_name": sm.model_name,
                    "domain": sm.domain,
                    "weight": sm.weight,
                }
                for sm in self.source_models
            ],
            "fusion_strategy": self.fusion_strategy.value,
            "dataset_id": self.dataset_id,
            "dataset_name": self.dataset_name,
            "parameters": {
                "learning_rate": self.parameters.learning_rate,
                "epochs": self.parameters.epochs,
                "batch_size": self.parameters.batch_size,
                "gradient_accumulation_steps": self.parameters.gradient_accumulation_steps,
                "sample_ratio": self.parameters.sample_ratio,
                "max_length": self.parameters.max_length,
                "top_k": self.parameters.top_k,
                "logits_normalize": self.parameters.logits_normalize,
                "offline_teacher": self.parameters.offline_teacher,
                "temperature": self.parameters.temperature,
                "distill_weight": self.parameters.distill_weight,
            },
            "status": self.status.value,
            "progress": self.progress,
            "mlflow_run_id": self.mlflow_run_id,
            "mlflow_experiment_id": self.mlflow_experiment_id,
            "output_model_path": self.output_model_path,
            "metrics": self.metrics,
            "logs": self.logs,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "gpu_config": self.gpu_config,
            "estimated_duration": self.estimated_duration,
            "storage_required": self.storage_required,
        }
