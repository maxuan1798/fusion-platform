"""
Worker 状态收集器
负责收集 Worker 节点的系统信息、GPU 状态、资源使用情况
"""
import logging
import platform
import psutil
import socket
from typing import Optional, Dict, List
from dataclasses import dataclass, field, asdict

logger = logging.getLogger(__name__)


@dataclass
class GPUInfo:
    """GPU 信息"""
    index: int
    name: str
    total_memory: int  # 总显存 (bytes)
    used_memory: int   # 已用显存 (bytes)
    free_memory: int   # 空闲显存 (bytes)
    gpu_utilization: float  # GPU 利用率 (%)
    memory_utilization: float  # 显存利用率 (%)
    temperature: Optional[float] = None  # 温度 (°C)
    power_usage: Optional[float] = None  # 功耗 (W)
    is_available: bool = True

    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class SystemInfo:
    """系统信息"""
    hostname: str
    platform: str
    os_version: str
    cpu_count: int
    cpu_percent: float
    total_memory: int  # 总内存 (bytes)
    used_memory: int   # 已用内存 (bytes)
    free_memory: int   # 空闲内存 (bytes)
    memory_percent: float
    total_disk: int    # 总磁盘 (bytes)
    used_disk: int     # 已用磁盘 (bytes)
    free_disk: int     # 空闲磁盘 (bytes)
    disk_percent: float

    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class WorkerStatus:
    """Worker 完整状态"""
    system_info: SystemInfo
    gpus: List[GPUInfo] = field(default_factory=list)
    gpu_count: int = 0
    current_tasks: int = 0
    max_concurrent_tasks: int = 2

    def to_dict(self) -> Dict:
        return {
            'system_info': self.system_info.to_dict(),
            'gpus': [gpu.to_dict() for gpu in self.gpus],
            'gpu_count': self.gpu_count,
            'current_tasks': self.current_tasks,
            'max_concurrent_tasks': self.max_concurrent_tasks
        }


class StatusCollector:
    """
    状态收集器

    参考 GPUStack WorkerStatusCollector 实现
    负责收集 Worker 节点的完整状态信息
    """

    def __init__(self, max_concurrent_tasks: int = 2):
        """
        初始化状态收集器

        Args:
            max_concurrent_tasks: 最大并发任务数
        """
        self.max_concurrent_tasks = max_concurrent_tasks
        self._has_nvidia_gpu = self._check_nvidia_gpu()
        self._current_tasks = 0

        logger.info(f"StatusCollector initialized (NVIDIA GPU: {self._has_nvidia_gpu})")

    def _check_nvidia_gpu(self) -> bool:
        """检查是否有 NVIDIA GPU"""
        try:
            import pynvml
            pynvml.nvmlInit()
            device_count = pynvml.nvmlDeviceGetCount()
            logger.info(f"Detected {device_count} NVIDIA GPU(s)")
            return device_count > 0
        except Exception as e:
            logger.warning(f"NVIDIA GPU not available: {e}")
            return False

    def collect_system_info(self) -> SystemInfo:
        """
        收集系统信息

        Returns:
            SystemInfo 对象
        """
        try:
            # CPU 信息
            cpu_count = psutil.cpu_count(logical=True)
            cpu_percent = psutil.cpu_percent(interval=1)

            # 内存信息
            memory = psutil.virtual_memory()

            # 磁盘信息
            disk = psutil.disk_usage('/')

            system_info = SystemInfo(
                hostname=socket.gethostname(),
                platform=platform.system(),
                os_version=platform.version(),
                cpu_count=cpu_count,
                cpu_percent=cpu_percent,
                total_memory=memory.total,
                used_memory=memory.used,
                free_memory=memory.available,
                memory_percent=memory.percent,
                total_disk=disk.total,
                used_disk=disk.used,
                free_disk=disk.free,
                disk_percent=disk.percent
            )

            logger.debug(f"System info collected: CPU {cpu_percent}%, Memory {memory.percent}%")
            return system_info

        except Exception as e:
            logger.error(f"Failed to collect system info: {e}")
            # 返回默认值
            return SystemInfo(
                hostname=socket.gethostname(),
                platform=platform.system(),
                os_version=platform.version(),
                cpu_count=1,
                cpu_percent=0.0,
                total_memory=0,
                used_memory=0,
                free_memory=0,
                memory_percent=0.0,
                total_disk=0,
                used_disk=0,
                free_disk=0,
                disk_percent=0.0
            )

    def collect_gpu_info(self) -> List[GPUInfo]:
        """
        收集 GPU 信息

        如果系统有 NVIDIA GPU,使用 pynvml 收集真实数据
        否则返回 mock 数据用于测试

        Returns:
            GPUInfo 对象列表
        """
        if self._has_nvidia_gpu:
            return self._collect_nvidia_gpu_info()
        else:
            return self._collect_mock_gpu_info()

    def _collect_nvidia_gpu_info(self) -> List[GPUInfo]:
        """收集真实的 NVIDIA GPU 信息"""
        gpus = []

        try:
            import pynvml
            pynvml.nvmlInit()

            device_count = pynvml.nvmlDeviceGetCount()

            for i in range(device_count):
                handle = pynvml.nvmlDeviceGetHandleByIndex(i)

                # 基本信息
                name = pynvml.nvmlDeviceGetName(handle)
                if isinstance(name, bytes):
                    name = name.decode('utf-8')

                # 显存信息
                memory_info = pynvml.nvmlDeviceGetMemoryInfo(handle)

                # GPU 利用率
                utilization = pynvml.nvmlDeviceGetUtilizationRates(handle)

                # 温度 (可选)
                try:
                    temperature = pynvml.nvmlDeviceGetTemperature(
                        handle, pynvml.NVML_TEMPERATURE_GPU
                    )
                except:
                    temperature = None

                # 功耗 (可选)
                try:
                    power_usage = pynvml.nvmlDeviceGetPowerUsage(handle) / 1000.0  # mW -> W
                except:
                    power_usage = None

                gpu_info = GPUInfo(
                    index=i,
                    name=name,
                    total_memory=memory_info.total,
                    used_memory=memory_info.used,
                    free_memory=memory_info.free,
                    gpu_utilization=utilization.gpu,
                    memory_utilization=(memory_info.used / memory_info.total * 100),
                    temperature=temperature,
                    power_usage=power_usage,
                    is_available=(utilization.gpu < 90)  # GPU 利用率 < 90% 认为可用
                )

                gpus.append(gpu_info)

                logger.debug(
                    f"GPU {i}: {name}, "
                    f"Memory: {memory_info.used / 1024**3:.1f}GB / {memory_info.total / 1024**3:.1f}GB, "
                    f"Utilization: {utilization.gpu}%"
                )

            pynvml.nvmlShutdown()

        except Exception as e:
            logger.error(f"Failed to collect NVIDIA GPU info: {e}")
            # 返回空列表
            gpus = []

        return gpus

    def _collect_mock_gpu_info(self) -> List[GPUInfo]:
        """
        生成 Mock GPU 数据 (用于无 GPU 环境测试)

        模拟 2 个 NVIDIA A100 GPU
        """
        gpus = [
            GPUInfo(
                index=0,
                name="NVIDIA A100-SXM4-80GB (Mock)",
                total_memory=80 * 1024 ** 3,  # 80 GB
                used_memory=1 * 1024 ** 3,    # 1 GB
                free_memory=79 * 1024 ** 3,   # 79 GB
                gpu_utilization=5.0,
                memory_utilization=1.25,
                temperature=35.0,
                power_usage=80.0,
                is_available=True
            ),
            GPUInfo(
                index=1,
                name="NVIDIA A100-SXM4-80GB (Mock)",
                total_memory=80 * 1024 ** 3,
                used_memory=512 * 1024 ** 2,  # 0.5 GB
                free_memory=79.5 * 1024 ** 3,
                gpu_utilization=2.0,
                memory_utilization=0.625,
                temperature=33.0,
                power_usage=75.0,
                is_available=True
            )
        ]

        logger.debug("Using mock GPU data (2x NVIDIA A100)")
        return gpus

    def collect(self) -> WorkerStatus:
        """
        收集完整的 Worker 状态

        这是主要的公共接口,返回完整的状态信息

        Returns:
            WorkerStatus 对象
        """
        try:
            # 收集系统信息
            system_info = self.collect_system_info()

            # 收集 GPU 信息
            gpus = self.collect_gpu_info()

            # 构建完整状态
            status = WorkerStatus(
                system_info=system_info,
                gpus=gpus,
                gpu_count=len(gpus),
                current_tasks=self._current_tasks,
                max_concurrent_tasks=self.max_concurrent_tasks
            )

            logger.debug(
                f"Status collected: {status.gpu_count} GPUs, "
                f"{status.current_tasks}/{status.max_concurrent_tasks} tasks"
            )

            return status

        except Exception as e:
            logger.error(f"Failed to collect worker status: {e}")
            # 返回最小状态
            return WorkerStatus(
                system_info=self.collect_system_info(),
                gpus=[],
                gpu_count=0,
                current_tasks=0,
                max_concurrent_tasks=self.max_concurrent_tasks
            )

    def set_current_tasks(self, count: int):
        """
        设置当前任务数

        Args:
            count: 任务数量
        """
        self._current_tasks = max(0, count)
        logger.debug(f"Current tasks updated: {self._current_tasks}")

    def increment_tasks(self):
        """增加任务计数"""
        self._current_tasks += 1
        logger.debug(f"Task count incremented: {self._current_tasks}")

    def decrement_tasks(self):
        """减少任务计数"""
        self._current_tasks = max(0, self._current_tasks - 1)
        logger.debug(f"Task count decremented: {self._current_tasks}")


# 工具函数

def format_bytes(bytes_value: int) -> str:
    """
    格式化字节数为人类可读格式

    Args:
        bytes_value: 字节数

    Returns:
        格式化字符串 (如 "1.5 GB")
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_value < 1024.0:
            return f"{bytes_value:.1f} {unit}"
        bytes_value /= 1024.0
    return f"{bytes_value:.1f} PB"


def format_percent(value: float) -> str:
    """
    格式化百分比

    Args:
        value: 百分比值 (0-100)

    Returns:
        格式化字符串 (如 "75.5%")
    """
    return f"{value:.1f}%"
