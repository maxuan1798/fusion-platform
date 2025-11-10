"""
Worker节点监控脚本
定期检查Worker心跳超时并重新调度任务
参考GPUStack的监控机制
"""
import sys
import os
import time
import logging
from datetime import datetime, timedelta

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from infrastructure.database import get_session
from infrastructure.database.models import WorkerNodeRecord, WorkerNodeStatus
from application.services.task_scheduler_service import TaskSchedulerService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def check_worker_heartbeats():
    """检查Worker心跳超时"""
    session = get_session()
    try:
        timeout_threshold = datetime.utcnow() - timedelta(seconds=120)  # 2分钟超时

        # 查找可能超时的Worker
        workers = session.query(WorkerNodeRecord).filter(
            WorkerNodeRecord.status.in_([WorkerNodeStatus.ONLINE, WorkerNodeStatus.BUSY])
        ).all()

        offline_count = 0

        for worker in workers:
            if worker.last_heartbeat and worker.last_heartbeat < timeout_threshold:
                logger.warning(f"Worker {worker.node_name} heartbeat timeout, marking as offline")
                worker.status = WorkerNodeStatus.OFFLINE
                worker.updated_at = datetime.utcnow()
                offline_count += 1

        if offline_count > 0:
            session.commit()
            logger.info(f"Marked {offline_count} workers as offline due to heartbeat timeout")

    except Exception as e:
        logger.error(f"Error checking worker heartbeats: {e}")
        session.rollback()
    finally:
        session.close()


def reschedule_pending_tasks():
    """重新调度pending状态的任务"""
    try:
        scheduled = TaskSchedulerService.reschedule_pending_tasks()
        if scheduled > 0:
            logger.info(f"Rescheduled {scheduled} pending tasks")
    except Exception as e:
        logger.error(f"Error rescheduling tasks: {e}")


def main():
    """主循环"""
    logger.info("Starting Worker Monitor...")

    check_interval = 30  # 30秒检查一次
    reschedule_interval = 60  # 60秒尝试重新调度一次

    last_reschedule = time.time()

    try:
        while True:
            # 检查心跳
            check_worker_heartbeats()

            # 定期重新调度
            current_time = time.time()
            if current_time - last_reschedule >= reschedule_interval:
                reschedule_pending_tasks()
                last_reschedule = current_time

            # 等待下一次检查
            time.sleep(check_interval)

    except KeyboardInterrupt:
        logger.info("Worker Monitor stopped by user")
    except Exception as e:
        logger.error(f"Worker Monitor crashed: {e}")
        raise


if __name__ == "__main__":
    main()
