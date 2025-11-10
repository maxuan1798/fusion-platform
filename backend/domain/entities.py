"""
领域实体层
定义核心业务实体
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List
from enum import Enum


class ModelStatus(str, Enum):
    """模型状态"""
    READY = "ready"
    IMPORTING = "importing"
    ERROR = "error"


class ModelSource(str, Enum):
    """模型来源"""
    HUGGING_FACE = "Hugging Face"
    LOCAL_UPLOAD = "本地上传"
    PRIVATE_REPO = "私有仓库"


class ModelArchitecture(str, Enum):
    """模型架构"""
    QWEN = "Qwen"
    LLAMA = "Llama"
    MISTRAL = "Mistral"
    PHI = "Phi"
    OTHER = "Other"


@dataclass
class Model:
    """模型实体"""
    id: Optional[int]
    name: str
    architecture: ModelArchitecture
    parameters: str  # 如 "7B", "13B"
    source: ModelSource
    status: ModelStatus
    size: Optional[int] = None  # 字节
    size_display: Optional[str] = None  # 如 "14.2 GB"
    repo_url: Optional[str] = None
    version: Optional[str] = None
    alias: Optional[str] = None
    private_url: Optional[str] = None
    file_path: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def is_ready(self) -> bool:
        """检查模型是否就绪"""
        return self.status == ModelStatus.READY

    def is_importing(self) -> bool:
        """检查模型是否正在导入"""
        return self.status == ModelStatus.IMPORTING

    def has_error(self) -> bool:
        """检查模型是否出错"""
        return self.status == ModelStatus.ERROR

    def mark_as_ready(self):
        """标记为就绪"""
        self.status = ModelStatus.READY

    def mark_as_importing(self):
        """标记为导入中"""
        self.status = ModelStatus.IMPORTING

    def mark_as_error(self):
        """标记为错误"""
        self.status = ModelStatus.ERROR

    @staticmethod
    def calculate_size_display(size_bytes: int) -> str:
        """计算大小显示字符串"""
        if size_bytes is None:
            return "Unknown"

        units = ["B", "KB", "MB", "GB", "TB"]
        size = float(size_bytes)
        unit_index = 0

        while size >= 1024 and unit_index < len(units) - 1:
            size /= 1024
            unit_index += 1

        return f"{size:.1f} {units[unit_index]}"
