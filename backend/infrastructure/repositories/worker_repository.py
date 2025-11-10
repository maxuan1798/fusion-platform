"""
Worker节点仓储实现
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from infrastructure.database.models import WorkerNodeRecord, WorkerNodeStatus


class WorkerRepository:
    """Worker节点仓储"""

    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, worker_id: int) -> Optional[WorkerNodeRecord]:
        """根据ID获取Worker节点"""
        return self.session.query(WorkerNodeRecord).filter(WorkerNodeRecord.id == worker_id).first()

    def get_by_name(self, node_name: str) -> Optional[WorkerNodeRecord]:
        """根据节点名称获取Worker节点"""
        return self.session.query(WorkerNodeRecord).filter(WorkerNodeRecord.node_name == node_name).first()

    def list_by_status(self, status: WorkerNodeStatus) -> List[WorkerNodeRecord]:
        """根据状态获取Worker节点列表"""
        workers = self.session.query(WorkerNodeRecord).filter(WorkerNodeRecord.status == status).all()
        return workers or []

    def list_all(self) -> List[WorkerNodeRecord]:
        """获取所有Worker节点"""
        return self.session.query(WorkerNodeRecord).all()

    def create(self, worker_data: dict) -> WorkerNodeRecord:
        """创建Worker节点"""
        worker = WorkerNodeRecord(**worker_data)
        self.session.add(worker)
        self.session.flush()
        return worker

    def update_status(self, worker_id: int, status: WorkerNodeStatus) -> Optional[WorkerNodeRecord]:
        """更新Worker节点状态"""
        worker = self.get_by_id(worker_id)
        if worker:
            worker.status = status
            self.session.flush()
        return worker

    def update_current_tasks(self, worker_id: int, current_tasks: int) -> Optional[WorkerNodeRecord]:
        """更新Worker当前任务数"""
        worker = self.get_by_id(worker_id)
        if worker:
            worker.current_tasks = current_tasks
            self.session.flush()
        return worker

    def update_gpu_info(self, worker_id: int, gpu_info: dict) -> Optional[WorkerNodeRecord]:
        """更新Worker GPU信息"""
        worker = self.get_by_id(worker_id)
        if worker:
            worker.gpus_info = gpu_info
            self.session.flush()
        return worker

    def delete(self, worker_id: int) -> bool:
        """删除Worker节点"""
        worker = self.get_by_id(worker_id)
        if worker:
            self.session.delete(worker)
            self.session.flush()
            return True
        return False