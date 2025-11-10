"""
初始化示例数据脚本
用于创建 leaderboard 示例数据
"""
import sys
import os

# 添加父目录到 Python 路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from infrastructure.database.connection import SessionLocal
from infrastructure.database.models import LeaderboardModelRecord
from datetime import datetime, timedelta
import json


def init_leaderboard_sample_data():
    """初始化排行榜示例数据"""
    session = SessionLocal()

    try:
        # 检查是否已有数据
        existing_count = session.query(LeaderboardModelRecord).count()
        if existing_count > 0:
            print(f"Leaderboard already has {existing_count} models, skipping initialization.")
            return

        # 示例数据
        sample_models = [
            {
                "name": "Qwen-Math-Fusion-Pro",
                "parameters": "14B",
                "strategy": "InfiFusion+InfiFPO",
                "math_score": 89.2,
                "code_score": 76.5,
                "reasoning_score": 84.1,
                "preference_score": 88.3,
                "overall_score": 84.525,
                "efficiency": 92.3,
                "creator": "张三",
                "detailed_scores": json.dumps({
                    "gsm8kScore": 91.5,
                    "mathDatasetScore": 88.2,
                    "theoremqaScore": 87.9,
                    "mbppScore": 78.3,
                    "humanevalScore": 74.7,
                    "mmluScore": 85.2,
                    "bbhScore": 83.5,
                    "arcScore": 83.6,
                    "mtbenchScore": 89.1,
                    "ifevalScore": 87.5,
                }),
                "created_at": datetime.utcnow() - timedelta(days=2),
            },
            {
                "name": "Phi-4-Code-Enhanced",
                "parameters": "14B",
                "strategy": "MergeKit+InfiFPO",
                "math_score": 82.1,
                "code_score": 88.7,
                "reasoning_score": 81.5,
                "preference_score": 85.2,
                "overall_score": 84.375,
                "efficiency": 88.1,
                "creator": "李四",
                "detailed_scores": json.dumps({
                    "gsm8kScore": 83.2,
                    "mathDatasetScore": 81.5,
                    "theoremqaScore": 81.6,
                    "mbppScore": 90.2,
                    "humanevalScore": 87.2,
                    "mmluScore": 82.3,
                    "bbhScore": 80.9,
                    "arcScore": 81.3,
                    "mtbenchScore": 86.5,
                    "ifevalScore": 83.9,
                }),
                "created_at": datetime.utcnow() - timedelta(days=3),
            },
            {
                "name": "Mistral-General-Ultra",
                "parameters": "22B",
                "strategy": "InfiFusion",
                "math_score": 85.3,
                "code_score": 79.8,
                "reasoning_score": 87.2,
                "preference_score": 82.1,
                "overall_score": 83.6,
                "efficiency": 75.4,
                "creator": "王五",
                "detailed_scores": json.dumps({
                    "gsm8kScore": 86.7,
                    "mathDatasetScore": 84.8,
                    "theoremqaScore": 84.4,
                    "mbppScore": 81.2,
                    "humanevalScore": 78.4,
                    "mmluScore": 88.5,
                    "bbhScore": 86.7,
                    "arcScore": 86.4,
                    "mtbenchScore": 83.8,
                    "ifevalScore": 80.4,
                }),
                "created_at": datetime.utcnow() - timedelta(days=4),
            },
            {
                "name": "Llama-3-Fusion-v2",
                "parameters": "8B",
                "strategy": "MergeKit",
                "math_score": 78.5,
                "code_score": 81.2,
                "reasoning_score": 79.8,
                "preference_score": 80.5,
                "overall_score": 80.0,
                "efficiency": 95.2,
                "creator": "赵六",
                "detailed_scores": json.dumps({
                    "gsm8kScore": 79.8,
                    "mathDatasetScore": 77.9,
                    "theoremqaScore": 77.8,
                    "mbppScore": 82.5,
                    "humanevalScore": 79.9,
                    "mmluScore": 80.2,
                    "bbhScore": 79.6,
                    "arcScore": 79.6,
                    "mtbenchScore": 81.3,
                    "ifevalScore": 79.7,
                }),
                "created_at": datetime.utcnow() - timedelta(days=5),
            },
        ]

        # 插入数据
        for model_data in sample_models:
            model = LeaderboardModelRecord(**model_data)
            session.add(model)

        session.commit()
        print(f"Successfully initialized {len(sample_models)} leaderboard models.")

    except Exception as e:
        session.rollback()
        print(f"Error initializing sample data: {e}")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    print("Initializing sample data...")
    init_leaderboard_sample_data()
    print("Done!")
