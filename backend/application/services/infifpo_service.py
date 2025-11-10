"""
InfiFPO 偏好优化服务层
基于DPO的多源模型偏好对齐优化
"""
from typing import List, Optional, Dict, Any
from datetime import datetime

from domain.infifpo_entities import (
    FPOTask,
    FPOParameters,
    FPOTaskStatus,
    ReferenceMode,
    PreferenceDatasetType,
    PreferenceDataset,
)
from infrastructure.repositories.infifpo_repository import InfiFPORepository


class InfiFPOService:
    """InfiFPO偏好优化服务"""

    def __init__(self, repository: Optional[InfiFPORepository] = None):
        self.repository = repository or InfiFPORepository()

    def create_fpo_task(
        self,
        task_name: str,
        sft_model_id: int,
        sft_model_name: str,
        reference_mode: str,
        preference_dataset: str,
        dataset_name: str,
        dataset_size: str,
        parameters: Dict[str, Any],
        reference_model_config: Optional[Dict[str, Any]] = None,
        custom_dataset_path: Optional[str] = None,
    ) -> FPOTask:
        """
        创建FPO偏好优化任务

        Args:
            task_name: 任务名称
            sft_model_id: SFT模型ID
            sft_model_name: SFT模型名称
            reference_mode: 参考模型构建方式 (auto/manual)
            preference_dataset: 偏好数据集类型
            dataset_name: 数据集名称
            dataset_size: 数据集大小
            parameters: 优化参数
            reference_model_config: 参考模型配置（manual模式需要）
            custom_dataset_path: 自定义数据集路径
        """
        # 检查任务名是否已存在
        existing = self.repository.get_by_name(task_name)
        if existing:
            raise ValueError(f"FPO task '{task_name}' already exists")

        # 构建FPO参数
        fpo_params = FPOParameters(
            beta=parameters.get("beta", 2.5),
            learning_rate=parameters.get("learning_rate", 1e-7),
            epochs=parameters.get("epochs", 1),
            batch_size=parameters.get("batch_size", 4),
            length_normalize=parameters.get("length_normalize", False),
            prob_clipping=parameters.get("prob_clipping", False),
            max_margin_fusion=parameters.get("max_margin_fusion", False),
            val_ratio=parameters.get("val_ratio", 0.1),
            patience=parameters.get("patience", 3),
            data_size=parameters.get("data_size", 1.0),
            task_filters=parameters.get("task_filters", []),
        )

        # 创建FPO任务实体
        fpo_task = FPOTask(
            task_name=task_name,
            sft_model_id=sft_model_id,
            sft_model_name=sft_model_name,
            reference_mode=ReferenceMode(reference_mode),
            reference_model_config=reference_model_config,
            preference_dataset=PreferenceDatasetType(preference_dataset),
            dataset_name=dataset_name,
            dataset_size=dataset_size,
            custom_dataset_path=custom_dataset_path,
            parameters=fpo_params,
            status=FPOTaskStatus.PENDING,
        )

        # 计算预期效果
        fpo_task.calculate_expected_improvement()

        # 保存到数据库
        return self.repository.create(fpo_task)

    def start_fpo_task(self, task_id: int) -> FPOTask:
        """
        启动FPO偏好优化任务

        预留接口：这里会调用 infifpo_client 触发 MLflow 偏好优化任务

        TODO: 集成 infifpo_client 和 MLflow
        """
        task = self.repository.get_by_id(task_id)
        if not task:
            raise ValueError(f"FPO task with id {task_id} not found")

        if task.status != FPOTaskStatus.PENDING:
            raise ValueError(f"Cannot start task in {task.status} status")

        # 更新任务状态
        task.status = FPOTaskStatus.RUNNING
        task.started_at = datetime.utcnow()
        task.progress = 0.0
        task.logs = f"[{datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}] FPO optimization task started\n"

        # TODO: 调用 infifpo_client 启动 MLflow 偏好优化任务
        # 预留接口示例:
        # try:
        #     from infifpo_client import InfiFPOClient
        #     client = InfiFPOClient()
        #
        #     # 启动DPO偏好优化
        #     mlflow_run = client.start_preference_optimization(
        #         sft_model=task.sft_model_name,
        #         reference_mode=task.reference_mode.value,
        #         reference_config=task.reference_model_config,
        #         preference_dataset=task.preference_dataset.value,
        #         dataset_path=task.custom_dataset_path,
        #         beta=task.parameters.beta,
        #         learning_rate=task.parameters.learning_rate,
        #         epochs=task.parameters.epochs,
        #         batch_size=task.parameters.batch_size,
        #         length_normalize=task.parameters.length_normalize,
        #         prob_clipping=task.parameters.prob_clipping,
        #         max_margin_fusion=task.parameters.max_margin_fusion,
        #         val_ratio=task.parameters.val_ratio,
        #         patience=task.parameters.patience,
        #         data_size=task.parameters.data_size,
        #         task_filters=task.parameters.task_filters,
        #     )
        #
        #     task.mlflow_run_id = mlflow_run.run_id
        #     task.mlflow_experiment_id = mlflow_run.experiment_id
        #     task.logs += f"[{datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}] MLflow run started: {mlflow_run.run_id}\n"
        #
        # except Exception as e:
        #     task.status = FPOTaskStatus.FAILED
        #     task.error_message = str(e)
        #     task.logs += f"[{datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}] Error: {str(e)}\n"
        #     return self.repository.update(task)

        # 临时模拟：直接设置为运行中
        task.logs += f"[{datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}] INFO: InfiFPO client integration pending\n"
        task.logs += f"[{datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}] INFO: Task queued for DPO optimization\n"

        return self.repository.update(task)

    def cancel_fpo_task(self, task_id: int) -> FPOTask:
        """
        取消FPO任务

        TODO: 通过 MLflow API 取消正在运行的任务
        """
        task = self.repository.get_by_id(task_id)
        if not task:
            raise ValueError(f"FPO task with id {task_id} not found")

        if task.status not in [FPOTaskStatus.PENDING, FPOTaskStatus.RUNNING]:
            raise ValueError(f"Cannot cancel task in {task.status} status")

        task.status = FPOTaskStatus.CANCELLED
        task.logs += f"\n[{datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}] Task cancelled by user\n"

        # TODO: 调用 MLflow API 取消运行
        # if task.mlflow_run_id:
        #     mlflow_client.cancel_run(task.mlflow_run_id)

        return self.repository.update(task)

    def get_fpo_task(self, task_id: int) -> Optional[FPOTask]:
        """获取FPO任务详情"""
        return self.repository.get_by_id(task_id)

    def list_fpo_tasks(self, status: Optional[str] = None, limit: int = 100) -> List[FPOTask]:
        """获取FPO任务列表"""
        return self.repository.list_all(status=status, limit=limit)

    def delete_fpo_task(self, task_id: int) -> bool:
        """删除FPO任务"""
        task = self.repository.get_by_id(task_id)
        if not task:
            return False

        # 只允许删除已完成、失败或取消的任务
        if task.status == FPOTaskStatus.RUNNING:
            raise ValueError("Cannot delete running task. Please cancel it first.")

        return self.repository.delete(task_id)

    def update_fpo_task_progress(self, task_id: int, progress: float, logs: Optional[str] = None) -> FPOTask:
        """更新FPO任务进度和日志"""
        task = self.repository.get_by_id(task_id)
        if not task:
            raise ValueError(f"FPO task with id {task_id} not found")

        task.progress = min(100.0, max(0.0, progress))

        if logs:
            task.logs += f"\n{logs}"

        # 如果进度达到100%，标记为完成
        if task.progress >= 100.0 and task.status == FPOTaskStatus.RUNNING:
            task.status = FPOTaskStatus.COMPLETED
            task.completed_at = datetime.utcnow()
            task.output_model_name = f"{task.task_name}_fpo_output"
            task.logs += f"\n[{datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}] Task completed successfully\n"

        return self.repository.update(task)

    def get_fpo_task_logs(self, task_id: int) -> str:
        """获取FPO任务日志"""
        task = self.repository.get_by_id(task_id)
        if not task:
            raise ValueError(f"FPO task with id {task_id} not found")
        return task.logs

    def get_fpo_task_metrics(self, task_id: int) -> Dict[str, Any]:
        """获取FPO任务评估指标"""
        task = self.repository.get_by_id(task_id)
        if not task:
            raise ValueError(f"FPO task with id {task_id} not found")
        return task.metrics

    def get_available_datasets(self) -> List[PreferenceDataset]:
        """获取可用的偏好数据集列表"""
        return [
            PreferenceDataset(
                id="ultrafeedback",
                name="UltraFeedback",
                size="64K",
                type="通用偏好",
                domains="通用对话、多任务",
                description="大规模通用偏好数据集，包含多轮对话和各类任务的偏好对",
            ),
            PreferenceDataset(
                id="math-preference",
                name="数学偏好数据集",
                size="20K",
                type="数学任务",
                domains="数学推理、问题求解",
                description="专注于数学任务的偏好数据，包含GSM8K、MATH等数据集的偏好对",
            ),
            PreferenceDataset(
                id="code-preference",
                name="代码偏好数据集",
                size="15K",
                type="代码任务",
                domains="代码生成、调试",
                description="代码任务偏好数据，包含HumanEval、MBPP等数据集的偏好对",
            ),
            PreferenceDataset(
                id="auto-generate",
                name="自动生成偏好对",
                size="自定义",
                type="基于源模型",
                domains="根据源模型自动生成",
                description="基于源模型自动生成偏好对，利用模型之间的输出差异构建偏好数据",
            ),
        ]

    def get_available_sft_models(self) -> List[Dict[str, Any]]:
        """
        获取可用的SFT模型列表
        TODO: 从fusion任务或模型仓库中获取已完成的模型
        """
        # 临时返回模拟数据
        return [
            {
                "id": 1,
                "name": "Qwen-Math-Fusion-v1",
                "source": "InfiFusion输出",
                "parameters": "14B",
                "created_at": "2025-01-10",
            },
            {
                "id": 2,
                "name": "Phi-4-Enhanced",
                "source": "InfiFusion输出",
                "parameters": "14B",
                "created_at": "2025-01-09",
            },
            {
                "id": 3,
                "name": "Mistral-General-v2",
                "source": "历史模型",
                "parameters": "22B",
                "created_at": "2025-01-08",
            },
        ]
