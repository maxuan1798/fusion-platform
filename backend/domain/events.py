"""
领域事件定义
遵循DDD规则：领域事件是不可变的，表示业务中发生的重要事情
"""
from dataclasses import dataclass
from datetime import datetime
from typing import List, Dict, Any
from .value_objects import ModelId
from .entities import ModelStatus, ModelArchitecture


@dataclass(frozen=True)
class DomainEvent:
    """领域事件基类"""
    event_id: str
    occurred_on: datetime
    version: int


@dataclass(frozen=True)
class ModelImported(DomainEvent):
    """模型导入事件"""
    # 所有字段都必须是必需的，不能有默认值
    model_id: ModelId
    model_name: str
    architecture: ModelArchitecture
    parameters: str
    source: str


@dataclass(frozen=True)
class ModelStatusChanged(DomainEvent):
    """模型状态变更事件"""
    model_id: ModelId
    old_status: ModelStatus
    new_status: ModelStatus
    reason: str


@dataclass(frozen=True)
class FusionTaskCreated(DomainEvent):
    """融合任务创建事件"""
    task_id: str
    source_model_ids: List[ModelId]
    target_model_name: str
    fusion_method: str


@dataclass(frozen=True)
class FusionTaskCompleted(DomainEvent):
    """融合任务完成事件"""
    task_id: str
    target_model_id: ModelId
    metrics: Dict[str, Any]


@dataclass(frozen=True)
class EvaluationTaskCreated(DomainEvent):
    """评估任务创建事件"""
    task_id: str
    model_id: ModelId
    evaluation_type: str
    dataset: str


@dataclass(frozen=True)
class EvaluationTaskCompleted(DomainEvent):
    """评估任务完成事件"""
    task_id: str
    model_id: ModelId
    scores: Dict[str, float]
    evaluation_type: str


@dataclass(frozen=True)
class WorkerNodeRegistered(DomainEvent):
    """工作节点注册事件"""
    node_id: str
    node_name: str
    gpu_type: str
    vram_gb: int
    capabilities: List[str]


@dataclass(frozen=True)
class WorkerNodeUnavailable(DomainEvent):
    """工作节点不可用事件"""
    node_id: str
    reason: str
    last_seen: datetime