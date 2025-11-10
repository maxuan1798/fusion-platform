"""
Leaderboard 排行榜 API 路由
"""
from flask import Blueprint, request, jsonify
from application.services.leaderboard_service import LeaderboardService
import logging

logger = logging.getLogger(__name__)

leaderboard_bp = Blueprint("leaderboard", __name__, url_prefix="/api/leaderboard")


@leaderboard_bp.route("/models", methods=["GET"])
def get_leaderboard():
    """
    获取排行榜列表

    Query Parameters:
    - sort_by: 排序字段 (overall, math, code, reasoning, preference, efficiency)
    - parameters: 参数量筛选 (7B, 14B, 22B 等)
    - strategy: 策略筛选 (InfiFusion, MergeKit, InfiFPO)
    - search: 搜索关键词
    - limit: 返回数量限制 (默认100)
    """
    try:
        sort_by = request.args.get("sort_by", "overall")
        parameters = request.args.get("parameters")
        strategy = request.args.get("strategy")
        search = request.args.get("search")
        limit = int(request.args.get("limit", 100))

        leaderboard_service = LeaderboardService()
        models = leaderboard_service.get_leaderboard(
            sort_by=sort_by, parameters=parameters, strategy=strategy, search=search, limit=limit
        )

        return jsonify({"success": True, "message": "Success", "data": models})

    except Exception as e:
        logger.error(f"Failed to get leaderboard: {e}")
        return jsonify({"success": False, "message": str(e), "data": None}), 500


@leaderboard_bp.route("/models/<int:model_id>", methods=["GET"])
def get_model_detail(model_id: int):
    """获取模型详情"""
    try:
        leaderboard_service = LeaderboardService()
        model = leaderboard_service.get_model_detail(model_id)
        if not model:
            return jsonify({"success": False, "message": "Model not found", "data": None}), 404

        return jsonify({"success": True, "message": "Success", "data": model})

    except Exception as e:
        logger.error(f"Failed to get model detail: {e}")
        return jsonify({"success": False, "message": str(e), "data": None}), 500


@leaderboard_bp.route("/models", methods=["POST"])
def submit_model():
    """
    提交模型到排行榜

    Request Body:
    {
        "name": "模型名称",
        "parameters": "7B",
        "strategy": "InfiFusion",
        "math_score": 89.2,
        "code_score": 76.5,
        "reasoning_score": 84.1,
        "preference_score": 88.3,
        "efficiency": 92.3,
        "creator": "张三",
        "fusion_task_id": 1,  // optional
        "model_path": "/models/path",  // optional
        "detailed_scores": {  // optional
            "gsm8k": 90.5,
            "math": 88.0,
            ...
        }
    }
    """
    try:
        data = request.get_json()

        # 验证必需字段
        required_fields = ["name", "parameters", "strategy", "math_score", "code_score", "reasoning_score", "preference_score", "efficiency", "creator"]
        for field in required_fields:
            if field not in data:
                return jsonify({"success": False, "message": f"Missing required field: {field}", "data": None}), 400

        leaderboard_service = LeaderboardService()
        model = leaderboard_service.submit_model(
            name=data["name"],
            parameters=data["parameters"],
            strategy=data["strategy"],
            math_score=data["math_score"],
            code_score=data["code_score"],
            reasoning_score=data["reasoning_score"],
            preference_score=data["preference_score"],
            efficiency=data["efficiency"],
            creator=data["creator"],
            fusion_task_id=data.get("fusion_task_id"),
            model_path=data.get("model_path"),
            detailed_scores=data.get("detailed_scores"),
        )

        return jsonify(
            {
                "success": True,
                "message": "Model submitted to leaderboard successfully",
                "data": {"id": model.id, "name": model.name, "overall_score": model.overall_score},
            }
        ), 201

    except ValueError as e:
        return jsonify({"success": False, "message": str(e), "data": None}), 400
    except Exception as e:
        logger.error(f"Failed to submit model: {e}")
        return jsonify({"success": False, "message": str(e), "data": None}), 500


@leaderboard_bp.route("/models/<int:model_id>", methods=["DELETE"])
def delete_model(model_id: int):
    """从排行榜删除模型"""
    try:
        leaderboard_service = LeaderboardService()
        success = leaderboard_service.delete_model(model_id)
        if not success:
            return jsonify({"success": False, "message": "Model not found", "data": None}), 404

        return jsonify({"success": True, "message": "Model deleted from leaderboard", "data": None})

    except Exception as e:
        logger.error(f"Failed to delete model: {e}")
        return jsonify({"success": False, "message": str(e), "data": None}), 500


@leaderboard_bp.route("/models/<int:model_id>/scores", methods=["PATCH"])
def update_model_scores(model_id: int):
    """
    更新模型得分

    Request Body:
    {
        "math_score": 90.0,
        "code_score": 85.0,
        "reasoning_score": 88.0,
        "preference_score": 87.0,
        "efficiency": 95.0
    }
    """
    try:
        data = request.get_json()
        leaderboard_service = LeaderboardService()
        model = leaderboard_service.update_model_scores(model_id, data)

        return jsonify(
            {
                "success": True,
                "message": "Model scores updated successfully",
                "data": {"id": model.id, "overall_score": model.overall_score},
            }
        )

    except ValueError as e:
        return jsonify({"success": False, "message": str(e), "data": None}), 404
    except Exception as e:
        logger.error(f"Failed to update model scores: {e}")
        return jsonify({"success": False, "message": str(e), "data": None}), 500


@leaderboard_bp.route("/stats", methods=["GET"])
def get_stats():
    """获取排行榜统计信息"""
    try:
        leaderboard_service = LeaderboardService()
        stats = leaderboard_service.get_stats()
        return jsonify({"success": True, "message": "Success", "data": stats})

    except Exception as e:
        logger.error(f"Failed to get leaderboard stats: {e}")
        return jsonify({"success": False, "message": str(e), "data": None}), 500
