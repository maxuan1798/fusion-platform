"""
模型仓储实现层（Adapter）
实现领域层的仓储接口
遵循DDD规则：基础设施层实现领域接口
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from domain.repository_interface import IModelRepository
from domain.entities import Model, ModelArchitecture, ModelStatus, ModelSource
from domain.value_objects import ModelId, ModelSize, ModelParameters, ModelVersion, FilePath
from infrastructure.database.models import ModelRecord
from infrastructure.database.models import (
    ModelArchitecture as DBModelArchitecture,
    ModelStatus as DBModelStatus,
    ModelSource as DBModelSource,
)


class ModelRepository(IModelRepository):
    """模型仓储实现"""

    def __init__(self, session: Session):
        self.session = session

    def _to_domain(self, db_model: ModelRecord) -> Model:
        """将数据库模型转换为领域模型"""
        # 创建值对象
        model_id = ModelId(db_model.id)
        parameters = ModelParameters(db_model.parameters)
        size = ModelSize(db_model.size) if db_model.size else None
        version = ModelVersion(db_model.version) if db_model.version else None
        file_path = FilePath(db_model.file_path) if db_model.file_path else None

        # 创建领域模型
        model = Model(
            name=db_model.name,
            architecture=ModelArchitecture(db_model.architecture.value),
            parameters=parameters,
            source=ModelSource(db_model.source.value),
            status=ModelStatus(db_model.status.value),
            size=size,
            version=version,
            alias=db_model.alias,
            repo_url=db_model.repo_url,
            private_url=db_model.private_url,
            file_path=file_path,
            description=db_model.description,
            tags=set(db_model.tags.split(",")) if db_model.tags else set(),
            created_at=db_model.created_at,
            updated_at=db_model.updated_at,
        )

        # 设置ID（绕过__post_init__的自动生成）
        model.id = model_id
        return model

    def _to_db_model(self, model: Model) -> ModelRecord:
        """将领域模型转换为数据库模型"""
        db_model = ModelRecord(
            name=model.name,
            architecture=DBModelArchitecture(model.architecture.value),
            parameters=model.parameters.value,
            source=DBModelSource(model.source.value),
            status=DBModelStatus(model.status.value),
            size=model.size.bytes if model.size else None,
            size_display=model.get_size_display(),
            repo_url=model.repo_url,
            version=model.version.value if model.version else None,
            alias=model.alias,
            private_url=model.private_url,
            file_path=model.file_path.value if model.file_path else None,
            description=model.description,
            tags=",".join(model.tags) if model.tags else None,
        )

        if model.id and model.id.value:
            db_model.id = model.id.value
        if model.created_at:
            db_model.created_at = model.created_at
        if model.updated_at:
            db_model.updated_at = model.updated_at

        return db_model

    def create(self, model: Model) -> Model:
        """创建模型"""
        db_model = self._to_db_model(model)
        self.session.add(db_model)
        self.session.flush()
        return self._to_domain(db_model)

    def get_by_id(self, model_id: ModelId) -> Optional[Model]:
        """根据 ID 获取模型"""
        db_model = self.session.query(ModelRecord).filter(ModelRecord.id == model_id.value).first()
        return self._to_domain(db_model) if db_model else None

    def get_all(self, skip: int = 0, limit: int = 100) -> List[Model]:
        """获取所有模型"""
        db_models = self.session.query(ModelRecord).order_by(ModelRecord.created_at.desc()).offset(skip).limit(limit).all()
        return [self._to_domain(db_model) for db_model in db_models]

    def get_by_architecture(self, architecture: ModelArchitecture, skip: int = 0, limit: int = 100) -> List[Model]:
        """根据架构获取模型"""
        db_architecture = DBModelArchitecture(architecture.value)
        db_models = (
            self.session.query(ModelRecord)
            .filter(ModelRecord.architecture == db_architecture)
            .order_by(ModelRecord.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
        return [self._to_domain(db_model) for db_model in db_models]

    def get_by_status(self, status: ModelStatus, skip: int = 0, limit: int = 100) -> List[Model]:
        """根据状态获取模型"""
        db_status = DBModelStatus(status.value)
        db_models = (
            self.session.query(ModelRecord)
            .filter(ModelRecord.status == db_status)
            .order_by(ModelRecord.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
        return [self._to_domain(db_model) for db_model in db_models]

    def update(self, model: Model) -> Model:
        """更新模型"""
        db_model = self.session.query(ModelRecord).filter(ModelRecord.id == model.id).first()
        if not db_model:
            raise ValueError(f"Model with id {model.id} not found")

        # 更新字段
        db_model.name = model.name
        db_model.architecture = DBModelArchitecture(model.architecture.value)
        db_model.parameters = model.parameters
        db_model.source = DBModelSource(model.source.value)
        db_model.status = DBModelStatus(model.status.value)
        db_model.size = model.size
        db_model.size_display = model.size_display
        db_model.repo_url = model.repo_url
        db_model.version = model.version
        db_model.alias = model.alias
        db_model.private_url = model.private_url
        db_model.file_path = model.file_path
        db_model.description = model.description
        db_model.tags = ",".join(model.tags) if model.tags else None

        self.session.flush()
        return self._to_domain(db_model)

    def delete(self, model_id: int) -> bool:
        """删除模型"""
        db_model = self.session.query(ModelRecord).filter(ModelRecord.id == model_id).first()
        if db_model:
            self.session.delete(db_model)
            self.session.flush()
            return True
        return False

    def exists(self, name: str) -> bool:
        """检查模型是否存在"""
        return self.session.query(ModelRecord).filter(ModelRecord.name == name).count() > 0

    def count(self) -> int:
        """获取模型总数"""
        return self.session.query(ModelRecord).count()

    def search(self, keyword: str, skip: int = 0, limit: int = 100) -> List[Model]:
        """搜索模型"""
        db_models = (
            self.session.query(ModelRecord)
            .filter(
                (ModelRecord.name.like(f"%{keyword}%"))
                | (ModelRecord.description.like(f"%{keyword}%"))
                | (ModelRecord.tags.like(f"%{keyword}%"))
            )
            .order_by(ModelRecord.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
        return [self._to_domain(db_model) for db_model in db_models]
