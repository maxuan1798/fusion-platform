"""
Merging-EVAL 项目特定领域实体
用于集成 Merging-EVAL 项目的模型融合功能
"""
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum


class MergingEVALMethod(str, Enum):
    """Merging-EVAL 融合方法"""
    TASK_ARITHMETIC = "task_arithmetic"
    TIES_MERGING = "ties_merging"
    DARE_TIES = "dare_ties"
    SLERP = "slerp"
    LINEAR = "linear"


class GPUSelection(str, Enum):
    """GPU 选择策略"""
    AUTO = "auto"
    SPECIFIC = "specific"
    ROUND_ROBIN = "round_robin"


@dataclass
class MergingEVALParameters:
    """Merging-EVAL 参数配置"""

    # 基础参数
    merge_method: MergingEVALMethod = MergingEVALMethod.TASK_ARITHMETIC
    scaling_coefficient: float = 0.2

    # GPU 配置
    use_gpu: bool = True
    gpu_device: Optional[int] = None
    gpu_selection: GPUSelection = GPUSelection.AUTO

    # 模型路径配置
    base_model_path: str = ""
    models_to_merge: List[str] = field(default_factory=list)
    output_dir: str = ""

    # 环境配置
    protocol_buffers_python_implementation: str = "python"

    def validate(self) -> bool:
        """验证参数配置"""
        if not self.base_model_path:
            return False
        if len(self.models_to_merge) < 1:
            return False
        if not self.output_dir:
            return False
        return True

    def to_command_args(self) -> Dict[str, Any]:
        """转换为命令行参数"""
        return {
            'merge_method': self.merge_method.value,
            'output_dir': self.output_dir,
            'base_model': self.base_model_path,
            'models_to_merge': ','.join(self.models_to_merge),
            'scaling_coefficient': self.scaling_coefficient,
            'use_gpu': self.use_gpu
        }


@dataclass
class MergingEVALTask:
    """Merging-EVAL 融合任务实体"""

    id: Optional[int] = None
    task_name: str = ""

    # 任务参数
    parameters: MergingEVALParameters = field(default_factory=MergingEVALParameters)

    # 执行状态
    status: str = "pending"  # pending, running, completed, failed
    progress: float = 0.0
    error_message: Optional[str] = None

    # 输出结果
    output_model_path: Optional[str] = None
    logs: str = ""

    # 资源使用
    gpu_device_used: Optional[int] = None
    execution_time: Optional[float] = None

    # 时间戳
    created_at: str = ""
    started_at: Optional[str] = None
    completed_at: Optional[str] = None

    def validate(self) -> bool:
        """验证任务配置"""
        return self.parameters.validate()

    def start_execution(self, gpu_device: Optional[int] = None):
        """开始执行任务"""
        self.status = "running"
        self.gpu_device_used = gpu_device
        self.started_at = "now"  # 实际应该使用 datetime

    def complete_execution(self, output_path: str, execution_time: float):
        """完成任务执行"""
        self.status = "completed"
        self.output_model_path = output_path
        self.execution_time = execution_time
        self.completed_at = "now"  # 实际应该使用 datetime

    def fail_execution(self, error_message: str):
        """任务执行失败"""
        self.status = "failed"
        self.error_message = error_message
        self.completed_at = "now"  # 实际应该使用 datetime