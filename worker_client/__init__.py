"""
Fusion Platform Worker Client

基于 GPUStack 架构实现的 Worker 客户端
用于执行模型训练任务 (Fusion/Merge/FPO/Evaluation)
"""

__version__ = "1.0.0"

from .config import WorkerConfig
from .collector import StatusCollector, GPUInfo, SystemInfo, WorkerStatus
from .manager import WorkerManager, HeartbeatThread
from .executor import TaskExecutor, TaskType, TaskStatus, TaskResult
from .worker import Worker

__all__ = [
    # 配置
    "WorkerConfig",
    # 状态收集
    "StatusCollector",
    "GPUInfo",
    "SystemInfo",
    "WorkerStatus",
    # Worker 管理
    "WorkerManager",
    "HeartbeatThread",
    # 任务执行
    "TaskExecutor",
    "TaskType",
    "TaskStatus",
    "TaskResult",
    # 主 Worker
    "Worker",
]
