"""
API 路由层
"""
from .model_routes import model_bp
from .fusion_routes import fusion_bp
from .leaderboard_routes import leaderboard_bp
from .infifpo_routes import infifpo_bp
from .mergekit_routes import mergekit_bp
from .worker_routes import worker_bp
from .auth_routes import auth_bp
from .merging_eval_routes import merging_eval_bp
from .model_import_routes import model_import_bp
from .model_search_routes import model_search_bp

__all__ = ["model_bp", "fusion_bp", "leaderboard_bp", "infifpo_bp", "mergekit_bp", "worker_bp", "auth_bp", "merging_eval_bp", "model_import_bp", "model_search_bp"]
