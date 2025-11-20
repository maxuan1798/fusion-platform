"""
模型API集成测试
"""
import pytest
import json
from unittest.mock import patch, Mock
from datetime import datetime


class TestModelAPI:
    """模型API集成测试类"""

    def test_get_models_success(self, client, mock_model_repository):
        """测试获取模型列表成功"""
        # 模拟数据 - 使用简单对象而不是Mock
        class SimpleModel:
            def __init__(self, id, name, architecture, parameters, source, status, size, size_display, created_at, updated_at=None):
                self.id = id
                self.name = name
                self.architecture = SimpleEnum(architecture)
                self.parameters = parameters
                self.source = SimpleEnum(source)
                self.status = SimpleEnum(status)
                self.size = size
                self.size_display = size_display
                self.created_at = created_at
                self.updated_at = updated_at or created_at

            def to_dict(self):
                return {
                    'id': self.id,
                    'name': self.name,
                    'architecture': self.architecture.value,
                    'parameters': self.parameters,
                    'source': self.source.value,
                    'status': self.status.value,
                    'size': self.size,
                    'size_display': self.size_display,
                    'created_at': self.created_at.strftime("%Y-%m-%d %H:%M") if self.created_at else None,
                    'updated_at': self.updated_at.strftime("%Y-%m-%d %H:%M") if self.updated_at else None
                }

        class SimpleEnum:
            def __init__(self, value):
                self.value = value

        mock_model1 = SimpleModel(
            id=1,
            name='test-model-1',
            architecture='Qwen',
            parameters='7B',
            source='Hugging Face',
            status='ready',
            size=1000,
            size_display='1.0 GB',
            created_at=datetime.now(),
            updated_at=datetime.now()
        )

        mock_model2 = SimpleModel(
            id=2,
            name='test-model-2',
            architecture='Llama',
            parameters='13B',
            source='Local Upload',
            status='ready',
            size=2000,
            size_display='2.0 GB',
            created_at=datetime.now(),
            updated_at=datetime.now()
        )

        mock_models = [mock_model1, mock_model2]

        with patch('api.routes.model_routes.get_model_service') as mock_get_service:
            mock_service = Mock()
            mock_service.list_models.return_value = mock_models
            mock_get_service.return_value = (mock_service, Mock())

            response = client.get('/api/models')

            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True
            assert len(data['data']) == 2
            assert data['data'][0]['name'] == 'test-model-1'
            assert data['data'][1]['name'] == 'test-model-2'

    def test_get_model_by_id_success(self, client, mock_model_repository):
        """测试根据ID获取模型成功"""
        mock_model = Mock()
        mock_model.id = 1
        mock_model.name = 'test-model'
        mock_model.architecture = Mock()
        mock_model.architecture.value = 'Qwen'
        mock_model.parameters = '7B'
        mock_model.source = Mock()
        mock_model.source.value = 'Hugging Face'
        mock_model.status = Mock()
        mock_model.status.value = 'ready'
        mock_model.size = 1000
        mock_model.size_display = '1.0 GB'
        mock_model.repo_url = 'https://example.com'
        mock_model.version = '1.0'
        mock_model.alias = 'test-alias'
        mock_model.private_url = None
        mock_model.file_path = '/path/to/model'
        mock_model.description = 'Test model'
        mock_model.tags = ['test', 'integration']
        mock_model.created_at = datetime.now()
        mock_model.updated_at = datetime.now()

        with patch('api.routes.model_routes.get_model_service') as mock_get_service:
            mock_service = Mock()
            mock_service.get_model.return_value = mock_model
            mock_get_service.return_value = (mock_service, Mock())

            response = client.get('/api/models/1')

            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True
            assert data['data']['name'] == 'test-model'
            assert data['data']['architecture'] == 'Qwen'

    def test_get_model_by_id_not_found(self, client, mock_model_repository):
        """测试获取不存在的模型"""
        with patch('api.routes.model_routes.get_model_service') as mock_get_service:
            mock_service = Mock()
            mock_service.get_model.return_value = None
            mock_get_service.return_value = (mock_service, Mock())

            response = client.get('/api/models/999')

            assert response.status_code == 404
            data = json.loads(response.data)
            assert data['success'] is False
            assert 'not found' in data['message'].lower()

    def test_create_model_success(self, client, mock_model_repository, sample_model_data):
        """测试创建模型成功"""
        mock_model = Mock()
        mock_model.id = 1
        mock_model.name = sample_model_data['name']
        mock_model.architecture = sample_model_data['architecture']
        mock_model.parameters = sample_model_data['parameters']
        mock_model.source = sample_model_data['source']
        mock_model.status = 'importing'
        mock_model.created_at = datetime.now()

        with patch('api.routes.model_routes.get_model_service') as mock_get_service:
            mock_service = Mock()
            mock_service.import_from_huggingface.return_value = mock_model
            mock_get_service.return_value = (mock_service, Mock())

            response = client.post(
                '/api/models/import/huggingface',
                data=json.dumps({'repoUrl': 'test-url'}),
                content_type='application/json'
            )

            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True
            assert data['data']['name'] == sample_model_data['name']
            assert data['data']['id'] == 1

    def test_create_model_invalid_data(self, client):
        """测试创建模型时数据验证失败"""
        invalid_data = {
            'repoUrl': '',  # 空仓库URL
        }

        response = client.post(
            '/api/models/import/huggingface',
            data=json.dumps(invalid_data),
            content_type='application/json'
        )

        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['success'] is False

    def test_update_model_success(self, client, mock_model_repository):
        """测试更新模型成功"""
        existing_model = Mock()
        existing_model.id = 1
        existing_model.name = 'old-name'
        existing_model.architecture = 'Qwen'
        existing_model.parameters = '7B'
        existing_model.source = 'Hugging Face'
        existing_model.status = 'ready'
        existing_model.created_at = datetime.now()

        update_data = {
            'name': 'updated-name',
            'description': 'Updated description'
        }

        with patch('api.routes.model_routes.get_model_service') as mock_get_service:
            mock_service = Mock()
            mock_service.get_model.return_value = existing_model
            mock_service.update_model.return_value = existing_model
            mock_get_service.return_value = (mock_service, Mock())

            response = client.put(
                '/api/models/1',
                data=json.dumps(update_data),
                content_type='application/json'
            )

            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True

    def test_delete_model_success(self, client, mock_model_repository):
        """测试删除模型成功"""
        mock_model = Mock()
        mock_model.id = 1
        mock_model.name = 'test-model'
        mock_model.architecture = Mock()
        mock_model.architecture.value = 'Qwen'
        mock_model.parameters = '7B'
        mock_model.source = Mock()
        mock_model.source.value = 'Hugging Face'
        mock_model.status = Mock()
        mock_model.status.value = 'ready'
        mock_model.size = 1000
        mock_model.size_display = '1.0 GB'
        mock_model.repo_url = 'https://example.com'
        mock_model.version = '1.0'
        mock_model.alias = 'test-alias'
        mock_model.private_url = None
        mock_model.file_path = '/path/to/model'
        mock_model.description = 'Test model'
        mock_model.tags = ['test', 'integration']
        mock_model.created_at = datetime.now()
        mock_model.updated_at = datetime.now()

        with patch('api.routes.model_routes.get_model_service') as mock_get_service:
            mock_service = Mock()
            mock_service.get_model.return_value = mock_model
            mock_get_service.return_value = (mock_service, Mock())
            mock_model_repository.delete.return_value = None

            response = client.delete('/api/models/1')

            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True
            assert 'deleted' in data['message'].lower()

    def test_get_model_statistics(self, client, mock_model_repository):
        """测试获取模型统计信息"""
        # 使用简单对象而不是Mock
        class SimpleModel:
            def __init__(self, id, name, architecture, parameters, source, status, size, size_display, created_at, updated_at=None):
                self.id = id
                self.name = name
                self.architecture = SimpleEnum(architecture)
                self.parameters = parameters
                self.source = SimpleEnum(source)
                self.status = SimpleEnum(status)
                self.size = size
                self.size_display = size_display
                self.created_at = created_at
                self.updated_at = updated_at or created_at

        class SimpleEnum:
            def __init__(self, value):
                self.value = value

        mock_model1 = SimpleModel(
            id=1,
            name='model-1',
            architecture='Qwen',
            parameters='7B',
            source='Hugging Face',
            status='ready',
            size=1000,
            size_display='1.0 GB',
            created_at=datetime.now(),
            updated_at=datetime.now()
        )

        mock_model2 = SimpleModel(
            id=2,
            name='model-2',
            architecture='Llama',
            parameters='13B',
            source='Local Upload',
            status='importing',
            size=2000,
            size_display='2.0 GB',
            created_at=datetime.now(),
            updated_at=datetime.now()
        )

        mock_models = [mock_model1, mock_model2]

        with patch('api.routes.model_routes.get_model_service') as mock_get_service:
            mock_service = Mock()
            # Mock the get_statistics method instead of list_models
            mock_service.get_statistics.return_value = {
                'total': 2,
                'by_architecture': {'Qwen': 1, 'Llama': 1},
                'by_status': {'ready': 1, 'importing': 1},
                'by_source': {'Hugging Face': 1, 'Local Upload': 1},
                'total_size': 3000
            }
            mock_get_service.return_value = (mock_service, Mock())

            response = client.get('/api/models/statistics')

            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True
            assert 'total' in data['data']
            assert 'by_architecture' in data['data']
            assert 'by_status' in data['data']

    def test_search_models(self, client, mock_model_repository):
        """测试搜索模型"""
        # 使用简单对象而不是Mock
        class SimpleModel:
            def __init__(self, id, name, architecture, parameters, source, status, size, size_display, created_at, updated_at=None):
                self.id = id
                self.name = name
                self.architecture = SimpleEnum(architecture)
                self.parameters = parameters
                self.source = SimpleEnum(source)
                self.status = SimpleEnum(status)
                self.size = size
                self.size_display = size_display
                self.created_at = created_at
                self.updated_at = updated_at or created_at

        class SimpleEnum:
            def __init__(self, value):
                self.value = value

        mock_model = SimpleModel(
            id=1,
            name='qwen-model',
            architecture='Qwen',
            parameters='7B',
            source='Hugging Face',
            status='ready',
            size=1000,
            size_display='1.0 GB',
            created_at=datetime.now(),
            updated_at=datetime.now()
        )

        mock_models = [mock_model]

        with patch('api.routes.model_routes.get_model_service') as mock_get_service:
            mock_service = Mock()
            mock_service.search_models.return_value = mock_models
            mock_get_service.return_value = (mock_service, Mock())

            response = client.get('/api/models?keyword=qwen')

            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True
            assert len(data['data']) == 1
            assert 'qwen' in data['data'][0]['name'].lower()