"""
数据库初始化脚本
创建数据库表并插入示例数据
"""
import sys
import os

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from infrastructure.database import init_db, get_db_session
from infrastructure.database.models import ModelRecord, ModelStatus, ModelSource, ModelArchitecture
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_sample_data():
    """创建示例数据"""
    sample_models = [
        {
            "name": "Qwen-Math-7B",
            "architecture": ModelArchitecture.QWEN,
            "parameters": "7B",
            "source": ModelSource.HUGGING_FACE,
            "status": ModelStatus.READY,
            "size": 15248179200,  # 14.2 GB
            "size_display": "14.2 GB",
            "repo_url": "https://huggingface.co/Qwen/Qwen-Math-7B",
            "version": "main",
            "description": "Qwen Math 7B 模型，专注于数学推理任务",
            "tags": "math,reasoning,qwen",
        },
        {
            "name": "Phi-4",
            "architecture": ModelArchitecture.PHI,
            "parameters": "14B",
            "source": ModelSource.HUGGING_FACE,
            "status": ModelStatus.READY,
            "size": 30601748480,  # 28.5 GB
            "size_display": "28.5 GB",
            "repo_url": "https://huggingface.co/microsoft/phi-4",
            "version": "main",
            "description": "Microsoft Phi-4 模型，高效的语言模型",
            "tags": "phi,microsoft,language-model",
        },
        {
            "name": "Mistral-Small",
            "architecture": ModelArchitecture.MISTRAL,
            "parameters": "22B",
            "source": ModelSource.PRIVATE_REPO,
            "status": ModelStatus.READY,
            "size": 47368658944,  # 44.1 GB
            "size_display": "44.1 GB",
            "private_url": "https://private-repo.example.com/mistral-small",
            "description": "Mistral Small 模型，来自私有仓库",
            "tags": "mistral,private",
        },
        {
            "name": "CodeLlama-13B",
            "architecture": ModelArchitecture.LLAMA,
            "parameters": "13B",
            "source": ModelSource.LOCAL_UPLOAD,
            "status": ModelStatus.IMPORTING,
            "size": 28254035968,  # 26.3 GB
            "size_display": "26.3 GB",
            "file_path": "/models/codellama-13b",
            "description": "Code Llama 13B，专注于代码生成",
            "tags": "code,llama,programming",
        },
    ]

    with get_db_session() as session:
        for model_data in sample_models:
            # 检查是否已存在
            existing = session.query(ModelRecord).filter(ModelRecord.name == model_data["name"]).first()
            if existing:
                logger.info(f"Model {model_data['name']} already exists, skipping...")
                continue

            model = ModelRecord(**model_data)
            session.add(model)
            logger.info(f"Created sample model: {model_data['name']}")

        session.commit()
        logger.info("Sample data created successfully!")


def main():
    """主函数"""
    logger.info("Initializing database...")

    try:
        # 创建表
        init_db()
        logger.info("Database tables created successfully!")

        # 创建示例数据
        logger.info("Creating sample data...")
        create_sample_data()

        logger.info("Database initialization completed!")

    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
