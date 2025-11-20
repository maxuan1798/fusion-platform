"""
Task Executor Integration Tests

测试任务执行器的集成功能，包括:
- 任务执行流程
- 不同类型任务的执行
- 任务状态管理
- 错误处理和恢复
"""
import pytest
import tempfile
import os
from unittest.mock import Mock, patch, MagicMock
from worker_client.executor import TaskExecutor, TaskType, TaskStatus, TaskResult


class TestTaskExecutorIntegration:
    """任务执行器集成测试"""

    @pytest.fixture
    def task_executor(self):
        """创建任务执行器实例"""
        workspace_dir = tempfile.mkdtemp()
        executor = TaskExecutor(
            workspace_dir=workspace_dir,
            on_task_start=Mock(),
            on_task_complete=Mock(),
            on_task_failed=Mock()
        )
        return executor

    def test_executor_initialization(self, task_executor):
        """测试执行器初始化"""
        assert task_executor.workspace_dir is not None
        assert os.path.exists(task_executor.workspace_dir)
        assert task_executor.on_task_start is not None
        assert task_executor.on_task_complete is not None
        assert task_executor.on_task_failed is not None
        assert task_executor._running_tasks == {}

    def test_fusion_task_execution(self, task_executor):
        """测试融合任务执行"""
        task_data = {
            'task_id': 1,
            'task_type': 'fusion',
            'parameters': {
                'pivot_model_id': 1,
                'source_models': [
                    {
                        'model_id': 2,
                        'model_name': 'Source Model',
                        'domain': 'general',
                        'weight': 0.5
                    }
                ],
                'fusion_strategy': 'unified',
                'dataset_id': 'dataset-1',
                'dataset_name': 'Test Dataset',
                'parameters': {
                    'learning_rate': 0.001,
                    'epochs': 10,
                    'batch_size': 32
                },
                'gpu_config': 'single-gpu'
            }
        }

        # Mock 融合执行器
        with patch('worker_client.executor.FusionExecutor') as mock_fusion_executor:
            mock_executor_instance = Mock()
            mock_executor_instance.execute.return_value = TaskResult(
                task_id=1,
                status=TaskStatus.COMPLETED,
                output='Fusion task completed successfully',
                metrics={'accuracy': 0.95, 'loss': 0.1},
                duration=120.5
            )
            mock_fusion_executor.return_value = mock_executor_instance

            # 执行任务
            success = task_executor.execute_task(task_data)

            # 验证任务执行
            assert success is True
            mock_fusion_executor.assert_called_once()
            mock_executor_instance.execute.assert_called_once()

            # 验证回调函数被调用
            task_executor.on_task_start.assert_called_once_with(1)
            task_executor.on_task_complete.assert_called_once()

    def test_merge_task_execution(self, task_executor):
        """测试合并任务执行"""
        task_data = {
            'task_id': 2,
            'task_type': 'merge',
            'parameters': {
                'model_ids': [1, 2, 3],
                'merge_method': 'linear',
                'weights': [0.4, 0.3, 0.3],
                'output_model_name': 'merged-model',
                'gpu_config': 'single-gpu'
            }
        }

        # Mock 合并执行器
        with patch('worker_client.executor.MergeExecutor') as mock_merge_executor:
            mock_executor_instance = Mock()
            mock_executor_instance.execute.return_value = TaskResult(
                task_id=2,
                status=TaskStatus.COMPLETED,
                output='Merge task completed successfully',
                metrics={'model_size': 14000000000},
                duration=60.0
            )
            mock_merge_executor.return_value = mock_executor_instance

            # 执行任务
            success = task_executor.execute_task(task_data)

            # 验证任务执行
            assert success is True
            mock_merge_executor.assert_called_once()
            mock_executor_instance.execute.assert_called_once()

    def test_evaluation_task_execution(self, task_executor):
        """测试评估任务执行"""
        task_data = {
            'task_id': 3,
            'task_type': 'evaluation',
            'parameters': {
                'model_id': 1,
                'dataset_id': 'eval-dataset-1',
                'metrics': ['accuracy', 'perplexity', 'bleu'],
                'gpu_config': 'single-gpu'
            }
        }

        # Mock 评估执行器
        with patch('worker_client.executor.EvaluationExecutor') as mock_eval_executor:
            mock_executor_instance = Mock()
            mock_executor_instance.execute.return_value = TaskResult(
                task_id=3,
                status=TaskStatus.COMPLETED,
                output='Evaluation task completed successfully',
                metrics={'accuracy': 0.92, 'perplexity': 15.2, 'bleu': 0.45},
                duration=180.0
            )
            mock_eval_executor.return_value = mock_executor_instance

            # 执行任务
            success = task_executor.execute_task(task_data)

            # 验证任务执行
            assert success is True
            mock_eval_executor.assert_called_once()
            mock_executor_instance.execute.assert_called_once()

    def test_model_import_task_execution(self, task_executor):
        """测试模型导入任务执行"""
        task_data = {
            'task_id': 4,
            'task_type': 'model_import',
            'parameters': {
                'repo_url': 'https://huggingface.co/Qwen/Qwen2.5-7B-Instruct',
                'version': 'main',
                'alias': 'qwen-7b',
                'destination_path': '/models/qwen-7b'
            }
        }

        # Mock 模型导入执行器
        with patch('worker_client.executor.ModelImportExecutor') as mock_import_executor:
            mock_executor_instance = Mock()
            mock_executor_instance.execute.return_value = TaskResult(
                task_id=4,
                status=TaskStatus.COMPLETED,
                output='Model import completed successfully',
                metrics={'model_size': 14000000000, 'download_time': 300.5},
                duration=305.0
            )
            mock_import_executor.return_value = mock_executor_instance

            # 执行任务
            success = task_executor.execute_task(task_data)

            # 验证任务执行
            assert success is True
            mock_import_executor.assert_called_once()
            mock_executor_instance.execute.assert_called_once()

    def test_task_execution_failure(self, task_executor):
        """测试任务执行失败"""
        task_data = {
            'task_id': 5,
            'task_type': 'fusion',
            'parameters': {}
        }

        # Mock 执行器抛出异常
        with patch('worker_client.executor.FusionExecutor') as mock_fusion_executor:
            mock_executor_instance = Mock()
            mock_executor_instance.execute.side_effect = Exception('Task execution failed')
            mock_fusion_executor.return_value = mock_executor_instance

            # 执行任务
            success = task_executor.execute_task(task_data)

            # 验证任务执行失败
            assert success is False
            task_executor.on_task_failed.assert_called_once()

    def test_concurrent_task_execution(self, task_executor):
        """测试并发任务执行"""
        task_data_1 = {
            'task_id': 1,
            'task_type': 'fusion',
            'parameters': {}
        }

        task_data_2 = {
            'task_id': 2,
            'task_type': 'merge',
            'parameters': {}
        }

        # Mock 执行器
        with patch('worker_client.executor.FusionExecutor') as mock_fusion_executor, \
             patch('worker_client.executor.MergeExecutor') as mock_merge_executor:

            mock_fusion_instance = Mock()
            mock_fusion_instance.execute.return_value = TaskResult(
                task_id=1,
                status=TaskStatus.COMPLETED,
                output='Task 1 completed',
                metrics={},
                duration=100.0
            )
            mock_fusion_executor.return_value = mock_fusion_instance

            mock_merge_instance = Mock()
            mock_merge_instance.execute.return_value = TaskResult(
                task_id=2,
                status=TaskStatus.COMPLETED,
                output='Task 2 completed',
                metrics={},
                duration=80.0
            )
            mock_merge_executor.return_value = mock_merge_instance

            # 执行多个任务
            success_1 = task_executor.execute_task(task_data_1)
            success_2 = task_executor.execute_task(task_data_2)

            # 验证两个任务都成功执行
            assert success_1 is True
            assert success_2 is True

            # 验证两个执行器都被调用
            mock_fusion_executor.assert_called_once()
            mock_merge_executor.assert_called_once()

    def test_task_cancellation(self, task_executor):
        """测试任务取消"""
        task_data = {
            'task_id': 6,
            'task_type': 'fusion',
            'parameters': {}
        }

        # Mock 执行器支持取消
        with patch('worker_client.executor.FusionExecutor') as mock_fusion_executor:
            mock_executor_instance = Mock()
            mock_executor_instance.cancel = Mock()
            mock_executor_instance.execute.return_value = TaskResult(
                task_id=6,
                status=TaskStatus.CANCELLED,
                output='Task cancelled',
                metrics={},
                duration=30.0
            )
            mock_fusion_executor.return_value = mock_executor_instance

            # 执行任务
            success = task_executor.execute_task(task_data)
            assert success is True

            # 取消任务
            cancel_success = task_executor.cancel_task(6)
            assert cancel_success is True
            mock_executor_instance.cancel.assert_called_once()

    def test_get_running_tasks(self, task_executor):
        """测试获取运行中的任务"""
        # 初始状态没有运行中的任务
        running_tasks = task_executor.get_running_tasks()
        assert running_tasks == []

        # 执行一个任务
        task_data = {
            'task_id': 7,
            'task_type': 'fusion',
            'parameters': {}
        }

        with patch('worker_client.executor.FusionExecutor') as mock_fusion_executor:
            mock_executor_instance = Mock()
            mock_executor_instance.execute.return_value = TaskResult(
                task_id=7,
                status=TaskStatus.COMPLETED,
                output='Task completed',
                metrics={},
                duration=100.0
            )
            mock_fusion_executor.return_value = mock_executor_instance

            task_executor.execute_task(task_data)

            # 验证任务在运行中
            running_tasks = task_executor.get_running_tasks()
            assert 7 in running_tasks

    def test_executor_shutdown(self, task_executor):
        """测试执行器关闭"""
        # 执行一个任务
        task_data = {
            'task_id': 8,
            'task_type': 'fusion',
            'parameters': {}
        }

        with patch('worker_client.executor.FusionExecutor') as mock_fusion_executor:
            mock_executor_instance = Mock()
            mock_executor_instance.cancel = Mock()
            mock_executor_instance.execute.return_value = TaskResult(
                task_id=8,
                status=TaskStatus.COMPLETED,
                output='Task completed',
                metrics={},
                duration=100.0
            )
            mock_fusion_executor.return_value = mock_executor_instance

            task_executor.execute_task(task_data)

            # 关闭执行器
            task_executor.shutdown()

            # 验证所有运行中的任务都被取消
            mock_executor_instance.cancel.assert_called_once()

    def test_unknown_task_type(self, task_executor):
        """测试未知任务类型"""
        task_data = {
            'task_id': 9,
            'task_type': 'unknown_task_type',
            'parameters': {}
        }

        # 执行未知类型的任务
        success = task_executor.execute_task(task_data)

        # 验证任务执行失败
        assert success is False
        task_executor.on_task_failed.assert_called_once()


class TestTaskResult:
    """任务结果测试"""

    def test_task_result_creation(self):
        """测试任务结果创建"""
        result = TaskResult(
            task_id=1,
            status=TaskStatus.COMPLETED,
            output='Task completed successfully',
            metrics={'accuracy': 0.95},
            duration=120.5
        )

        assert result.task_id == 1
        assert result.status == TaskStatus.COMPLETED
        assert result.output == 'Task completed successfully'
        assert result.metrics == {'accuracy': 0.95}
        assert result.duration == 120.5
        assert result.error is None

    def test_task_result_with_error(self):
        """测试带错误的任务结果"""
        result = TaskResult(
            task_id=2,
            status=TaskStatus.FAILED,
            output='Task failed',
            metrics={},
            duration=30.0,
            error='Runtime error occurred'
        )

        assert result.task_id == 2
        assert result.status == TaskStatus.FAILED
        assert result.error == 'Runtime error occurred'

    def test_task_result_serialization(self):
        """测试任务结果序列化"""
        result = TaskResult(
            task_id=3,
            status=TaskStatus.COMPLETED,
            output='Task completed',
            metrics={'loss': 0.1},
            duration=150.0
        )

        # 验证可以转换为字典
        result_dict = {
            'task_id': result.task_id,
            'status': result.status.value,
            'output': result.output,
            'metrics': result.metrics,
            'duration': result.duration,
            'error': result.error
        }

        assert result_dict['task_id'] == 3
        assert result_dict['status'] == 'completed'
        assert result_dict['output'] == 'Task completed'
        assert result_dict['metrics'] == {'loss': 0.1}
        assert result_dict['duration'] == 150.0