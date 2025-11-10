"""
模型导入服务
处理模型导入任务创建、状态更新和验证
"""
import logging
from typing import Dict, Any, Optional
from infrastructure.database import get_session
from infrastructure.database.models import ModelRecord, ModelStatus
from application.services import ModelService

logger = logging.getLogger(__name__)


class ModelImportService:
    """模型导入服务"""

    @staticmethod
    def create_import_task(model_id: int, import_type: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        创建模型导入任务

        Args:
            model_id: 模型ID
            import_type: 导入类型 (huggingface, local, private)
            parameters: 导入参数

        Returns:
            Dict: 任务信息
        """
        session = get_session()
        try:
            # 获取模型
            model = session.query(ModelRecord).filter(ModelRecord.id == model_id).first()
            if not model:
                raise ValueError(f"Model with id {model_id} not found")

            # 创建导入任务数据
            task_data = {
                'task_id': model_id,  # 使用模型ID作为任务ID
                'model_id': model_id,
                'import_type': import_type,
                'parameters': parameters
            }

            logger.info(f"Created model import task for model {model_id} (type: {import_type})")

            return task_data

        finally:
            session.close()

    @staticmethod
    def update_model_status(model_id: int, status: str, error_message: Optional[str] = None) -> bool:
        """
        更新模型状态

        Args:
            model_id: 模型ID
            status: 新状态 (ready, error)
            error_message: 错误信息（如果状态为error）

        Returns:
            bool: 是否成功更新
        """
        session = get_session()
        try:
            model = session.query(ModelRecord).filter(ModelRecord.id == model_id).first()
            if not model:
                logger.error(f"Model with id {model_id} not found")
                return False

            # 更新状态
            model.status = ModelStatus(status)

            # 如果有错误信息，可以记录到日志或存储到数据库
            if error_message:
                logger.error(f"Model {model_id} import failed: {error_message}")

            session.commit()
            logger.info(f"Model {model_id} status updated to {status}")
            return True

        except Exception as e:
            session.rollback()
            logger.error(f"Failed to update model {model_id} status: {e}")
            return False
        finally:
            session.close()

    @staticmethod
    def handle_import_task_result(task_result: Dict[str, Any]) -> bool:
        """
        处理模型导入任务结果

        Args:
            task_result: 任务执行结果
                - task_id: 任务ID
                - status: 任务状态
                - error: 错误信息
                - metrics: 任务指标

        Returns:
            bool: 是否成功处理
        """
        task_id = task_result.get('task_id')
        status = task_result.get('status')
        error = task_result.get('error')
        metrics = task_result.get('metrics', {})

        if not task_id:
            logger.error("Task result missing task_id")
            return False

        try:
            # 根据任务状态更新模型状态
            if status == 'completed':
                # 导入成功，更新模型状态为 ready
                success = ModelImportService.update_model_status(
                    model_id=task_id,
                    status='ready'
                )
                if success:
                    logger.info(f"Model import task {task_id} completed successfully")

                    # 可以在这里更新模型的额外信息，如文件路径等
                    if metrics:
                        ModelImportService._update_model_metadata(task_id, metrics)

                    return True
                else:
                    return False

            elif status == 'failed':
                # 导入失败，更新模型状态为 error
                success = ModelImportService.update_model_status(
                    model_id=task_id,
                    status='error',
                    error_message=error
                )
                if success:
                    logger.error(f"Model import task {task_id} failed: {error}")
                    return True
                else:
                    return False

            else:
                logger.warning(f"Unknown task status: {status} for task {task_id}")
                return False

        except Exception as e:
            logger.error(f"Failed to handle import task result for task {task_id}: {e}")
            return False

    @staticmethod
    def _update_model_metadata(model_id: int, metrics: Dict[str, Any]) -> bool:
        """
        更新模型元数据

        Args:
            model_id: 模型ID
            metrics: 任务指标

        Returns:
            bool: 是否成功更新
        """
        session = get_session()
        try:
            model = session.query(ModelRecord).filter(ModelRecord.id == model_id).first()
            if not model:
                return False

            # 根据导入类型更新不同的元数据
            import_type = metrics.get('import_type')

            if import_type == 'huggingface':
                # 更新 Hugging Face 模型信息
                model_info = metrics.get('model_info', {})
                if model_info:
                    # 可以在这里存储额外的模型信息
                    pass

            elif import_type == 'local':
                # 更新本地模型信息
                file_path = metrics.get('file_path')
                file_size = metrics.get('file_size')
                if file_path:
                    model.file_path = file_path
                if file_size:
                    model.size = file_size
                    # 更新大小显示
                    from domain.entities import Model
                    model.size_display = Model.calculate_size_display(file_size)

            elif import_type == 'private':
                # 更新私有仓库信息
                repo_info = metrics.get('repo_info', {})
                if repo_info:
                    # 可以在这里存储仓库信息
                    pass

            session.commit()
            return True

        except Exception as e:
            session.rollback()
            logger.error(f"Failed to update model metadata for model {model_id}: {e}")
            return False
        finally:
            session.close()

    @staticmethod
    def get_stuck_importing_models() -> list:
        """
        获取卡在导入状态的模型列表

        Returns:
            list: 卡在导入状态的模型列表
        """
        session = get_session()
        try:
            # 查找状态为 importing 的模型
            stuck_models = session.query(ModelRecord).filter(
                ModelRecord.status == ModelStatus.IMPORTING
            ).all()

            return [model.to_dict() for model in stuck_models]

        finally:
            session.close()

    @staticmethod
    def fix_stuck_importing_models() -> Dict[str, Any]:
        """
        修复卡在导入状态的模型

        Returns:
            Dict: 修复结果统计
        """
        stuck_models = ModelImportService.get_stuck_importing_models()

        if not stuck_models:
            return {
                'total': 0,
                'fixed': 0,
                'failed': 0,
                'message': 'No stuck importing models found'
            }

        fixed_count = 0
        failed_count = 0

        for model in stuck_models:
            model_id = model['id']

            # 尝试将状态更新为 ready
            success = ModelImportService.update_model_status(
                model_id=model_id,
                status='ready'
            )

            if success:
                fixed_count += 1
                logger.info(f"Fixed stuck importing model {model_id}")
            else:
                failed_count += 1
                logger.error(f"Failed to fix stuck importing model {model_id}")

        return {
            'total': len(stuck_models),
            'fixed': fixed_count,
            'failed': failed_count,
            'message': f'Fixed {fixed_count} out of {len(stuck_models)} stuck importing models'
        }