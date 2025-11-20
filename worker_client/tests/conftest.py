import pytest
import tempfile
import os
from unittest.mock import Mock, patch
from worker_client.config import WorkerConfig
from worker_client.domain.repository_interface import ITaskRepository, IWorkerRepository


@pytest.fixture
def mock_worker_config():
    """Mock worker configuration for testing"""
    config = WorkerConfig(
        server_url="http://localhost:8000",
        node_name="test-worker",
        max_concurrent_tasks=2,
        heartbeat_interval=30,
        task_poll_interval=10,
        health_check_interval=60,
        data_dir=tempfile.mkdtemp(),
        api_host="127.0.0.1",
        api_port=8002
    )
    return config


@pytest.fixture
def mock_status_collector():
    """Mock status collector"""
    with patch('worker_client.collector.StatusCollector') as mock:
        collector = Mock()
        collector.collect.return_value = Mock(
            gpu_count=1,
            current_tasks=0,
            max_concurrent_tasks=2
        )
        collector.increment_tasks = Mock()
        collector.decrement_tasks = Mock()
        mock.return_value = collector
        yield collector


@pytest.fixture
def mock_task_executor():
    """Mock task executor"""
    with patch('worker_client.executor.TaskExecutor') as mock:
        executor = Mock()
        executor.execute_task.return_value = True
        executor.get_running_tasks.return_value = []
        executor.shutdown = Mock()
        executor.cancel_task.return_value = True
        mock.return_value = executor
        yield executor


@pytest.fixture
def mock_worker_manager():
    """Mock worker manager"""
    with patch('worker_client.manager.WorkerManager') as mock:
        manager = Mock()
        manager.register.return_value = True
        manager.worker_id = 1
        manager.is_registered = True
        manager.is_healthy.return_value = True
        manager.sync_worker_status = Mock()
        manager.shutdown = Mock()
        mock.return_value = manager
        yield manager


@pytest.fixture
def mock_heartbeat_thread():
    """Mock heartbeat thread"""
    with patch('worker_client.manager.HeartbeatThread') as mock:
        heartbeat = Mock()
        heartbeat.start = Mock()
        heartbeat.stop = Mock()
        heartbeat.running = True
        mock.return_value = heartbeat
        yield heartbeat


@pytest.fixture
def mock_requests():
    """Mock requests for API calls"""
    with patch('worker_client.worker.requests') as mock_requests:
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'success': True,
            'data': []
        }
        mock_response.raise_for_status = Mock()
        mock_requests.get.return_value = mock_response
        mock_requests.post.return_value = mock_response
        yield mock_requests


@pytest.fixture
def sample_task_data():
    """Sample task data for testing"""
    return {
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


@pytest.fixture
def mock_task_repository():
    """Mock task repository"""
    return Mock(spec=ITaskRepository)


@pytest.fixture
def mock_worker_repository():
    """Mock worker repository"""
    return Mock(spec=IWorkerRepository)