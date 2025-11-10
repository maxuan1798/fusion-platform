"""
Leaderboard 排行榜服务层
"""
from typing import List, Optional, Dict, Any
from domain.leaderboard_entities import LeaderboardModel, LeaderboardStats
from infrastructure.repositories.leaderboard_repository import LeaderboardRepository


class LeaderboardService:
    """排行榜服务"""

    def __init__(self, repository: Optional[LeaderboardRepository] = None):
        self.repository = repository or LeaderboardRepository()

    def submit_model(
        self,
        name: str,
        parameters: str,
        strategy: str,
        math_score: float,
        code_score: float,
        reasoning_score: float,
        preference_score: float,
        efficiency: float,
        creator: str,
        fusion_task_id: Optional[int] = None,
        model_path: Optional[str] = None,
        detailed_scores: Optional[Dict[str, float]] = None,
    ) -> LeaderboardModel:
        """
        提交模型到排行榜

        Args:
            name: 模型名称
            parameters: 参数量
            strategy: 融合策略
            math_score: 数学得分
            code_score: 代码得分
            reasoning_score: 推理得分
            preference_score: 偏好得分
            efficiency: 效率指标
            creator: 创建者
            fusion_task_id: 关联融合任务ID
            model_path: 模型路径
            detailed_scores: 详细评估得分
        """
        # 检查模型名称是否已存在
        existing = self.repository.get_by_name(name)
        if existing:
            raise ValueError(f"Model '{name}' already exists in leaderboard")

        # 创建领域实体
        model = LeaderboardModel(
            name=name,
            parameters=parameters,
            strategy=strategy,
            math_score=math_score,
            code_score=code_score,
            reasoning_score=reasoning_score,
            preference_score=preference_score,
            efficiency=efficiency,
            creator=creator,
            fusion_task_id=fusion_task_id,
            model_path=model_path,
        )

        # 设置详细得分
        if detailed_scores:
            model.gsm8k_score = detailed_scores.get("gsm8k")
            model.math_dataset_score = detailed_scores.get("math")
            model.theoremqa_score = detailed_scores.get("theoremqa")
            model.mbpp_score = detailed_scores.get("mbpp")
            model.humaneval_score = detailed_scores.get("humaneval")
            model.mmlu_score = detailed_scores.get("mmlu")
            model.bbh_score = detailed_scores.get("bbh")
            model.arc_score = detailed_scores.get("arc")
            model.mtbench_score = detailed_scores.get("mtbench")
            model.ifeval_score = detailed_scores.get("ifeval")

        # 计算综合得分
        model.calculate_overall_score()

        # 保存到数据库
        return self.repository.create(model)

    def get_leaderboard(
        self,
        sort_by: str = "overall",
        parameters: Optional[str] = None,
        strategy: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        获取排行榜列表

        Args:
            sort_by: 排序字段 (overall, math, code, reasoning, preference, efficiency)
            parameters: 参数量筛选
            strategy: 策略筛选
            search: 搜索关键词
            limit: 返回数量限制
        """
        # 映射前端排序字段到数据库字段
        sort_mapping = {
            "overall": "overall_score",
            "math": "math_score",
            "code": "code_score",
            "reasoning": "reasoning_score",
            "preference": "preference_score",
            "efficiency": "efficiency",
        }
        db_sort_by = sort_mapping.get(sort_by, "overall_score")

        # 查询排行榜
        models = self.repository.list_all(
            sort_by=db_sort_by, order="desc", parameters=parameters, strategy=strategy, search=search, limit=limit
        )

        # 添加排名
        result = []
        for rank, model in enumerate(models, start=1):
            model_dict = {
                "key": str(model.id),
                "rank": rank,
                "id": model.id,
                "name": model.name,
                "parameters": model.parameters,
                "strategy": model.strategy,
                "mathScore": model.math_score,
                "codeScore": model.code_score,
                "reasoningScore": model.reasoning_score,
                "preferenceScore": model.preference_score,
                "overallScore": model.overall_score,
                "efficiency": model.efficiency,
                "creator": model.creator,
                "createdAt": model.created_at.strftime("%Y-%m-%d"),
                "fusionTaskId": model.fusion_task_id,
            }

            # 添加详细得分（如果存在）
            if model.gsm8k_score:
                model_dict["gsm8kScore"] = model.gsm8k_score
            if model.math_dataset_score:
                model_dict["mathDatasetScore"] = model.math_dataset_score
            if model.theoremqa_score:
                model_dict["theoremqaScore"] = model.theoremqa_score
            if model.mbpp_score:
                model_dict["mbppScore"] = model.mbpp_score
            if model.humaneval_score:
                model_dict["humanevalScore"] = model.humaneval_score
            if model.mmlu_score:
                model_dict["mmluScore"] = model.mmlu_score
            if model.bbh_score:
                model_dict["bbhScore"] = model.bbh_score
            if model.arc_score:
                model_dict["arcScore"] = model.arc_score
            if model.mtbench_score:
                model_dict["mtbenchScore"] = model.mtbench_score
            if model.ifeval_score:
                model_dict["ifevalScore"] = model.ifeval_score

            result.append(model_dict)

        return result

    def get_model_detail(self, model_id: int) -> Optional[Dict[str, Any]]:
        """获取模型详情"""
        model = self.repository.get_by_id(model_id)
        if not model:
            return None

        return {
            "id": model.id,
            "name": model.name,
            "parameters": model.parameters,
            "strategy": model.strategy,
            "mathScore": model.math_score,
            "codeScore": model.code_score,
            "reasoningScore": model.reasoning_score,
            "preferenceScore": model.preference_score,
            "overallScore": model.overall_score,
            "efficiency": model.efficiency,
            "creator": model.creator,
            "createdAt": model.created_at.strftime("%Y-%m-%d"),
            "fusionTaskId": model.fusion_task_id,
            "modelPath": model.model_path,
            "configPath": model.config_path,
            # 详细得分
            "gsm8kScore": model.gsm8k_score,
            "mathDatasetScore": model.math_dataset_score,
            "theoremqaScore": model.theoremqa_score,
            "mbppScore": model.mbpp_score,
            "humanevalScore": model.humaneval_score,
            "mmluScore": model.mmlu_score,
            "bbhScore": model.bbh_score,
            "arcScore": model.arc_score,
            "mtbenchScore": model.mtbench_score,
            "ifevalScore": model.ifeval_score,
        }

    def get_stats(self) -> Dict[str, Any]:
        """获取排行榜统计信息"""
        stats = self.repository.get_stats()
        return {
            "totalModels": stats.total_models,
            "weeklyNewModels": stats.weekly_new_models,
            "averageScore": stats.average_score,
            "highestScore": stats.highest_score,
            "topModelName": stats.top_model_name,
        }

    def delete_model(self, model_id: int) -> bool:
        """从排行榜删除模型"""
        return self.repository.delete(model_id)

    def update_model_scores(self, model_id: int, scores: Dict[str, float]) -> LeaderboardModel:
        """更新模型得分"""
        model = self.repository.get_by_id(model_id)
        if not model:
            raise ValueError(f"Model with id {model_id} not found")

        # 更新得分
        if "math_score" in scores:
            model.math_score = scores["math_score"]
        if "code_score" in scores:
            model.code_score = scores["code_score"]
        if "reasoning_score" in scores:
            model.reasoning_score = scores["reasoning_score"]
        if "preference_score" in scores:
            model.preference_score = scores["preference_score"]
        if "efficiency" in scores:
            model.efficiency = scores["efficiency"]

        # 重新计算综合得分
        model.calculate_overall_score()

        # 更新数据库
        return self.repository.update(model)
