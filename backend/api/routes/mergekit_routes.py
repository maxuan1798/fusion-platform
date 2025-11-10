"""MergeKit API路由"""
from flask import Blueprint, request, jsonify
from application.services.mergekit_service import MergeKitService
import logging

logger = logging.getLogger(__name__)
mergekit_bp = Blueprint("mergekit", __name__, url_prefix="/api/mergekit")


@mergekit_bp.route("/tasks", methods=["GET"])
def get_tasks():
    try:
        service = MergeKitService()
        tasks = service.list_tasks(status=request.args.get("status"))
        data = [{"id": t.id, "task_name": t.task_name, "status": t.status.value,
                 "progress": t.progress, "merge_method": t.merge_method.value,
                 "created_at": t.created_at.strftime("%Y-%m-%d %H:%M:%S")} for t in tasks]
        return jsonify({"success": True, "data": data})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


@mergekit_bp.route("/tasks/<int:task_id>", methods=["GET"])
def get_task(task_id):
    try:
        service = MergeKitService()
        task = service.get_task(task_id)
        if not task:
            return jsonify({"success": False, "message": "Not found"}), 404
        return jsonify({"success": True, "data": {
            "id": task.id, "task_name": task.task_name,
            "selected_models": [{"model_id": m.model_id, "model_name": m.model_name,
                               "weight": m.weight} for m in task.selected_models],
            "merge_method": task.merge_method.value, "status": task.status.value,
            "progress": task.progress, "logs": task.logs
        }})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


@mergekit_bp.route("/tasks", methods=["POST"])
def create_task():
    try:
        data = request.get_json()
        service = MergeKitService()
        task = service.create_merge_task(
            task_name=data["task_name"],
            selected_models=data["selected_models"],
            merge_method=data["merge_method"],
            parameters=data.get("parameters", {}),
            output_model_name=data.get("output_model_name", "merged-model")
        )
        return jsonify({"success": True, "data": {"id": task.id}}), 201
    except ValueError as e:
        return jsonify({"success": False, "message": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


@mergekit_bp.route("/tasks/<int:task_id>/start", methods=["POST"])
def start_task(task_id):
    try:
        data = request.get_json() or {}
        worker_id = data.get("worker_id")

        service = MergeKitService()
        task = service.start_merge_task(task_id, worker_id=worker_id)
        return jsonify({"success": True, "data": {"id": task.id, "status": task.status.value}})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


@mergekit_bp.route("/tasks/<int:task_id>/cancel", methods=["POST"])
def cancel_task(task_id):
    """取消融合任务"""
    try:
        service = MergeKitService()
        task = service.cancel_merge_task(task_id)
        if not task:
            return jsonify({"success": False, "message": "Task not found"}), 404
        return jsonify({
            "success": True,
            "data": {
                "id": task.id,
                "status": task.status.value
            },
            "message": "Merge task cancelled successfully"
        })
    except ValueError as e:
        logger.warning(f"Cancel task validation error: {e}")
        return jsonify({"success": False, "message": str(e)}), 400
    except Exception as e:
        logger.error(f"Failed to cancel merge task {task_id}: {e}")
        return jsonify({"success": False, "message": "Failed to cancel task"}), 500


@mergekit_bp.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    try:
        service = MergeKitService()
        if not service.delete_task(task_id):
            return jsonify({"success": False, "message": "Not found"}), 404
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
