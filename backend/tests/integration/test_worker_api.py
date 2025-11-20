"""
工作节点API集成测试
"""
import pytest
import json
from unittest.mock import patch, Mock
from datetime import datetime


class TestWorkerAPI:
    """工作节点API集成测试类"""

    def test_get_workers_success(self, client, mock_worker_repository):
        """测试获取工作节点列表成功"""
        # WorkerService 返回字典而不是对象
        mock_worker1 = {
            'id': 1,
            'node_name': "worker-1",
            'host_ip': "192.168.1.100",
            'port': 8000,
            'gpu_count': 2,
            'status': "online",
            'current_tasks': 1,
            'max_concurrent_tasks': 4,
            'last_heartbeat': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        mock_worker2 = {
            'id': 2,
            'node_name': "worker-2",
            'host_ip': "192.168.1.101",
            'port': 8001,
            'gpu_count': 1,
            'status': "offline",
            'current_tasks': 0,
            'max_concurrent_tasks': 2,
            'last_heartbeat': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        mock_workers = [mock_worker1, mock_worker2]

        with patch('api.routes.worker_routes.WorkerService') as mock_worker_service:
            mock_worker_service.get_workers.return_value = mock_workers

            response = client.get('/api/workers')

            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True
            assert len(data['data']) == 2
            assert data['data'][0]['node_name'] == 'worker-1'
            assert data['data'][1]['node_name'] == 'worker-2'

    def test_get_worker_by_id_success(self, client, mock_worker_repository):
        """测试根据ID获取工作节点成功"""
        # WorkerService 返回字典而不是对象
        mock_worker = {
            'id': 1,
            'node_name': 'test-worker',
            'host_ip': '192.168.1.100',
            'port': 8000,
            'gpu_count': 2,
            'status': 'online',
            'current_tasks': 1,
            'max_concurrent_tasks': 4,
            'last_heartbeat': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        with patch('api.routes.worker_routes.WorkerService') as mock_worker_service:
            mock_worker_service.get_worker_by_id.return_value = mock_worker

            response = client.get('/api/workers/1')

            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True
            assert data['data']['node_name'] == 'test-worker'
            assert data['data']['status'] == 'online'

    def test_register_worker_success(self, client, mock_worker_repository, sample_worker_data):
        """测试注册工作节点成功"""
        # WorkerService 返回字典而不是对象
        mock_worker = {
            'id': 1,
            'node_name': sample_worker_data['node_name'],
            'status': 'online',
            'created_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        with patch('api.routes.worker_routes.WorkerService') as mock_worker_service:
            mock_worker_service.register_worker.return_value = mock_worker

            response = client.post('/api/workers/register',
                                 json=sample_worker_data,
                                 content_type='application/json')

            assert response.status_code == 201
            data = json.loads(response.data)
            assert data['success'] is True
            assert 'id' in data['data']

    def test_update_worker_status_success(self, client, mock_worker_repository):
        """测试更新工作节点状态成功"""
        # WorkerService 返回字典而不是对象
        mock_worker = {
            'id': 1,
            'node_name': 'test-worker',
            'status': 'busy',
            'current_tasks': 3
        }

        with patch('api.routes.worker_routes.WorkerService') as mock_worker_service:
            mock_worker_service.update_worker_status.return_value = mock_worker

            update_data = {
                'status': 'busy'
            }

            response = client.patch('/api/workers/1/status',
                                  json=update_data,
                                  content_type='application/json')

            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True
            assert data['data']['status'] == 'busy'

    def test_delete_worker_success(self, client, mock_worker_repository):
        """测试删除工作节点成功"""
        with patch('api.routes.worker_routes.WorkerService') as mock_worker_service:
            mock_worker_service.delete_worker.return_value = True

            response = client.delete('/api/workers/1')

            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True
            assert data['message'] == 'Worker deleted successfully'

    def test_get_worker_not_found(self, client, mock_worker_repository):
        """测试获取不存在的工作节点"""
        with patch('api.routes.worker_routes.WorkerService') as mock_worker_service:
            mock_worker_service.get_worker_by_id.return_value = None

            response = client.get('/api/workers/999')

            assert response.status_code == 404
            data = json.loads(response.data)
            assert data['success'] is False
            assert 'Worker not found' in data['message']

    def test_register_worker_invalid_data(self, client):
        """测试注册工作节点时数据无效"""
        invalid_data = {
            'node_name': '',  # 空节点名
            'host_ip': 'invalid-ip',  # 无效IP
            'port': 'invalid-port'  # 无效端口
        }

        with patch('api.routes.worker_routes.WorkerService') as mock_worker_service:
            # Mock the service to raise ValueError for invalid data
            mock_worker_service.register_worker.side_effect = ValueError("Invalid worker data")

            response = client.post('/api/workers/register',
                                 json=invalid_data,
                                 content_type='application/json')

            assert response.status_code == 400
            data = json.loads(response.data)
            assert data['success'] is False

    def test_update_worker_not_found(self, client, mock_worker_repository):
        """测试更新不存在的工作节点"""
        with patch('api.routes.worker_routes.WorkerService') as mock_worker_service:
            # Mock the service to raise ValueError for non-existent worker
            mock_worker_service.update_worker_status.side_effect = ValueError("Worker not found")

            update_data = {
                'status': 'busy'
            }

            response = client.patch('/api/workers/999/status',
                                  json=update_data,
                                  content_type='application/json')

            assert response.status_code == 400
            data = json.loads(response.data)
            assert data['success'] is False
            assert 'Worker not found' in data['message']

    def test_delete_worker_not_found(self, client, mock_worker_repository):
        """测试删除不存在的工作节点"""
        with patch('api.routes.worker_routes.WorkerService') as mock_worker_service:
            # Mock the service to raise ValueError for non-existent worker
            mock_worker_service.delete_worker.side_effect = ValueError("Worker not found")

            response = client.delete('/api/workers/999')

            assert response.status_code == 404
            data = json.loads(response.data)
            assert data['success'] is False
            assert 'Worker not found' in data['message']

    def test_worker_heartbeat_success(self, client, mock_worker_repository):
        """测试工作节点心跳成功"""
        # WorkerService 返回字典而不是对象
        mock_worker = {
            'id': 1,
            'node_name': 'test-worker',
            'status': 'online'
        }

        with patch('api.routes.worker_routes.WorkerService') as mock_worker_service:
            # Use the correct method name from the routes file
            mock_worker_service.update_heartbeat.return_value = mock_worker

            heartbeat_data = {
                'status': 'online',
                'current_tasks': 1,
                'gpu_count': 2
            }

            response = client.post('/api/workers/1/heartbeat',
                                 json=heartbeat_data,
                                 content_type='application/json')

            assert response.status_code == 200
            data = json.loads(response.data)
            assert data['success'] is True
            assert data['message'] == 'Heartbeat received'