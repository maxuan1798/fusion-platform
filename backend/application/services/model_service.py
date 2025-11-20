"""
模型应用服务层
处理业务逻辑和用例编排
遵循DDD规则：应用服务专注于用例编排，不包含业务逻辑
"""
from typing import List, Optional, Dict, Any
from domain.entities import Model, ModelArchitecture, ModelStatus, ModelSource
from domain.value_objects import ModelId, ModelSize, ModelParameters, ModelVersion, FilePath
from domain.repository_interface import IModelRepository
from domain.events import ModelImported, ModelStatusChanged
import os
import uuid
from datetime import datetime


class ModelService:
    """模型服务"""

    def __init__(self, repository: IModelRepository):
        self.repository = repository

    def create_model(self, data: Dict[str, Any]) -> Model:
        """创建模型用例"""
        # 检查模型是否已存在
        if self.repository.exists(data["name"]):
            raise ValueError(f"Model with name '{data['name']}' already exists")

        # 创建值对象
        parameters = ModelParameters(data["parameters"])
        size = ModelSize(data.get("size", 0)) if data.get("size") else None
        version = ModelVersion(data.get("version", "1.0")) if data.get("version") else None
        file_path = FilePath(data["file_path"]) if data.get("file_path") else None

        # 创建领域模型
        model = Model(
            name=data["name"],
            architecture=ModelArchitecture(data["architecture"]),
            parameters=parameters,
            source=ModelSource(data["source"]),
            status=ModelStatus.IMPORTING,
            size=size,
            version=version,
            alias=data.get("alias"),
            repo_url=data.get("repo_url"),
            private_url=data.get("private_url"),
            file_path=file_path,
            description=data.get("description"),
            tags=set(data.get("tags", [])),
        )

        # 保存到仓储
        created_model = self.repository.create(model)

        # 发布领域事件
        event = ModelImported(
            event_id=str(uuid.uuid4()),
            occurred_on=datetime.now(),
            model_id=created_model.id,
            model_name=created_model.name,
            architecture=created_model.architecture,
            parameters=created_model.parameters.value,
            source=created_model.source.value,
        )
        self._publish_event(event)

        return created_model

    def import_from_huggingface(self, repo_url: str, version: Optional[str] = None, alias: Optional[str] = None) -> Model:
        """从 Hugging Face 导入模型"""
        # 从 URL 提取模型名称
        model_name = alias or repo_url.split("/")[-1]

        # 从模型名称自动识别架构和参数量
        architecture = self._detect_architecture(model_name)
        parameters = self._detect_parameters(model_name)

        data = {
            "name": model_name,
            "architecture": architecture,
            "parameters": parameters,
            "source": ModelSource.HUGGING_FACE.value,
            "repo_url": repo_url,
            "version": version or "main",
            "alias": alias,
        }

        # 创建模型
        model = self.create_model(data)

        # 立即更新状态为就绪（因为HuggingFace导入实际上是元数据导入，不需要实际下载）
        model.status = ModelStatus.READY
        return self.repository.update(model)

    def _detect_architecture(self, model_name: str) -> str:
        """从模型名称检测架构"""
        model_name_lower = model_name.lower()

        # 架构识别规则
        if any(keyword in model_name_lower for keyword in ["llama", "llama-3", "llama-2"]):
            return "Llama"
        elif any(keyword in model_name_lower for keyword in ["qwen", "qwen2"]):
            return "Qwen"
        elif any(keyword in model_name_lower for keyword in ["mistral"]):
            return "Mistral"
        elif any(keyword in model_name_lower for keyword in ["phi"]):
            return "Phi"
        elif any(keyword in model_name_lower for keyword in ["gpt", "chatgpt"]):
            return "GPT"
        elif any(keyword in model_name_lower for keyword in ["bert"]):
            return "BERT"
        else:
            return "Other"

    def _detect_parameters(self, model_name: str) -> str:
        """从模型名称检测参数量"""
        import re

        # 参数量识别规则
        # 匹配模式：数字+B/M，如 7B, 13B, 70B, 1.8B, 7B-Instruct, 13B-Chat
        param_patterns = [
            r'(\d+\.?\d*)[Bb]',  # 匹配 7B, 13B, 1.8B
            r'(\d+\.?\d*)[Mm]',  # 匹配 7M, 13M
        ]

        for pattern in param_patterns:
            match = re.search(pattern, model_name)
            if match:
                param_value = match.group(1)
                # 如果是小数，转换为标准格式
                if '.' in param_value:
                    param_value = str(float(param_value))
                return f"{param_value}B"

        # 如果没有匹配到，尝试从名称中推断
        if any(keyword in model_name.lower() for keyword in ["tiny", "small"]):
            return "<1B"
        elif any(keyword in model_name.lower() for keyword in ["medium"]):
            return "1-7B"
        elif any(keyword in model_name.lower() for keyword in ["large"]):
            return "7-13B"
        elif any(keyword in model_name.lower() for keyword in ["xlarge", "xl"]):
            return "13-70B"
        else:
            return "Unknown"

    def import_from_local(self, file_path: str, model_name: str, architecture: str, parameters: str) -> Model:
        """从本地上传导入模型"""
        # 获取文件大小
        size = None
        if os.path.exists(file_path):
            size = os.path.getsize(file_path)

        data = {
            "name": model_name,
            "architecture": architecture,
            "parameters": parameters,
            "source": ModelSource.LOCAL_UPLOAD.value,
            "file_path": file_path,
            "size": size,
        }

        # 创建模型
        model = self.create_model(data)

        # 立即更新状态为就绪（因为本地上传文件已经存在，不需要额外处理）
        model.status = ModelStatus.READY
        return self.repository.update(model)

    def import_from_private_repo(self, private_url: str, access_token: str, alias: Optional[str] = None) -> Model:
        """从私有仓库导入模型"""
        model_name = alias or private_url.split("/")[-1]

        # 从模型名称自动识别架构和参数量
        architecture = self._detect_architecture(model_name)
        parameters = self._detect_parameters(model_name)

        data = {
            "name": model_name,
            "architecture": architecture,
            "parameters": parameters,
            "source": ModelSource.PRIVATE_REPO.value,
            "private_url": private_url,
            "alias": alias,
        }

        # 创建模型
        model = self.create_model(data)

        # 立即更新状态为就绪（因为私有仓库导入实际上是元数据导入，不需要实际下载）
        model.status = ModelStatus.READY
        return self.repository.update(model)

    def get_model(self, model_id: int) -> Optional[Model]:
        """获取单个模型"""
        return self.repository.get_by_id(model_id)

    def list_models(self, skip: int = 0, limit: int = 100) -> List[Model]:
        """列出所有模型"""
        return self.repository.get_all(skip=skip, limit=limit)

    def list_models_by_architecture(self, architecture: str, skip: int = 0, limit: int = 100) -> List[Model]:
        """根据架构列出模型"""
        arch = ModelArchitecture(architecture)
        return self.repository.get_by_architecture(arch, skip=skip, limit=limit)

    def list_models_by_status(self, status: str, skip: int = 0, limit: int = 100) -> List[Model]:
        """根据状态列出模型"""
        model_status = ModelStatus(status)
        return self.repository.get_by_status(model_status, skip=skip, limit=limit)

    def update_model(self, model_id: int, data: Dict[str, Any]) -> Model:
        """更新模型"""
        model = self.repository.get_by_id(model_id)
        if not model:
            raise ValueError(f"Model with id {model_id} not found")

        # 更新字段
        if "name" in data:
            model.name = data["name"]
        if "architecture" in data:
            model.architecture = ModelArchitecture(data["architecture"])
        if "parameters" in data:
            model.parameters = data["parameters"]
        if "status" in data:
            model.status = ModelStatus(data["status"])
        if "size" in data:
            model.size = data["size"]
            model.size_display = Model.calculate_size_display(data["size"])
        if "description" in data:
            model.description = data["description"]
        if "tags" in data:
            model.tags = data["tags"]

        return self.repository.update(model)

    def update_model_status(self, model_id: int, status: str, reason: str = "") -> Model:
        """更新模型状态用例"""
        model = self.repository.get_by_id(model_id)
        if not model:
            raise ValueError(f"Model with id {model_id} not found")

        old_status = model.status
        new_status = ModelStatus(status)

        # 调用实体方法更新状态
        if new_status == ModelStatus.READY:
            model.mark_as_ready()
        elif new_status == ModelStatus.IMPORTING:
            model.mark_as_importing()
        elif new_status == ModelStatus.ERROR:
            model.mark_as_error()

        updated_model = self.repository.update(model)

        # 发布状态变更事件
        if old_status != new_status:
            event = ModelStatusChanged(
                event_id=str(uuid.uuid4()),
                occurred_on=datetime.now(),
                model_id=updated_model.id,
                old_status=old_status,
                new_status=new_status,
                reason=reason,
            )
            self._publish_event(event)

        return updated_model

    def _publish_event(self, event):
        """发布领域事件（简化实现）"""
        # 在实际实现中，这里会连接到事件总线
        # 现在只是打印日志
        print(f"[Domain Event] {event.__class__.__name__}: {event}")

    def delete_model(self, model_id: int) -> bool:
        """删除模型"""
        model = self.repository.get_by_id(model_id)
        if not model:
            raise ValueError(f"Model with id {model_id} not found")

        # 如果有本地文件，可以在这里删除
        if model.file_path and os.path.exists(model.file_path):
            # TODO: 实现文件删除逻辑
            pass

        return self.repository.delete(model_id)

    def search_models(self, keyword: str, skip: int = 0, limit: int = 100) -> List[Model]:
        """搜索模型"""
        return self.repository.search(keyword, skip=skip, limit=limit)

    def get_model_count(self) -> int:
        """获取模型总数"""
        return self.repository.count()

    def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        total = self.repository.count()

        # 按架构统计
        arch_stats = {}
        for arch in ModelArchitecture:
            count = len(self.repository.get_by_architecture(arch))
            if count > 0:
                arch_stats[arch.value] = count

        # 按状态统计
        status_stats = {}
        for status in ModelStatus:
            count = len(self.repository.get_by_status(status))
            if count > 0:
                status_stats[status.value] = count

        return {
            "total": total,
            "by_architecture": arch_stats,
            "by_status": status_stats,
        }
