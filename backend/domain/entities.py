"""
领域实体层
定义核心业务实体
遵循DDD规则：实体必须有唯一标识和业务逻辑
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Set
from enum import Enum
from .value_objects import ModelId, ModelSize, ModelParameters, ModelVersion, FilePath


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
    id: ModelId = field(init=False)
    name: str
    architecture: ModelArchitecture
    parameters: ModelParameters
    source: ModelSource
    status: ModelStatus
    size: Optional[ModelSize] = None
    version: Optional[ModelVersion] = None
    alias: Optional[str] = None
    repo_url: Optional[str] = None
    private_url: Optional[str] = None
    file_path: Optional[FilePath] = None
    description: Optional[str] = None
    tags: Set[str] = field(default_factory=set)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def __post_init__(self):
        # 自动生成ID（在实际实现中，这通常由数据库生成）
        if not hasattr(self, 'id'):
            self.id = ModelId(0)  # 临时ID，将在保存时替换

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
        self.updated_at = datetime.now()

    def mark_as_importing(self):
        """标记为导入中"""
        self.status = ModelStatus.IMPORTING
        self.updated_at = datetime.now()

    def mark_as_error(self):
        """标记为错误"""
        self.status = ModelStatus.ERROR
        self.updated_at = datetime.now()

    def add_tag(self, tag: str):
        """添加标签"""
        self.tags.add(tag)
        self.updated_at = datetime.now()

    def remove_tag(self, tag: str):
        """移除标签"""
        self.tags.discard(tag)
        self.updated_at = datetime.now()

    def update_description(self, description: str):
        """更新描述"""
        self.description = description
        self.updated_at = datetime.now()

    def get_size_display(self) -> str:
        """获取大小显示字符串"""
        if self.size:
            return self.size.display
        return "Unknown"
