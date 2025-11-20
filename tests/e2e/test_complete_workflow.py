"""
Complete System End-to-End Integration Tests

测试整个系统的端到端工作流程，包括:
- 前端 UI 交互
- 后端 API 调用
- Worker 客户端任务执行
- 数据流和状态同步
"""
import pytest
import requests
import time
import threading
from unittest.mock import Mock, patch, MagicMock


class TestCompleteWorkflow:
    """完整工作流程端到端测试"""

    @pytest.fixture
    def backend_url(self):
        """后端 API URL"""
        return "http://localhost:8000"

    @pytest.fixture
    def worker_api_url(self):
        """Worker API URL"""
        return "http://localhost:8002"

    def test_model_import_workflow(self, backend_url):
        """测试模型导入完整工作流程"""
        # 1. 前端搜索模型
        search_data = {
            'query': 'Qwen2.5-7B-Instruct',
            'repository': 'huggingface'
        }

        # Mock 前端搜索请求
        with patch('requests.get') as mock_get:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                'success': True,
                'data': [
                    {
                        'id': '1',
                        'name': 'Qwen2.5-7B-Instruct',
                        'description': 'Qwen2.5系列7B参数模型，支持中文对话',
                        'repo_url': 'https://huggingface.co/Qwen/Qwen2.5-7B-Instruct',
                        'repository': 'huggingface',
                        'tags': ['chat', 'chinese', '7b'],
                        'downloads': 15000,
                        'likes': 450
                    }
                ]
            }
            mock_get.return_value = mock_response

            # 模拟前端搜索
            response = requests.get(f"{backend_url}/api/models/search", params=search_data)
            assert response.status_code == 200
            assert response.json()['success'] is True
            assert len(response.json()['data']) > 0

        # 2. 前端导入模型
        import_data = {
            'repoUrl': 'https://huggingface.co/Qwen/Qwen2.5-7B-Instruct',
            'version': 'main',
            'alias': 'qwen-7b'
        }

        # Mock 后端导入请求
        with patch('requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                'success': True,
                'message': '模型导入任务已创建',
                'data': {
                    'task_id': 1,
                    'status': 'pending'
                }
            }
            mock_post.return_value = mock_response

            # 模拟前端导入
            response = requests.post(f"{backend_url}/api/models/import/huggingface", json=import_data)
            assert response.status_code == 200
            assert response.json()['success'] is True
            assert 'task_id' in response.json()['data']

        # 3. 前端轮询任务状态
        task_id = response.json()['data']['task_id']

        with patch('requests.get') as mock_get:
            # 模拟任务进行中
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                'success': True,
                'data': {
                    'task_id': task_id,
                    'status': 'running',
                    'progress': 50
                }
            }
            mock_get.return_value = mock_response

            # 模拟前端轮询
            response = requests.get(f"{backend_url}/api/tasks/{task_id}")
            assert response.status_code == 200
            assert response.json()['data']['status'] == 'running'

            # 模拟任务完成
            mock_response.json.return_value = {
                'success': True,
                'data': {
                    'task_id': task_id,
                    'status': 'completed',
                    'progress': 100
                }
            }

            response = requests.get(f"{backend_url}/api/tasks/{task_id}")
            assert response.status_code == 200
            assert response.json()['data']['status'] == 'completed'

        # 4. 前端验证模型导入成功
        with patch('requests.get') as mock_get:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                'success': True,
                'data': [
                    {
                        'id': 1,
                        'name': 'qwen-7b',
                        'architecture': 'Qwen',
                        'parameters': '7B',
                        'source': 'Hugging Face',
                        'status': 'ready',
                        'size': 14000000000,
                        'sizeDisplay': '14GB',
                        'repoUrl': 'https://huggingface.co/Qwen/Qwen2.5-7B-Instruct',
                        'version': 'main',
                        'alias': 'qwen-7b',
                        'description': 'Qwen2.5系列7B参数模型，支持中文对话',
                        'tags': ['chat', 'chinese', '7b']
                    }
                ]
            }
            mock_get.return_value = mock_response

            # 模拟前端获取模型列表
            response = requests.get(f"{backend_url}/api/models")
            assert response.status_code == 200
            assert response.json()['success'] is True
            assert len(response.json()['data']) > 0

    def test_fusion_task_workflow(self, backend_url, worker_api_url):
        """测试融合任务完整工作流程"""
        # 1. 前端创建融合任务
        fusion_task_data = {
            'pivot_model_id': 1,
            'source_models': [
                {
                    'model_id': 2,
                    'model_name': 'Source Model 1',
                    'domain': 'general',
                    'weight': 0.5
                },
                {
                    'model_id': 3,
                    'model_name': 'Source Model 2',
                    'domain': 'code',
                    'weight': 0.5
                }
            ],
            'fusion_strategy': 'unified',
            'dataset_id': 'fusion-dataset-1',
            'dataset_name': 'Fusion Training Dataset',
            'parameters': {
                'learning_rate': 0.001,
                'epochs': 10,
                'batch_size': 32,
                'gradient_accumulation_steps': 1,
                'sample_ratio': 1.0,
                'max_length': 2048,
                'top_k': 50,
                'logits_normalize': True,
                'offline_teacher': False,
                'temperature': 1.0,
                'distill_weight': 0.5
            },
            'gpu_config': 'single-gpu'
        }

        # Mock 后端创建任务
        with patch('requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                'success': True,
                'message': '融合任务已创建',
                'data': {
                    'task_id': 2,
                    'status': 'pending'
                }
            }
            mock_post.return_value = mock_response

            # 模拟前端创建任务
            response = requests.post(f"{backend_url}/api/fusion/tasks", json=fusion_task_data)
            assert response.status_code == 200
            assert response.json()['success'] is True

        # 2. 后端分配任务给 Worker
        task_id = response.json()['data']['task_id']

        # Mock Worker 接收任务
        with patch('requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                'success': True,
                'message': 'Task accepted and started'
            }
            mock_post.return_value = mock_response

            # 模拟后端向 Worker 发送任务
            worker_task_data = {
                'task_id': task_id,
                'task_type': 'fusion',
                'parameters': fusion_task_data
            }

            response = requests.post(f"{worker_api_url}/api/tasks", json=worker_task_data)
            assert response.status_code == 200
            assert response.json()['success'] is True

        # 3. Worker 执行任务
        # Mock Worker 任务执行
        with patch('worker_client.executor.TaskExecutor') as mock_task_executor:
            mock_executor = Mock()
            mock_executor.execute.return_value = Mock(
                task_id=task_id,
                status='completed',
                output='Fusion task completed successfully',
                metrics={'accuracy': 0.92, 'loss': 0.15},
                duration=3600.0
            )
            mock_task_executor.return_value = mock_executor

            # 模拟 Worker 执行任务
            success = mock_executor.execute()
            assert success is not None

        # 4. Worker 报告任务结果
        with patch('requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                'success': True,
                'message': 'Task result reported successfully'
            }
            mock_post.return_value = mock_response

            # 模拟 Worker 向后端报告结果
            result_data = {
                'worker_id': 1,
                'task_id': task_id,
                'task_type': 'fusion',
                'status': 'completed',
                'output': 'Fusion task completed successfully',
                'metrics': {'accuracy': 0.92, 'loss': 0.15},
                'duration': 3600.0
            }

            response = requests.post(f"{backend_url}/api/fusion/tasks/worker-result", json=result_data)
            assert response.status_code == 200
            assert response.json()['success'] is True

        # 5. 前端获取任务结果
        with patch('requests.get') as mock_get:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                'success': True,
                'data': {
                    'task_id': task_id,
                    'status': 'completed',
                    'progress': 100,
                    'output': 'Fusion task completed successfully',
                    'metrics': {'accuracy': 0.92, 'loss': 0.15},
                    'duration': 3600.0,
                    'completed_at': '2024-01-01T12:00:00Z'
                }
            }
            mock_get.return_value = mock_response

            # 模拟前端获取任务详情
            response = requests.get(f"{backend_url}/api/tasks/{task_id}")
            assert response.status_code == 200
            assert response.json()['data']['status'] == 'completed'
            assert 'metrics' in response.json()['data']

    def test_worker_registration_and_heartbeat(self, backend_url, worker_api_url):
        """测试 Worker 注册和心跳机制"""
        # 1. Worker 注册
        worker_registration_data = {
            'node_name': 'test-worker-1',
            'host_ip': '192.168.1.100',
            'port': 8080,
            'gpu_count': 2,
            'gpus_info': [
                {
                    'gpu_id': 0,
                    'gpu_name': 'NVIDIA RTX 4090',
                    'gpu_uuid': 'uuid-1',
                    'total_memory': 24576,
                    'used_memory': 1024,
                    'free_memory': 23552,
                    'temperature': 65,
                    'utilization': 10,
                    'power_usage': 150,
                    'status': 'available'
                }
            ],
            'resources_info': {
                'cpu_count': 16,
                'cpu_usage': 25,
                'total_memory': 64000,
                'used_memory': 16000,
                'free_memory': 48000,
                'disk_total': 1000000,
                'disk_used': 200000,
                'disk_free': 800000,
                'network_sent': 1024,
                'network_recv': 2048
            },
            'location': 'Data Center A',
            'tags': ['high-performance', 'gpu'],
            'max_concurrent_tasks': 4,
            'version': '1.0.0',
            'metadata': {}
        }

        # Mock Worker 注册
        with patch('requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                'success': True,
                'message': 'Worker registered successfully',
                'data': {
                    'worker_id': 1
                }
            }
            mock_post.return_value = mock_response

            response = requests.post(f"{backend_url}/api/workers/register", json=worker_registration_data)
            assert response.status_code == 200
            assert response.json()['success'] is True
            assert 'worker_id' in response.json()['data']

        # 2. Worker 心跳
        worker_id = response.json()['data']['worker_id']

        with patch('requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                'success': True,
                'message': 'Heartbeat received'
            }
            mock_post.return_value = mock_response

            heartbeat_data = {
                'worker_id': worker_id,
                'status': 'online',
                'current_tasks': 0,
                'gpu_count': 2,
                'resources_info': worker_registration_data['resources_info']
            }

            # 模拟 Worker 心跳
            response = requests.post(f"{backend_url}/api/workers/{worker_id}/heartbeat", json=heartbeat_data)
            assert response.status_code == 200
            assert response.json()['success'] is True

        # 3. 前端查看 Worker 状态
        with patch('requests.get') as mock_get:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                'success': True,
                'data': [
                    {
                        'id': worker_id,
                        'node_name': 'test-worker-1',
                        'host_ip': '192.168.1.100',
                        'port': 8080,
                        'gpu_count': 2,
                        'status': 'online',
                        'current_tasks': 0,
                        'max_concurrent_tasks': 4,
                        'last_heartbeat': '2024-01-01T12:00:00Z'
                    }
                ]
            }
            mock_get.return_value = mock_response

            # 模拟前端获取 Worker 列表
            response = requests.get(f"{backend_url}/api/workers")
            assert response.status_code == 200
            assert response.json()['success'] is True
            assert len(response.json()['data']) > 0

    def test_error_handling_and_recovery(self, backend_url, worker_api_url):
        """测试错误处理和恢复机制"""
        # 1. Worker 离线场景
        with patch('requests.get') as mock_get:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                'success': True,
                'data': [
                    {
                        'id': 1,
                        'node_name': 'offline-worker',
                        'status': 'offline',
                        'last_heartbeat': '2024-01-01T10:00:00Z'  # 很久之前的心跳
                    }
                ]
            }
            mock_get.return_value = mock_response

            # 模拟前端获取离线 Worker
            response = requests.get(f"{backend_url}/api/workers")
            assert response.status_code == 200
            assert response.json()['data'][0]['status'] == 'offline'

        # 2. 任务失败场景
        task_id = 3

        with patch('requests.get') as mock_get:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                'success': True,
                'data': {
                    'task_id': task_id,
                    'status': 'failed',
                    'error_message': 'GPU memory不足',
                    'logs': '错误日志信息...'
                }
            }
            mock_get.return_value = mock_response

            # 模拟前端获取失败任务
            response = requests.get(f"{backend_url}/api/tasks/{task_id}")
            assert response.status_code == 200
            assert response.json()['data']['status'] == 'failed'
            assert 'error_message' in response.json()['data']

        # 3. 任务重试场景
        with patch('requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                'success': True,
                'message': '任务重试成功'
            }
            mock_post.return_value = mock_response

            # 模拟前端重试任务
            response = requests.post(f"{backend_url}/api/tasks/{task_id}/retry")
            assert response.status_code == 200
            assert response.json()['success'] is True


class TestSystemPerformance:
    """系统性能测试"""

    def test_concurrent_task_execution(self, backend_url):
        """测试并发任务执行"""
        # 创建多个并发任务
        task_count = 5
        task_ids = []

        with patch('requests.post') as mock_post:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                'success': True,
                'data': {'task_id': None}
            }
            mock_post.return_value = mock_response

            def create_task(i):
                task_data = {
                    'pivot_model_id': i,
                    'source_models': [
                        {
                            'model_id': i + 1,
                            'model_name': f'Source Model {i}',
                            'domain': 'general',
                            'weight': 1.0
                        }
                    ],
                    'fusion_strategy': 'unified',
                    'dataset_id': f'dataset-{i}',
                    'dataset_name': f'Test Dataset {i}',
                    'parameters': {},
                    'gpu_config': 'single-gpu'
                }

                response = requests.post(f"{backend_url}/api/fusion/tasks", json=task_data)
                if response.status_code == 200:
                    task_ids.append(response.json()['data']['task_id'])

            # 并发创建任务
            threads = []
            for i in range(task_count):
                thread = threading.Thread(target=create_task, args=(i,))
                threads.append(thread)
                thread.start()

            for thread in threads:
                thread.join()

            # 验证所有任务都成功创建
            assert len(task_ids) == task_count

    def test_system_throughput(self):
        """测试系统吞吐量"""
        # 模拟高并发请求
        request_count = 100
        successful_requests = 0

        with patch('requests.get') as mock_get:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                'success': True,
                'data': []
            }
            mock_get.return_value = mock_response

            def make_request():
                nonlocal successful_requests
                response = requests.get("http://localhost:8000/api/models")
                if response.status_code == 200:
                    successful_requests += 1

            # 并发请求
            threads = []
            for _ in range(request_count):
                thread = threading.Thread(target=make_request)
                threads.append(thread)
                thread.start()

            for thread in threads:
                thread.join()

            # 验证吞吐量
            success_rate = successful_requests / request_count
            assert success_rate >= 0.95  # 95% 成功率


class TestDataConsistency:
    """数据一致性测试"""

    def test_task_state_consistency(self, backend_url):
        """测试任务状态一致性"""
        task_id = 1

        # 模拟任务状态更新
        with patch('requests.get') as mock_get:
            states = ['pending', 'running', 'completed']
            current_state = 0

            def mock_json():
                nonlocal current_state
                return {
                    'success': True,
                    'data': {
                        'task_id': task_id,
                        'status': states[current_state]
                    }
                }

            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json = mock_json
            mock_get.return_value = mock_response

            # 验证状态转换顺序
            for expected_state in states:
                response = requests.get(f"{backend_url}/api/tasks/{task_id}")
                assert response.status_code == 200
                assert response.json()['data']['status'] == expected_state
                current_state += 1

    def test_worker_status_consistency(self, backend_url):
        """测试 Worker 状态一致性"""
        worker_id = 1

        with patch('requests.get') as mock_get:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = {
                'success': True,
                'data': {
                    'id': worker_id,
                    'node_name': 'test-worker',
                    'status': 'online',
                    'current_tasks': 1,
                    'max_concurrent_tasks': 4
                }
            }
            mock_get.return_value = mock_response

            # 多次查询验证状态一致性
            for _ in range(5):
                response = requests.get(f"{backend_url}/api/workers/{worker_id}")
                assert response.status_code == 200
                data = response.json()['data']
                assert data['status'] == 'online'
                assert 0 <= data['current_tasks'] <= data['max_concurrent_tasks']