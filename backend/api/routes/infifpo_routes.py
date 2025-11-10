"""
InfiFPO 偏好优化 API 路由
"""
from flask import Blueprint, request, jsonify
from application.services.infifpo_service import InfiFPOService
import logging

logger = logging.getLogger(__name__)

infifpo_bp = Blueprint("infifpo", __name__, url_prefix="/api/infifpo")


@infifpo_bp.route("/tasks", methods=["GET"])
def get_fpo_tasks():
    """
    获取FPO任务列表

    Query Parameters:
    - status: 任务状态筛选 (pending, running, completed, failed, cancelled)
    - limit: 返回数量限制 (默认100)
    """
    try:
        status = request.args.get("status")
        limit = int(request.args.get("limit", 100))

        service = InfiFPOService()
        tasks = service.list_fpo_tasks(status=status, limit=limit)

        # 转换为字典格式
        tasks_data = []
        for task in tasks:
            tasks_data.append({
                "id": task.id,
                "task_name": task.task_name,
                "sft_model_id": task.sft_model_id,
                "sft_model_name": task.sft_model_name,
                "reference_mode": task.reference_mode.value,
                "preference_dataset": task.preference_dataset.value,
                "dataset_name": task.dataset_name,
                "dataset_size": task.dataset_size,
                "status": task.status.value,
                "progress": task.progress,
                "gpu_config": task.gpu_config,
                "estimated_duration": task.estimated_duration,
                "created_at": task.created_at.strftime("%Y-%m-%d %H:%M:%S") if task.created_at else None,
                "started_at": task.started_at.strftime("%Y-%m-%d %H:%M:%S") if task.started_at else None,
            })

        return jsonify({"success": True, "message": "Success", "data": tasks_data})

    except Exception as e:
        logger.error(f"Failed to get FPO tasks: {e}")
        return jsonify({"success": False, "message": str(e), "data": None}), 500


@infifpo_bp.route("/tasks/<int:task_id>", methods=["GET"])
def get_fpo_task(task_id: int):
    """获取FPO任务详情"""
    try:
        service = InfiFPOService()
        task = service.get_fpo_task(task_id)

        if not task:
            return jsonify({"success": False, "message": "Task not found", "data": None}), 404

        task_data = {
            "id": task.id,
            "task_name": task.task_name,
            "sft_model_id": task.sft_model_id,
            "sft_model_name": task.sft_model_name,
            "reference_mode": task.reference_mode.value,
            "reference_model_config": task.reference_model_config,
            "preference_dataset": task.preference_dataset.value,
            "dataset_name": task.dataset_name,
            "dataset_size": task.dataset_size,
            "custom_dataset_path": task.custom_dataset_path,
            "parameters": {
                "beta": task.parameters.beta,
                "learning_rate": task.parameters.learning_rate,
                "epochs": task.parameters.epochs,
                "batch_size": task.parameters.batch_size,
                "length_normalize": task.parameters.length_normalize,
                "prob_clipping": task.parameters.prob_clipping,
                "max_margin_fusion": task.parameters.max_margin_fusion,
                "val_ratio": task.parameters.val_ratio,
                "patience": task.parameters.patience,
                "data_size": task.parameters.data_size,
                "task_filters": task.parameters.task_filters,
            },
            "status": task.status.value,
            "progress": task.progress,
            "error_message": task.error_message,
            "mlflow_run_id": task.mlflow_run_id,
            "mlflow_experiment_id": task.mlflow_experiment_id,
            "output_model_name": task.output_model_name,
            "output_model_path": task.output_model_path,
            "metrics": task.metrics,
            "expected_improvement": task.expected_improvement,
            "gpu_config": task.gpu_config,
            "estimated_duration": task.estimated_duration,
            "logs": task.logs,
            "created_at": task.created_at.strftime("%Y-%m-%d %H:%M:%S") if task.created_at else None,
            "updated_at": task.updated_at.strftime("%Y-%m-%d %H:%M:%S") if task.updated_at else None,
            "started_at": task.started_at.strftime("%Y-%m-%d %H:%M:%S") if task.started_at else None,
            "completed_at": task.completed_at.strftime("%Y-%m-%d %H:%M:%S") if task.completed_at else None,
        }

        return jsonify({"success": True, "message": "Success", "data": task_data})

    except Exception as e:
        logger.error(f"Failed to get FPO task: {e}")
        return jsonify({"success": False, "message": str(e), "data": None}), 500


@infifpo_bp.route("/tasks", methods=["POST"])
def create_fpo_task():
    """
    创建FPO偏好优化任务

    Request Body:
    {
        "task_name": "task-name",
        "sft_model_id": 1,
        "sft_model_name": "Qwen-Math-Fusion-v1",
        "reference_mode": "auto",
        "preference_dataset": "ultrafeedback",
        "dataset_name": "UltraFeedback",
        "dataset_size": "64K",
        "parameters": {
            "beta": 2.5,
            "learning_rate": 1e-7,
            "epochs": 1,
            "batch_size": 4,
            ...
        },
        "reference_model_config": {...},  // optional
        "custom_dataset_path": "..."  // optional
    }
    """
    try:
        data = request.get_json()

        # 验证必需字段
        required_fields = ["task_name", "sft_model_id", "sft_model_name", "reference_mode",
                          "preference_dataset", "dataset_name", "parameters"]
        for field in required_fields:
            if field not in data:
                return jsonify({"success": False, "message": f"Missing required field: {field}", "data": None}), 400

        service = InfiFPOService()
        task = service.create_fpo_task(
            task_name=data["task_name"],
            sft_model_id=data["sft_model_id"],
            sft_model_name=data["sft_model_name"],
            reference_mode=data["reference_mode"],
            preference_dataset=data["preference_dataset"],
            dataset_name=data["dataset_name"],
            dataset_size=data.get("dataset_size", ""),
            parameters=data["parameters"],
            reference_model_config=data.get("reference_model_config"),
            custom_dataset_path=data.get("custom_dataset_path"),
        )

        return jsonify({
            "success": True,
            "message": "FPO task created successfully",
            "data": {
                "id": task.id,
                "task_name": task.task_name,
                "status": task.status.value,
            }
        }), 201

    except ValueError as e:
        return jsonify({"success": False, "message": str(e), "data": None}), 400
    except Exception as e:
        logger.error(f"Failed to create FPO task: {e}")
        return jsonify({"success": False, "message": str(e), "data": None}), 500


@infifpo_bp.route("/tasks/<int:task_id>/start", methods=["POST"])
def start_fpo_task(task_id: int):
    """启动FPO任务"""
    try:
        service = InfiFPOService()
        task = service.start_fpo_task(task_id)

        return jsonify({
            "success": True,
            "message": "FPO task started successfully",
            "data": {
                "id": task.id,
                "task_name": task.task_name,
                "status": task.status.value,
            }
        })

    except ValueError as e:
        return jsonify({"success": False, "message": str(e), "data": None}), 400
    except Exception as e:
        logger.error(f"Failed to start FPO task: {e}")
        return jsonify({"success": False, "message": str(e), "data": None}), 500


@infifpo_bp.route("/tasks/<int:task_id>/cancel", methods=["POST"])
def cancel_fpo_task(task_id: int):
    """取消FPO任务"""
    try:
        service = InfiFPOService()
        task = service.cancel_fpo_task(task_id)

        return jsonify({
            "success": True,
            "message": "FPO task cancelled successfully",
            "data": {
                "id": task.id,
                "task_name": task.task_name,
                "status": task.status.value,
            }
        })

    except ValueError as e:
        return jsonify({"success": False, "message": str(e), "data": None}), 400
    except Exception as e:
        logger.error(f"Failed to cancel FPO task: {e}")
        return jsonify({"success": False, "message": str(e), "data": None}), 500


@infifpo_bp.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_fpo_task(task_id: int):
    """删除FPO任务"""
    try:
        service = InfiFPOService()
        success = service.delete_fpo_task(task_id)

        if not success:
            return jsonify({"success": False, "message": "Task not found", "data": None}), 404

        return jsonify({"success": True, "message": "FPO task deleted successfully", "data": None})

    except ValueError as e:
        return jsonify({"success": False, "message": str(e), "data": None}), 400
    except Exception as e:
        logger.error(f"Failed to delete FPO task: {e}")
        return jsonify({"success": False, "message": str(e), "data": None}), 500


@infifpo_bp.route("/tasks/<int:task_id>/logs", methods=["GET"])
def get_fpo_task_logs(task_id: int):
    """获取FPO任务日志"""
    try:
        service = InfiFPOService()
        logs = service.get_fpo_task_logs(task_id)

        return jsonify({"success": True, "message": "Success", "data": {"logs": logs}})

    except ValueError as e:
        return jsonify({"success": False, "message": str(e), "data": None}), 404
    except Exception as e:
        logger.error(f"Failed to get FPO task logs: {e}")
        return jsonify({"success": False, "message": str(e), "data": None}), 500


@infifpo_bp.route("/tasks/<int:task_id>/metrics", methods=["GET"])
def get_fpo_task_metrics(task_id: int):
    """获取FPO任务评估指标"""
    try:
        service = InfiFPOService()
        metrics = service.get_fpo_task_metrics(task_id)

        return jsonify({"success": True, "message": "Success", "data": metrics})

    except ValueError as e:
        return jsonify({"success": False, "message": str(e), "data": None}), 404
    except Exception as e:
        logger.error(f"Failed to get FPO task metrics: {e}")
        return jsonify({"success": False, "message": str(e), "data": None}), 500


@infifpo_bp.route("/tasks/<int:task_id>/progress", methods=["PATCH"])
def update_fpo_task_progress(task_id: int):
    """
    更新FPO任务进度

    Request Body:
    {
        "progress": 50.0,
        "logs": "Optional log message"
    }
    """
    try:
        data = request.get_json()
        progress = data.get("progress")
        logs = data.get("logs")

        if progress is None:
            return jsonify({"success": False, "message": "Missing required field: progress", "data": None}), 400

        service = InfiFPOService()
        task = service.update_fpo_task_progress(task_id, progress, logs)

        return jsonify({
            "success": True,
            "message": "Progress updated successfully",
            "data": {
                "id": task.id,
                "progress": task.progress,
                "status": task.status.value,
            }
        })

    except ValueError as e:
        return jsonify({"success": False, "message": str(e), "data": None}), 404
    except Exception as e:
        logger.error(f"Failed to update FPO task progress: {e}")
        return jsonify({"success": False, "message": str(e), "data": None}), 500


@infifpo_bp.route("/datasets", methods=["GET"])
def get_available_datasets():
    """获取可用的偏好数据集列表"""
    try:
        service = InfiFPOService()
        datasets = service.get_available_datasets()

        datasets_data = [
            {
                "id": ds.id,
                "name": ds.name,
                "size": ds.size,
                "type": ds.type,
                "domains": ds.domains,
                "description": ds.description,
            }
            for ds in datasets
        ]

        return jsonify({"success": True, "message": "Success", "data": datasets_data})

    except Exception as e:
        logger.error(f"Failed to get datasets: {e}")
        return jsonify({"success": False, "message": str(e), "data": None}), 500


@infifpo_bp.route("/sft-models", methods=["GET"])
def get_available_sft_models():
    """获取可用的SFT模型列表"""
    try:
        service = InfiFPOService()
        models = service.get_available_sft_models()

        return jsonify({"success": True, "message": "Success", "data": models})

    except Exception as e:
        logger.error(f"Failed to get SFT models: {e}")
        return jsonify({"success": False, "message": str(e), "data": None}), 500
