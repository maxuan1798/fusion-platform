"""
模型管理 REST API 路由
遵循DDD规则：API层是主适配器，负责HTTP请求/响应映射
"""
from flask import Blueprint, request, jsonify
from infrastructure.database.connection import get_db
from infrastructure.repositories import ModelRepository
from application.services import ModelService
from domain.value_objects import ModelId
from typing import Dict, Any

# 创建蓝图
model_bp = Blueprint("models", __name__, url_prefix="/api/models")


def get_model_service():
    """获取模型服务实例"""
    db = next(get_db())
    repository = ModelRepository(db)
    return ModelService(repository), db


def success_response(data: Any = None, message: str = "Success") -> Dict:
    """成功响应"""
    return {"success": True, "message": message, "data": data}


def error_response(message: str, code: int = 400) -> tuple:
    """错误响应"""
    return jsonify({"success": False, "message": message, "data": None}), code


@model_bp.route("", methods=["GET"])
def list_models():
    """
    获取模型列表
    Query Params:
        - skip: 跳过的记录数 (默认: 0)
        - limit: 返回的记录数 (默认: 100)
        - architecture: 按架构筛选 (可选)
        - status: 按状态筛选 (可选)
        - keyword: 搜索关键词 (可选)
    """
    try:
        service, db = get_model_service()

        skip = int(request.args.get("skip", 0))
        limit = int(request.args.get("limit", 100))
        architecture = request.args.get("architecture")
        status = request.args.get("status")
        keyword = request.args.get("keyword")

        # 根据不同条件获取模型列表
        if keyword:
            models = service.search_models(keyword, skip=skip, limit=limit)
        elif architecture:
            models = service.list_models_by_architecture(architecture, skip=skip, limit=limit)
        elif status:
            models = service.list_models_by_status(status, skip=skip, limit=limit)
        else:
            models = service.list_models(skip=skip, limit=limit)

        # 转换为字典
        models_data = [
            {
                "key": str(model.id),
                "id": model.id,
                "name": model.name,
                "architecture": model.architecture.value,
                "parameters": model.parameters,
                "source": model.source.value,
                "status": model.status.value,
                "size": model.size,
                "sizeDisplay": model.size_display,
                "createdAt": model.created_at.strftime("%Y-%m-%d %H:%M") if model.created_at else None,
                "updatedAt": model.updated_at.strftime("%Y-%m-%d %H:%M") if model.updated_at else None,
            }
            for model in models
        ]

        db.commit()
        db.close()

        return jsonify(success_response(data=models_data))

    except Exception as e:
        return error_response(str(e), 500)


@model_bp.route("/<int:model_id>", methods=["GET"])
def get_model(model_id: int):
    """获取单个模型详情"""
    try:
        service, db = get_model_service()

        model_id_obj = ModelId(model_id)
        model = service.get_model(model_id_obj)
        if not model:
            db.close()
            return error_response(f"Model with id {model_id} not found", 404)

        model_data = {
            "key": str(model.id),
            "id": model.id,
            "name": model.name,
            "architecture": model.architecture.value,
            "parameters": model.parameters,
            "source": model.source.value,
            "status": model.status.value,
            "size": model.size,
            "sizeDisplay": model.size_display,
            "repoUrl": model.repo_url,
            "version": model.version,
            "alias": model.alias,
            "privateUrl": model.private_url,
            "filePath": model.file_path,
            "description": model.description,
            "tags": model.tags or [],
            "createdAt": model.created_at.strftime("%Y-%m-%d %H:%M") if model.created_at else None,
            "updatedAt": model.updated_at.strftime("%Y-%m-%d %H:%M") if model.updated_at else None,
        }

        db.commit()
        db.close()

        return jsonify(success_response(data=model_data))

    except Exception as e:
        return error_response(str(e), 500)


@model_bp.route("/import/huggingface", methods=["POST"])
def import_from_huggingface():
    """
    从 Hugging Face 导入模型
    Request Body:
        - repo_url: 仓库 URL (必填)
        - version: 版本号 (可选, 默认: main)
        - alias: 别名 (可选)
    """
    try:
        data = request.get_json()

        if not data or "repoUrl" not in data:
            return error_response("repo_url is required", 400)

        service, db = get_model_service()

        model = service.import_from_huggingface(
            repo_url=data["repoUrl"], version=data.get("version"), alias=data.get("alias")
        )

        db.commit()
        db.close()

        return jsonify(success_response(data={"id": model.id, "name": model.name}, message="Model import started"))

    except ValueError as e:
        return error_response(str(e), 400)
    except Exception as e:
        return error_response(str(e), 500)


@model_bp.route("/import/local", methods=["POST"])
def import_from_local():
    """
    从本地上传导入模型
    Request Body:
        - file_path: 文件路径 (必填)
        - model_name: 模型名称 (必填)
        - architecture: 架构 (必填)
        - parameters: 参数量 (可选, 默认: Unknown)
    """
    try:
        data = request.get_json()

        required_fields = ["filePath", "modelName", "architecture"]
        for field in required_fields:
            if field not in data:
                return error_response(f"{field} is required", 400)

        service, db = get_model_service()

        model = service.import_from_local(
            file_path=data["filePath"],
            model_name=data["modelName"],
            architecture=data["architecture"],
            parameters=data.get("parameters", "Unknown"),
        )

        db.commit()
        db.close()

        return jsonify(success_response(data={"id": model.id, "name": model.name}, message="Model import started"))

    except ValueError as e:
        return error_response(str(e), 400)
    except Exception as e:
        return error_response(str(e), 500)


@model_bp.route("/import/private", methods=["POST"])
def import_from_private():
    """
    从私有仓库导入模型
    Request Body:
        - private_url: 私有仓库 URL (必填)
        - access_token: 访问令牌 (必填)
        - alias: 别名 (可选)
    """
    try:
        data = request.get_json()

        required_fields = ["privateUrl", "accessToken"]
        for field in required_fields:
            if field not in data:
                return error_response(f"{field} is required", 400)

        service, db = get_model_service()

        model = service.import_from_private_repo(
            private_url=data["privateUrl"], access_token=data["accessToken"], alias=data.get("alias")
        )

        db.commit()
        db.close()

        return jsonify(success_response(data={"id": model.id, "name": model.name}, message="Model import started"))

    except ValueError as e:
        return error_response(str(e), 400)
    except Exception as e:
        return error_response(str(e), 500)


@model_bp.route("/<int:model_id>", methods=["PUT"])
def update_model(model_id: int):
    """
    更新模型信息
    Request Body: 任意模型字段
    """
    try:
        data = request.get_json()

        if not data:
            return error_response("Request body is required", 400)

        service, db = get_model_service()

        model_id_obj = ModelId(model_id)
        model = service.update_model(model_id_obj, data)

        db.commit()
        db.close()

        return jsonify(success_response(data={"id": model.id, "name": model.name}, message="Model updated successfully"))

    except ValueError as e:
        return error_response(str(e), 404)
    except Exception as e:
        return error_response(str(e), 500)


@model_bp.route("/<int:model_id>/status", methods=["PATCH"])
def update_model_status(model_id: int):
    """
    更新模型状态
    Request Body:
        - status: 状态 (ready, importing, error)
    """
    try:
        data = request.get_json()

        if not data or "status" not in data:
            return error_response("status is required", 400)

        service, db = get_model_service()

        model_id_obj = ModelId(model_id)
        model = service.update_model_status(model_id_obj, data["status"])

        db.commit()
        db.close()

        return jsonify(success_response(data={"id": model.id, "status": model.status.value}, message="Model status updated"))

    except ValueError as e:
        return error_response(str(e), 404)
    except Exception as e:
        return error_response(str(e), 500)


@model_bp.route("/<int:model_id>", methods=["DELETE"])
def delete_model(model_id: int):
    """删除模型"""
    try:
        service, db = get_model_service()

        model_id_obj = ModelId(model_id)
        success = service.delete_model(model_id_obj)

        db.commit()
        db.close()

        if success:
            return jsonify(success_response(message="Model deleted successfully"))
        else:
            return error_response(f"Model with id {model_id} not found", 404)

    except ValueError as e:
        return error_response(str(e), 404)
    except Exception as e:
        return error_response(str(e), 500)


@model_bp.route("/statistics", methods=["GET"])
def get_statistics():
    """获取统计信息"""
    try:
        service, db = get_model_service()

        stats = service.get_statistics()

        db.commit()
        db.close()

        return jsonify(success_response(data=stats))

    except Exception as e:
        return error_response(str(e), 500)
