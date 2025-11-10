"""
Fusion 融合任务 REST API 路由
"""
from flask import Blueprint, request, jsonify
from infrastructure.database.connection import get_db
from infrastructure.repositories import FusionRepository, WorkerRepository
from application.services import FusionService, TaskDistributionService
from typing import Dict, Any

# 创建蓝图
fusion_bp = Blueprint("fusion", __name__, url_prefix="/api/fusion")


def get_fusion_service():
    """获取融合服务实例"""
    db = next(get_db())
    repository = FusionRepository(db)
    worker_repository = WorkerRepository(db)
    return FusionService(repository, worker_repository), db


def get_task_distribution_service():
    """获取任务分发服务实例"""
    db = next(get_db())
    return TaskDistributionService(), db


def success_response(data: Any = None, message: str = "Success") -> Dict:
    """成功响应"""
    return {"success": True, "message": message, "data": data}


def error_response(message: str, code: int = 400) -> tuple:
    """错误响应"""
    return jsonify({"success": False, "message": message, "data": None}), code


@fusion_bp.route("/tasks", methods=["GET"])
def list_tasks():
    """
    获取融合任务列表
    Query Params:
        - skip: 跳过的记录数 (默认: 0)
        - limit: 返回的记录数 (默认: 100)
        - status: 按状态筛选 (可选: pending, running, completed, failed, cancelled)
    """
    try:
        service, db = get_fusion_service()

        skip = int(request.args.get("skip", 0))
        limit = int(request.args.get("limit", 100))
        status = request.args.get("status")

        if status:
            tasks = service.list_tasks_by_status(status, skip=skip, limit=limit)
        else:
            tasks = service.list_tasks(skip=skip, limit=limit)

        tasks_data = [task.to_dict() for task in tasks]

        db.commit()
        db.close()

        return jsonify(success_response(data=tasks_data))

    except Exception as e:
        return error_response(str(e), 500)


@fusion_bp.route("/tasks/<int:task_id>", methods=["GET"])
def get_task(task_id: int):
    """获取单个融合任务详情"""
    try:
        service, db = get_fusion_service()

        task = service.get_task(task_id)
        if not task:
            db.close()
            return error_response(f"Task with id {task_id} not found", 404)

        task_data = task.to_dict()

        db.commit()
        db.close()

        return jsonify(success_response(data=task_data))

    except Exception as e:
        return error_response(str(e), 500)


@fusion_bp.route("/tasks", methods=["POST"])
def create_task():
    """
    创建融合任务
    Request Body:
        - task_name: 任务名称 (必填)
        - pivot_model_id: Pivot模型ID (必填)
        - pivot_model_name: Pivot模型名称 (必填)
        - source_models: 源模型配置列表 (必填)
        - fusion_strategy: 融合策略 (必填: unified, pairwise)
        - dataset_id: 数据集ID (必填)
        - dataset_name: 数据集名称 (必填)
        - parameters: 融合参数 (可选)
    """
    try:
        data = request.get_json()

        required_fields = [
            "task_name",
            "pivot_model_id",
            "pivot_model_name",
            "source_models",
            "fusion_strategy",
            "dataset_id",
            "dataset_name",
        ]
        for field in required_fields:
            if field not in data:
                return error_response(f"{field} is required", 400)

        service, db = get_fusion_service()

        task = service.create_fusion_task(
            task_name=data["task_name"],
            pivot_model_id=data["pivot_model_id"],
            pivot_model_name=data["pivot_model_name"],
            source_models=data["source_models"],
            fusion_strategy=data["fusion_strategy"],
            dataset_id=data["dataset_id"],
            dataset_name=data["dataset_name"],
            parameters=data.get("parameters", {}),
        )

        db.commit()
        db.close()

        return jsonify(
            success_response(
                data={"id": task.id, "task_name": task.task_name, "status": task.status.value},
                message="Fusion task created successfully",
            )
        )

    except ValueError as e:
        return error_response(str(e), 400)
    except Exception as e:
        return error_response(str(e), 500)


@fusion_bp.route("/tasks/<int:task_id>/start", methods=["POST"])
def start_task(task_id: int):
    """启动融合任务 - 分发到可用Worker"""
    try:
        service, db = get_fusion_service()

        # 先验证任务存在且状态正确
        task = service.get_task(task_id)
        if not task:
            db.close()
            return error_response(f"Task with id {task_id} not found", 404)

        if task.status.value not in ['pending', 'failed']:
            db.close()
            return error_response(f"Task cannot be started from status: {task.status.value}", 400)

        # 使用任务分发服务分发任务
        distribution_service, _ = get_task_distribution_service()
        success = distribution_service.distribute_fusion_task(task_id)

        if success:
            db.commit()
            db.close()
            return jsonify(
                success_response(
                    data={"id": task.id, "task_name": task.task_name, "status": "running"},
                    message="Fusion task started and distributed to worker successfully",
                )
            )
        else:
            db.close()
            return error_response("Failed to distribute fusion task to worker", 500)

    except ValueError as e:
        return error_response(str(e), 400)
    except Exception as e:
        return error_response(str(e), 500)


@fusion_bp.route("/tasks/<int:task_id>/cancel", methods=["POST"])
def cancel_task(task_id: int):
    """取消融合任务"""
    try:
        service, db = get_fusion_service()

        task = service.cancel_task(task_id)

        db.commit()
        db.close()

        return jsonify(
            success_response(
                data={"id": task.id, "task_name": task.task_name, "status": task.status.value},
                message="Fusion task cancelled successfully",
            )
        )

    except ValueError as e:
        return error_response(str(e), 400)
    except Exception as e:
        return error_response(str(e), 500)


@fusion_bp.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id: int):
    """删除融合任务"""
    try:
        service, db = get_fusion_service()

        success = service.delete_task(task_id)

        db.commit()
        db.close()

        if success:
            return jsonify(success_response(message="Fusion task deleted successfully"))
        else:
            return error_response(f"Task with id {task_id} not found", 404)

    except ValueError as e:
        return error_response(str(e), 400)
    except Exception as e:
        return error_response(str(e), 500)


@fusion_bp.route("/tasks/<int:task_id>/logs", methods=["GET"])
def get_task_logs(task_id: int):
    """获取任务日志"""
    try:
        service, db = get_fusion_service()

        logs = service.get_task_logs(task_id)

        db.commit()
        db.close()

        return jsonify(success_response(data={"logs": logs}))

    except ValueError as e:
        return error_response(str(e), 404)
    except Exception as e:
        return error_response(str(e), 500)


@fusion_bp.route("/tasks/<int:task_id>/metrics", methods=["GET"])
def get_task_metrics(task_id: int):
    """获取任务指标"""
    try:
        service, db = get_fusion_service()

        metrics = service.get_task_metrics(task_id)

        db.commit()
        db.close()

        return jsonify(success_response(data=metrics))

    except ValueError as e:
        return error_response(str(e), 404)
    except Exception as e:
        return error_response(str(e), 500)


@fusion_bp.route("/tasks/worker-result", methods=["POST"])
def handle_worker_task_result():
    """
    处理Worker返回的任务结果
    Request Body:
        - worker_id: Worker节点ID
        - task_id: 任务ID
        - task_type: 任务类型 (fusion, merge, fpo, evaluation)
        - status: 任务状态 (completed, failed)
        - output: 任务输出 (可选)
        - error: 错误信息 (可选)
        - metrics: 任务指标 (可选)
    """
    try:
        data = request.get_json()

        required_fields = ["worker_id", "task_id", "task_type", "status"]
        for field in required_fields:
            if field not in data:
                return error_response(f"{field} is required", 400)

        distribution_service, db = get_task_distribution_service()
        success = distribution_service.handle_task_result(data["worker_id"], data)

        if success:
            db.commit()
            db.close()
            return jsonify(success_response(message="Task result processed successfully"))
        else:
            db.close()
            return error_response("Failed to process task result", 500)

    except Exception as e:
        return error_response(str(e), 500)


@fusion_bp.route("/tasks/<int:task_id>/progress", methods=["PATCH"])
def update_task_progress(task_id: int):
    """
    更新任务进度
    Request Body:
        - progress: 进度百分比 (必填, 0-100)
        - logs: 日志信息 (可选)
    """
    try:
        data = request.get_json()

        if "progress" not in data:
            return error_response("progress is required", 400)

        service, db = get_fusion_service()

        task = service.update_task_progress(task_id, data["progress"], data.get("logs", ""))

        db.commit()
        db.close()

        return jsonify(
            success_response(data={"id": task.id, "progress": task.progress}, message="Progress updated successfully")
        )

    except ValueError as e:
        return error_response(str(e), 404)
    except Exception as e:
        return error_response(str(e), 500)


@fusion_bp.route("/datasets", methods=["GET"])
def list_datasets():
    """获取可用数据集列表"""
    # 这里返回预定义的数据集列表
    datasets = [
        {"id": "infifusion-mix", "name": "InfiFusion-Mix", "size": "180K", "domains": "通用+数学+代码"},
        {"id": "math-only", "name": "数学专项数据集", "size": "50K", "domains": "数学"},
        {"id": "code-only", "name": "代码专项数据集", "size": "50K", "domains": "代码"},
        {"id": "general-only", "name": "通用对话数据集", "size": "80K", "domains": "通用"},
        {"id": "custom", "name": "自定义数据集", "size": "-", "domains": "自定义"},
    ]

    return jsonify(success_response(data=datasets))
