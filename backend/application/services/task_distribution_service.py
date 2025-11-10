"""
任务分发服务
负责将任务分发给可用的Worker节点
"""
import logging
import requests
import json
from typing import Dict, Any, Optional, List
from infrastructure.database import get_session
from infrastructure.database.models import FusionTaskRecord, WorkerNodeRecord, WorkerNodeStatus
from application.services import FusionService
from infrastructure.repositories import WorkerRepository, FusionRepository

logger = logging.getLogger(__name__)


class TaskDistributionService:
    """任务分发服务"""

    def __init__(self):
        self.session = get_session()
        self.worker_repository = WorkerRepository(self.session)
        self.fusion_repository = FusionRepository(self.session)

    def find_available_worker(self, task_type: str, required_gpu_memory: int = 0) -> Optional[WorkerNodeRecord]:
        """
        查找可用的Worker节点

        Args:
            task_type: 任务类型 (fusion, merge, fpo, evaluation)
            required_gpu_memory: 需要的GPU内存 (MB)

        Returns:
            WorkerNodeRecord: 可用的Worker节点
        """
        try:
            # 获取在线的Worker节点
            online_workers = self.worker_repository.list_by_status(WorkerNodeStatus.ONLINE)
            logger.info(f"Found {len(online_workers)} online workers")

            for worker in online_workers:
                logger.info(f"Checking worker: {worker.node_name} (ID: {worker.id}), tags: {worker.tags}, current_tasks: {worker.current_tasks}")

                # 检查Worker是否支持该任务类型
                if not self._worker_supports_task_type(worker, task_type):
                    logger.info(f"Worker {worker.node_name} does not support task type {task_type}")
                    continue

                # 检查Worker的并发任务限制
                if worker.current_tasks >= worker.max_concurrent_tasks:
                    logger.info(f"Worker {worker.node_name} is at capacity: {worker.current_tasks}/{worker.max_concurrent_tasks}")
                    continue

                # 检查GPU资源
                if not self._check_gpu_resources(worker, required_gpu_memory):
                    logger.info(f"Worker {worker.node_name} does not have enough GPU memory: {required_gpu_memory}MB")
                    continue

                logger.info(f"Found available worker: {worker.node_name} (ID: {worker.id})")
                return worker

            logger.warning("No available worker found")
            return None

        except Exception as e:
            logger.error(f"Error finding available worker: {e}")
            return None

    def _worker_supports_task_type(self, worker: WorkerNodeRecord, task_type: str) -> bool:
        """检查Worker是否支持任务类型"""
        # 检查Worker的标签，处理None和字符串情况
        worker_tags = []
        if worker.tags:
            if isinstance(worker.tags, str):
                # 处理逗号分隔的字符串格式
                worker_tags = [tag.strip().lower() for tag in worker.tags.split(',')]
            elif isinstance(worker.tags, list):
                # 处理列表格式
                worker_tags = [tag.lower() for tag in worker.tags]

        task_type_map = {
            'fusion': ['fusion', 'training'],
            'merge': ['merge', 'merging'],
            'fpo': ['fpo', 'optimization'],
            'evaluation': ['evaluation', 'benchmark']
        }

        supported_tags = task_type_map.get(task_type, [])

        # Debug logging
        logger.info(f"Worker {worker.node_name} tags: {worker_tags}")
        logger.info(f"Supported tags for {task_type}: {supported_tags}")
        logger.info(f"Worker supports task: {any(tag in worker_tags for tag in supported_tags)}")

        return any(tag in worker_tags for tag in supported_tags)

    def _check_gpu_resources(self, worker: WorkerNodeRecord, required_memory: int) -> bool:
        """检查GPU资源是否足够"""
        if required_memory <= 0:
            return True

        # 解析GPU信息
        try:
            gpu_info = json.loads(worker.gpus_info) if isinstance(worker.gpus_info, str) else worker.gpus_info

            logger.info(f"Checking GPU resources for worker {worker.node_name}")
            logger.info(f"GPU info: {gpu_info}")
            logger.info(f"Required memory: {required_memory}MB")

            for gpu in gpu_info:
                # 检查GPU是否可用（支持多种字段名）
                is_available = (
                    gpu.get('status') == 'available' or
                    gpu.get('is_available') == True or
                    gpu.get('available') == True
                )

                if is_available:
                    free_memory = gpu.get('free_memory', 0)
                    logger.info(f"GPU {gpu.get('index')}: free_memory={free_memory}MB, available={is_available}")
                    if free_memory >= required_memory:
                        logger.info(f"GPU {gpu.get('index')} has sufficient memory")
                        return True

        except Exception as e:
            logger.error(f"Error checking GPU resources: {e}")

        logger.info("No GPU with sufficient memory found")
        return False

    def distribute_fusion_task(self, task_id: int) -> bool:
        """
        分发融合任务到Worker

        Args:
            task_id: 融合任务ID

        Returns:
            bool: 是否成功分发
        """
        try:
            # 获取任务详情
            fusion_service = FusionService(self.fusion_repository, self.worker_repository)
            task = fusion_service.get_task(task_id)

            if not task:
                logger.error(f"Fusion task {task_id} not found")
                return False

            # 估算需要的GPU内存
            required_memory = self._estimate_gpu_memory_for_fusion(task)

            # 查找可用Worker
            worker = self.find_available_worker('fusion', required_memory)

            if not worker:
                logger.error(f"No available worker found for fusion task {task_id}")
                return False

            # 准备任务数据
            task_data = self._prepare_fusion_task_data(task)

            # 发送任务到Worker
            success = self._send_task_to_worker(worker, task_data)

            if success:
                # 更新任务状态为运行中
                fusion_service.start_fusion_task(task_id)

                # 更新Worker的当前任务数
                self.worker_repository.update_current_tasks(worker.id, worker.current_tasks + 1)

                logger.info(f"Fusion task {task_id} distributed to worker {worker.node_name}")
                return True
            else:
                logger.error(f"Failed to send fusion task {task_id} to worker")
                return False

        except Exception as e:
            logger.error(f"Error distributing fusion task {task_id}: {e}")
            return False

    def _estimate_gpu_memory_for_fusion(self, task: FusionTaskRecord) -> int:
        """估算融合任务需要的GPU内存"""
        # 根据模型参数和策略估算内存需求
        # 这里是一个简化的估算逻辑

        # 基础内存需求
        base_memory = 4000  # 4GB基础内存

        # 根据模型大小增加内存
        model_size_factor = 1.0
        if task.parameters:
            # 解析参数，处理字符串和对象格式
            try:
                if isinstance(task.parameters, str):
                    # 处理JSON字符串格式
                    params_dict = json.loads(task.parameters)
                    params = params_dict.get('parameters', '7B')
                else:
                    # 处理FusionParameters对象格式
                    params = getattr(task.parameters, 'parameters', '7B')

                if '70B' in params:
                    model_size_factor = 4.0
                elif '13B' in params:
                    model_size_factor = 2.0
                elif '7B' in params:
                    model_size_factor = 1.5
            except Exception as e:
                logger.warning(f"Failed to parse fusion parameters: {e}, using default model size factor")

        # 根据融合策略调整内存
        strategy_factor = 1.0
        if task.fusion_strategy.value == 'unified':
            strategy_factor = 1.2
        elif task.fusion_strategy.value == 'pairwise':
            strategy_factor = 1.5

        estimated_memory = int(base_memory * model_size_factor * strategy_factor)

        logger.info(f"Estimated GPU memory for fusion task: {estimated_memory}MB")
        return estimated_memory

    def _prepare_fusion_task_data(self, task: FusionTaskRecord) -> Dict[str, Any]:
        """准备融合任务数据"""
        # 解析融合参数
        learning_rate = 1e-4
        epochs = 3
        batch_size = 32
        max_length = 2048

        if task.parameters:
            try:
                if isinstance(task.parameters, str):
                    # 处理JSON字符串格式
                    params_dict = json.loads(task.parameters)
                    learning_rate = params_dict.get('learning_rate', 1e-4)
                    epochs = params_dict.get('epochs', 3)
                    batch_size = params_dict.get('batch_size', 32)
                    max_length = params_dict.get('max_length', 2048)
                else:
                    # 处理FusionParameters对象格式
                    learning_rate = getattr(task.parameters, 'learning_rate', 1e-4)
                    epochs = getattr(task.parameters, 'epochs', 3)
                    batch_size = getattr(task.parameters, 'batch_size', 32)
                    max_length = getattr(task.parameters, 'max_length', 2048)
            except Exception as e:
                logger.warning(f"Failed to parse fusion parameters: {e}")

        # 解析源模型
        source_models = []
        if task.source_models:
            try:
                if isinstance(task.source_models, str):
                    source_models = json.loads(task.source_models)
                else:
                    # 处理SourceModelConfig对象列表
                    source_models = []
                    for model in task.source_models:
                        if hasattr(model, '__dict__'):
                            # 转换为字典
                            source_models.append(model.__dict__)
                        else:
                            source_models.append(model)
            except Exception as e:
                logger.warning(f"Failed to parse source models: {e}")

        return {
            'task_id': task.id,
            'task_type': 'fusion',
            'task_name': task.task_name,
            'parameters': {
                'pivot_model': task.pivot_model_name,
                'source_models': source_models,
                'strategy': task.fusion_strategy.value,
                'dataset': task.dataset_id,
                'learning_rate': learning_rate,
                'epochs': epochs,
                'batch_size': batch_size,
                'max_length': max_length
            }
        }

    def _send_task_to_worker(self, worker: WorkerNodeRecord, task_data: Dict[str, Any]) -> bool:
        """发送任务到Worker节点"""
        try:
            worker_url = f"http://{worker.host_ip}:{worker.port}"

            # 发送任务到Worker的API端点
            response = requests.post(
                f"{worker_url}/api/tasks",
                json=task_data,
                timeout=30
            )

            if response.status_code == 200:
                result = response.json()
                return result.get('success', False)
            else:
                logger.error(f"Worker API returned status {response.status_code}")
                return False

        except Exception as e:
            logger.error(f"Error sending task to worker {worker.node_name}: {e}")
            return False

    def handle_task_result(self, worker_id: int, task_result: Dict[str, Any]) -> bool:
        """
        处理Worker返回的任务结果

        Args:
            worker_id: Worker节点ID
            task_result: 任务结果数据

        Returns:
            bool: 是否成功处理
        """
        try:
            task_id = task_result.get('task_id')
            status = task_result.get('status')

            if not task_id or not status:
                logger.error("Invalid task result: missing task_id or status")
                return False

            # 更新Worker的当前任务数
            worker = self.worker_repository.get_by_id(worker_id)
            if worker:
                self.worker_repository.update_current_tasks(worker_id, max(0, worker.current_tasks - 1))

            # 根据任务类型处理结果
            task_type = task_result.get('task_type')

            if task_type == 'fusion':
                return self._handle_fusion_task_result(task_id, task_result)
            elif task_type == 'merge':
                return self._handle_merge_task_result(task_id, task_result)
            elif task_type == 'fpo':
                return self._handle_fpo_task_result(task_id, task_result)
            elif task_type == 'evaluation':
                return self._handle_evaluation_task_result(task_id, task_result)
            else:
                logger.error(f"Unknown task type: {task_type}")
                return False

        except Exception as e:
            logger.error(f"Error handling task result: {e}")
            return False

    def _handle_fusion_task_result(self, task_id: int, task_result: Dict[str, Any]) -> bool:
        """处理融合任务结果"""
        try:
            fusion_service = FusionService(self.fusion_repository, self.worker_repository)

            if task_result['status'] == 'completed':
                # 任务成功完成
                output_model_path = task_result.get('output_model_path')
                metrics = task_result.get('metrics', {})

                return fusion_service.complete_task(task_id, output_model_path, metrics)

            elif task_result['status'] == 'failed':
                # 任务失败
                error_message = task_result.get('error', 'Unknown error')
                return fusion_service.fail_task(task_id, error_message)

            else:
                logger.warning(f"Unknown task status: {task_result['status']}")
                return False

        except Exception as e:
            logger.error(f"Error handling fusion task result: {e}")
            return False

    def _handle_merge_task_result(self, task_id: int, task_result: Dict[str, Any]) -> bool:
        """处理合并任务结果"""
        # TODO: 实现合并任务结果处理
        logger.info(f"Merge task {task_id} result: {task_result}")
        return True

    def _handle_fpo_task_result(self, task_id: int, task_result: Dict[str, Any]) -> bool:
        """处理FPO任务结果"""
        # TODO: 实现FPO任务结果处理
        logger.info(f"FPO task {task_id} result: {task_result}")
        return True

    def _handle_evaluation_task_result(self, task_id: int, task_result: Dict[str, Any]) -> bool:
        """处理评估任务结果"""
        # TODO: 实现评估任务结果处理
        logger.info(f"Evaluation task {task_id} result: {task_result}")
        return True

    def close(self):
        """关闭服务"""
        if self.session:
            self.session.close()