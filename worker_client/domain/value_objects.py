"""
Worker Client 值对象
遵循DDD规则：值对象必须是不可变的
"""
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class TaskId:
    """任务ID值对象"""
    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Task ID cannot be empty")


@dataclass(frozen=True)
class WorkerId:
    """工作节点ID值对象"""
    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Worker ID cannot be empty")


@dataclass(frozen=True)
class GPUType:
    """GPU类型值对象"""
    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("GPU type cannot be empty")


@dataclass(frozen=True)
class VRAMSize:
    """VRAM大小值对象"""
    gb: int

    def __post_init__(self):
        if self.gb <= 0:
            raise ValueError("VRAM size must be positive")

    @property
    def display(self) -> str:
        """显示大小"""
        return f"{self.gb}GB"


@dataclass(frozen=True)
class TaskProgress:
    """任务进度值对象"""
    value: float

    def __post_init__(self):
        if not 0.0 <= self.value <= 100.0:
            raise ValueError("Progress must be between 0 and 100")

    @property
    def percentage(self) -> str:
        """百分比显示"""
        return f"{self.value:.1f}%"