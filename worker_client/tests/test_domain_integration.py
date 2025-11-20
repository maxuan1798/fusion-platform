"""
Domain Layer Integration Tests

测试领域层组件的集成功能，包括:
- 实体和值对象
- 领域服务
- 仓储接口
- 领域事件
"""
import pytest
from datetime import datetime
from unittest.mock import Mock
from worker_client.domain.entities import WorkerNode, Task, TaskType, TaskStatus, WorkerStatus
from worker_client.domain.value_objects import TaskId, WorkerId, GPUType, VRAMSize, TaskProgress
from worker_client.application.services import TaskService, WorkerService
from worker_client.domain.repository_interface import ITaskRepository, IWorkerRepository


class TestDomainEntities:
    """领域实体测试"""

    def test_worker_node_entity(self):
        """测试 Worker 节点实体"""
        # 创建 Worker 节点
        worker = WorkerNode(
            id='worker-1',
            name='test-worker',
            status=WorkerStatus.IDLE,
            gpu_type='NVIDIA RTX 4090',
            vram_gb=24,
            capabilities=['fusion', 'merge', 'evaluation']
        )

        # 验证实体属性
        assert worker.id == 'worker-1'
        assert worker.name == 'test-worker'
        assert worker.status == WorkerStatus.IDLE
        assert worker.gpu_type == 'NVIDIA RTX 4090'
        assert worker.vram_gb == 24
        assert 'fusion' in worker.capabilities
        assert worker.current_task is None

    def test_task_entity(self):
        """测试任务实体"""
        # 创建任务
        task = Task(
            id='task-1',
            type=TaskType.FUSION,
            status=TaskStatus.PENDING,
            config={
                'model_ids': [1, 2, 3],
                'dataset_id': 'dataset-1',
                'learning_rate': 0.001,
                'gpu_config': 'single-gpu'
            }
        )

        # 验证任务属性
        assert task.id == 'task-1'
        assert task.type == TaskType.FUSION
        assert task.status == TaskStatus.PENDING
        assert task.config['model_ids'] == [1, 2, 3]
        assert task.config['learning_rate'] == 0.001
        assert task.progress == 0.0
        assert task.started_at is None
        assert task.completed_at is None

    def test_task_methods(self):
        """测试任务方法"""
        # 创建任务
        task = Task(
            id='task-1',
            type=TaskType.FUSION,
            status=TaskStatus.PENDING,
            config={}
        )

        # 测试开始任务
        task.start()
        assert task.status == TaskStatus.RUNNING
        assert task.started_at is not None

        # 测试更新进度
        task.update_progress(50.0)
        assert task.progress == 50.0

        # 测试完成任务
        task.complete('Task completed successfully')
        assert task.status == TaskStatus.COMPLETED
        assert task.completed_at is not None
        assert task.output == 'Task completed successfully'
        assert task.progress == 100.0


class TestValueObjects:
    """值对象测试"""

    def test_task_id_value_object(self):
        """测试任务ID值对象"""
        task_id = TaskId('task-123')
        assert task_id.value == 'task-123'

        # 测试验证逻辑
        with pytest.raises(ValueError):
            TaskId('')

    def test_worker_id_value_object(self):
        """测试工作节点ID值对象"""
        worker_id = WorkerId('worker-456')
        assert worker_id.value == 'worker-456'

        # 测试验证逻辑
        with pytest.raises(ValueError):
            WorkerId('')

    def test_gpu_type_value_object(self):
        """测试GPU类型值对象"""
        gpu_type = GPUType('NVIDIA RTX 4090')
        assert gpu_type.value == 'NVIDIA RTX 4090'

        # 测试验证逻辑
        with pytest.raises(ValueError):
            GPUType('')

    def test_vram_size_value_object(self):
        """测试VRAM大小值对象"""
        vram = VRAMSize(24)
        assert vram.gb == 24
        assert vram.display == '24GB'

        # 测试验证逻辑
        with pytest.raises(ValueError):
            VRAMSize(0)

    def test_task_progress_value_object(self):
        """测试任务进度值对象"""
        progress = TaskProgress(75.5)
        assert progress.value == 75.5
        assert progress.percentage == '75.5%'

        # 测试验证逻辑
        with pytest.raises(ValueError):
            TaskProgress(-1.0)
        with pytest.raises(ValueError):
            TaskProgress(101.0)


class TestDomainServices:
    """领域服务测试"""

    @pytest.fixture
    def mock_task_repository(self):
        """Mock 任务仓储"""
        return Mock(spec=ITaskRepository)

    @pytest.fixture
    def mock_worker_repository(self):
        """Mock Worker 仓储"""
        return Mock(spec=IWorkerRepository)

    def test_task_service_creation(self, mock_task_repository, mock_worker_repository):
        """测试任务服务创建"""
        task_service = TaskService(mock_task_repository, mock_worker_repository)

        assert task_service.task_repository == mock_task_repository
        assert task_service.worker_repository == mock_worker_repository

    def test_worker_service_creation(self, mock_worker_repository):
        """测试 Worker 服务创建"""
        worker_service = WorkerService(mock_worker_repository)

        assert worker_service.worker_repository == mock_worker_repository

    def test_task_service_start_task(self, mock_task_repository, mock_worker_repository):
        """测试任务服务开始任务"""
        task_service = TaskService(mock_task_repository, mock_worker_repository)

        # Mock 数据
        task = Mock(spec=Task)
        task.id = 'task-1'
        task.status = 'pending'

        worker = Mock(spec=WorkerNode)
        worker.id = 'worker-1'
        worker.current_task = None
        worker.assign_task = Mock()

        mock_task_repository.get_by_id.return_value = task
        mock_worker_repository.get_by_id.return_value = worker

        # 开始任务
        task_service.start_task(TaskId('task-1'), WorkerId('worker-1'))

        # 验证任务开始成功
        worker.assign_task.assert_called_once_with(task)
        mock_task_repository.save.assert_called_once()
        mock_worker_repository.save.assert_called_once()

    def test_task_service_update_progress(self, mock_task_repository, mock_worker_repository):
        """测试任务服务更新进度"""
        task_service = TaskService(mock_task_repository, mock_worker_repository)

        # Mock 数据
        task = Mock(spec=Task)
        task.id = 'task-1'
        task.update_progress = Mock()

        mock_task_repository.get_by_id.return_value = task

        # 更新进度
        task_service.update_task_progress(TaskId('task-1'), 50.0)

        # 验证进度更新成功
        task.update_progress.assert_called_once_with(50.0)
        mock_task_repository.save.assert_called_once()

    def test_worker_service_register_worker(self, mock_worker_repository):
        """测试 Worker 服务注册 Worker"""
        worker_service = WorkerService(mock_worker_repository)

        # Mock Worker 节点
        worker = Mock(spec=WorkerNode)
        worker.id = 'worker-1'
        worker.name = 'test-worker'
        worker.status = 'idle'

        mock_worker_repository.save.return_value = worker

        # 注册 Worker
        result = worker_service.register_worker('test-worker', 'NVIDIA RTX 4090', 24, ['fusion', 'merge'])

        # 验证注册成功
        assert result is not None
        mock_worker_repository.save.assert_called_once()

    def test_worker_service_update_heartbeat(self, mock_worker_repository):
        """测试 Worker 服务更新心跳"""
        worker_service = WorkerService(mock_worker_repository)

        # Mock Worker 节点
        worker = Mock(spec=WorkerNode)
        worker.id = 'worker-1'
        worker.update_heartbeat = Mock()

        mock_worker_repository.get_by_id.return_value = worker

        # 更新心跳
        result = worker_service.update_heartbeat(WorkerId('worker-1'))

        # 验证心跳更新成功
        assert result is not None
        worker.update_heartbeat.assert_called_once()
        mock_worker_repository.save.assert_called_once()


class TestRepositoryInterfaces:
    """仓储接口测试"""

    def test_task_repository_interface(self):
        """测试任务仓储接口"""
        # 验证接口方法存在
        assert hasattr(ITaskRepository, 'get_by_id')
        assert hasattr(ITaskRepository, 'save')
        assert hasattr(ITaskRepository, 'get_pending_tasks')
        assert hasattr(ITaskRepository, 'get_running_tasks')

    def test_worker_repository_interface(self):
        """测试 Worker 仓储接口"""
        # 验证接口方法存在
        assert hasattr(IWorkerRepository, 'get_by_id')
        assert hasattr(IWorkerRepository, 'save')
        assert hasattr(IWorkerRepository, 'get_by_task_id')
        assert hasattr(IWorkerRepository, 'get_available_workers')
        assert hasattr(IWorkerRepository, 'get_all_workers')


class TestDomainIntegrationScenarios:
    """领域集成场景测试"""

    def test_complete_task_workflow(self, mock_task_repository, mock_worker_repository):
        """测试完整的任务工作流程"""
        # 创建服务
        task_service = TaskService(mock_task_repository, mock_worker_repository)
        worker_service = WorkerService(mock_worker_repository)

        # Mock Worker 注册
        worker = Mock(spec=WorkerNode)
        worker.id = 'worker-1'
        worker.name = 'test-worker'
        worker.status = 'idle'
        worker.current_task = None
        worker.assign_task = Mock()
        worker.complete_task = Mock()

        mock_worker_repository.save.return_value = worker
        worker_service.register_worker('test-worker', 'NVIDIA RTX 4090', 24, ['fusion'])

        # Mock 任务创建
        task = Mock(spec=Task)
        task.id = 'task-1'
        task.type = 'fusion'
        task.status = 'pending'
        task.start = Mock()
        task.complete = Mock()

        mock_task_repository.save.return_value = task

        # 开始任务
        mock_task_repository.get_by_id.return_value = task
        mock_worker_repository.get_by_id.return_value = worker

        task_service.start_task(TaskId('task-1'), WorkerId('worker-1'))

        # 验证任务开始成功
        worker.assign_task.assert_called_once_with(task)
        task.start.assert_called_once()

        # 完成任务
        mock_worker_repository.get_by_task_id.return_value = worker
        task_service.complete_task(TaskId('task-1'), 'Task completed successfully')

        # 验证任务完成成功
        worker.complete_task.assert_called_once()
        task.complete.assert_called_once_with('Task completed successfully')

    def test_worker_find_available_worker(self, mock_worker_repository):
        """测试 Worker 查找可用工作节点"""
        worker_service = WorkerService(mock_worker_repository)

        # Mock Worker
        worker = Mock(spec=WorkerNode)
        worker.id = 'worker-1'
        worker.name = 'test-worker'
        worker.status = 'idle'
        worker.has_capability = Mock(return_value=True)
        worker.get_available_vram = Mock(return_value=24)

        mock_worker_repository.get_available_workers.return_value = [worker]

        # 查找可用 Worker
        available_worker = worker_service.find_available_worker(['fusion'], 16)

        # 验证找到可用 Worker
        assert available_worker is not None
        assert available_worker.id == 'worker-1'
        worker.has_capability.assert_called_with('fusion')
        worker.get_available_vram.assert_called_once()