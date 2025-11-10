"""
MergeKit 模型融合领域实体
轻量级同架构模型合并工具
"""
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum

# 导入 Merging-EVAL 实体
try:
    from domain.merging_eval_entities import MergingEVALParameters
except ImportError:
    # 备用导入路径
    try:
        from backend.domain.merging_eval_entities import MergingEVALParameters
    except ImportError:
        # 如果都无法导入，使用本地定义
        from dataclasses import dataclass, field
        from typing import Optional, List, Dict, Any
        from enum import Enum

        class MergingEVALMethod(str, Enum):
            TASK_ARITHMETIC = "task_arithmetic"
            TIES_MERGING = "ties_merging"
            DARE_TIES = "dare_ties"
            SLERP = "slerp"
            LINEAR = "linear"

        @dataclass
        class MergingEVALParameters:
            merge_method: MergingEVALMethod = MergingEVALMethod.TASK_ARITHMETIC
            scaling_coefficient: float = 0.2
            use_gpu: bool = True
            gpu_device: Optional[int] = None
            base_model_path: str = ""
            models_to_merge: List[str] = field(default_factory=list)
            output_dir: str = ""
            protocol_buffers_python_implementation: str = "python"


class MergeTaskStatus(str, Enum):
    """MergeKit任务状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class MergeMethod(str, Enum):
    """融合方法"""
    SLERP = "slerp"  # 球面线性插值
    TIES = "ties"  # TIES-Merging冲突解决
    TASK_ARITHMETIC = "task-arithmetic"  # 任务向量算术
    DARE = "dare"  # Drop And REscale
    LINEAR = "linear"  # 线性插值


class MergeStrategy(str, Enum):
    """合并策略"""
    SUM = "sum"  # 求和
    MEAN = "mean"  # 平均


@dataclass
class SelectedModel:
    """选中的模型配置"""
    model_id: int
    model_name: str
    architecture: str
    parameters: str
    weight: float = 0.5  # 权重 (0-1)


@dataclass
class MergeParameters:
    """MergeKit参数配置"""
    # SLERP参数
    t_value: float = 0.5  # 插值参数 (0-1)

    # TIES参数
    prune_threshold: float = 0.2  # 修剪阈值
    merge_strategy: MergeStrategy = MergeStrategy.MEAN

    # DARE参数
    drop_rate: float = 0.5  # Drop比率
    rescale_factor: float = 1.0  # 重缩放因子

    # 合并层范围
    merge_attention: bool = True  # 自注意力层
    merge_mlp: bool = True  # MLP层
    merge_output: bool = True  # 输出层
    merge_embedding: bool = True  # 嵌入层

    # 高级选项
    normalize_weights: bool = True  # 权重归一化
    gradient_checkpointing: bool = False  # 梯度检查点
    use_fp16: bool = False  # FP16精度


@dataclass
class MergeTask:
    """MergeKit融合任务实体"""

    id: Optional[int] = None
    task_name: str = ""

    # 选中的模型列表
    selected_models: List[SelectedModel] = field(default_factory=list)

    # 融合方法和参数
    merge_method: MergeMethod = MergeMethod.SLERP
    parameters: MergeParameters = field(default_factory=MergeParameters)

    # Merging-EVAL 参数（用于实际执行）
    merging_eval_parameters: Optional[MergingEVALParameters] = None

    # 输出配置
    output_model_name: str = "merged-model"

    # 任务状态
    status: MergeTaskStatus = MergeTaskStatus.PENDING
    progress: float = 0.0
    error_message: Optional[str] = None

    # MLflow集成
    mlflow_run_id: Optional[str] = None
    mlflow_experiment_id: Optional[str] = None

    # 输出模型
    output_model_path: Optional[str] = None

    # 资源预估
    gpu_required: str = "1x A100 (40GB)"
    estimated_duration: str = "15-20 minutes"
    estimated_size: str = "14.2 GB"

    # 日志
    logs: str = ""

    # 时间戳
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    def validate_models(self) -> bool:
        """验证模型选择（至少2个模型，且架构相同）"""
        if len(self.selected_models) < 2:
            return False

        # 检查架构是否相同
        if len(self.selected_models) > 1:
            first_arch = self.selected_models[0].architecture
            if not all(m.architecture == first_arch for m in self.selected_models):
                return False

        return True

    def normalize_model_weights(self):
        """归一化模型权重，使其总和为1"""
        if not self.parameters.normalize_weights or not self.selected_models:
            return

        total_weight = sum(m.weight for m in self.selected_models)
        if total_weight > 0:
            for model in self.selected_models:
                model.weight = model.weight / total_weight

    def calculate_resources(self):
        """根据模型数量和参数量计算资源需求"""
        if not self.selected_models:
            return

        # 获取参数量
        params = self.selected_models[0].parameters
        total_models = len(self.selected_models)

        # 估算GPU需求
        if "22B" in params or "70B" in params:
            self.gpu_required = "2x A100 (80GB)"
            self.estimated_duration = "25-30 minutes"
        elif "13B" in params or "14B" in params:
            self.gpu_required = "1x A100 (40GB)"
            self.estimated_duration = "15-20 minutes"
        else:
            self.gpu_required = "1x A100 (40GB)"
            self.estimated_duration = "10-15 minutes"

        # 估算输出大小（基于第一个模型）
        try:
            param_num = float(params.replace("B", ""))
            # 假设每个参数约2字节（FP16）
            size_gb = param_num * 2
            self.estimated_size = f"约 {size_gb:.1f} GB"
        except:
            self.estimated_size = "约 14.2 GB"
