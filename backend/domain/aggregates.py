"""
聚合定义
遵循DDD规则：聚合是业务一致性的边界
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Set
from .entities import Model, ModelStatus, ModelArchitecture, ModelSource
from .value_objects import ModelId, ModelSize, ModelParameters, ModelVersion, FilePath


@dataclass
class ModelAggregate:
    """模型聚合根"""
    model: Model
    evaluation_results: List['EvaluationResult'] = field(default_factory=list)
    fusion_tasks: List['FusionTask'] = field(default_factory=list)

    @property
    def id(self) -> ModelId:
        return ModelId(self.model.id)

    def add_evaluation_result(self, result: 'EvaluationResult') -> None:
        """添加评估结果"""
        self.evaluation_results.append(result)

    def add_fusion_task(self, task: 'FusionTask') -> None:
        """添加融合任务"""
        self.fusion_tasks.append(task)

    def get_latest_evaluation(self) -> Optional['EvaluationResult']:
        """获取最新评估结果"""
        if not self.evaluation_results:
            return None
        return sorted(self.evaluation_results, key=lambda x: x.created_at, reverse=True)[0]


@dataclass
class FusionAggregate:
    """模型融合聚合根"""
    task: 'FusionTask'
    source_models: List[Model] = field(default_factory=list)
    target_model: Optional[Model] = None

    def add_source_model(self, model: Model) -> None:
        """添加源模型"""
        self.source_models.append(model)

    def set_target_model(self, model: Model) -> None:
        """设置目标模型"""
        self.target_model = model

    def validate_fusion_compatibility(self) -> bool:
        """验证融合兼容性"""
        if len(self.source_models) < 2:
            return False

        # 检查所有源模型是否具有相同的架构
        architectures = {model.architecture for model in self.source_models}
        return len(architectures) == 1