"""
Worker Client 领域实体
遵循DDD规则：定义核心业务实体
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum


class TaskType(str, Enum):
    """任务类型"""
    FUSION = "fusion"
    MERGE = "merge"
    FPO = "fpo"
    EVALUATION = "evaluation"
    MERGING_EVAL = "merging_eval"


class TaskStatus(str, Enum):
    """任务状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class WorkerStatus(str, Enum):
    """工作节点状态"""
    IDLE = "idle"
    BUSY = "busy"
    OFFLINE = "offline"
    ERROR = "error"


@dataclass
class Task:
    """任务实体"""
    id: str
    type: TaskType
    status: TaskStatus
    config: Dict[str, Any]
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    output: Optional[str] = None
    error: Optional[str] = None
    progress: float = 0.0

    def start(self):
        """开始任务"""
        self.status = TaskStatus.RUNNING
        self.started_at = datetime.now()

    def complete(self, output: str = None):
        """完成任务"""
        self.status = TaskStatus.COMPLETED
        self.completed_at = datetime.now()
        self.output = output
        self.progress = 100.0

    def fail(self, error: str):
        """任务失败"""
        self.status = TaskStatus.FAILED
        self.completed_at = datetime.now()
        self.error = error

    def update_progress(self, progress: float):
        """更新进度"""
        self.progress = max(0.0, min(100.0, progress))

    def is_running(self) -> bool:
        """检查是否正在运行"""
        return self.status == TaskStatus.RUNNING

    def is_completed(self) -> bool:
        """检查是否完成"""
        return self.status == TaskStatus.COMPLETED

    def is_failed(self) -> bool:
        """检查是否失败"""
        return self.status == TaskStatus.FAILED


@dataclass
class WorkerNode:
    """工作节点实体"""
    id: str
    name: str
    status: WorkerStatus
    gpu_type: str
    vram_gb: int
    capabilities: List[str]
    current_task: Optional[Task] = None
    last_heartbeat: datetime = field(default_factory=datetime.now)
    created_at: datetime = field(default_factory=datetime.now)

    def assign_task(self, task: Task):
        """分配任务"""
        if self.status != WorkerStatus.IDLE:
            raise ValueError("Worker is not idle")

        self.current_task = task
        self.status = WorkerStatus.BUSY

    def complete_task(self):
        """完成任务"""
        self.current_task = None
        self.status = WorkerStatus.IDLE

    def update_heartbeat(self):
        """更新心跳"""
        self.last_heartbeat = datetime.now()

    def mark_offline(self):
        """标记为离线"""
        self.status = WorkerStatus.OFFLINE

    def mark_error(self):
        """标记为错误"""
        self.status = WorkerStatus.ERROR

    def has_capability(self, capability: str) -> bool:
        """检查是否具有特定能力"""
        return capability in self.capabilities

    def get_available_vram(self) -> int:
        """获取可用VRAM"""
        # 根据当前任务计算可用VRAM
        if self.current_task:
            # 简单估算：假设任务使用一半VRAM
            return self.vram_gb // 2
        return self.vram_gb