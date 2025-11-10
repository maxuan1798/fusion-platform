"""
模型导入管理 REST API 路由
"""
from flask import Blueprint, request, jsonify
from application.services.model_import_service import ModelImportService
from typing import Dict, Any

# 创建蓝图
model_import_bp = Blueprint("model_import", __name__, url_prefix="/api/model-import")


def success_response(data: Any = None, message: str = "Success") -> Dict:
    """成功响应"""
    return {"success": True, "message": message, "data": data}


def error_response(message: str, code: int = 400) -> tuple:
    """错误响应"""
    return jsonify({"success": False, "message": message, "data": None}), code


@model_import_bp.route("/stuck-models", methods=["GET"])
def get_stuck_importing_models():
    """
    获取卡在导入状态的模型列表
    """
    try:
        stuck_models = ModelImportService.get_stuck_importing_models()

        return jsonify(success_response(data={
            'stuck_models': stuck_models,
            'count': len(stuck_models)
        }))

    except Exception as e:
        return error_response(str(e), 500)


@model_import_bp.route("/fix-stuck-models", methods=["POST"])
def fix_stuck_importing_models():
    """
    修复卡在导入状态的模型
    """
    try:
        result = ModelImportService.fix_stuck_importing_models()

        return jsonify(success_response(data=result))

    except Exception as e:
        return error_response(str(e), 500)


@model_import_bp.route("/task-result", methods=["POST"])
def handle_import_task_result():
    """
    处理模型导入任务结果

    Request Body:
        - task_id: 任务ID
        - status: 任务状态 (completed, failed)
        - error: 错误信息 (可选)
        - metrics: 任务指标 (可选)
    """
    try:
        data = request.get_json()

        if not data:
            return error_response("Request body is required", 400)

        if 'task_id' not in data or 'status' not in data:
            return error_response("task_id and status are required", 400)

        success = ModelImportService.handle_import_task_result(data)

        if success:
            return jsonify(success_response(message="Task result handled successfully"))
        else:
            return error_response("Failed to handle task result", 500)

    except Exception as e:
        return error_response(str(e), 500)


@model_import_bp.route("/<int:model_id>/status", methods=["PATCH"])
def update_model_import_status():
    """
    手动更新模型导入状态

    Request Body:
        - status: 状态 (ready, error)
        - error_message: 错误信息 (可选)
    """
    try:
        data = request.get_json()

        if not data or 'status' not in data:
            return error_response("status is required", 400)

        status = data['status']
        error_message = data.get('error_message')

        if status not in ['ready', 'error']:
            return error_response("status must be 'ready' or 'error'", 400)

        success = ModelImportService.update_model_status(
            model_id=model_id,
            status=status,
            error_message=error_message
        )

        if success:
            return jsonify(success_response(message=f"Model {model_id} status updated to {status}"))
        else:
            return error_response(f"Failed to update model {model_id} status", 500)

    except Exception as e:
        return error_response(str(e), 500)