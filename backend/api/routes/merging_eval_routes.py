"""Merging-EVAL API 路由"""
from flask import Blueprint, request, jsonify
from application.services.merging_eval_service import MergingEVALService
import logging

logger = logging.getLogger(__name__)
merging_eval_bp = Blueprint("merging_eval", __name__, url_prefix="/api/merging-eval")


@merging_eval_bp.route("/tasks", methods=["GET"])
def get_tasks():
    """获取 Merging-EVAL 任务列表"""
    try:
        service = MergingEVALService()
        status = request.args.get("status")
        tasks = service.list_tasks(status=status)

        data = [{
            "id": t.id,
            "task_name": t.task_name,
            "status": t.status,
            "progress": t.progress,
            "merge_method": t.parameters.merge_method.value,
            "created_at": t.created_at
        } for t in tasks]

        return jsonify({"success": True, "data": data})
    except Exception as e:
        logger.error(f"Failed to get tasks: {e}")
        return jsonify({"success": False, "message": str(e)}), 500


@merging_eval_bp.route("/tasks/<int:task_id>", methods=["GET"])
def get_task(task_id):
    """获取 Merging-EVAL 任务详情"""
    try:
        service = MergingEVALService()
        task = service.get_task(task_id)
        if not task:
            return jsonify({"success": False, "message": "Task not found"}), 404

        return jsonify({"success": True, "data": {
            "id": task.id,
            "task_name": task.task_name,
            "status": task.status,
            "progress": task.progress,
            "merge_method": task.parameters.merge_method.value,
            "base_model_path": task.parameters.base_model_path,
            "models_to_merge": task.parameters.models_to_merge,
            "output_dir": task.parameters.output_dir,
            "scaling_coefficient": task.parameters.scaling_coefficient,
            "use_gpu": task.parameters.use_gpu,
            "gpu_device": task.parameters.gpu_device,
            "error_message": task.error_message,
            "output_model_path": task.output_model_path,
            "execution_time": task.execution_time,
            "created_at": task.created_at,
            "started_at": task.started_at,
            "completed_at": task.completed_at
        }})
    except Exception as e:
        logger.error(f"Failed to get task {task_id}: {e}")
        return jsonify({"success": False, "message": str(e)}), 500


@merging_eval_bp.route("/tasks", methods=["POST"])
def create_task():
    """创建 Merging-EVAL 任务"""
    try:
        data = request.get_json()

        # 验证必需字段
        required_fields = ["task_name", "merge_method", "base_model_path", "models_to_merge", "output_dir"]
        for field in required_fields:
            if field not in data:
                return jsonify({"success": False, "message": f"Missing required field: {field}"}), 400

        service = MergingEVALService()
        task = service.create_merging_eval_task(
            task_name=data["task_name"],
            merge_method=data["merge_method"],
            base_model_path=data["base_model_path"],
            models_to_merge=data["models_to_merge"],
            output_dir=data["output_dir"],
            scaling_coefficient=data.get("scaling_coefficient", 0.2),
            use_gpu=data.get("use_gpu", True),
            gpu_device=data.get("gpu_device")
        )

        return jsonify({"success": True, "data": {"id": task.id}}), 201

    except ValueError as e:
        return jsonify({"success": False, "message": str(e)}), 400
    except Exception as e:
        logger.error(f"Failed to create task: {e}")
        return jsonify({"success": False, "message": str(e)}), 500


@merging_eval_bp.route("/tasks/<int:task_id>/status", methods=["PUT"])
def update_task_status(task_id):
    """更新任务状态（Worker调用）"""
    try:
        data = request.get_json()
        status = data.get("status")
        progress = data.get("progress")
        error_message = data.get("error_message")

        if not status:
            return jsonify({"success": False, "message": "Missing status field"}), 400

        service = MergingEVALService()
        task = service.update_task_status(task_id, status, progress, error_message)
        if not task:
            return jsonify({"success": False, "message": "Task not found"}), 404

        return jsonify({"success": True, "message": "Task status updated"})

    except Exception as e:
        logger.error(f"Failed to update task status {task_id}: {e}")
        return jsonify({"success": False, "message": str(e)}), 500


@merging_eval_bp.route("/tasks/<int:task_id>/complete", methods=["POST"])
def complete_task(task_id):
    """标记任务完成（Worker调用）"""
    try:
        data = request.get_json()
        output_path = data.get("output_path")
        execution_time = data.get("execution_time")

        if not output_path or execution_time is None:
            return jsonify({"success": False, "message": "Missing required fields"}), 400

        service = MergingEVALService()
        task = service.complete_task(task_id, output_path, execution_time)
        if not task:
            return jsonify({"success": False, "message": "Task not found"}), 404

        return jsonify({"success": True, "message": "Task completed"})

    except Exception as e:
        logger.error(f"Failed to complete task {task_id}: {e}")
        return jsonify({"success": False, "message": str(e)}), 500


@merging_eval_bp.route("/tasks/<int:task_id>/fail", methods=["POST"])
def fail_task(task_id):
    """标记任务失败（Worker调用）"""
    try:
        data = request.get_json()
        error_message = data.get("error_message")

        if not error_message:
            return jsonify({"success": False, "message": "Missing error_message field"}), 400

        service = MergingEVALService()
        task = service.fail_task(task_id, error_message)
        if not task:
            return jsonify({"success": False, "message": "Task not found"}), 404

        return jsonify({"success": True, "message": "Task marked as failed"})

    except Exception as e:
        logger.error(f"Failed to fail task {task_id}: {e}")
        return jsonify({"success": False, "message": str(e)}), 500


@merging_eval_bp.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    """删除 Merging-EVAL 任务"""
    try:
        service = MergingEVALService()
        if not service.delete_task(task_id):
            return jsonify({"success": False, "message": "Task not found"}), 404

        return jsonify({"success": True, "message": "Task deleted"})

    except Exception as e:
        logger.error(f"Failed to delete task {task_id}: {e}")
        return jsonify({"success": False, "message": str(e)}), 500