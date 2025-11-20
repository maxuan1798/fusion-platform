"""
值对象定义
遵循DDD规则：值对象必须是不可变的
"""
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


@dataclass(frozen=True)
class ModelId:
    """模型ID值对象"""
    value: int

    def __post_init__(self):
        if self.value <= 0:
            raise ValueError("Model ID must be positive")


@dataclass(frozen=True)
class Email:
    """邮箱值对象"""
    value: str

    def __post_init__(self):
        if '@' not in self.value:
            raise ValueError("Invalid email format")

    @property
    def domain(self) -> str:
        return self.value.split('@')[1]


@dataclass(frozen=True)
class FilePath:
    """文件路径值对象"""
    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("File path cannot be empty")


@dataclass(frozen=True)
class ModelSize:
    """模型大小值对象"""
    bytes: int

    def __post_init__(self):
        if self.bytes < 0:
            raise ValueError("Model size cannot be negative")

    @property
    def display(self) -> str:
        """计算大小显示字符串"""
        units = ["B", "KB", "MB", "GB", "TB"]
        size = float(self.bytes)
        unit_index = 0

        while size >= 1024 and unit_index < len(units) - 1:
            size /= 1024
            unit_index += 1

        return f"{size:.1f} {units[unit_index]}"


@dataclass(frozen=True)
class ModelParameters:
    """模型参数量值对象"""
    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Model parameters cannot be empty")


@dataclass(frozen=True)
class ModelVersion:
    """模型版本值对象"""
    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Model version cannot be empty")