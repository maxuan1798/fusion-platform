"""
Worker服务层
处理Worker节点的注册、心跳、状态管理等业务逻辑
"""
from datetime import datetime, timedelta
from sqlalchemy import and_
from infrastructure.database import get_session
from infrastructure.database.models import WorkerNodeRecord, WorkerNodeStatus
import json
import secrets
import logging

logger = logging.getLogger(__name__)


class WorkerService:
    """Worker服务"""

    @staticmethod
    def get_workers(status=None):
        """获取Worker列表"""
        session = get_session()
        try:
            query = session.query(WorkerNodeRecord)
            if status:
                query = query.filter(WorkerNodeRecord.status == status)

            # 按注册时间倒序
            workers = query.order_by(WorkerNodeRecord.registered_at.desc()).all()

            # 检查心跳超时,更新状态
            for worker in workers:
                WorkerService._check_heartbeat_timeout(session, worker)

            session.commit()

            return [worker.to_dict() for worker in workers]
        finally:
            session.close()

    @staticmethod
    def get_worker_by_id(worker_id):
        """根据ID获取Worker"""
        session = get_session()
        try:
            worker = session.query(WorkerNodeRecord).filter(
                WorkerNodeRecord.id == worker_id
            ).first()

            if not worker:
                return None

            # 检查心跳超时
            WorkerService._check_heartbeat_timeout(session, worker)
            session.commit()

            return worker.to_dict()
        finally:
            session.close()

    @staticmethod
    def register_worker(data):
        """注册Worker节点"""
        session = get_session()
        try:
            # 支持两种字段名: gpu_info/gpus_info, system_info/system_resources
            gpu_data = data.get('gpus_info') or data.get('gpu_info', [])
            system_data = data.get('system_info') or data.get('system_resources', {})

            # 检查是否已存在
            existing = session.query(WorkerNodeRecord).filter(
                WorkerNodeRecord.node_name == data['node_name']
            ).first()

            if existing:
                # 如果已存在,更新信息并重新激活
                logger.info(f"Worker {data['node_name']} already exists, updating...")
                existing.host_ip = data['host_ip']
                existing.port = data['port']
                existing.gpu_count = data.get('gpu_count') or len(gpu_data)
                existing.gpus_info = json.dumps(gpu_data)
                existing.resources_info = json.dumps(system_data)
                existing.status = WorkerNodeStatus.ONLINE
                existing.location = data.get('location')
                existing.tags = ','.join(data.get('tags', [])) if data.get('tags') else None
                existing.max_concurrent_tasks = data.get('max_concurrent_tasks', 2)
                existing.version = data.get('version')
                existing.last_heartbeat = datetime.utcnow()
                existing.updated_at = datetime.utcnow()

                session.commit()

                result = existing.to_dict()
                result['token'] = WorkerService._generate_token(existing.id)
                return result

            # 创建新Worker
            worker = WorkerNodeRecord(
                node_name=data['node_name'],
                host_ip=data['host_ip'],
                port=data['port'],
                gpu_count=data.get('gpu_count') or len(gpu_data),
                gpus_info=json.dumps(gpu_data),
                resources_info=json.dumps(system_data),
                status=WorkerNodeStatus.ONLINE,
                location=data.get('location'),
                tags=','.join(data.get('tags', [])) if data.get('tags') else None,
                max_concurrent_tasks=data.get('max_concurrent_tasks', 2),
                current_tasks=0,
                version=data.get('version'),
                last_heartbeat=datetime.utcnow()
            )

            session.add(worker)
            session.commit()

            logger.info(f"Worker {worker.node_name} registered with ID {worker.id}")

            result = worker.to_dict()
            result['token'] = WorkerService._generate_token(worker.id)
            return result

        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    @staticmethod
    def update_heartbeat(worker_id, data):
        """更新Worker心跳"""
        session = get_session()
        try:
            worker = session.query(WorkerNodeRecord).filter(
                WorkerNodeRecord.id == worker_id
            ).first()

            if not worker:
                raise ValueError(f"Worker {worker_id} not found")

            # 更新状态
            if data.get('status'):
                worker.status = data['status']

            # 更新当前任务数
            if 'current_tasks' in data:
                worker.current_tasks = data['current_tasks']

                # 根据任务数更新状态
                if worker.current_tasks >= worker.max_concurrent_tasks:
                    worker.status = WorkerNodeStatus.BUSY
                elif worker.current_tasks > 0:
                    worker.status = WorkerNodeStatus.ONLINE

            # 更新GPU信息 (支持两种字段名)
            gpu_data = data.get('gpus_info') or data.get('gpu_info')
            if gpu_data:
                worker.gpus_info = json.dumps(gpu_data)

            # 更新系统资源信息 (支持两种字段名)
            system_data = data.get('system_info') or data.get('system_resources')
            if system_data:
                worker.resources_info = json.dumps(system_data)

            # 更新心跳时间
            worker.last_heartbeat = datetime.utcnow()
            worker.updated_at = datetime.utcnow()

            session.commit()

            logger.debug(f"Worker {worker.node_name} heartbeat updated")

            return worker.to_dict()

        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    @staticmethod
    def update_worker_status(worker_id, status):
        """更新Worker状态"""
        session = get_session()
        try:
            worker = session.query(WorkerNodeRecord).filter(
                WorkerNodeRecord.id == worker_id
            ).first()

            if not worker:
                raise ValueError(f"Worker {worker_id} not found")

            # 验证状态值
            valid_statuses = [s.value for s in WorkerNodeStatus]
            if status not in valid_statuses:
                raise ValueError(f"Invalid status: {status}")

            worker.status = status
            worker.updated_at = datetime.utcnow()

            session.commit()

            logger.info(f"Worker {worker.node_name} status updated to {status}")

            return worker.to_dict()

        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    @staticmethod
    def delete_worker(worker_id):
        """删除Worker节点"""
        session = get_session()
        try:
            worker = session.query(WorkerNodeRecord).filter(
                WorkerNodeRecord.id == worker_id
            ).first()

            if not worker:
                raise ValueError(f"Worker {worker_id} not found")

            # 检查是否有正在运行的任务
            if worker.current_tasks > 0:
                raise ValueError(f"Worker {worker.node_name} has {worker.current_tasks} running tasks")

            session.delete(worker)
            session.commit()

            logger.info(f"Worker {worker.node_name} deleted")

        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    @staticmethod
    def get_worker_stats():
        """获取Worker统计信息"""
        session = get_session()
        try:
            workers = session.query(WorkerNodeRecord).all()

            # 检查心跳超时
            for worker in workers:
                WorkerService._check_heartbeat_timeout(session, worker)
            session.commit()

            # 重新获取更新后的workers
            workers = session.query(WorkerNodeRecord).all()

            total = len(workers)
            online = len([w for w in workers if w.status == WorkerNodeStatus.ONLINE])
            busy = len([w for w in workers if w.status == WorkerNodeStatus.BUSY])
            offline = len([w for w in workers if w.status == WorkerNodeStatus.OFFLINE])

            total_gpus = sum([w.gpu_count for w in workers])

            # 计算可用GPU
            available_gpus = 0
            for worker in workers:
                if worker.status in [WorkerNodeStatus.ONLINE, WorkerNodeStatus.BUSY]:
                    gpus = json.loads(worker.gpus_info) if worker.gpus_info else []
                    available_gpus += len([g for g in gpus if g.get('is_available') == True])

            return {
                "total": total,
                "online": online,
                "busy": busy,
                "offline": offline,
                "total_gpus": total_gpus,
                "available_gpus": available_gpus
            }

        finally:
            session.close()

    @staticmethod
    def assign_task(worker_id, task_data):
        """分配任务到Worker"""
        session = get_session()
        try:
            worker = session.query(WorkerNodeRecord).filter(
                WorkerNodeRecord.id == worker_id
            ).first()

            if not worker:
                raise ValueError(f"Worker {worker_id} not found")

            if worker.status not in [WorkerNodeStatus.ONLINE, WorkerNodeStatus.BUSY]:
                raise ValueError(f"Worker {worker.node_name} is not available (status: {worker.status})")

            if worker.current_tasks >= worker.max_concurrent_tasks:
                raise ValueError(f"Worker {worker.node_name} has reached max concurrent tasks")

            # 增加当前任务数
            worker.current_tasks += 1

            # 更新状态
            if worker.current_tasks >= worker.max_concurrent_tasks:
                worker.status = WorkerNodeStatus.BUSY

            worker.updated_at = datetime.utcnow()
            session.commit()

            logger.info(f"Task {task_data.get('task_id')} assigned to Worker {worker.node_name}")

            return {
                "worker_id": worker.id,
                "worker_name": worker.node_name,
                "current_tasks": worker.current_tasks,
                "status": worker.status.value
            }

        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    @staticmethod
    def complete_task(worker_id, task_data):
        """完成任务"""
        session = get_session()
        try:
            worker = session.query(WorkerNodeRecord).filter(
                WorkerNodeRecord.id == worker_id
            ).first()

            if not worker:
                raise ValueError(f"Worker {worker_id} not found")

            # 减少当前任务数
            if worker.current_tasks > 0:
                worker.current_tasks -= 1

            # 更新状态
            if worker.current_tasks < worker.max_concurrent_tasks:
                if worker.status == WorkerNodeStatus.BUSY:
                    worker.status = WorkerNodeStatus.ONLINE

            worker.updated_at = datetime.utcnow()
            session.commit()

            logger.info(f"Task {task_data.get('task_id')} completed on Worker {worker.node_name}")

            return {
                "worker_id": worker.id,
                "worker_name": worker.node_name,
                "current_tasks": worker.current_tasks,
                "status": worker.status.value
            }

        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    @staticmethod
    def find_available_worker(required_gpus=1, tags=None):
        """查找可用的Worker节点"""
        session = get_session()
        try:
            query = session.query(WorkerNodeRecord).filter(
                and_(
                    WorkerNodeRecord.status.in_([WorkerNodeStatus.ONLINE, WorkerNodeStatus.BUSY]),
                    WorkerNodeRecord.current_tasks < WorkerNodeRecord.max_concurrent_tasks,
                    WorkerNodeRecord.gpu_count >= required_gpus
                )
            )

            # 标签过滤
            if tags:
                for tag in tags:
                    query = query.filter(WorkerNodeRecord.tags.like(f'%{tag}%'))

            # 按当前任务数排序,优先选择负载低的
            workers = query.order_by(WorkerNodeRecord.current_tasks.asc()).all()

            # 进一步检查可用GPU
            for worker in workers:
                gpus = json.loads(worker.gpus_info) if worker.gpus_info else []
                available = len([g for g in gpus if g.get('is_available') == True])
                if available >= required_gpus:
                    return worker.to_dict()

            return None

        finally:
            session.close()

    @staticmethod
    def _check_heartbeat_timeout(session, worker):
        """检查心跳超时"""
        if not worker.last_heartbeat:
            return

        timeout_threshold = datetime.utcnow() - timedelta(seconds=120)  # 2分钟超时

        if worker.last_heartbeat < timeout_threshold:
            if worker.status != WorkerNodeStatus.OFFLINE:
                logger.warning(f"Worker {worker.node_name} heartbeat timeout, marking as offline")
                worker.status = WorkerNodeStatus.OFFLINE
                worker.updated_at = datetime.utcnow()

    @staticmethod
    def _generate_token(worker_id):
        """生成Worker认证token"""
        # 生成随机token
        token = secrets.token_urlsafe(32)
        return f"worker_{worker_id}_{token}"

    # ==================== Worker Client 专用方法 ====================

    @staticmethod
    def get_pending_tasks(worker_id):
        """
        获取 Worker 的待执行任务列表

        此方法返回分配给该 Worker 但尚未开始执行的任务
        Worker Client 通过轮询此接口获取新任务

        Returns:
            list: 任务列表，每个任务包含 task_id, task_type, parameters
        """
        from infrastructure.database.models import (
            FusionTaskRecord, MergeTaskRecord,
            FPOTaskRecord, EvaluationTaskRecord
        )

        session = get_session()
        try:
            # 验证 Worker 存在
            worker = session.query(WorkerNodeRecord).filter(
                WorkerNodeRecord.id == worker_id
            ).first()

            if not worker:
                raise ValueError(f"Worker {worker_id} not found")

            tasks = []

            # 查询各类型任务表中分配给该 Worker 的 pending 任务

            # 1. Fusion 任务
            fusion_tasks = session.query(FusionTaskRecord).filter(
                and_(
                    FusionTaskRecord.worker_id == worker_id,
                    FusionTaskRecord.status == 'pending'
                )
            ).all()

            for task in fusion_tasks:
                tasks.append({
                    'task_id': task.id,
                    'task_type': 'fusion',
                    'parameters': {
                        'name': task.name,
                        'model_ids': json.loads(task.model_ids) if task.model_ids else [],
                        'fusion_method': task.fusion_method,
                        'weights': json.loads(task.weights) if task.weights else None,
                        'output_path': f'/models/fusion_{task.id}'
                    }
                })

            # 2. Merge 任务
            merge_tasks = session.query(MergeTaskRecord).filter(
                and_(
                    MergeTaskRecord.worker_id == worker_id,
                    MergeTaskRecord.status == 'pending'
                )
            ).all()

            for task in merge_tasks:
                merge_config = json.loads(task.merge_config) if task.merge_config else {}
                tasks.append({
                    'task_id': task.id,
                    'task_type': 'merge',
                    'parameters': {
                        'name': task.name,
                        'merge_config': merge_config,
                        'output_path': f'/models/merge_{task.id}'
                    }
                })

            # 3. InfiFPO 任务
            fpo_tasks = session.query(FPOTaskRecord).filter(
                and_(
                    FPOTaskRecord.worker_id == worker_id,
                    FPOTaskRecord.status == 'pending'
                )
            ).all()

            for task in fpo_tasks:
                tasks.append({
                    'task_id': task.id,
                    'task_type': 'fpo',
                    'parameters': {
                        'name': task.name,
                        'model_id': task.model_id,
                        'dataset': task.dataset,
                        'epochs': task.epochs or 3,
                        'output_path': f'/models/fpo_{task.id}'
                    }
                })

            # 4. Evaluation 任务
            eval_tasks = session.query(EvaluationTaskRecord).filter(
                and_(
                    EvaluationTaskRecord.worker_id == worker_id,
                    EvaluationTaskRecord.status == 'pending'
                )
            ).all()

            for task in eval_tasks:
                tasks.append({
                    'task_id': task.id,
                    'task_type': 'evaluation',
                    'parameters': {
                        'name': task.name,
                        'model_id': task.model_id,
                        'benchmark': task.benchmark,
                        'output_path': f'/models/eval_{task.id}'
                    }
                })

            logger.debug(f"Found {len(tasks)} pending tasks for Worker {worker_id}")

            return tasks

        finally:
            session.close()

    @staticmethod
    def mark_task_started(worker_id, task_id, data):
        """
        标记任务已开始执行

        Worker Client 在开始执行任务时调用此方法
        """
        from infrastructure.database.models import (
            FusionTaskRecord, MergeTaskRecord,
            FPOTaskRecord, EvaluationTaskRecord
        )

        session = get_session()
        try:
            # 验证 Worker 存在
            worker = session.query(WorkerNodeRecord).filter(
                WorkerNodeRecord.id == worker_id
            ).first()

            if not worker:
                raise ValueError(f"Worker {worker_id} not found")

            # 尝试在各任务表中查找任务
            task_updated = False

            # 尝试 Fusion
            task = session.query(FusionTaskRecord).filter(
                FusionTaskRecord.id == task_id
            ).first()
            if task:
                task.status = 'running'
                task.started_at = datetime.utcnow()
                task_updated = True

            # 尝试 Merge
            if not task_updated:
                task = session.query(MergeTaskRecord).filter(
                    MergeTaskRecord.id == task_id
                ).first()
                if task:
                    task.status = 'running'
                    task.started_at = datetime.utcnow()
                    task_updated = True

            # 尝试 FPO
            if not task_updated:
                task = session.query(FPOTaskRecord).filter(
                    FPOTaskRecord.id == task_id
                ).first()
                if task:
                    task.status = 'running'
                    task.started_at = datetime.utcnow()
                    task_updated = True

            # 尝试 Evaluation
            if not task_updated:
                task = session.query(EvaluationTaskRecord).filter(
                    EvaluationTaskRecord.id == task_id
                ).first()
                if task:
                    task.status = 'running'
                    task.started_at = datetime.utcnow()
                    task_updated = True

            if not task_updated:
                raise ValueError(f"Task {task_id} not found")

            session.commit()

            logger.info(f"Task {task_id} marked as started on Worker {worker_id}")

            return {
                "task_id": task_id,
                "status": "running",
                "worker_id": worker_id
            }

        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    @staticmethod
    def mark_task_completed(worker_id, task_id, data):
        """
        标记任务已完成

        Worker Client 在任务成功完成时调用此方法
        """
        from infrastructure.database.models import (
            FusionTaskRecord, MergeTaskRecord,
            FPOTaskRecord, EvaluationTaskRecord
        )

        session = get_session()
        try:
            # 验证 Worker 存在
            worker = session.query(WorkerNodeRecord).filter(
                WorkerNodeRecord.id == worker_id
            ).first()

            if not worker:
                raise ValueError(f"Worker {worker_id} not found")

            # 减少 Worker 当前任务数
            if worker.current_tasks > 0:
                worker.current_tasks -= 1

            # 更新状态
            if worker.current_tasks < worker.max_concurrent_tasks:
                if worker.status == WorkerNodeStatus.BUSY:
                    worker.status = WorkerNodeStatus.ONLINE

            # 尝试在各任务表中查找任务
            task_updated = False

            # 尝试 Fusion
            task = session.query(FusionTaskRecord).filter(
                FusionTaskRecord.id == task_id
            ).first()
            if task:
                task.status = 'completed'
                task.completed_at = datetime.utcnow()
                task.result = json.dumps(data.get('metrics', {})) if data.get('metrics') else None
                task_updated = True

            # 尝试 Merge
            if not task_updated:
                task = session.query(MergeTaskRecord).filter(
                    MergeTaskRecord.id == task_id
                ).first()
                if task:
                    task.status = 'completed'
                    task.completed_at = datetime.utcnow()
                    task.result = json.dumps(data.get('metrics', {})) if data.get('metrics') else None
                    task_updated = True

            # 尝试 FPO
            if not task_updated:
                task = session.query(FPOTaskRecord).filter(
                    FPOTaskRecord.id == task_id
                ).first()
                if task:
                    task.status = 'completed'
                    task.completed_at = datetime.utcnow()
                    task.result = json.dumps(data.get('metrics', {})) if data.get('metrics') else None
                    task_updated = True

            # 尝试 Evaluation
            if not task_updated:
                task = session.query(EvaluationTaskRecord).filter(
                    EvaluationTaskRecord.id == task_id
                ).first()
                if task:
                    task.status = 'completed'
                    task.completed_at = datetime.utcnow()
                    task.result = json.dumps(data.get('metrics', {})) if data.get('metrics') else None
                    task_updated = True

            if not task_updated:
                raise ValueError(f"Task {task_id} not found")

            session.commit()

            logger.info(f"Task {task_id} marked as completed on Worker {worker_id}")

            return {
                "task_id": task_id,
                "status": "completed",
                "worker_id": worker_id,
                "duration": data.get('duration')
            }

        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    @staticmethod
    def mark_task_failed(worker_id, task_id, data):
        """
        标记任务执行失败

        Worker Client 在任务执行失败时调用此方法
        """
        from infrastructure.database.models import (
            FusionTaskRecord, MergeTaskRecord,
            FPOTaskRecord, EvaluationTaskRecord
        )

        session = get_session()
        try:
            # 验证 Worker 存在
            worker = session.query(WorkerNodeRecord).filter(
                WorkerNodeRecord.id == worker_id
            ).first()

            if not worker:
                raise ValueError(f"Worker {worker_id} not found")

            # 减少 Worker 当前任务数
            if worker.current_tasks > 0:
                worker.current_tasks -= 1

            # 更新状态
            if worker.current_tasks < worker.max_concurrent_tasks:
                if worker.status == WorkerNodeStatus.BUSY:
                    worker.status = WorkerNodeStatus.ONLINE

            # 尝试在各任务表中查找任务
            task_updated = False

            # 尝试 Fusion
            task = session.query(FusionTaskRecord).filter(
                FusionTaskRecord.id == task_id
            ).first()
            if task:
                task.status = 'failed'
                task.completed_at = datetime.utcnow()
                task.error_message = data.get('error', 'Unknown error')
                task_updated = True

            # 尝试 Merge
            if not task_updated:
                task = session.query(MergeTaskRecord).filter(
                    MergeTaskRecord.id == task_id
                ).first()
                if task:
                    task.status = 'failed'
                    task.completed_at = datetime.utcnow()
                    task.error_message = data.get('error', 'Unknown error')
                    task_updated = True

            # 尝试 FPO
            if not task_updated:
                task = session.query(FPOTaskRecord).filter(
                    FPOTaskRecord.id == task_id
                ).first()
                if task:
                    task.status = 'failed'
                    task.completed_at = datetime.utcnow()
                    task.error_message = data.get('error', 'Unknown error')
                    task_updated = True

            # 尝试 Evaluation
            if not task_updated:
                task = session.query(EvaluationTaskRecord).filter(
                    EvaluationTaskRecord.id == task_id
                ).first()
                if task:
                    task.status = 'failed'
                    task.completed_at = datetime.utcnow()
                    task.error_message = data.get('error', 'Unknown error')
                    task_updated = True

            if not task_updated:
                raise ValueError(f"Task {task_id} not found")

            session.commit()

            logger.error(f"Task {task_id} marked as failed on Worker {worker_id}: {data.get('error')}")

            return {
                "task_id": task_id,
                "status": "failed",
                "worker_id": worker_id,
                "error": data.get('error'),
                "duration": data.get('duration')
            }

        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    @staticmethod
    def mark_worker_offline(worker_id, data):
        """
        标记 Worker 离线

        Worker Client 在优雅关闭时调用此方法
        """
        session = get_session()
        try:
            worker = session.query(WorkerNodeRecord).filter(
                WorkerNodeRecord.id == worker_id
            ).first()

            if not worker:
                raise ValueError(f"Worker {worker_id} not found")

            worker.status = WorkerNodeStatus.OFFLINE
            worker.updated_at = datetime.utcnow()

            session.commit()

            logger.info(f"Worker {worker.node_name} marked as offline: {data.get('reason', 'shutdown')}")

            return {
                "worker_id": worker_id,
                "status": "offline"
            }

        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    @staticmethod
    def get_worker_tasks(worker_id, limit=50):
        """
        获取 Worker 的任务历史

        包括正在执行和已完成的任务

        Args:
            worker_id: Worker ID
            limit: 返回的任务数量限制

        Returns:
            list: 任务列表，包含任务详情
        """
        from infrastructure.database.models import (
            FusionTaskRecord, MergeTaskRecord,
            FPOTaskRecord, EvaluationTaskRecord
        )

        session = get_session()
        try:
            # 验证 Worker 存在
            worker = session.query(WorkerNodeRecord).filter(
                WorkerNodeRecord.id == worker_id
            ).first()

            if not worker:
                raise ValueError(f"Worker {worker_id} not found")

            tasks = []

            # 查询各类型任务表中分配给该 Worker 的所有任务
            # 1. Fusion 任务
            fusion_tasks = session.query(FusionTaskRecord).filter(
                FusionTaskRecord.worker_id == worker_id
            ).order_by(FusionTaskRecord.created_at.desc()).limit(limit).all()

            for task in fusion_tasks:
                tasks.append({
                    'task_id': task.id,
                    'task_type': 'fusion',
                    'task_name': task.task_name,
                    'status': task.status.value if hasattr(task.status, 'value') else task.status,
                    'created_at': task.created_at.isoformat() if task.created_at else None,
                    'started_at': task.started_at.isoformat() if task.started_at else None,
                    'completed_at': task.completed_at.isoformat() if task.completed_at else None,
                    'duration': None,  # 可以计算
                    'progress': getattr(task, 'progress', 0),
                    'error_message': task.error_message,
                    'result': json.loads(task.metrics) if task.metrics else None
                })

            # 2. Merge 任务
            merge_tasks = session.query(MergeTaskRecord).filter(
                MergeTaskRecord.worker_id == worker_id
            ).order_by(MergeTaskRecord.created_at.desc()).limit(limit).all()

            for task in merge_tasks:
                tasks.append({
                    'task_id': task.id,
                    'task_type': 'merge',
                    'task_name': task.task_name,
                    'status': task.status,
                    'created_at': task.created_at.isoformat() if task.created_at else None,
                    'started_at': task.started_at.isoformat() if task.started_at else None,
                    'completed_at': task.completed_at.isoformat() if task.completed_at else None,
                    'duration': None,
                    'progress': getattr(task, 'progress', 0),
                    'error_message': task.error_message,
                    'result': None  # Merge tasks don't have result field
                })

            # 3. InfiFPO 任务
            fpo_tasks = session.query(FPOTaskRecord).filter(
                FPOTaskRecord.worker_id == worker_id
            ).order_by(FPOTaskRecord.created_at.desc()).limit(limit).all()

            for task in fpo_tasks:
                tasks.append({
                    'task_id': task.id,
                    'task_type': 'fpo',
                    'task_name': task.task_name,
                    'status': task.status,
                    'created_at': task.created_at.isoformat() if task.created_at else None,
                    'started_at': task.started_at.isoformat() if task.started_at else None,
                    'completed_at': task.completed_at.isoformat() if task.completed_at else None,
                    'duration': None,
                    'progress': getattr(task, 'progress', 0),
                    'error_message': task.error_message,
                    'result': json.loads(task.result) if task.result else None
                })

            # 4. Evaluation 任务
            eval_tasks = session.query(EvaluationTaskRecord).filter(
                EvaluationTaskRecord.worker_id == worker_id
            ).order_by(EvaluationTaskRecord.created_at.desc()).limit(limit).all()

            for task in eval_tasks:
                tasks.append({
                    'task_id': task.id,
                    'task_type': 'evaluation',
                    'task_name': task.task_name,
                    'status': task.status,
                    'created_at': task.created_at.isoformat() if task.created_at else None,
                    'started_at': task.started_at.isoformat() if task.started_at else None,
                    'completed_at': task.completed_at.isoformat() if task.completed_at else None,
                    'duration': None,
                    'progress': getattr(task, 'progress', 0),
                    'error_message': task.error_message,
                    'result': json.loads(task.result) if task.result else None
                })

            # 按创建时间排序
            tasks.sort(key=lambda x: x['created_at'] or '', reverse=True)

            # 计算任务持续时间
            for task in tasks:
                if task['started_at'] and task['completed_at']:
                    started = datetime.fromisoformat(task['started_at'].replace('Z', '+00:00'))
                    completed = datetime.fromisoformat(task['completed_at'].replace('Z', '+00:00'))
                    task['duration'] = (completed - started).total_seconds()
                elif task['started_at']:
                    started = datetime.fromisoformat(task['started_at'].replace('Z', '+00:00'))
                    task['duration'] = (datetime.utcnow() - started).total_seconds()

            logger.debug(f"Found {len(tasks)} tasks for Worker {worker_id}")

            return tasks

        finally:
            session.close()
