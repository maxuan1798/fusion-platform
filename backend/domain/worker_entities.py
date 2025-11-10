"""
GPU Worker Node Domain Entities

Domain entities for GPU worker node management following DDD principles.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from datetime import datetime
from enum import Enum


class WorkerStatus(Enum):
    """Worker node status enumeration"""
    ONLINE = "online"
    OFFLINE = "offline"
    BUSY = "busy"
    MAINTENANCE = "maintenance"
    ERROR = "error"


class GPUStatus(Enum):
    """GPU status enumeration"""
    AVAILABLE = "available"
    IN_USE = "in_use"
    ERROR = "error"


@dataclass
class GPUInfo:
    """GPU device information"""
    gpu_id: int  # GPU index on the node
    gpu_name: str  # e.g., "NVIDIA A100-SXM4-80GB"
    gpu_uuid: str  # Unique GPU identifier
    total_memory: int  # Total memory in MB
    used_memory: int  # Used memory in MB
    free_memory: int  # Free memory in MB
    temperature: Optional[float] = None  # GPU temperature in Celsius
    utilization: Optional[float] = None  # GPU utilization percentage (0-100)
    power_usage: Optional[float] = None  # Power usage in Watts
    status: GPUStatus = GPUStatus.AVAILABLE

    def get_memory_usage_percent(self) -> float:
        """Calculate memory usage percentage"""
        if self.total_memory == 0:
            return 0.0
        return (self.used_memory / self.total_memory) * 100

    def is_available(self) -> bool:
        """Check if GPU is available for new tasks"""
        return self.status == GPUStatus.AVAILABLE and self.get_memory_usage_percent() < 90


@dataclass
class WorkerResources:
    """Worker node system resources"""
    cpu_count: int
    cpu_usage: float  # Percentage (0-100)
    total_memory: int  # Total RAM in MB
    used_memory: int  # Used RAM in MB
    free_memory: int  # Free RAM in MB
    disk_total: int  # Total disk in GB
    disk_used: int  # Used disk in GB
    disk_free: int  # Free disk in GB
    network_sent: int  # Network bytes sent
    network_recv: int  # Network bytes received

    def get_memory_usage_percent(self) -> float:
        """Calculate memory usage percentage"""
        if self.total_memory == 0:
            return 0.0
        return (self.used_memory / self.total_memory) * 100

    def get_disk_usage_percent(self) -> float:
        """Calculate disk usage percentage"""
        if self.disk_total == 0:
            return 0.0
        return (self.disk_used / self.disk_total) * 100


@dataclass
class WorkerNode:
    """GPU Worker Node domain entity"""
    node_name: str  # Unique node identifier
    host_ip: str  # IP address
    port: int  # Service port

    # GPU information
    gpu_count: int
    gpus: List[GPUInfo]

    # System resources
    resources: WorkerResources

    # Node metadata
    status: WorkerStatus = WorkerStatus.ONLINE
    location: Optional[str] = None  # Physical location or datacenter
    tags: List[str] = field(default_factory=list)  # Tags for categorization

    # Capacity and limits
    max_concurrent_tasks: int = 2  # Maximum concurrent tasks
    current_tasks: int = 0  # Current running tasks

    # Optional fields
    id: Optional[int] = None
    version: Optional[str] = None  # Worker client version
    last_heartbeat: Optional[datetime] = None
    registered_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Post initialization validation"""
        if not self.node_name:
            raise ValueError("Node name is required")
        if not self.host_ip:
            raise ValueError("Host IP is required")
        if self.port <= 0 or self.port > 65535:
            raise ValueError("Invalid port number")
        if self.gpu_count != len(self.gpus):
            raise ValueError("GPU count mismatch with GPU list length")

    def get_available_gpus(self) -> List[GPUInfo]:
        """Get list of available GPUs"""
        return [gpu for gpu in self.gpus if gpu.is_available()]

    def get_total_gpu_memory(self) -> int:
        """Get total GPU memory across all GPUs in MB"""
        return sum(gpu.total_memory for gpu in self.gpus)

    def get_used_gpu_memory(self) -> int:
        """Get total used GPU memory across all GPUs in MB"""
        return sum(gpu.used_memory for gpu in self.gpus)

    def get_gpu_utilization_avg(self) -> float:
        """Get average GPU utilization across all GPUs"""
        if not self.gpus:
            return 0.0
        utilizations = [gpu.utilization for gpu in self.gpus if gpu.utilization is not None]
        if not utilizations:
            return 0.0
        return sum(utilizations) / len(utilizations)

    def can_accept_task(self) -> bool:
        """Check if worker can accept new tasks"""
        return (
            self.status == WorkerStatus.ONLINE and
            self.current_tasks < self.max_concurrent_tasks and
            len(self.get_available_gpus()) > 0
        )

    def update_heartbeat(self):
        """Update last heartbeat timestamp"""
        self.last_heartbeat = datetime.now()

    def assign_task(self) -> bool:
        """Assign a new task to this worker"""
        if not self.can_accept_task():
            return False
        self.current_tasks += 1
        if self.current_tasks >= self.max_concurrent_tasks:
            self.status = WorkerStatus.BUSY
        return True

    def release_task(self):
        """Release a task from this worker"""
        if self.current_tasks > 0:
            self.current_tasks -= 1
        if self.current_tasks < self.max_concurrent_tasks and self.status == WorkerStatus.BUSY:
            self.status = WorkerStatus.ONLINE

    def mark_offline(self):
        """Mark worker as offline"""
        self.status = WorkerStatus.OFFLINE

    def mark_online(self):
        """Mark worker as online"""
        if self.current_tasks >= self.max_concurrent_tasks:
            self.status = WorkerStatus.BUSY
        else:
            self.status = WorkerStatus.ONLINE

    def mark_maintenance(self):
        """Mark worker as in maintenance"""
        self.status = WorkerStatus.MAINTENANCE

    def mark_error(self):
        """Mark worker as error state"""
        self.status = WorkerStatus.ERROR

    def to_summary_dict(self) -> Dict[str, Any]:
        """Convert to summary dictionary for API response"""
        return {
            "id": self.id,
            "node_name": self.node_name,
            "host_ip": self.host_ip,
            "port": self.port,
            "status": self.status.value,
            "gpu_count": self.gpu_count,
            "available_gpus": len(self.get_available_gpus()),
            "current_tasks": self.current_tasks,
            "max_concurrent_tasks": self.max_concurrent_tasks,
            "location": self.location,
            "last_heartbeat": self.last_heartbeat.isoformat() if self.last_heartbeat else None,
        }


@dataclass
class WorkerRegistration:
    """Worker registration request"""
    node_name: str
    host_ip: str
    port: int
    gpu_info: List[Dict[str, Any]]  # Raw GPU info from worker
    system_info: Dict[str, Any]  # Raw system info from worker
    version: Optional[str] = None
    location: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    max_concurrent_tasks: int = 2


@dataclass
class WorkerHeartbeat:
    """Worker heartbeat data"""
    node_name: str
    status: str
    current_tasks: int
    gpu_info: List[Dict[str, Any]]  # Updated GPU info
    system_resources: Dict[str, Any]  # Updated system resources
    timestamp: datetime = field(default_factory=datetime.now)
