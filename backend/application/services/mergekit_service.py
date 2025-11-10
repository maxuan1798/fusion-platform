"""MergeKit服务层"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from domain.mergekit_entities import MergeTask, SelectedModel, MergeParameters, MergeTaskStatus, MergeMethod, MergeStrategy
from domain.merging_eval_entities import MergingEVALParameters, MergingEVALMethod, GPUSelection
from infrastructure.repositories.mergekit_repository import MergeKitRepository
from application.services.worker_service import WorkerService


class MergeKitService:
    def __init__(self, repository: Optional[MergeKitRepository] = None):
        self.repository = repository or MergeKitRepository()

    def create_merge_task(self, task_name: str, selected_models: List[Dict], merge_method: str,
                         parameters: Dict, output_model_name: str) -> MergeTask:
        models = [SelectedModel(**m) for m in selected_models]

        # 使用统一的缩放系数参数
        scaling_coefficient = parameters.get("scaling_coefficient", 0.5)

        params = MergeParameters(
            t_value=scaling_coefficient,  # SLERP使用缩放系数
            prune_threshold=1.0 - scaling_coefficient,  # TIES使用反向缩放系数
            merge_strategy=MergeStrategy(parameters.get("merge_strategy", "mean")),
            drop_rate=scaling_coefficient,  # DARE使用缩放系数
            rescale_factor=1.0,
            merge_attention=True,  # Merging-EVAL不支持分层控制
            merge_mlp=True,
            merge_output=True,
            merge_embedding=True,
            normalize_weights=True,  # 默认启用权重归一化
            gradient_checkpointing=False,  # Merging-EVAL不支持
            use_fp16=False,  # Merging-EVAL不支持
        )

        task = MergeTask(
            task_name=task_name,
            selected_models=models,
            merge_method=MergeMethod(merge_method),
            parameters=params,
            output_model_name=output_model_name,
        )

        if not task.validate_models():
            raise ValueError("At least 2 models with same architecture required")

        task.normalize_model_weights()
        task.calculate_resources()

        # 添加 Merging-EVAL 参数到任务数据
        task.merging_eval_parameters = self._map_to_merging_eval_parameters(merge_method, params, models, output_model_name, parameters)

        return self.repository.create(task)

    def start_merge_task(self, task_id: int, worker_id: Optional[int] = None) -> MergeTask:
        task = self.repository.get_by_id(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")

        # 如果未指定worker_id，自动选择可用worker
        if worker_id is None:
            worker_service = WorkerService()
            worker = worker_service.find_available_worker(required_gpus=1)
            if not worker:
                raise ValueError("No available worker nodes found")
            worker_id = worker['id']

        # 分配任务到worker
        worker_service = WorkerService()
        assignment_result = worker_service.assign_task(worker_id, {
            'task_id': task_id,
            'task_type': 'merge',
            'task_name': task.task_name
        })

        task.status = MergeTaskStatus.RUNNING
        task.started_at = datetime.utcnow()
        task.worker_id = worker_id
        task.logs = f"[{datetime.utcnow()}] MergeKit task started\n"
        task.logs += f"[{datetime.utcnow()}] Assigned to Worker: {assignment_result['worker_name']} (ID: {worker_id})\n"
        # TODO: MLflow integration here
        return self.repository.update(task)

    def list_tasks(self, status: Optional[str] = None) -> List[MergeTask]:
        return self.repository.list_all(status=status)

    def get_task(self, task_id: int) -> Optional[MergeTask]:
        return self.repository.get_by_id(task_id)

    def cancel_merge_task(self, task_id: int) -> Optional[MergeTask]:
        """取消融合任务"""
        task = self.repository.get_by_id(task_id)
        if not task:
            return None
        
        # 只有运行中或等待中的任务可以取消
        if task.status not in [MergeTaskStatus.PENDING, MergeTaskStatus.RUNNING]:
            raise ValueError(f"Cannot cancel task with status: {task.status.value}")
        
        # 更新任务状态为已取消
        task.status = MergeTaskStatus.CANCELLED
        task.error_message = "Task cancelled by user"
        task.completed_at = datetime.utcnow()
        
        # 保存更新的任务
        self.repository.update(task)
        return task

    def delete_task(self, task_id: int) -> bool:
        return self.repository.delete(task_id)

    def _map_to_merging_eval_parameters(self, merge_method: str, merge_params: MergeParameters, selected_models: List[SelectedModel],
                                      output_model_name: str, parameters: Dict[str, Any]) -> MergingEVALParameters:
        """
        将 MergeKit 参数映射到 Merging-EVAL 参数

        Args:
            merge_params: MergeKit 参数
            selected_models: 选中的模型列表
            output_model_name: 输出模型名称

        Returns:
            MergingEVALParameters: Merging-EVAL 参数
        """
        # 映射融合方法
        merge_method_mapping = {
            MergeMethod.SLERP: MergingEVALMethod.SLERP,
            MergeMethod.TIES: MergingEVALMethod.TIES_MERGING,
            MergeMethod.TASK_ARITHMETIC: MergingEVALMethod.TASK_ARITHMETIC,
            MergeMethod.DARE: MergingEVALMethod.DARE_TIES,
            MergeMethod.LINEAR: MergingEVALMethod.LINEAR
        }

        # 获取基础模型（第一个模型作为基础模型）
        base_model = selected_models[0] if selected_models else None
        models_to_merge = [model.model_name for model in selected_models[1:]] if len(selected_models) > 1 else []

        # 构建 Merging-EVAL 参数
        eval_params = MergingEVALParameters(
            merge_method=merge_method_mapping.get(MergeMethod(merge_method), MergingEVALMethod.TASK_ARITHMETIC),
            scaling_coefficient=self._calculate_scaling_coefficient(MergeMethod(merge_method), merge_params),
            use_gpu=parameters.get("use_gpu", True),  # 从前端获取GPU设置
            gpu_device=None,  # 自动选择
            gpu_selection=GPUSelection.AUTO,  # 默认自动选择
            base_model_path=base_model.model_name if base_model else "",
            models_to_merge=models_to_merge,
            output_dir=f"output/{output_model_name}",
            protocol_buffers_python_implementation="python"  # 默认使用Python实现
        )

        return eval_params

    def _calculate_scaling_coefficient(self, merge_method: MergeMethod, merge_params: MergeParameters) -> float:
        """根据 MergeKit 参数计算 Merging-EVAL 的缩放系数"""
        # 根据不同的融合方法计算缩放系数
        if merge_method == MergeMethod.SLERP:
            return merge_params.t_value or 0.5
        elif merge_method == MergeMethod.TIES:
            return 1.0 - (merge_params.prune_threshold or 0.2)
        elif merge_method == MergeMethod.DARE:
            return merge_params.drop_rate or 0.5
        elif merge_method == MergeMethod.TASK_ARITHMETIC:
            return 0.2  # 默认值
        else:
            return 0.5  # 默认值
