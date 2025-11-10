"""
Leaderboard 排行榜领域实体
"""
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class LeaderboardModel:
    """排行榜模型实体"""

    id: Optional[int] = None
    name: str = ""
    parameters: str = ""  # 参数量，如 "7B", "14B"
    strategy: str = ""  # 融合策略，如 "InfiFusion", "MergeKit"
    math_score: float = 0.0  # 数学能力得分
    code_score: float = 0.0  # 代码能力得分
    reasoning_score: float = 0.0  # 推理能力得分
    preference_score: float = 0.0  # 偏好对齐得分
    overall_score: float = 0.0  # 综合得分
    efficiency: float = 0.0  # 效率指标
    creator: str = ""  # 创建者
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    # 详细评估结果
    gsm8k_score: Optional[float] = None
    math_dataset_score: Optional[float] = None
    theoremqa_score: Optional[float] = None
    mbpp_score: Optional[float] = None
    humaneval_score: Optional[float] = None
    mmlu_score: Optional[float] = None
    bbh_score: Optional[float] = None
    arc_score: Optional[float] = None
    mtbench_score: Optional[float] = None
    ifeval_score: Optional[float] = None

    # 模型元数据
    fusion_task_id: Optional[int] = None  # 关联的融合任务ID
    model_path: Optional[str] = None  # 模型路径
    config_path: Optional[str] = None  # 配置文件路径

    def calculate_overall_score(self) -> float:
        """计算综合得分（数学、代码、推理、偏好的平均值）"""
        scores = [self.math_score, self.code_score, self.reasoning_score, self.preference_score]
        valid_scores = [s for s in scores if s > 0]
        if valid_scores:
            self.overall_score = sum(valid_scores) / len(valid_scores)
        return self.overall_score

    def calculate_category_scores(self):
        """根据详细评估结果计算类别得分"""
        # 数学能力 = GSM8K + MATH + TheoremQA 平均
        math_scores = [s for s in [self.gsm8k_score, self.math_dataset_score, self.theoremqa_score] if s is not None]
        if math_scores:
            self.math_score = sum(math_scores) / len(math_scores)

        # 代码能力 = MBPP + HumanEval 平均
        code_scores = [s for s in [self.mbpp_score, self.humaneval_score] if s is not None]
        if code_scores:
            self.code_score = sum(code_scores) / len(code_scores)

        # 推理能力 = MMLU + BBH + ARC-C 平均
        reasoning_scores = [s for s in [self.mmlu_score, self.bbh_score, self.arc_score] if s is not None]
        if reasoning_scores:
            self.reasoning_score = sum(reasoning_scores) / len(reasoning_scores)

        # 偏好对齐 = MT-Bench + IFEval 平均
        preference_scores = [s for s in [self.mtbench_score, self.ifeval_score] if s is not None]
        if preference_scores:
            self.preference_score = sum(preference_scores) / len(preference_scores)


@dataclass
class LeaderboardStats:
    """排行榜统计信息"""

    total_models: int = 0
    weekly_new_models: int = 0
    average_score: float = 0.0
    highest_score: float = 0.0
    top_model_name: str = ""
