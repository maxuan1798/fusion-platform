"""
仓储接口层（Port）
定义领域层的仓储接口
遵循DDD规则：仓储接口在领域层定义
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from .entities import Model, ModelArchitecture, ModelStatus
from .value_objects import ModelId


class IModelRepository(ABC):
    """模型仓储接口"""

    @abstractmethod
    def create(self, model: Model) -> Model:
        """创建模型"""
        pass

    @abstractmethod
    def get_by_id(self, model_id: ModelId) -> Optional[Model]:
        """根据 ID 获取模型"""
        pass

    @abstractmethod
    def get_all(self, skip: int = 0, limit: int = 100) -> List[Model]:
        """获取所有模型"""
        pass

    @abstractmethod
    def get_by_architecture(self, architecture: ModelArchitecture, skip: int = 0, limit: int = 100) -> List[Model]:
        """根据架构获取模型"""
        pass

    @abstractmethod
    def get_by_status(self, status: ModelStatus, skip: int = 0, limit: int = 100) -> List[Model]:
        """根据状态获取模型"""
        pass

    @abstractmethod
    def update(self, model: Model) -> Model:
        """更新模型"""
        pass

    @abstractmethod
    def delete(self, model_id: int) -> bool:
        """删除模型"""
        pass

    @abstractmethod
    def exists(self, name: str) -> bool:
        """检查模型是否存在"""
        pass

    @abstractmethod
    def count(self) -> int:
        """获取模型总数"""
        pass

    @abstractmethod
    def search(self, keyword: str, skip: int = 0, limit: int = 100) -> List[Model]:
        """搜索模型"""
        pass
