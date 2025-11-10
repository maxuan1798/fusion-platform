"""
Worker 管理器
负责 Worker 注册、心跳上报、与 Server 通信
"""
import logging
import requests
import time
from typing import Optional, Dict, Any
from datetime import datetime
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from .config import WorkerConfig
from .collector import StatusCollector, WorkerStatus

logger = logging.getLogger(__name__)


class WorkerManager:
    """
    Worker 管理器

    参考 GPUStack WorkerManager 实现
    负责:
    1. Worker 注册到 Server
    2. 定期发送心跳
    3. 同步 Worker 状态
    """

    def __init__(self, config: WorkerConfig, collector: StatusCollector):
        """
        初始化 Worker 管理器

        Args:
            config: Worker 配置
            collector: 状态收集器
        """
        self.config = config
        self.collector = collector
        self.worker_id: Optional[int] = None
        self.is_registered = False
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'User-Agent': 'FusionWorkerClient/1.0'
        })

        logger.info(
            f"WorkerManager initialized for {config.node_name} "
            f"(Server: {config.server_url})"
        )

    @retry(
        stop=stop_after_attempt(5),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type((requests.RequestException, ConnectionError)),
        reraise=True
    )
    def register(self) -> bool:
        """
        注册 Worker 到 Server

        使用 tenacity 实现重试机制:
        - 最多重试 5 次
        - 指数退避: 2s, 4s, 8s, 16s, 30s

        Returns:
            bool: 注册是否成功
        """
        try:
            # 收集初始状态
            status = self.collector.collect()

            # 构建注册数据
            register_data = {
                'node_name': self.config.node_name,
                'host_ip': self.config.host_ip,
                'port': self.config.port,
                'gpu_count': status.gpu_count,
                'gpus_info': [gpu.to_dict() for gpu in status.gpus],
                'system_info': status.system_info.to_dict(),
                'location': self.config.location,
                'tags': self.config.tags,
                'max_concurrent_tasks': status.max_concurrent_tasks
            }

            # 发送注册请求
            url = f"{self.config.server_url}/api/workers/register"
            logger.info(f"Registering worker to {url}...")

            response = self.session.post(url, json=register_data, timeout=10)
            response.raise_for_status()

            result = response.json()

            if result.get('success'):
                self.worker_id = result['data']['id']
                self.is_registered = True
                logger.info(
                    f"Worker registered successfully! "
                    f"ID: {self.worker_id}, Name: {self.config.node_name}"
                )
                return True
            else:
                error_msg = result.get('message', 'Unknown error')
                logger.error(f"Worker registration failed: {error_msg}")
                return False

        except requests.RequestException as e:
            logger.error(f"Failed to register worker (will retry): {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error during registration: {e}")
            return False

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type(requests.RequestException),
        reraise=False
    )
    def send_heartbeat(self) -> bool:
        """
        发送心跳到 Server

        心跳包含当前的完整状态信息

        Returns:
            bool: 心跳是否成功
        """
        if not self.is_registered or self.worker_id is None:
            logger.warning("Worker not registered, skipping heartbeat")
            return False

        try:
            # 收集当前状态
            status = self.collector.collect()

            # 构建心跳数据
            heartbeat_data = {
                'gpus_info': [gpu.to_dict() for gpu in status.gpus],
                'system_info': status.system_info.to_dict(),
                'current_tasks': status.current_tasks,
                'timestamp': datetime.now().isoformat()
            }

            # 发送心跳请求
            url = f"{self.config.server_url}/api/workers/{self.worker_id}/heartbeat"

            response = self.session.post(url, json=heartbeat_data, timeout=5)
            response.raise_for_status()

            result = response.json()

            if result.get('success'):
                logger.debug(
                    f"Heartbeat sent successfully "
                    f"(Tasks: {status.current_tasks}/{status.max_concurrent_tasks})"
                )
                return True
            else:
                error_msg = result.get('message', 'Unknown error')
                logger.warning(f"Heartbeat failed: {error_msg}")
                return False

        except requests.RequestException as e:
            logger.warning(f"Failed to send heartbeat (will retry): {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error during heartbeat: {e}")
            return False

    def sync_worker_status(self) -> bool:
        """
        同步 Worker 状态

        这是 GPUStack 中的方法,本质上就是发送心跳
        用于定期调用

        Returns:
            bool: 同步是否成功
        """
        return self.send_heartbeat()

    def get_worker_info(self) -> Optional[Dict[str, Any]]:
        """
        从 Server 获取 Worker 信息

        Returns:
            Worker 信息字典,失败返回 None
        """
        if not self.is_registered or self.worker_id is None:
            logger.warning("Worker not registered")
            return None

        try:
            url = f"{self.config.server_url}/api/workers/{self.worker_id}"
            response = self.session.get(url, timeout=5)
            response.raise_for_status()

            result = response.json()

            if result.get('success'):
                return result['data']
            else:
                logger.warning(f"Failed to get worker info: {result.get('message')}")
                return None

        except Exception as e:
            logger.error(f"Failed to get worker info: {e}")
            return None

    def update_task_count(self, count: int) -> bool:
        """
        更新任务计数到 Server

        Args:
            count: 当前任务数

        Returns:
            bool: 更新是否成功
        """
        if not self.is_registered or self.worker_id is None:
            logger.warning("Worker not registered")
            return False

        try:
            # 更新本地计数
            self.collector.set_current_tasks(count)

            # 发送心跳同步状态
            return self.send_heartbeat()

        except Exception as e:
            logger.error(f"Failed to update task count: {e}")
            return False

    def shutdown(self):
        """
        关闭 Worker 管理器

        发送离线通知到 Server
        """
        if not self.is_registered or self.worker_id is None:
            return

        try:
            url = f"{self.config.server_url}/api/workers/{self.worker_id}/offline"
            response = self.session.post(url, timeout=5)
            response.raise_for_status()

            logger.info(f"Worker {self.worker_id} marked as offline")

        except Exception as e:
            logger.warning(f"Failed to send offline notification: {e}")

        finally:
            self.session.close()

    def is_healthy(self) -> bool:
        """
        检查 Worker 是否健康

        Returns:
            bool: 是否健康
        """
        if not self.is_registered:
            return False

        try:
            # 检查能否连接到 Server
            url = f"{self.config.server_url}/api/workers/{self.worker_id}"
            response = self.session.get(url, timeout=3)
            return response.status_code == 200

        except Exception:
            return False


class HeartbeatThread:
    """
    心跳线程

    参考 GPUStack 的 run_periodically_in_thread 实现
    在后台线程中定期发送心跳
    """

    def __init__(self, manager: WorkerManager, interval: int = 30):
        """
        初始化心跳线程

        Args:
            manager: Worker 管理器
            interval: 心跳间隔 (秒)
        """
        self.manager = manager
        self.interval = interval
        self.running = False
        self._thread = None

        logger.info(f"HeartbeatThread initialized (interval: {interval}s)")

    def start(self):
        """启动心跳线程"""
        import threading

        if self.running:
            logger.warning("HeartbeatThread already running")
            return

        self.running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

        logger.info("HeartbeatThread started")

    def stop(self):
        """停止心跳线程"""
        self.running = False

        if self._thread:
            self._thread.join(timeout=5)

        logger.info("HeartbeatThread stopped")

    def _run(self):
        """心跳线程主循环"""
        while self.running:
            try:
                # 发送心跳
                self.manager.sync_worker_status()

            except Exception as e:
                logger.error(f"Error in heartbeat thread: {e}")

            # 等待下一次心跳
            for _ in range(self.interval):
                if not self.running:
                    break
                time.sleep(1)


# 工具函数

def test_server_connection(server_url: str, timeout: int = 5) -> bool:
    """
    测试与 Server 的连接

    Args:
        server_url: Server URL
        timeout: 超时时间 (秒)

    Returns:
        bool: 连接是否成功
    """
    try:
        url = f"{server_url}/api/workers"
        response = requests.get(url, timeout=timeout)
        return response.status_code == 200

    except Exception as e:
        logger.error(f"Failed to connect to server {server_url}: {e}")
        return False
