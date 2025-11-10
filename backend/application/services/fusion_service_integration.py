"""
Fusion服务集成任务调度
在创建Fusion任务后自动调度到Worker节点
"""
from application.services.task_scheduler_service import TaskSchedulerService
import logging

logger = logging.getLogger(__name__)


def on_fusion_task_created(task_id):
    """
    Fusion任务创建后的回调
    自动触发任务调度
    """
    try:
        logger.info(f"Fusion task {task_id} created, scheduling to worker...")
        result = TaskSchedulerService.schedule_fusion_task(task_id)

        if result:
            logger.info(f"Fusion task {task_id} scheduled to worker {result['worker_name']}")
        else:
            logger.warning(f"Fusion task {task_id} could not be scheduled, will retry later")

    except Exception as e:
        logger.error(f"Error scheduling fusion task {task_id}: {e}")


def on_merge_task_created(task_id):
    """Merge任务创建后的回调"""
    try:
        logger.info(f"Merge task {task_id} created, scheduling to worker...")
        result = TaskSchedulerService.schedule_merge_task(task_id)

        if result:
            logger.info(f"Merge task {task_id} scheduled to worker {result['worker_name']}")
        else:
            logger.warning(f"Merge task {task_id} could not be scheduled, will retry later")

    except Exception as e:
        logger.error(f"Error scheduling merge task {task_id}: {e}")


def on_fpo_task_created(task_id):
    """FPO任务创建后的回调"""
    try:
        logger.info(f"FPO task {task_id} created, scheduling to worker...")
        result = TaskSchedulerService.schedule_fpo_task(task_id)

        if result:
            logger.info(f"FPO task {task_id} scheduled to worker {result['worker_name']}")
        else:
            logger.warning(f"FPO task {task_id} could not be scheduled, will retry later")

    except Exception as e:
        logger.error(f"Error scheduling FPO task {task_id}: {e}")


def on_evaluation_task_created(task_id):
    """评估任务创建后的回调"""
    try:
        logger.info(f"Evaluation task {task_id} created, scheduling to worker...")
        result = TaskSchedulerService.schedule_evaluation_task(task_id)

        if result:
            logger.info(f"Evaluation task {task_id} scheduled to worker {result['worker_name']}")
        else:
            logger.warning(f"Evaluation task {task_id} could not be scheduled, will retry later")

    except Exception as e:
        logger.error(f"Error scheduling evaluation task {task_id}: {e}")
