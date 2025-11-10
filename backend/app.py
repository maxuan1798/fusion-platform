"""
Flask 应用主入口
"""
from flask import Flask, jsonify
from flask_cors import CORS
from flasgger import Swagger
from api.routes import model_bp, fusion_bp, leaderboard_bp, infifpo_bp, mergekit_bp, worker_bp, auth_bp, merging_eval_bp, model_import_bp, model_search_bp
from infrastructure.database import init_db
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def create_app():
    """创建 Flask 应用"""
    app = Flask(__name__)

    # 配置 CORS
    CORS(app, resources={
        r"/api/dashboard/*": {"origins": "*"},
        r"/api/workers/*": {"origins": "*"},
        r"/api/v1/auth/*": {"origins": "*"},
        r"/api/model-search/*": {"origins": "*"},
        r"/docs/*": {"origins": "*"},
        r"/apispec*": {"origins": "*"}
    })

    # 配置 Swagger 文档
    swagger_config = {
        "headers": [],
        "specs": [
            {
                "endpoint": "apispec",
                "route": "/apispec.json",
                "rule_filter": lambda rule: True,
                "model_filter": lambda tag: True,
            }
        ],
        "static_url_path": "/flasgger_static",
        "swagger_ui": True,
        "specs_route": "/docs"
    }
    
    swagger_template = {
        "info": {
            "title": "Fusion Platform Backend API",
            "description": "API documentation for Fusion Platform Backend",
            "version": "1.0.0"
        },
        "securityDefinitions": {
            "Bearer": {
                "type": "apiKey",
                "name": "Authorization",
                "in": "header",
                "description": "JWT Authorization header using the Bearer scheme. Example: \"Authorization: Bearer {token}\""
            }
        }
    }
    
    Swagger(app, config=swagger_config, template=swagger_template)

    # 注册蓝图
    app.register_blueprint(model_bp)
    app.register_blueprint(fusion_bp)
    app.register_blueprint(leaderboard_bp)
    app.register_blueprint(infifpo_bp)
    app.register_blueprint(mergekit_bp)
    app.register_blueprint(worker_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(merging_eval_bp)
    app.register_blueprint(model_import_bp)
    app.register_blueprint(model_search_bp)

    # 健康检查端点
    @app.route("/health")
    def health_check():
        """
        健康检查端点
        ---
        tags:
          - Health
        responses:
          200:
            description: 服务健康状态
            schema:
              type: object
              properties:
                status:
                  type: string
                  example: healthy
                service:
                  type: string
                  example: fusion-platform-backend
        """
        return jsonify({"status": "healthy", "service": "fusion-platform-backend"})

    # 根路由
    @app.route("/")
    def index():
        """
        API 根端点
        ---
        tags:
          - Info
        responses:
          200:
            description: API 基本信息
            schema:
              type: object
              properties:
                message:
                  type: string
                version:
                  type: string
                endpoints:
                  type: object
        """
        return jsonify(
            {
                "message": "Fusion Platform Backend API",
                "version": "1.0.0",
                "endpoints": {
                    "models": "/api/dashboard/models",
                    "fusion": "/api/dashboard/fusion",
                    "leaderboard": "/api/dashboard/leaderboard",
                    "infifpo": "/api/dashboard/infifpo",
                    "health": "/health",
                    "docs": "/docs"
                },
            }
        )

    # 错误处理
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"success": False, "message": "Resource not found", "data": None}), 404

    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Internal error: {error}")
        return jsonify({"success": False, "message": "Internal server error", "data": None}), 500

    return app


if __name__ == "__main__":
    # 初始化数据库
    logger.info("Initializing database...")
    try:
        init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        exit(1)

    # 创建并运行应用
    app = create_app()
    logger.info("Starting Fusion Platform Backend...")
    app.run(host="0.0.0.0", port=8001, debug=True)
