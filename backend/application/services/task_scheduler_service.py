"""
任务调度服务
负责将Fusion/Merge/FPO任务分配到可用的Worker节点
参考GPUStack的调度逻辑
"""
from application.services.worker_service import WorkerService
from infrastructure.database import get_session
from infrastructure.database.models import (
    FusionTaskRecord, FusionTaskStatus,
    MergeTaskRecord, MergeTaskStatus,
    FPOTaskRecord, FPOTaskStatus,
    EvaluationTaskRecord, EvaluationTaskStatus
)
import logging
import json

logger = logging.getLogger(__name__)


class TaskSchedulerService:
    """任务调度服务"""

    @staticmethod
    def schedule_fusion_task(task_id):
        """
        调度Fusion任务
        参考GPUStack的模型部署流程
        """
        session = get_session()
        try:
            task = session.query(FusionTaskRecord).filter(
                FusionTaskRecord.id == task_id
            ).first()

            if not task:
                raise ValueError(f"Fusion task {task_id} not found")

            if task.status != FusionTaskStatus.PENDING:
                raise ValueError(f"Task {task_id} is not in pending status")

            # 解析源模型配置
            source_models = json.loads(task.source_models) if task.source_models else []

            # 计算GPU需求 (每个源模型至少需要1个GPU)
            required_gpus = max(len(source_models), 2)  # 至少2个GPU

            # 查找可用Worker
            worker = WorkerService.find_available_worker(
                required_gpus=required_gpus,
                tags=['fusion', 'training']  # 可以通过标签过滤专用的训练节点
            )

            if not worker:
                logger.warning(f"No available worker for fusion task {task_id}")
                task.status = FusionTaskStatus.PENDING
                task.error_message = "No available worker with sufficient resources"
                session.commit()
                return None

            # 分配任务到Worker
            assignment = WorkerService.assign_task(worker['id'], {
                'task_id': task_id,
                'task_type': 'fusion',
                'gpu_indexes': list(range(required_gpus)),
                'resource_requirements': {
                    'gpus': required_gpus,
                    'memory': '60GB',
                    'storage': '100GB'
                }
            })

            # 更新任务状态
            task.status = FusionTaskStatus.RUNNING
            task.logs = f"Task assigned to worker {worker['node_name']}\n"
            task.metadata = json.dumps({
                'worker_id': worker['id'],
                'worker_name': worker['node_name'],
                'gpu_count': required_gpus
            })

            session.commit()

            logger.info(f"Fusion task {task_id} assigned to worker {worker['node_name']}")

            return {
                'task_id': task_id,
                'worker_id': worker['id'],
                'worker_name': worker['node_name'],
                'status': 'running'
            }

        except Exception as e:
            session.rollback()
            logger.error(f"Failed to schedule fusion task {task_id}: {e}")
            raise e
        finally:
            session.close()

    @staticmethod
    def schedule_merge_task(task_id):
        """调度Merge任务"""
        session = get_session()
        try:
            task = session.query(MergeTaskRecord).filter(
                MergeTaskRecord.id == task_id
            ).first()

            if not task:
                raise ValueError(f"Merge task {task_id} not found")

            if task.status != MergeTaskStatus.PENDING:
                raise ValueError(f"Task {task_id} is not in pending status")

            # 解析模型列表
            selected_models = json.loads(task.selected_models) if task.selected_models else []

            # Merge任务通常需要1-2个GPU
            required_gpus = min(len(selected_models), 2)

            # 查找可用Worker
            worker = WorkerService.find_available_worker(
                required_gpus=required_gpus,
                tags=['merge', 'training']
            )

            if not worker:
                logger.warning(f"No available worker for merge task {task_id}")
                task.status = MergeTaskStatus.PENDING
                task.error_message = "No available worker with sufficient resources"
                session.commit()
                return None

            # 分配任务
            WorkerService.assign_task(worker['id'], {
                'task_id': task_id,
                'task_type': 'merge',
                'gpu_indexes': list(range(required_gpus)),
            })

            # 更新任务状态
            task.status = MergeTaskStatus.RUNNING
            task.logs = f"Task assigned to worker {worker['node_name']}\n"

            session.commit()

            logger.info(f"Merge task {task_id} assigned to worker {worker['node_name']}")

            return {
                'task_id': task_id,
                'worker_id': worker['id'],
                'worker_name': worker['node_name'],
                'status': 'running'
            }

        except Exception as e:
            session.rollback()
            logger.error(f"Failed to schedule merge task {task_id}: {e}")
            raise e
        finally:
            session.close()

    @staticmethod
    def schedule_fpo_task(task_id):
        """调度FPO任务"""
        session = get_session()
        try:
            task = session.query(FPOTaskRecord).filter(
                FPOTaskRecord.id == task_id
            ).first()

            if not task:
                raise ValueError(f"FPO task {task_id} not found")

            if task.status != FPOTaskStatus.PENDING:
                raise ValueError(f"Task {task_id} is not in pending status")

            # FPO任务通常需要2个GPU (SFT模型 + Reference模型)
            required_gpus = 2

            # 查找可用Worker
            worker = WorkerService.find_available_worker(
                required_gpus=required_gpus,
                tags=['fpo', 'training']
            )

            if not worker:
                logger.warning(f"No available worker for FPO task {task_id}")
                task.status = FPOTaskStatus.PENDING
                task.error_message = "No available worker with sufficient resources"
                session.commit()
                return None

            # 分配任务
            WorkerService.assign_task(worker['id'], {
                'task_id': task_id,
                'task_type': 'fpo',
                'gpu_indexes': list(range(required_gpus)),
            })

            # 更新任务状态
            task.status = FPOTaskStatus.RUNNING
            task.logs = f"Task assigned to worker {worker['node_name']}\n"

            session.commit()

            logger.info(f"FPO task {task_id} assigned to worker {worker['node_name']}")

            return {
                'task_id': task_id,
                'worker_id': worker['id'],
                'worker_name': worker['node_name'],
                'status': 'running'
            }

        except Exception as e:
            session.rollback()
            logger.error(f"Failed to schedule FPO task {task_id}: {e}")
            raise e
        finally:
            session.close()

    @staticmethod
    def schedule_evaluation_task(task_id):
        """调度评估任务"""
        session = get_session()
        try:
            task = session.query(EvaluationTaskRecord).filter(
                EvaluationTaskRecord.id == task_id
            ).first()

            if not task:
                raise ValueError(f"Evaluation task {task_id} not found")

            if task.status != EvaluationTaskStatus.PENDING:
                raise ValueError(f"Task {task_id} is not in pending status")

            # 评估任务通常需要1个GPU
            required_gpus = 1

            # 查找可用Worker
            worker = WorkerService.find_available_worker(
                required_gpus=required_gpus,
                tags=['evaluation']
            )

            if not worker:
                logger.warning(f"No available worker for evaluation task {task_id}")
                task.status = EvaluationTaskStatus.PENDING
                task.error_message = "No available worker with sufficient resources"
                session.commit()
                return None

            # 分配任务
            WorkerService.assign_task(worker['id'], {
                'task_id': task_id,
                'task_type': 'evaluation',
                'gpu_indexes': [0],
            })

            # 更新任务状态
            task.status = EvaluationTaskStatus.RUNNING
            task.logs = f"Task assigned to worker {worker['node_name']}\n"

            session.commit()

            logger.info(f"Evaluation task {task_id} assigned to worker {worker['node_name']}")

            return {
                'task_id': task_id,
                'worker_id': worker['id'],
                'worker_name': worker['node_name'],
                'status': 'running'
            }

        except Exception as e:
            session.rollback()
            logger.error(f"Failed to schedule evaluation task {task_id}: {e}")
            raise e
        finally:
            session.close()

    @staticmethod
    def on_task_complete(task_id, task_type, worker_id):
        """
        任务完成回调
        释放Worker资源
        """
        try:
            # 通知Worker完成任务
            WorkerService.complete_task(worker_id, {
                'task_id': task_id,
                'task_type': task_type
            })

            logger.info(f"Task {task_id} ({task_type}) completed on worker {worker_id}")

        except Exception as e:
            logger.error(f"Failed to handle task completion: {e}")
            raise e

    @staticmethod
    def on_task_failed(task_id, task_type, worker_id, error_message):
        """
        任务失败回调
        释放Worker资源并记录错误
        """
        try:
            # 通知Worker完成任务 (即使失败也要释放资源)
            WorkerService.complete_task(worker_id, {
                'task_id': task_id,
                'task_type': task_type
            })

            logger.error(f"Task {task_id} ({task_type}) failed on worker {worker_id}: {error_message}")

        except Exception as e:
            logger.error(f"Failed to handle task failure: {e}")
            raise e

    @staticmethod
    def reschedule_pending_tasks():
        """
        重新调度pending状态的任务
        可以定期调用此方法
        """
        session = get_session()
        try:
            # 查找pending状态的任务
            fusion_tasks = session.query(FusionTaskRecord).filter(
                FusionTaskRecord.status == FusionTaskStatus.PENDING
            ).all()

            merge_tasks = session.query(MergeTaskRecord).filter(
                MergeTaskRecord.status == MergeTaskStatus.PENDING
            ).all()

            fpo_tasks = session.query(FPOTaskRecord).filter(
                FPOTaskRecord.status == FPOTaskStatus.PENDING
            ).all()

            evaluation_tasks = session.query(EvaluationTaskRecord).filter(
                EvaluationTaskRecord.status == EvaluationTaskStatus.PENDING
            ).all()

            scheduled = 0

            # 尝试调度
            for task in fusion_tasks:
                try:
                    result = TaskSchedulerService.schedule_fusion_task(task.id)
                    if result:
                        scheduled += 1
                except Exception as e:
                    logger.error(f"Failed to reschedule fusion task {task.id}: {e}")

            for task in merge_tasks:
                try:
                    result = TaskSchedulerService.schedule_merge_task(task.id)
                    if result:
                        scheduled += 1
                except Exception as e:
                    logger.error(f"Failed to reschedule merge task {task.id}: {e}")

            for task in fpo_tasks:
                try:
                    result = TaskSchedulerService.schedule_fpo_task(task.id)
                    if result:
                        scheduled += 1
                except Exception as e:
                    logger.error(f"Failed to reschedule FPO task {task.id}: {e}")

            for task in evaluation_tasks:
                try:
                    result = TaskSchedulerService.schedule_evaluation_task(task.id)
                    if result:
                        scheduled += 1
                except Exception as e:
                    logger.error(f"Failed to reschedule evaluation task {task.id}: {e}")

            logger.info(f"Rescheduled {scheduled} pending tasks")

            return scheduled

        finally:
            session.close()
