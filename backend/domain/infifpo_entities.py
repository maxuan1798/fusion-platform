"""
InfiFPO 偏好优化领域实体
基于DPO (Direct Preference Optimization) 的多源模型偏好对齐
"""
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class FPOTaskStatus(str, Enum):
    """FPO任务状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ReferenceMode(str, Enum):
    """参考模型构建方式"""
    AUTO = "auto"  # 自动生成
    MANUAL = "manual"  # 手动配置


class PreferenceDatasetType(str, Enum):
    """偏好数据集类型"""
    ULTRAFEEDBACK = "ultrafeedback"
    MATH_PREFERENCE = "math-preference"
    CODE_PREFERENCE = "code-preference"
    AUTO_GENERATE = "auto-generate"
    CUSTOM = "custom"


@dataclass
class FPOParameters:
    """FPO优化参数"""
    beta: float = 2.5  # 偏差系数
    learning_rate: float = 1e-7  # 学习率
    epochs: int = 1  # 训练轮次
    batch_size: int = 4  # 批次大小

    # 增强策略
    length_normalize: bool = False  # 长度归一化
    prob_clipping: bool = False  # 概率裁剪
    max_margin_fusion: bool = False  # 最大边际融合

    # 早停配置
    val_ratio: float = 0.1  # 验证集比例
    patience: int = 3  # 早停耐心值

    # 数据配置
    data_size: float = 1.0  # 数据量比例 (0-1)
    task_filters: List[str] = field(default_factory=list)  # 任务类型筛选


@dataclass
class FPOTask:
    """FPO偏好优化任务实体"""

    id: Optional[int] = None
    task_name: str = ""

    # SFT模型配置
    sft_model_id: int = 0
    sft_model_name: str = ""

    # 参考模型配置
    reference_mode: ReferenceMode = ReferenceMode.AUTO
    reference_model_config: Optional[Dict[str, Any]] = None

    # 偏好数据集配置
    preference_dataset: PreferenceDatasetType = PreferenceDatasetType.ULTRAFEEDBACK
    dataset_name: str = ""
    dataset_size: str = ""
    custom_dataset_path: Optional[str] = None

    # 优化参数
    parameters: FPOParameters = field(default_factory=FPOParameters)

    # 任务状态
    status: FPOTaskStatus = FPOTaskStatus.PENDING
    progress: float = 0.0
    error_message: Optional[str] = None

    # MLflow集成
    mlflow_run_id: Optional[str] = None
    mlflow_experiment_id: Optional[str] = None

    # 输出模型
    output_model_name: Optional[str] = None
    output_model_path: Optional[str] = None

    # 评估指标
    metrics: Dict[str, Any] = field(default_factory=dict)

    # 预期效果
    expected_improvement: Dict[str, Any] = field(default_factory=dict)

    # 资源配置
    gpu_config: str = "2x A100"
    estimated_duration: str = "3-5 hours"

    # 日志
    logs: str = ""

    # 时间戳
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    def calculate_expected_improvement(self):
        """计算预期效果提升"""
        # 基于不同配置计算预期提升
        base_improvement = 8.0  # 基础提升8%

        # Beta系数影响
        if self.parameters.beta >= 2.0 and self.parameters.beta <= 3.0:
            base_improvement += 2.0

        # 数据量影响
        if self.parameters.data_size >= 0.8:
            base_improvement += 2.0

        # 增强策略影响
        if self.parameters.max_margin_fusion:
            base_improvement += 2.0

        self.expected_improvement = {
            "mt_bench_improvement": round(base_improvement + 0.5, 1),
            "ifeval_improvement": round(base_improvement - 0.8, 1),
            "knowledge_retention": round(96.0 + (base_improvement * 0.2), 1),
            "overall_improvement": round(base_improvement, 1),
        }


@dataclass
class PreferenceDataset:
    """偏好数据集信息"""
    id: str
    name: str
    size: str  # 如 "64K"
    type: str  # 如 "通用偏好"
    domains: str  # 如 "数学、代码、通用对话"
    description: str
