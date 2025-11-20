"""
测试配置和fixtures
"""
import pytest
import os
import sys
from unittest.mock import Mock, patch

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from infrastructure.repositories import ModelRepository, FusionRepository, WorkerRepository


@pytest.fixture
def app():
    """创建测试应用实例"""
    app = create_app()
    app.config.update({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'SQLALCHEMY_TRACK_MODIFICATIONS': False,
    })

    with app.app_context():
        yield app


@pytest.fixture
def client(app):
    """创建测试客户端"""
    return app.test_client()


@pytest.fixture
def mock_model_repository():
    """模拟模型仓储"""
    return Mock(spec=ModelRepository)


@pytest.fixture
def mock_task_repository():
    """模拟任务仓储"""
    return Mock(spec=FusionRepository)


@pytest.fixture
def mock_worker_repository():
    """模拟工作节点仓储"""
    return Mock(spec=WorkerRepository)


@pytest.fixture
def auth_headers():
    """认证头信息"""
    return {
        'Authorization': 'Bearer test-token',
        'Content-Type': 'application/json'
    }


@pytest.fixture
def sample_model_data():
    """示例模型数据"""
    return {
        'name': 'test-model',
        'architecture': 'Qwen',
        'parameters': '7B',
        'source': 'Hugging Face',
        'repoUrl': 'https://huggingface.co/test/model',
        'description': 'Test model for integration testing'
    }


@pytest.fixture
def sample_fusion_task_data():
    """示例融合任务数据"""
    return {
        'task_name': 'Test Fusion Task',
        'pivot_model_id': 1,
        'pivot_model_name': 'Test Pivot Model',
        'source_models': [
            {
                'model_id': 2,
                'model_name': 'source-model-1',
                'domain': 'general',
                'weight': 0.5
            }
        ],
        'fusion_strategy': 'unified',
        'dataset_id': 'test-dataset',
        'dataset_name': 'Test Dataset',
        'parameters': {
            'learning_rate': 0.001,
            'epochs': 10,
            'batch_size': 32,
            'gradient_accumulation_steps': 1,
            'sample_ratio': 0.1,
            'max_length': 2048,
            'top_k': 50,
            'logits_normalize': True,
            'offline_teacher': False,
            'temperature': 1.0,
            'distill_weight': 0.5
        },
        'gpu_config': 'single-gpu'
    }


@pytest.fixture
def sample_worker_data():
    """示例工作节点数据"""
    return {
        'node_name': 'test-worker',
        'host_ip': '127.0.0.1',
        'port': 8000,
        'gpu_count': 1,
        'gpus_info': [
            {
                'gpu_id': 0,
                'gpu_name': 'NVIDIA RTX 4090',
                'gpu_uuid': 'test-uuid',
                'total_memory': 24576,
                'used_memory': 0,
                'free_memory': 24576,
                'status': 'available'
            }
        ],
        'resources_info': {
            'cpu_count': 8,
            'cpu_usage': 10.5,
            'total_memory': 32768,
            'used_memory': 8192,
            'free_memory': 24576,
            'disk_total': 512000,
            'disk_used': 102400,
            'disk_free': 409600,
            'network_sent': 1024,
            'network_recv': 2048
        },
        'location': 'test-location',
        'tags': ['test', 'integration'],
        'max_concurrent_tasks': 2
    }