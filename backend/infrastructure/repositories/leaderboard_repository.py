"""
Leaderboard 排行榜仓储实现
"""
from typing import List, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, asc
import json

from domain.leaderboard_entities import LeaderboardModel, LeaderboardStats
from infrastructure.database.models import LeaderboardModelRecord
from infrastructure.database.connection import SessionLocal


class LeaderboardRepository:
    """排行榜仓储"""

    def __init__(self, session: Optional[Session] = None):
        self.session = session or SessionLocal()

    def create(self, leaderboard_model: LeaderboardModel) -> LeaderboardModel:
        """创建排行榜模型记录"""
        # 准备详细得分JSON
        detailed_scores = {}
        if leaderboard_model.gsm8k_score:
            detailed_scores["gsm8kScore"] = leaderboard_model.gsm8k_score
        if leaderboard_model.math_dataset_score:
            detailed_scores["mathDatasetScore"] = leaderboard_model.math_dataset_score
        if leaderboard_model.theoremqa_score:
            detailed_scores["theoremqaScore"] = leaderboard_model.theoremqa_score
        if leaderboard_model.mbpp_score:
            detailed_scores["mbppScore"] = leaderboard_model.mbpp_score
        if leaderboard_model.humaneval_score:
            detailed_scores["humanevalScore"] = leaderboard_model.humaneval_score
        if leaderboard_model.mmlu_score:
            detailed_scores["mmluScore"] = leaderboard_model.mmlu_score
        if leaderboard_model.bbh_score:
            detailed_scores["bbhScore"] = leaderboard_model.bbh_score
        if leaderboard_model.arc_score:
            detailed_scores["arcScore"] = leaderboard_model.arc_score
        if leaderboard_model.mtbench_score:
            detailed_scores["mtbenchScore"] = leaderboard_model.mtbench_score
        if leaderboard_model.ifeval_score:
            detailed_scores["ifevalScore"] = leaderboard_model.ifeval_score

        record = LeaderboardModelRecord(
            name=leaderboard_model.name,
            parameters=leaderboard_model.parameters,
            strategy=leaderboard_model.strategy,
            math_score=leaderboard_model.math_score,
            code_score=leaderboard_model.code_score,
            reasoning_score=leaderboard_model.reasoning_score,
            preference_score=leaderboard_model.preference_score,
            overall_score=leaderboard_model.overall_score,
            efficiency=leaderboard_model.efficiency,
            detailed_scores=json.dumps(detailed_scores) if detailed_scores else None,
            creator=leaderboard_model.creator,
            fusion_task_id=leaderboard_model.fusion_task_id,
            model_path=leaderboard_model.model_path,
            config_path=leaderboard_model.config_path,
        )

        self.session.add(record)
        self.session.commit()
        self.session.refresh(record)

        leaderboard_model.id = record.id
        return leaderboard_model

    def get_by_id(self, model_id: int) -> Optional[LeaderboardModel]:
        """根据ID获取排行榜模型"""
        record = self.session.query(LeaderboardModelRecord).filter(LeaderboardModelRecord.id == model_id).first()
        if not record:
            return None
        return self._record_to_entity(record)

    def get_by_name(self, name: str) -> Optional[LeaderboardModel]:
        """根据名称获取排行榜模型"""
        record = self.session.query(LeaderboardModelRecord).filter(LeaderboardModelRecord.name == name).first()
        if not record:
            return None
        return self._record_to_entity(record)

    def list_all(
        self,
        sort_by: str = "overall_score",
        order: str = "desc",
        parameters: Optional[str] = None,
        strategy: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[LeaderboardModel]:
        """获取排行榜列表（支持排序、筛选、搜索）"""
        query = self.session.query(LeaderboardModelRecord)

        # 筛选条件
        if parameters:
            query = query.filter(LeaderboardModelRecord.parameters == parameters)
        if strategy:
            query = query.filter(LeaderboardModelRecord.strategy.contains(strategy))
        if search:
            query = query.filter(LeaderboardModelRecord.name.contains(search))

        # 排序
        sort_column = getattr(LeaderboardModelRecord, sort_by, LeaderboardModelRecord.overall_score)
        if order == "asc":
            query = query.order_by(asc(sort_column))
        else:
            query = query.order_by(desc(sort_column))

        # 分页
        query = query.limit(limit).offset(offset)

        records = query.all()
        return [self._record_to_entity(record) for record in records]

    def get_stats(self) -> LeaderboardStats:
        """获取排行榜统计信息"""
        stats = LeaderboardStats()

        # 总模型数
        stats.total_models = self.session.query(func.count(LeaderboardModelRecord.id)).scalar() or 0

        # 本周新增模型数
        one_week_ago = datetime.utcnow() - timedelta(days=7)
        stats.weekly_new_models = (
            self.session.query(func.count(LeaderboardModelRecord.id))
            .filter(LeaderboardModelRecord.created_at >= one_week_ago)
            .scalar()
            or 0
        )

        # 平均得分
        avg_score = self.session.query(func.avg(LeaderboardModelRecord.overall_score)).scalar()
        stats.average_score = round(float(avg_score), 1) if avg_score else 0.0

        # 最高得分和对应模型
        top_model = (
            self.session.query(LeaderboardModelRecord).order_by(desc(LeaderboardModelRecord.overall_score)).first()
        )
        if top_model:
            stats.highest_score = top_model.overall_score
            stats.top_model_name = top_model.name

        return stats

    def update(self, leaderboard_model: LeaderboardModel) -> LeaderboardModel:
        """更新排行榜模型"""
        record = (
            self.session.query(LeaderboardModelRecord).filter(LeaderboardModelRecord.id == leaderboard_model.id).first()
        )
        if not record:
            raise ValueError(f"Leaderboard model with id {leaderboard_model.id} not found")

        # 更新字段
        record.name = leaderboard_model.name
        record.parameters = leaderboard_model.parameters
        record.strategy = leaderboard_model.strategy
        record.math_score = leaderboard_model.math_score
        record.code_score = leaderboard_model.code_score
        record.reasoning_score = leaderboard_model.reasoning_score
        record.preference_score = leaderboard_model.preference_score
        record.overall_score = leaderboard_model.overall_score
        record.efficiency = leaderboard_model.efficiency
        record.creator = leaderboard_model.creator
        record.fusion_task_id = leaderboard_model.fusion_task_id
        record.model_path = leaderboard_model.model_path
        record.config_path = leaderboard_model.config_path
        record.updated_at = datetime.utcnow()

        self.session.commit()
        self.session.refresh(record)

        return self._record_to_entity(record)

    def delete(self, model_id: int) -> bool:
        """删除排行榜模型"""
        record = self.session.query(LeaderboardModelRecord).filter(LeaderboardModelRecord.id == model_id).first()
        if not record:
            return False

        self.session.delete(record)
        self.session.commit()
        return True

    def _record_to_entity(self, record: LeaderboardModelRecord) -> LeaderboardModel:
        """将数据库记录转换为领域实体"""
        detailed_scores = json.loads(record.detailed_scores) if record.detailed_scores else {}

        return LeaderboardModel(
            id=record.id,
            name=record.name,
            parameters=record.parameters,
            strategy=record.strategy,
            math_score=record.math_score,
            code_score=record.code_score,
            reasoning_score=record.reasoning_score,
            preference_score=record.preference_score,
            overall_score=record.overall_score,
            efficiency=record.efficiency,
            creator=record.creator,
            fusion_task_id=record.fusion_task_id,
            model_path=record.model_path,
            config_path=record.config_path,
            created_at=record.created_at,
            updated_at=record.updated_at,
            gsm8k_score=detailed_scores.get("gsm8kScore"),
            math_dataset_score=detailed_scores.get("mathDatasetScore"),
            theoremqa_score=detailed_scores.get("theoremqaScore"),
            mbpp_score=detailed_scores.get("mbppScore"),
            humaneval_score=detailed_scores.get("humanevalScore"),
            mmlu_score=detailed_scores.get("mmluScore"),
            bbh_score=detailed_scores.get("bbhScore"),
            arc_score=detailed_scores.get("arcScore"),
            mtbench_score=detailed_scores.get("mtbenchScore"),
            ifeval_score=detailed_scores.get("ifevalScore"),
        )
