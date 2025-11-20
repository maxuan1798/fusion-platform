"""
Worker Client Integration Tests

测试 Worker 客户端的集成功能，包括:
- Worker 初始化和启动
- 任务接收和执行
- 状态同步和心跳
- API 服务器功能
"""
import pytest
import time
import threading
from unittest.mock import Mock, patch, MagicMock
from worker_client.worker import Worker
from worker_client.api import WorkerAPI


class TestWorkerIntegration:
    """Worker 客户端集成测试"""

    def test_worker_initialization(self, mock_worker_config):
        """测试 Worker 初始化"""
        # 创建 Worker 实例
        worker = Worker(mock_worker_config)

        # 验证组件已正确初始化
        assert worker.config == mock_worker_config
        assert worker.running is False
        assert worker.collector is not None
        assert worker.executor is not None
        assert worker.manager is not None
        assert worker.heartbeat_thread is not None

    def test_worker_startup_sequence(
        self,
        mock_worker_config,
        mock_worker_manager,
        mock_heartbeat_thread,
        mock_task_executor
    ):
        """测试 Worker 启动流程"""
        worker = Worker(mock_worker_config)

        # 启动 Worker
        worker.start()

        # 验证启动流程
        mock_worker_manager.register.assert_called_once()
        mock_heartbeat_thread.start.assert_called_once()

        # 验证任务轮询线程已启动
        assert worker.task_poller is not None
        assert worker.task_poller.is_alive()

        # 验证 API 服务器已启动
        assert worker.api_server is not None

        # 验证运行状态
        assert worker.running is True

    def test_worker_shutdown_sequence(
        self,
        mock_worker_config,
        mock_worker_manager,
        mock_heartbeat_thread,
        mock_task_executor
    ):
        """测试 Worker 关闭流程"""
        worker = Worker(mock_worker_config)
        worker.running = True
        worker.task_poller = threading.Thread(target=lambda: None)
        worker.api_server = Mock()

        # 关闭 Worker
        worker.shutdown()

        # 验证关闭流程
        mock_heartbeat_thread.stop.assert_called_once()
        mock_task_executor.shutdown.assert_called_once()
        mock_worker_manager.shutdown.assert_called_once()

        # 验证运行状态已停止
        assert worker.running is False

    def test_task_polling_and_execution(
        self,
        mock_worker_config,
        mock_worker_manager,
        mock_task_executor,
        mock_requests
    ):
        """测试任务轮询和执行"""
        worker = Worker(mock_worker_config)
        worker.running = True

        # 模拟有任务可执行
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'success': True,
            'data': [
                {
                    'task_id': 1,
                    'task_type': 'fusion',
                    'parameters': {}
                }
            ]
        }
        mock_response.raise_for_status = Mock()
        mock_requests.get.return_value = mock_response

        # 执行任务轮询
        worker._fetch_and_execute_tasks()

        # 验证任务执行
        mock_task_executor.execute_task.assert_called_once()
        mock_requests.get.assert_called_once()

    def test_task_execution_at_capacity(
        self,
        mock_worker_config,
        mock_task_executor,
        mock_worker_manager
    ):
        """测试 Worker 容量满时任务处理"""
        worker = Worker(mock_worker_config)
        worker.running = True

        # 模拟 Worker 已满
        mock_task_executor.get_running_tasks.return_value = [1, 2]  # 2个任务在运行

        # 执行任务轮询
        worker._fetch_and_execute_tasks()

        # 验证没有执行新任务
        mock_task_executor.execute_task.assert_not_called()

    def test_task_callbacks(
        self,
        mock_worker_config,
        mock_worker_manager,
        mock_status_collector,
        mock_requests
    ):
        """测试任务回调函数"""
        worker = Worker(mock_worker_config)

        # 测试任务开始回调
        worker._on_task_start(1)
        mock_status_collector.increment_tasks.assert_called_once()
        mock_worker_manager.sync_worker_status.assert_called_once()

        # 测试任务完成回调
        task_result = Mock()
        task_result.task_id = 1
        task_result.status.value = 'completed'
        task_result.output = 'Task completed successfully'
        task_result.metrics = {'accuracy': 0.95}
        task_result.duration = 120.5

        worker._on_task_complete(task_result)
        mock_status_collector.decrement_tasks.assert_called_once()
        mock_requests.post.assert_called_once()

        # 测试任务失败回调
        task_result.status.value = 'failed'
        task_result.error = 'Task failed due to error'

        worker._on_task_failed(task_result)
        assert mock_status_collector.decrement_tasks.call_count == 2
        assert mock_requests.post.call_count == 2

    def test_worker_health_check(
        self,
        mock_worker_config,
        mock_heartbeat_thread,
        mock_worker_manager
    ):
        """测试 Worker 健康检查"""
        worker = Worker(mock_worker_config)
        worker.running = True

        # 模拟心跳线程停止
        mock_heartbeat_thread.running = False

        # 执行健康检查
        worker._health_check()

        # 验证心跳线程已重启
        mock_heartbeat_thread.start.assert_called()

    def test_worker_status_reporting(self, mock_worker_config, mock_worker_manager):
        """测试 Worker 状态报告"""
        worker = Worker(mock_worker_config)

        # 获取状态
        status = worker.get_status()

        # 验证状态信息
        assert 'worker_id' in status
        assert 'node_name' in status
        assert 'is_registered' in status
        assert 'is_running' in status
        assert 'gpu_count' in status
        assert 'current_tasks' in status
        assert 'max_concurrent_tasks' in status
        assert 'running_task_ids' in status


class TestWorkerAPIIntegration:
    """Worker API 集成测试"""

    def test_api_health_check(self):
        """测试 API 健康检查"""
        mock_worker = Mock()
        mock_worker.config.node_name = 'test-worker'
        mock_worker.manager.worker_id = 1
        mock_worker.running = True

        api = WorkerAPI(mock_worker)

        # 测试健康检查端点
        with api.app.test_client() as client:
            response = client.get('/api/health')

            assert response.status_code == 200
            data = response.get_json()
            assert data['success'] is True
            assert data['data']['node_name'] == 'test-worker'

    def test_api_status_endpoint(self):
        """测试 API 状态端点"""
        mock_worker = Mock()
        mock_worker.get_status.return_value = {
            'worker_id': 1,
            'node_name': 'test-worker',
            'is_registered': True,
            'is_running': True,
            'gpu_count': 1,
            'current_tasks': 0,
            'max_concurrent_tasks': 2,
            'running_task_ids': []
        }

        api = WorkerAPI(mock_worker)

        with api.app.test_client() as client:
            response = client.get('/api/status')

            assert response.status_code == 200
            data = response.get_json()
            assert data['success'] is True
            assert data['data']['worker_id'] == 1

    def test_api_receive_task_success(self):
        """测试 API 接收任务成功"""
        mock_worker = Mock()
        mock_worker.config.max_concurrent_tasks = 2
        mock_worker.executor.get_running_tasks.return_value = []
        mock_worker.executor.execute_task.return_value = True

        api = WorkerAPI(mock_worker)

        task_data = {
            'task_id': 1,
            'task_type': 'fusion',
            'parameters': {}
        }

        with api.app.test_client() as client:
            response = client.post('/api/tasks', json=task_data)

            assert response.status_code == 200
            data = response.get_json()
            assert data['success'] is True

    def test_api_receive_task_at_capacity(self):
        """测试 API 接收任务时容量已满"""
        mock_worker = Mock()
        mock_worker.config.max_concurrent_tasks = 2
        mock_worker.executor.get_running_tasks.return_value = [1, 2]  # 已满

        api = WorkerAPI(mock_worker)

        task_data = {
            'task_id': 3,
            'task_type': 'fusion',
            'parameters': {}
        }

        with api.app.test_client() as client:
            response = client.post('/api/tasks', json=task_data)

            assert response.status_code == 503
            data = response.get_json()
            assert data['success'] is False

    def test_api_cancel_task(self):
        """测试 API 取消任务"""
        mock_worker = Mock()
        mock_worker.executor.cancel_task.return_value = True

        api = WorkerAPI(mock_worker)

        with api.app.test_client() as client:
            response = client.post('/api/tasks/1/cancel')

            assert response.status_code == 200
            data = response.get_json()
            assert data['success'] is True

    def test_api_get_task_status(self):
        """测试 API 获取任务状态"""
        mock_worker = Mock()
        mock_worker.executor.get_running_tasks.return_value = [1, 2]

        api = WorkerAPI(mock_worker)

        # 测试存在的任务
        with api.app.test_client() as client:
            response = client.get('/api/tasks/1')

            assert response.status_code == 200
            data = response.get_json()
            assert data['success'] is True
            assert data['data']['status'] == 'running'

        # 测试不存在的任务
        with api.app.test_client() as client:
            response = client.get('/api/tasks/999')

            assert response.status_code == 404
            data = response.get_json()
            assert data['success'] is False

    def test_api_list_tasks(self):
        """测试 API 列出任务"""
        mock_worker = Mock()
        mock_worker.executor.get_running_tasks.return_value = [1, 2]

        api = WorkerAPI(mock_worker)

        with api.app.test_client() as client:
            response = client.get('/api/tasks')

            assert response.status_code == 200
            data = response.get_json()
            assert data['success'] is True
            assert data['data']['total'] == 2
            assert data['data']['running_tasks'] == [1, 2]


class TestWorkerIntegrationScenarios:
    """Worker 集成场景测试"""

    def test_complete_workflow(
        self,
        mock_worker_config,
        mock_worker_manager,
        mock_task_executor,
        mock_heartbeat_thread,
        mock_requests
    ):
        """测试完整的 Worker 工作流程"""
        # 创建 Worker
        worker = Worker(mock_worker_config)

        # 启动 Worker
        worker.start()
        assert worker.running is True

        # 模拟任务接收和执行
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'success': True,
            'data': [
                {
                    'task_id': 1,
                    'task_type': 'fusion',
                    'parameters': {}
                }
            ]
        }
        mock_response.raise_for_status = Mock()
        mock_requests.get.return_value = mock_response

        # 执行任务轮询
        worker._fetch_and_execute_tasks()

        # 验证任务已执行
        mock_task_executor.execute_task.assert_called_once()

        # 模拟任务完成
        task_result = Mock()
        task_result.task_id = 1
        task_result.status.value = 'completed'
        task_result.output = 'Task completed'
        task_result.metrics = {}
        task_result.duration = 100.0

        worker._on_task_complete(task_result)

        # 验证状态同步
        mock_worker_manager.sync_worker_status.assert_called()

        # 关闭 Worker
        worker.shutdown()
        assert worker.running is False

    def test_error_handling_and_recovery(
        self,
        mock_worker_config,
        mock_worker_manager,
        mock_task_executor
    ):
        """测试错误处理和恢复机制"""
        worker = Worker(mock_worker_config)

        # 模拟注册失败
        mock_worker_manager.register.return_value = False

        # 启动 Worker（应该失败）
        worker.start()

        # 验证 Worker 没有进入运行状态
        assert worker.running is False

        # 模拟任务执行失败
        mock_task_executor.execute_task.return_value = False

        # 验证错误处理
        success = worker.executor.execute_task({'task_id': 1})
        assert success is False