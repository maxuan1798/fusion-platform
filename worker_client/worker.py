"""
Worker 客户端主程序
整合所有组件,实现完整的 Worker 功能
"""
import logging
import signal
import sys
import time
import threading
import requests
from typing import Optional
from pathlib import Path

from .config import WorkerConfig
from .collector import StatusCollector
from .manager import WorkerManager, HeartbeatThread
from .executor import TaskExecutor, TaskResult, TaskStatus
from .api import WorkerAPI

logger = logging.getLogger(__name__)


class Worker:
    """
    Worker 客户端

    参考 GPUStack Worker 架构实现
    整合以下组件:
    1. StatusCollector - 状态收集
    2. WorkerManager - 注册和心跳
    3. TaskExecutor - 任务执行
    4. HeartbeatThread - 后台心跳线程
    """

    def __init__(self, config: WorkerConfig):
        """
        初始化 Worker

        Args:
            config: Worker 配置
        """
        self.config = config
        self.running = False

        # 初始化状态收集器
        self.collector = StatusCollector(
            max_concurrent_tasks=config.max_concurrent_tasks
        )

        # 初始化任务执行器
        self.executor = TaskExecutor(
            workspace_dir=str(Path(config.data_dir) / "tasks"),
            on_task_start=self._on_task_start,
            on_task_complete=self._on_task_complete,
            on_task_failed=self._on_task_failed
        )

        # 初始化 Worker 管理器
        self.manager = WorkerManager(config, self.collector)

        # 初始化心跳线程
        self.heartbeat_thread = HeartbeatThread(
            manager=self.manager,
            interval=config.heartbeat_interval
        )

        # 任务轮询线程
        self.task_poller: Optional[threading.Thread] = None

        # API服务器
        self.api_server: Optional[WorkerAPI] = None

        logger.info(
            f"Worker initialized: {config.node_name} "
            f"(Max tasks: {config.max_concurrent_tasks})"
        )

    def start(self):
        """
        启动 Worker

        执行流程:
        1. 注册到 Server
        2. 启动心跳线程
        3. 启动任务轮询线程
        4. 进入主循环
        """
        logger.info("Starting Worker...")

        try:
            # 1. 注册到 Server
            logger.info("Registering to server...")
            success = self.manager.register()

            if not success:
                logger.error("Failed to register worker, exiting")
                return

            logger.info(
                f"Worker registered successfully! ID: {self.manager.worker_id}"
            )

            # 2. 启动心跳线程
            logger.info("Starting heartbeat thread...")
            self.heartbeat_thread.start()

            # 3. 启动任务轮询线程
            logger.info("Starting task poller...")
            self.task_poller = threading.Thread(target=self._poll_tasks, daemon=True)
            self.task_poller.start()

            # 4. 启动API服务器
            logger.info("Starting API server...")
            self.api_server = WorkerAPI(self)
            api_thread = threading.Thread(
                target=self.api_server.run,
                args=(self.config.api_host, self.config.api_port),
                daemon=True
            )
            api_thread.start()

            # 5. 设置信号处理
            signal.signal(signal.SIGINT, self._signal_handler)
            signal.signal(signal.SIGTERM, self._signal_handler)

            # 6. 进入运行状态
            self.running = True
            logger.info(f"Worker is running! API: {self.config.api_host}:{self.config.api_port}")

            # 主循环 - 执行健康检查
            while self.running:
                self._health_check()
                time.sleep(self.config.health_check_interval)

        except Exception as e:
            logger.error(f"Worker error: {e}", exc_info=True)
            self.shutdown()

    def _poll_tasks(self):
        """
        轮询任务

        定期从 Server 获取待执行的任务
        """
        logger.info(f"Task poller started (interval: {self.config.task_poll_interval}s)")

        while self.running:
            try:
                self._fetch_and_execute_tasks()

            except Exception as e:
                logger.error(f"Error in task poller: {e}")

            # 等待下一次轮询
            for _ in range(self.config.task_poll_interval):
                if not self.running:
                    break
                time.sleep(1)

    def _fetch_and_execute_tasks(self):
        """
        从 Server 获取并执行任务
        """
        if not self.manager.is_registered:
            return

        try:
            # 检查是否有空闲资源
            running_tasks = len(self.executor.get_running_tasks())

            if running_tasks >= self.config.max_concurrent_tasks:
                logger.debug(
                    f"Worker at capacity ({running_tasks}/{self.config.max_concurrent_tasks})"
                )
                return

            # 获取待执行任务
            url = f"{self.config.server_url}/api/workers/{self.manager.worker_id}/tasks"
            response = requests.get(url, timeout=5)
            response.raise_for_status()

            result = response.json()

            if not result.get('success'):
                return

            tasks = result.get('data', [])

            if not tasks:
                return

            # 执行任务
            for task in tasks:
                if running_tasks >= self.config.max_concurrent_tasks:
                    break

                task_id = task.get('task_id')
                logger.info(f"Received task {task_id}, starting execution...")

                # 执行任务
                success = self.executor.execute_task(task)

                if success:
                    running_tasks += 1
                else:
                    logger.error(f"Failed to start task {task_id}")

        except requests.RequestException as e:
            logger.debug(f"Failed to fetch tasks: {e}")
        except Exception as e:
            logger.error(f"Error fetching tasks: {e}")

    def _on_task_start(self, task_id: int):
        """
        任务开始回调

        Args:
            task_id: 任务ID
        """
        logger.info(f"Task {task_id} started")

        # 增加任务计数
        self.collector.increment_tasks()

        # 同步状态到 Server
        self.manager.sync_worker_status()

        # 通知 Server 任务已开始
        try:
            url = f"{self.config.server_url}/api/workers/{self.manager.worker_id}/tasks/{task_id}/start"
            requests.post(url, timeout=5)
        except Exception as e:
            logger.warning(f"Failed to notify task start: {e}")

    def _on_task_complete(self, result: TaskResult):
        """
        任务完成回调

        Args:
            result: 任务结果
        """
        logger.info(
            f"Task {result.task_id} completed "
            f"(duration: {result.duration:.1f}s)"
        )

        # 减少任务计数
        self.collector.decrement_tasks()

        # 同步状态到 Server
        self.manager.sync_worker_status()

        # 通知 Server 任务完成
        try:
            url = f"{self.config.server_url}/api/fusion/tasks/worker-result"
            payload = {
                'worker_id': self.manager.worker_id,
                'task_id': result.task_id,
                'task_type': 'fusion',  # 从任务数据中获取，这里简化处理
                'status': result.status.value,
                'output': result.output,
                'metrics': result.metrics,
                'duration': result.duration
            }
            response = requests.post(url, json=payload, timeout=10)
            if response.status_code == 200:
                logger.info(f"Task {result.task_id} result reported successfully")
            else:
                logger.error(f"Failed to report task result: {response.status_code}")
        except Exception as e:
            logger.error(f"Failed to notify task completion: {e}")

    def _on_task_failed(self, result: TaskResult):
        """
        任务失败回调

        Args:
            result: 任务结果
        """
        logger.error(f"Task {result.task_id} failed: {result.error}")

        # 减少任务计数
        self.collector.decrement_tasks()

        # 同步状态到 Server
        self.manager.sync_worker_status()

        # 通知 Server 任务失败
        try:
            url = f"{self.config.server_url}/api/fusion/tasks/worker-result"
            payload = {
                'worker_id': self.manager.worker_id,
                'task_id': result.task_id,
                'task_type': 'fusion',  # 从任务数据中获取，这里简化处理
                'status': result.status.value,
                'error': result.error,
                'duration': result.duration
            }
            response = requests.post(url, json=payload, timeout=10)
            if response.status_code == 200:
                logger.info(f"Task {result.task_id} failure reported successfully")
            else:
                logger.error(f"Failed to report task failure: {response.status_code}")
        except Exception as e:
            logger.error(f"Failed to notify task failure: {e}")

    def _health_check(self):
        """
        健康检查

        检查 Worker 各组件是否正常运行
        """
        # 检查心跳线程
        if not self.heartbeat_thread.running:
            logger.warning("Heartbeat thread not running, restarting...")
            self.heartbeat_thread.start()

        # 检查任务轮询线程
        if self.task_poller and not self.task_poller.is_alive():
            logger.warning("Task poller not running, restarting...")
            self.task_poller = threading.Thread(target=self._poll_tasks, daemon=True)
            self.task_poller.start()

        # 检查与 Server 的连接
        if not self.manager.is_healthy():
            logger.warning("Connection to server lost, attempting to reconnect...")
            # 可以在这里实现重连逻辑

    def _signal_handler(self, signum, frame):
        """
        信号处理

        Args:
            signum: 信号编号
            frame: 堆栈帧
        """
        logger.info(f"Received signal {signum}, shutting down...")
        self.shutdown()

    def shutdown(self):
        """
        关闭 Worker

        优雅地关闭所有组件
        """
        if not self.running:
            return

        logger.info("Shutting down Worker...")
        self.running = False

        try:
            # 1. 停止心跳线程
            logger.info("Stopping heartbeat thread...")
            self.heartbeat_thread.stop()

            # 2. 停止任务执行器
            logger.info("Stopping task executor...")
            self.executor.shutdown()

            # 3. 通知 Server 离线
            logger.info("Notifying server...")
            self.manager.shutdown()

            logger.info("Worker shutdown complete")

        except Exception as e:
            logger.error(f"Error during shutdown: {e}")

        finally:
            sys.exit(0)

    def get_status(self) -> dict:
        """
        获取 Worker 状态

        Returns:
            状态字典
        """
        status = self.collector.collect()

        return {
            'worker_id': self.manager.worker_id,
            'node_name': self.config.node_name,
            'is_registered': self.manager.is_registered,
            'is_running': self.running,
            'gpu_count': status.gpu_count,
            'current_tasks': status.current_tasks,
            'max_concurrent_tasks': status.max_concurrent_tasks,
            'running_task_ids': self.executor.get_running_tasks()
        }


def main():
    """
    Worker 主程序入口
    """
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('worker.log')
        ]
    )

    # 从环境变量加载配置
    config = WorkerConfig.from_env()

    # 创建并启动 Worker
    worker = Worker(config)

    try:
        worker.start()
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt")
        worker.shutdown()
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        worker.shutdown()
        sys.exit(1)


if __name__ == '__main__':
    main()
