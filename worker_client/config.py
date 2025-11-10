"""
Worker Client 配置
"""
import os
from dataclasses import dataclass, field
from typing import Optional, List


@dataclass
class WorkerConfig:
    """Worker 客户端配置"""

    # Server 配置
    server_url: str = "http://localhost:8000"

    # Worker 基本信息
    node_name: Optional[str] = None  # None 则使用主机名
    host_ip: str = "127.0.0.1"
    port: int = 8001
    location: Optional[str] = None
    tags: List[str] = field(default_factory=lambda: ["training", "fusion"])
    max_concurrent_tasks: int = 2

    # API 服务器配置
    api_host: str = "0.0.0.0"
    api_port: int = 8002

    # 目录配置
    data_dir: str = field(default_factory=lambda: os.path.expanduser("~/.fusion_worker"))
    log_dir: Optional[str] = None
    cache_dir: Optional[str] = None

    # 心跳配置
    heartbeat_interval: int = 30  # 秒
    heartbeat_timeout: int = 120  # 秒

    # 健康检查配置
    health_check_interval: int = 5  # 秒
    health_check_timeout: int = 10  # 秒

    # 任务配置
    task_poll_interval: int = 10  # 秒
    task_executor_workers: int = 2  # 并发执行器数量

    # GPU 配置
    gpu_check_interval: int = 15  # 秒
    system_check_interval: int = 30  # 秒

    # 调试
    debug: bool = False

    def __post_init__(self):
        """初始化后处理"""
        if self.log_dir is None:
            self.log_dir = os.path.join(self.data_dir, "logs")

        if self.cache_dir is None:
            self.cache_dir = os.path.join(self.data_dir, "cache")

        # 创建目录
        for directory in [self.data_dir, self.log_dir, self.cache_dir]:
            os.makedirs(directory, exist_ok=True)

    @classmethod
    def from_env(cls) -> "WorkerConfig":
        """从环境变量创建配置"""
        return cls(
            server_url=os.getenv("FUSION_SERVER_URL", "http://localhost:8000"),
            node_name=os.getenv("FUSION_WORKER_NAME"),
            host_ip=os.getenv("FUSION_WORKER_IP", "127.0.0.1"),
            port=int(os.getenv("FUSION_WORKER_PORT", "8001")),
            location=os.getenv("FUSION_WORKER_LOCATION"),
            tags=os.getenv("FUSION_WORKER_TAGS", "training,fusion").split(","),
            max_concurrent_tasks=int(os.getenv("FUSION_MAX_TASKS", "2")),
            data_dir=os.getenv("FUSION_DATA_DIR", os.path.expanduser("~/.fusion_worker")),
            api_host=os.getenv("FUSION_API_HOST", "0.0.0.0"),
            api_port=int(os.getenv("FUSION_API_PORT", "8002")),
            debug=os.getenv("FUSION_DEBUG", "false").lower() == "true",
        )
