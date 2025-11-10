"""
模型搜索 REST API 路由
提供 HuggingFace 和 ModelScope 模型搜索功能
"""
from flask import Blueprint, request, jsonify
from application.services.model_repository_service import ModelRepositoryService
from typing import Dict, Any

# 创建蓝图
model_search_bp = Blueprint("model_search", __name__, url_prefix="/api/model-search")

# 创建服务实例
model_repository_service = ModelRepositoryService()


def success_response(data: Any = None, message: str = "Success") -> Dict:
    """成功响应"""
    return {"success": True, "message": message, "data": data}


def error_response(message: str, code: int = 400) -> tuple:
    """错误响应"""
    return jsonify({"success": False, "message": message, "data": None}), code


@model_search_bp.route("/search", methods=["GET"])
def search_models():
    """
    搜索模型
    Query Params:
        - q: 搜索关键词 (必填)
        - limit: 返回结果数量 (默认: 20)
        - repositories: 搜索的仓库，逗号分隔 (默认: huggingface,modelscope)
        - task: 任务类型过滤 (可选)
        - library: 库过滤 (可选)
    """
    try:
        query = request.args.get("q")
        if not query:
            return error_response("Search query (q) is required", 400)

        limit = int(request.args.get("limit", 20))
        repositories_str = request.args.get("repositories", "huggingface,modelscope")
        task = request.args.get("task")
        library = request.args.get("library")

        # 解析仓库列表
        repositories = [repo.strip() for repo in repositories_str.split(",")]

        # 验证仓库名称
        valid_repositories = ["huggingface", "modelscope"]
        for repo in repositories:
            if repo not in valid_repositories:
                return error_response(f"Invalid repository: {repo}", 400)

        # 搜索模型
        results = model_repository_service.search_models(
            query=query,
            limit=limit,
            repositories=repositories,
            task=task,
            library=library
        )

        return jsonify(success_response(data=results))

    except ValueError as e:
        return error_response(f"Invalid parameter: {str(e)}", 400)
    except Exception as e:
        return error_response(f"Search failed: {str(e)}", 500)


@model_search_bp.route("/popular", methods=["GET"])
def get_popular_models():
    """
    获取热门模型
    Query Params:
        - limit: 返回结果数量 (默认: 10)
    """
    try:
        limit = int(request.args.get("limit", 10))

        # 获取热门模型
        results = model_repository_service.get_popular_models(limit=limit)

        return jsonify(success_response(data=results))

    except ValueError as e:
        return error_response(f"Invalid parameter: {str(e)}", 400)
    except Exception as e:
        return error_response(f"Failed to get popular models: {str(e)}", 500)


@model_search_bp.route("/details", methods=["GET"])
def get_model_details():
    """
    获取模型详细信息
    Query Params:
        - repository: 仓库名称 (huggingface, modelscope) (必填)
        - model_id: 模型ID (必填)
    """
    try:
        repository = request.args.get("repository")
        model_id = request.args.get("model_id")

        if not repository or not model_id:
            return error_response("repository and model_id are required", 400)

        # 验证仓库名称
        valid_repositories = ["huggingface", "modelscope"]
        if repository not in valid_repositories:
            return error_response(f"Invalid repository: {repository}", 400)

        # 获取模型详情
        model_details = model_repository_service.get_model_details(
            repository=repository,
            model_id=model_id
        )

        if not model_details:
            return error_response("Model not found", 404)

        return jsonify(success_response(data=model_details))

    except ValueError as e:
        return error_response(f"Invalid parameter: {str(e)}", 400)
    except Exception as e:
        return error_response(f"Failed to get model details: {str(e)}", 500)


@model_search_bp.route("/huggingface/search", methods=["GET"])
def search_huggingface_models():
    """
    搜索 HuggingFace 模型
    Query Params:
        - q: 搜索关键词 (必填)
        - limit: 返回结果数量 (默认: 20)
        - sort: 排序方式 (downloads, likes, lastModified) (默认: downloads)
        - task: 任务类型过滤 (可选)
        - library: 库过滤 (可选)
    """
    try:
        query = request.args.get("q")
        if not query:
            return error_response("Search query (q) is required", 400)

        limit = int(request.args.get("limit", 20))
        sort = request.args.get("sort", "downloads")
        task = request.args.get("task")
        library = request.args.get("library")

        # 验证排序方式
        valid_sorts = ["downloads", "likes", "lastModified"]
        if sort not in valid_sorts:
            return error_response(f"Invalid sort: {sort}", 400)

        # 搜索 HuggingFace 模型
        results = model_repository_service.search_huggingface_models(
            query=query,
            limit=limit,
            sort=sort,
            task=task,
            library=library
        )

        return jsonify(success_response(data=results))

    except ValueError as e:
        return error_response(f"Invalid parameter: {str(e)}", 400)
    except Exception as e:
        return error_response(f"HuggingFace search failed: {str(e)}", 500)


@model_search_bp.route("/modelscope/search", methods=["GET"])
def search_modelscope_models():
    """
    搜索 ModelScope 模型
    Query Params:
        - q: 搜索关键词 (必填)
        - limit: 返回结果数量 (默认: 20)
        - task: 任务类型过滤 (可选)
    """
    try:
        query = request.args.get("q")
        if not query:
            return error_response("Search query (q) is required", 400)

        limit = int(request.args.get("limit", 20))
        task = request.args.get("task")

        # 搜索 ModelScope 模型
        results = model_repository_service.search_modelscope_models(
            query=query,
            limit=limit,
            task=task
        )

        return jsonify(success_response(data=results))

    except ValueError as e:
        return error_response(f"Invalid parameter: {str(e)}", 400)
    except Exception as e:
        return error_response(f"ModelScope search failed: {str(e)}", 500)