"""
Worker节点路由
提供Worker节点的注册、心跳、状态管理等API
"""
from flask import Blueprint, request, jsonify
from application.services.worker_service import WorkerService
import logging

logger = logging.getLogger(__name__)

worker_bp = Blueprint('worker', __name__, url_prefix='/api/workers')


@worker_bp.route('', methods=['GET'])
def get_workers():
    """获取Worker节点列表。

    根据状态筛选条件获取所有Worker节点的列表信息。

    Args:
        Query Parameters:
            status (str, optional): 按状态筛选Worker节点
                可选值: 'online', 'busy', 'offline', 'maintenance', 'error'

    Returns:
        JSON: 响应对象
            成功 (200):
                {
                    "success": True,
                    "message": "Success",
                    "data": [
                        {
                            "id": 1,
                            "node_name": "gpu-node-01",
                            "status": "online",
                            "gpu_info": [...],
                            ...
                        }
                    ]
                }
            失败 (500):
                {
                    "success": False,
                    "message": "错误信息",
                    "data": None
                }

    Example:
        GET /api/workers?status=online
    """
    try:
        status = request.args.get('status')
        workers = WorkerService.get_workers(status=status)
        return jsonify({
            "success": True,
            "message": "Success",
            "data": workers
        })
    except Exception as e:
        logger.error(f"Failed to get workers: {e}")
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 500


@worker_bp.route('/<int:worker_id>', methods=['GET'])
def get_worker(worker_id):
    """获取Worker节点详细信息。

    根据Worker ID获取单个Worker节点的完整信息。

    Args:
        worker_id (int): Worker节点ID

    Returns:
        JSON: 响应对象
            成功 (200):
                {
                    "success": True,
                    "message": "Success",
                    "data": {
                        "id": 1,
                        "node_name": "gpu-node-01",
                        "host_ip": "192.168.1.100",
                        "status": "online",
                        "gpu_info": [...],
                        "system_info": {...},
                        ...
                    }
                }
            未找到 (404):
                {
                    "success": False,
                    "message": "Worker not found",
                    "data": None
                }
            失败 (500):
                {
                    "success": False,
                    "message": "错误信息",
                    "data": None
                }

    Example:
        GET /api/workers/1
    """
    try:
        worker = WorkerService.get_worker_by_id(worker_id)
        if not worker:
            return jsonify({
                "success": False,
                "message": "Worker not found",
                "data": None
            }), 404

        return jsonify({
            "success": True,
            "message": "Success",
            "data": worker
        })
    except Exception as e:
        logger.error(f"Failed to get worker {worker_id}: {e}")
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 500


@worker_bp.route('/register', methods=['POST'])
def register_worker():
    """注册新的Worker节点。

    Worker节点初次连接时调用此接口进行注册，服务器会分配worker_id和token。

    Args:
        Request Body (JSON):
            {
                "node_name": str,              # Worker节点名称 (必填)
                "host_ip": str,                # Worker主机IP地址 (必填)
                "port": int,                   # Worker服务端口 (必填)
                "gpu_info": list,              # GPU信息列表 (必填)
                "system_info": dict,           # 系统信息 (必填)
                "version": str,                # Worker客户端版本 (必填)
                "location": str,               # 物理位置 (可选)
                "tags": list,                  # 标签列表 (可选)
                "max_concurrent_tasks": int    # 最大并发任务数 (可选, 默认1)
            }

    Returns:
        JSON: 响应对象
            成功 (201):
                {
                    "success": True,
                    "message": "Worker registered successfully",
                    "data": {
                        "id": 1,
                        "node_name": "gpu-node-01",
                        "token": "认证令牌"
                    }
                }
            参数错误 (400):
                {
                    "success": False,
                    "message": "错误信息",
                    "data": None
                }
            失败 (500):
                {
                    "success": False,
                    "message": "错误信息",
                    "data": None
                }

    Example:
        POST /api/workers/register
        Content-Type: application/json

        {
            "node_name": "gpu-node-01",
            "host_ip": "192.168.1.100",
            "port": 8000,
            "gpu_info": [
                {
                    "index": 0,
                    "name": "NVIDIA RTX 4090",
                    "memory_total": 24576,
                    "compute_capability": "8.9"
                }
            ],
            "system_info": {
                "os": "Linux",
                "cpu_count": 32,
                "memory_total": 65536
            },
            "version": "1.0.0",
            "location": "北京数据中心",
            "tags": ["production", "high-memory"],
            "max_concurrent_tasks": 2
        }
    """
    try:
        data = request.get_json()
        worker = WorkerService.register_worker(data)
        return jsonify({
            "success": True,
            "message": "Worker registered successfully",
            "data": {
                "id": worker["id"],
                "node_name": worker["node_name"],
                "token": worker.get("token")  # 返回认证token
            }
        }), 201
    except ValueError as e:
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 400
    except Exception as e:
        logger.error(f"Failed to register worker: {e}")
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 500


@worker_bp.route('/<int:worker_id>/heartbeat', methods=['POST'])
def worker_heartbeat(worker_id):
    """Worker节点心跳上报。

    Worker客户端定期调用此接口上报状态，维持连接活跃度。

    Args:
        worker_id (int): Worker节点ID
        Request Body (JSON):
            {
                "status": str,             # Worker状态 (online/busy/offline/error)
                "current_tasks": int,      # 当前正在执行的任务数
                "gpu_info": list,          # 最新的GPU状态信息
                "system_resources": dict   # 系统资源使用情况
            }

    Returns:
        JSON: 响应对象
            成功 (200):
                {
                    "success": True,
                    "message": "Heartbeat received",
                    "data": {
                        "id": 1,
                        "status": "online"
                    }
                }
            未找到 (404):
                {
                    "success": False,
                    "message": "Worker not found",
                    "data": None
                }

    Example:
        POST /api/workers/1/heartbeat
        {
            "status": "online",
            "current_tasks": 1,
            "gpu_info": [...],
            "system_resources": {
                "cpu_percent": 45.2,
                "memory_percent": 62.1,
                "disk_percent": 38.5
            }
        }
    """
    try:
        data = request.get_json()
        worker = WorkerService.update_heartbeat(worker_id, data)
        return jsonify({
            "success": True,
            "message": "Heartbeat received",
            "data": {
                "id": worker["id"],
                "status": worker["status"]
            }
        })
    except ValueError as e:
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 404
    except Exception as e:
        logger.error(f"Failed to process heartbeat for worker {worker_id}: {e}")
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 500


@worker_bp.route('/<int:worker_id>/status', methods=['PATCH'])
def update_worker_status(worker_id):
    """
    更新Worker状态
    Body:
        {
            "status": "maintenance"
        }
    """
    try:
        data = request.get_json()
        status = data.get('status')
        if not status:
            return jsonify({
                "success": False,
                "message": "Status is required",
                "data": None
            }), 400

        worker = WorkerService.update_worker_status(worker_id, status)
        return jsonify({
            "success": True,
            "message": "Status updated successfully",
            "data": {
                "id": worker["id"],
                "status": worker["status"]
            }
        })
    except ValueError as e:
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 400
    except Exception as e:
        logger.error(f"Failed to update worker status {worker_id}: {e}")
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 500


@worker_bp.route('/<int:worker_id>', methods=['DELETE'])
def delete_worker(worker_id):
    """删除Worker节点"""
    try:
        WorkerService.delete_worker(worker_id)
        return jsonify({
            "success": True,
            "message": "Worker deleted successfully",
            "data": None
        })
    except ValueError as e:
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 404
    except Exception as e:
        logger.error(f"Failed to delete worker {worker_id}: {e}")
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 500


@worker_bp.route('/stats', methods=['GET'])
def get_worker_stats():
    """获取Worker统计信息"""
    try:
        stats = WorkerService.get_worker_stats()
        return jsonify({
            "success": True,
            "message": "Success",
            "data": stats
        })
    except Exception as e:
        logger.error(f"Failed to get worker stats: {e}")
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 500


@worker_bp.route('/<int:worker_id>/assign-task', methods=['POST'])
def assign_task(worker_id):
    """
    分配任务到Worker
    Body:
        {
            "task_id": 123,
            "task_type": "fusion",  # fusion, merge, fpo, evaluation
            "gpu_indexes": [0, 1],
            "resource_requirements": {...}
        }
    """
    try:
        data = request.get_json()
        result = WorkerService.assign_task(worker_id, data)
        return jsonify({
            "success": True,
            "message": "Task assigned successfully",
            "data": result
        })
    except ValueError as e:
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 400
    except Exception as e:
        logger.error(f"Failed to assign task to worker {worker_id}: {e}")
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 500


@worker_bp.route('/<int:worker_id>/complete-task', methods=['POST'])
def complete_task(worker_id):
    """
    完成任务
    Body:
        {
            "task_id": 123,
            "task_type": "fusion"
        }
    """
    try:
        data = request.get_json()
        result = WorkerService.complete_task(worker_id, data)
        return jsonify({
            "success": True,
            "message": "Task completed",
            "data": result
        })
    except ValueError as e:
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 400
    except Exception as e:
        logger.error(f"Failed to complete task on worker {worker_id}: {e}")
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 500


# ==================== Worker Client API 端点 ====================
# 以下端点专门用于 Worker Client 通信

@worker_bp.route('/<int:worker_id>/tasks', methods=['GET'])
def get_worker_tasks(worker_id):
    """
    获取 Worker 待执行的任务列表

    Worker Client 定期调用此接口获取待执行任务

    Returns:
        {
            "success": true,
            "data": [
                {
                    "task_id": 123,
                    "task_type": "fusion",
                    "parameters": {...}
                }
            ]
        }
    """
    try:
        tasks = WorkerService.get_pending_tasks(worker_id)
        return jsonify({
            "success": True,
            "message": "Success",
            "data": tasks
        })
    except ValueError as e:
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 404
    except Exception as e:
        logger.error(f"Failed to get tasks for worker {worker_id}: {e}")
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 500


@worker_bp.route('/<int:worker_id>/tasks/<int:task_id>/start', methods=['POST'])
def task_start(worker_id, task_id):
    """
    Worker 通知任务已开始执行

    Body: (可选)
        {
            "timestamp": "2025-10-28T10:30:00"
        }
    """
    try:
        data = request.get_json() or {}
        result = WorkerService.mark_task_started(worker_id, task_id, data)
        return jsonify({
            "success": True,
            "message": "Task started",
            "data": result
        })
    except ValueError as e:
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 404
    except Exception as e:
        logger.error(f"Failed to mark task {task_id} as started: {e}")
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 500


@worker_bp.route('/<int:worker_id>/tasks/<int:task_id>/complete', methods=['POST'])
def task_complete(worker_id, task_id):
    """
    Worker 通知任务已完成

    Body:
        {
            "status": "completed",
            "output": "...",
            "metrics": {...},
            "duration": 3600.5
        }
    """
    try:
        data = request.get_json()
        result = WorkerService.mark_task_completed(worker_id, task_id, data)
        return jsonify({
            "success": True,
            "message": "Task completed",
            "data": result
        })
    except ValueError as e:
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 404
    except Exception as e:
        logger.error(f"Failed to mark task {task_id} as completed: {e}")
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 500


@worker_bp.route('/<int:worker_id>/tasks/<int:task_id>/fail', methods=['POST'])
def task_fail(worker_id, task_id):
    """
    Worker 通知任务执行失败

    Body:
        {
            "status": "failed",
            "error": "CUDA out of memory",
            "duration": 120.0
        }
    """
    try:
        data = request.get_json()
        result = WorkerService.mark_task_failed(worker_id, task_id, data)
        return jsonify({
            "success": True,
            "message": "Task failure recorded",
            "data": result
        })
    except ValueError as e:
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 404
    except Exception as e:
        logger.error(f"Failed to mark task {task_id} as failed: {e}")
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 500


@worker_bp.route('/<int:worker_id>/offline', methods=['POST'])
def worker_offline(worker_id):
    """
    Worker 通知即将离线 (优雅关闭)

    Body: (可选)
        {
            "reason": "shutdown"
        }
    """
    try:
        data = request.get_json() or {}
        result = WorkerService.mark_worker_offline(worker_id, data)
        return jsonify({
            "success": True,
            "message": "Worker marked as offline",
            "data": result
        })
    except ValueError as e:
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 404
    except Exception as e:
        logger.error(f"Failed to mark worker {worker_id} as offline: {e}")
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 500


@worker_bp.route('/<int:worker_id>/tasks/history', methods=['GET'])
def get_worker_task_history(worker_id):
    """
    获取 Worker 的任务历史

    包括正在执行和已完成的任务

    Args:
        worker_id: Worker ID
        Query Parameters:
            limit: 返回的任务数量限制 (默认50)

    Returns:
        JSON: 响应对象
            成功 (200):
                {
                    "success": true,
                    "message": "Success",
                    "data": [
                        {
                            "task_id": 123,
                            "task_type": "fusion",
                            "task_name": "模型融合任务",
                            "status": "completed",
                            "created_at": "2025-10-28T10:30:00Z",
                            "started_at": "2025-10-28T10:31:00Z",
                            "completed_at": "2025-10-28T11:30:00Z",
                            "duration": 3540.0,
                            "progress": 100,
                            "error_message": null,
                            "result": {...}
                        }
                    ]
                }
            未找到 (404):
                {
                    "success": false,
                    "message": "Worker not found",
                    "data": null
                }
            失败 (500):
                {
                    "success": false,
                    "message": "错误信息",
                    "data": null
                }

    Example:
        GET /api/workers/1/tasks/history?limit=100
    """
    try:
        limit = request.args.get('limit', 50, type=int)
        tasks = WorkerService.get_worker_tasks(worker_id, limit)
        return jsonify({
            "success": True,
            "message": "Success",
            "data": tasks
        })
    except ValueError as e:
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 404
    except Exception as e:
        logger.error(f"Failed to get task history for worker {worker_id}: {e}")
        return jsonify({
            "success": False,
            "message": str(e),
            "data": None
        }), 500
