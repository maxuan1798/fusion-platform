"""
数据库模型层
定义 SQLAlchemy ORM 模型
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, BigInteger, DateTime, Enum as SQLEnum, Text, Float, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
import enum
import json

Base = declarative_base()


class ModelStatus(str, enum.Enum):
    """模型状态枚举"""
    READY = "ready"
    IMPORTING = "importing"
    ERROR = "error"


class ModelSource(str, enum.Enum):
    """模型来源枚举"""
    HUGGING_FACE = "Hugging Face"
    LOCAL_UPLOAD = "本地上传"
    PRIVATE_REPO = "私有仓库"


class ModelArchitecture(str, enum.Enum):
    """模型架构枚举"""
    QWEN = "Qwen"
    LLAMA = "Llama"
    MISTRAL = "Mistral"
    PHI = "Phi"
    OTHER = "Other"


class ModelRecord(Base):
    """模型记录表"""
    __tablename__ = "model_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False, comment="模型名称")
    architecture = Column(SQLEnum(ModelArchitecture), nullable=False, comment="模型架构")
    parameters = Column(String(50), nullable=False, comment="参数量，如 7B, 13B")
    source = Column(SQLEnum(ModelSource), nullable=False, comment="模型来源")
    status = Column(SQLEnum(ModelStatus), default=ModelStatus.IMPORTING, comment="模型状态")
    size = Column(BigInteger, nullable=True, comment="模型大小(字节)")
    size_display = Column(String(50), nullable=True, comment="模型大小显示，如 14.2 GB")

    # 导入信息
    repo_url = Column(String(500), nullable=True, comment="HuggingFace 仓库 URL")
    version = Column(String(100), nullable=True, comment="版本号")
    alias = Column(String(255), nullable=True, comment="别名")
    private_url = Column(String(500), nullable=True, comment="私有仓库 URL")
    file_path = Column(String(500), nullable=True, comment="本地文件路径")

    # 元数据
    description = Column(String(1000), nullable=True, comment="模型描述")
    tags = Column(String(500), nullable=True, comment="标签，逗号分隔")

    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False, comment="更新时间")

    def to_dict(self):
        """转换为字典"""
        return {
            "key": str(self.id),
            "id": self.id,
            "name": self.name,
            "architecture": self.architecture.value if isinstance(self.architecture, ModelArchitecture) else self.architecture,
            "parameters": self.parameters,
            "source": self.source.value if isinstance(self.source, ModelSource) else self.source,
            "status": self.status.value if isinstance(self.status, ModelStatus) else self.status,
            "size": self.size,
            "sizeDisplay": self.size_display,
            "repoUrl": self.repo_url,
            "version": self.version,
            "alias": self.alias,
            "privateUrl": self.private_url,
            "filePath": self.file_path,
            "description": self.description,
            "tags": self.tags.split(",") if self.tags else [],
            "createdAt": self.created_at.strftime("%Y-%m-%d %H:%M") if self.created_at else None,
            "updatedAt": self.updated_at.strftime("%Y-%m-%d %H:%M") if self.updated_at else None,
        }

    def __repr__(self):
        return f"<ModelRecord(id={self.id}, name={self.name}, architecture={self.architecture})>"


class LeaderboardModelRecord(Base):
    """排行榜模型记录表"""
    __tablename__ = "leaderboard_models"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False, unique=True, comment="模型名称")
    parameters = Column(String(50), nullable=False, comment="参数量")
    strategy = Column(String(100), nullable=False, comment="融合策略")

    # 能力得分
    math_score = Column(Float, default=0.0, comment="数学能力得分")
    code_score = Column(Float, default=0.0, comment="代码能力得分")
    reasoning_score = Column(Float, default=0.0, comment="推理能力得分")
    preference_score = Column(Float, default=0.0, comment="偏好对齐得分")
    overall_score = Column(Float, default=0.0, comment="综合得分")
    efficiency = Column(Float, default=0.0, comment="效率指标")

    # 详细评估得分 (JSON格式存储)
    detailed_scores = Column(Text, nullable=True, comment="详细评估得分JSON")

    # 元数据
    creator = Column(String(100), nullable=False, comment="创建者")
    fusion_task_id = Column(Integer, nullable=True, comment="关联融合任务ID")
    model_path = Column(String(500), nullable=True, comment="模型路径")
    config_path = Column(String(500), nullable=True, comment="配置路径")

    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def to_dict(self):
        """转换为字典"""
        detailed = json.loads(self.detailed_scores) if self.detailed_scores else {}
        return {
            "key": str(self.id),
            "id": self.id,
            "name": self.name,
            "parameters": self.parameters,
            "strategy": self.strategy,
            "mathScore": self.math_score,
            "codeScore": self.code_score,
            "reasoningScore": self.reasoning_score,
            "preferenceScore": self.preference_score,
            "overallScore": self.overall_score,
            "efficiency": self.efficiency,
            "creator": self.creator,
            "fusionTaskId": self.fusion_task_id,
            "modelPath": self.model_path,
            "configPath": self.config_path,
            "createdAt": self.created_at.strftime("%Y-%m-%d") if self.created_at else None,
            "updatedAt": self.updated_at.strftime("%Y-%m-%d %H:%M") if self.updated_at else None,
            **detailed,
        }


class FusionTaskStatus(str, enum.Enum):
    """融合任务状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class FusionStrategy(str, enum.Enum):
    """融合策略枚举"""
    UNIFIED = "unified"
    PAIRWISE = "pairwise"


class FusionTaskRecord(Base):
    """融合任务记录表"""
    __tablename__ = "fusion_tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_name = Column(String(255), nullable=False, unique=True, comment="任务名称")

    # 模型配置
    pivot_model_id = Column(Integer, nullable=False, comment="Pivot模型ID")
    pivot_model_name = Column(String(255), nullable=False, comment="Pivot模型名称")
    source_models = Column(Text, nullable=False, comment="源模型配置(JSON)")

    # 融合配置
    fusion_strategy = Column(SQLEnum(FusionStrategy), nullable=False, comment="融合策略")
    dataset_id = Column(String(255), nullable=False, comment="数据集ID")
    dataset_name = Column(String(255), nullable=False, comment="数据集名称")

    # 融合参数(存储为JSON)
    parameters = Column(Text, nullable=False, comment="融合参数(JSON)")

    # 任务状态
    status = Column(SQLEnum(FusionTaskStatus), default=FusionTaskStatus.PENDING, comment="任务状态")
    progress = Column(Float, default=0.0, comment="进度百分比")

    # MLflow相关
    mlflow_run_id = Column(String(255), nullable=True, comment="MLflow运行ID")
    mlflow_experiment_id = Column(String(255), nullable=True, comment="MLflow实验ID")

    # 结果
    output_model_path = Column(String(500), nullable=True, comment="输出模型路径")
    metrics = Column(Text, nullable=True, comment="评估指标(JSON)")
    logs = Column(Text, nullable=True, comment="任务日志")
    error_message = Column(Text, nullable=True, comment="错误信息")

    # 资源需求
    gpu_config = Column(String(255), default="4x A100 (80GB)", comment="GPU配置")
    estimated_duration = Column(String(100), default="8-12 hours", comment="预计时长")
    storage_required = Column(String(100), default="60 GB", comment="存储需求")

    # Worker分配
    worker_id = Column(Integer, nullable=True, comment="分配的Worker节点ID")

    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False, comment="更新时间")
    started_at = Column(DateTime, nullable=True, comment="开始时间")
    completed_at = Column(DateTime, nullable=True, comment="完成时间")

    def to_dict(self):
        """转换为字典"""
        return {
            "id": self.id,
            "task_name": self.task_name,
            "pivot_model_id": self.pivot_model_id,
            "pivot_model_name": self.pivot_model_name,
            "source_models": json.loads(self.source_models) if self.source_models else [],
            "fusion_strategy": self.fusion_strategy.value if isinstance(self.fusion_strategy, FusionStrategy) else self.fusion_strategy,
            "dataset_id": self.dataset_id,
            "dataset_name": self.dataset_name,
            "parameters": json.loads(self.parameters) if self.parameters else {},
            "status": self.status.value if isinstance(self.status, FusionTaskStatus) else self.status,
            "progress": self.progress,
            "mlflow_run_id": self.mlflow_run_id,
            "mlflow_experiment_id": self.mlflow_experiment_id,
            "output_model_path": self.output_model_path,
            "metrics": json.loads(self.metrics) if self.metrics else {},
            "logs": self.logs,
            "error_message": self.error_message,
            "gpu_config": self.gpu_config,
            "estimated_duration": self.estimated_duration,
            "storage_required": self.storage_required,
            "worker_id": self.worker_id,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
            "updated_at": self.updated_at.strftime("%Y-%m-%d %H:%M:%S") if self.updated_at else None,
            "started_at": self.started_at.strftime("%Y-%m-%d %H:%M:%S") if self.started_at else None,
            "completed_at": self.completed_at.strftime("%Y-%m-%d %H:%M:%S") if self.completed_at else None,
        }

    def __repr__(self):
        return f"<FusionTaskRecord(id={self.id}, task_name={self.task_name}, status={self.status})>"


class FPOTaskStatus(str, enum.Enum):
    """FPO任务状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ReferenceMode(str, enum.Enum):
    """参考模型构建方式"""
    AUTO = "auto"
    MANUAL = "manual"


class PreferenceDatasetType(str, enum.Enum):
    """偏好数据集类型"""
    ULTRAFEEDBACK = "ultrafeedback"
    MATH_PREFERENCE = "math-preference"
    CODE_PREFERENCE = "code-preference"
    AUTO_GENERATE = "auto-generate"
    CUSTOM = "custom"


class FPOTaskRecord(Base):
    """InfiFPO偏好优化任务记录表"""
    __tablename__ = "fpo_tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_name = Column(String(255), nullable=False, unique=True, comment="任务名称")

    # SFT模型配置
    sft_model_id = Column(Integer, nullable=False, comment="SFT模型ID")
    sft_model_name = Column(String(255), nullable=False, comment="SFT模型名称")

    # 参考模型配置
    reference_mode = Column(SQLEnum(ReferenceMode), nullable=False, comment="参考模型构建方式")
    reference_model_config = Column(Text, nullable=True, comment="参考模型配置JSON")

    # 偏好数据集配置
    preference_dataset = Column(SQLEnum(PreferenceDatasetType), nullable=False, comment="偏好数据集类型")
    dataset_name = Column(String(255), nullable=False, comment="数据集名称")
    dataset_size = Column(String(50), nullable=True, comment="数据集大小")
    custom_dataset_path = Column(String(500), nullable=True, comment="自定义数据集路径")

    # 优化参数 (JSON格式存储)
    parameters = Column(Text, nullable=False, comment="优化参数JSON")

    # 任务状态
    status = Column(SQLEnum(FPOTaskStatus), default=FPOTaskStatus.PENDING, comment="任务状态")
    progress = Column(Float, default=0.0, comment="进度百分比")
    error_message = Column(Text, nullable=True, comment="错误信息")

    # MLflow集成
    mlflow_run_id = Column(String(255), nullable=True, comment="MLflow运行ID")
    mlflow_experiment_id = Column(String(255), nullable=True, comment="MLflow实验ID")

    # 输出模型
    output_model_name = Column(String(255), nullable=True, comment="输出模型名称")
    output_model_path = Column(String(500), nullable=True, comment="输出模型路径")

    # 评估指标 (JSON格式)
    metrics = Column(Text, nullable=True, comment="评估指标JSON")

    # 预期效果 (JSON格式)
    expected_improvement = Column(Text, nullable=True, comment="预期效果JSON")

    # 资源配置
    gpu_config = Column(String(100), default="2x A100", comment="GPU配置")
    estimated_duration = Column(String(50), default="3-5 hours", comment="预计耗时")

    # Worker分配
    worker_id = Column(Integer, nullable=True, comment="分配的Worker节点ID")

    # 日志
    logs = Column(Text, default="", comment="任务日志")

    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False, comment="更新时间")
    started_at = Column(DateTime, nullable=True, comment="开始时间")
    completed_at = Column(DateTime, nullable=True, comment="完成时间")

    def to_dict(self):
        """转换为字典"""
        return {
            "id": self.id,
            "task_name": self.task_name,
            "sft_model_id": self.sft_model_id,
            "sft_model_name": self.sft_model_name,
            "reference_mode": self.reference_mode.value if isinstance(self.reference_mode, ReferenceMode) else self.reference_mode,
            "reference_model_config": json.loads(self.reference_model_config) if self.reference_model_config else None,
            "preference_dataset": self.preference_dataset.value if isinstance(self.preference_dataset, PreferenceDatasetType) else self.preference_dataset,
            "dataset_name": self.dataset_name,
            "dataset_size": self.dataset_size,
            "custom_dataset_path": self.custom_dataset_path,
            "parameters": json.loads(self.parameters) if self.parameters else {},
            "status": self.status.value if isinstance(self.status, FPOTaskStatus) else self.status,
            "progress": self.progress,
            "error_message": self.error_message,
            "mlflow_run_id": self.mlflow_run_id,
            "mlflow_experiment_id": self.mlflow_experiment_id,
            "output_model_name": self.output_model_name,
            "output_model_path": self.output_model_path,
            "metrics": json.loads(self.metrics) if self.metrics else {},
            "expected_improvement": json.loads(self.expected_improvement) if self.expected_improvement else {},
            "gpu_config": self.gpu_config,
            "estimated_duration": self.estimated_duration,
            "worker_id": self.worker_id,
            "logs": self.logs,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
            "updated_at": self.updated_at.strftime("%Y-%m-%d %H:%M:%S") if self.updated_at else None,
            "started_at": self.started_at.strftime("%Y-%m-%d %H:%M:%S") if self.started_at else None,
            "completed_at": self.completed_at.strftime("%Y-%m-%d %H:%M:%S") if self.completed_at else None,
        }

    def __repr__(self):
        return f"<FPOTaskRecord(id={self.id}, task_name={self.task_name}, status={self.status})>"


class MergeTaskStatus(str, enum.Enum):
    """MergeKit任务状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class MergeMethod(str, enum.Enum):
    """融合方法枚举"""
    SLERP = "slerp"
    TIES = "ties"
    TASK_ARITHMETIC = "task-arithmetic"
    DARE = "dare"
    LINEAR = "linear"


class MergeStrategy(str, enum.Enum):
    """合并策略枚举"""
    SUM = "sum"
    MEAN = "mean"


class MergeTaskRecord(Base):
    """MergeKit融合任务记录表"""
    __tablename__ = "merge_tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_name = Column(String(255), nullable=False, unique=True, comment="任务名称")

    # 选中的模型列表 (JSON格式)
    selected_models = Column(Text, nullable=False, comment="选中模型列表JSON")

    # 融合方法和参数
    merge_method = Column(SQLEnum(MergeMethod), nullable=False, comment="融合方法")
    parameters = Column(Text, nullable=False, comment="融合参数JSON")

    # 输出配置
    output_model_name = Column(String(255), nullable=False, comment="输出模型名称")
    output_model_path = Column(String(500), nullable=True, comment="输出模型路径")

    # 任务状态
    status = Column(SQLEnum(MergeTaskStatus), default=MergeTaskStatus.PENDING, comment="任务状态")
    progress = Column(Float, default=0.0, comment="进度百分比")
    error_message = Column(Text, nullable=True, comment="错误信息")

    # MLflow集成
    mlflow_run_id = Column(String(255), nullable=True, comment="MLflow运行ID")
    mlflow_experiment_id = Column(String(255), nullable=True, comment="MLflow实验ID")

    # 资源预估
    gpu_required = Column(String(100), default="1x A100 (40GB)", comment="GPU需求")
    estimated_duration = Column(String(50), default="15-20 minutes", comment="预计耗时")
    estimated_size = Column(String(50), default="14.2 GB", comment="预计大小")

    # Worker分配
    worker_id = Column(Integer, nullable=True, comment="分配的Worker节点ID")

    # 日志
    logs = Column(Text, default="", comment="任务日志")

    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False, comment="更新时间")
    started_at = Column(DateTime, nullable=True, comment="开始时间")
    completed_at = Column(DateTime, nullable=True, comment="完成时间")

    def to_dict(self):
        """转换为字典"""
        return {
            "id": self.id,
            "task_name": self.task_name,
            "selected_models": json.loads(self.selected_models) if self.selected_models else [],
            "merge_method": self.merge_method.value if isinstance(self.merge_method, MergeMethod) else self.merge_method,
            "parameters": json.loads(self.parameters) if self.parameters else {},
            "output_model_name": self.output_model_name,
            "output_model_path": self.output_model_path,
            "status": self.status.value if isinstance(self.status, MergeTaskStatus) else self.status,
            "progress": self.progress,
            "error_message": self.error_message,
            "mlflow_run_id": self.mlflow_run_id,
            "mlflow_experiment_id": self.mlflow_experiment_id,
            "gpu_required": self.gpu_required,
            "estimated_duration": self.estimated_duration,
            "estimated_size": self.estimated_size,
            "worker_id": self.worker_id,
            "logs": self.logs,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
            "updated_at": self.updated_at.strftime("%Y-%m-%d %H:%M:%S") if self.updated_at else None,
            "started_at": self.started_at.strftime("%Y-%m-%d %H:%M:%S") if self.started_at else None,
            "completed_at": self.completed_at.strftime("%Y-%m-%d %H:%M:%S") if self.completed_at else None,
        }

    def __repr__(self):
        return f"<MergeTaskRecord(id={self.id}, task_name={self.task_name}, status={self.status})>"


class EvaluationTaskStatus(str, enum.Enum):
    """评估任务状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class EvaluationMode(str, enum.Enum):
    """评估模式枚举"""
    FULL = "full"  # 全量评估
    FAST = "fast"  # 快速评估 (10% 采样)


class EvaluationTaskRecord(Base):
    """评估任务记录表"""
    __tablename__ = "evaluation_tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_name = Column(String(255), nullable=False, unique=True, comment="任务名称")

    # 模型信息
    model_id = Column(Integer, nullable=False, comment="模型ID")
    model_name = Column(String(255), nullable=False, comment="模型名称")

    # 评估配置
    selected_dimensions = Column(Text, nullable=False, comment="选择的评估维度(JSON数组)")
    eval_mode = Column(SQLEnum(EvaluationMode), default=EvaluationMode.FULL, comment="评估模式")
    gpu_config = Column(String(100), default="1x A100 (40GB)", comment="GPU配置")

    # 任务状态
    status = Column(SQLEnum(EvaluationTaskStatus), default=EvaluationTaskStatus.PENDING, comment="任务状态")
    progress = Column(Float, default=0.0, comment="进度百分比")

    # MLflow集成
    mlflow_run_id = Column(String(255), nullable=True, comment="MLflow运行ID")
    mlflow_experiment_id = Column(String(255), nullable=True, comment="MLflow实验ID")

    # 评估结果
    results = Column(Text, nullable=True, comment="评估结果(JSON)")
    overall_score = Column(Float, nullable=True, comment="综合得分")

    # 日志和错误
    logs = Column(Text, default="", comment="任务日志")
    error_message = Column(Text, nullable=True, comment="错误信息")

    # 资源预估
    estimated_duration = Column(String(50), nullable=True, comment="预计耗时")

    # Worker分配
    worker_id = Column(Integer, nullable=True, comment="分配的Worker节点ID")

    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False, comment="更新时间")
    started_at = Column(DateTime, nullable=True, comment="开始时间")
    completed_at = Column(DateTime, nullable=True, comment="完成时间")

    def to_dict(self):
        """转换为字典"""
        return {
            "id": self.id,
            "task_name": self.task_name,
            "model_id": self.model_id,
            "model_name": self.model_name,
            "selected_dimensions": json.loads(self.selected_dimensions) if self.selected_dimensions else [],
            "eval_mode": self.eval_mode.value if isinstance(self.eval_mode, EvaluationMode) else self.eval_mode,
            "gpu_config": self.gpu_config,
            "status": self.status.value if isinstance(self.status, EvaluationTaskStatus) else self.status,
            "progress": self.progress,
            "mlflow_run_id": self.mlflow_run_id,
            "mlflow_experiment_id": self.mlflow_experiment_id,
            "results": json.loads(self.results) if self.results else None,
            "overall_score": self.overall_score,
            "logs": self.logs,
            "error_message": self.error_message,
            "estimated_duration": self.estimated_duration,
            "worker_id": self.worker_id,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
            "updated_at": self.updated_at.strftime("%Y-%m-%d %H:%M:%S") if self.updated_at else None,
            "started_at": self.started_at.strftime("%Y-%m-%d %H:%M:%S") if self.started_at else None,
            "completed_at": self.completed_at.strftime("%Y-%m-%d %H:%M:%S") if self.completed_at else None,
        }

    def __repr__(self):
        return f"<EvaluationTaskRecord(id={self.id}, task_name={self.task_name}, status={self.status})>"


class WorkerNodeStatus(str, enum.Enum):
    """Worker节点状态枚举"""
    ONLINE = "online"
    OFFLINE = "offline"
    BUSY = "busy"
    MAINTENANCE = "maintenance"
    ERROR = "error"


class WorkerNodeRecord(Base):
    """GPU Worker节点记录表"""
    __tablename__ = "worker_nodes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    node_name = Column(String(255), nullable=False, unique=True, comment="节点名称")
    host_ip = Column(String(100), nullable=False, comment="主机IP地址")
    port = Column(Integer, nullable=False, comment="服务端口")

    # GPU信息
    gpu_count = Column(Integer, nullable=False, comment="GPU数量")
    gpus_info = Column(Text, nullable=False, comment="GPU详细信息(JSON)")

    # 系统资源
    resources_info = Column(Text, nullable=False, comment="系统资源信息(JSON)")

    # 节点状态
    status = Column(SQLEnum(WorkerNodeStatus), default=WorkerNodeStatus.ONLINE, comment="节点状态")
    location = Column(String(255), nullable=True, comment="物理位置或数据中心")
    tags = Column(String(500), nullable=True, comment="标签，逗号分隔")

    # 容量和限制
    max_concurrent_tasks = Column(Integer, default=2, comment="最大并发任务数")
    current_tasks = Column(Integer, default=0, comment="当前运行任务数")

    # 版本和元数据
    version = Column(String(50), nullable=True, comment="Worker客户端版本")
    worker_metadata = Column(Text, nullable=True, comment="元数据(JSON)")

    # 时间戳
    last_heartbeat = Column(DateTime, nullable=True, comment="最后心跳时间")
    registered_at = Column(DateTime, default=datetime.utcnow, nullable=False, comment="注册时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False, comment="更新时间")

    def to_dict(self):
        """转换为字典"""
        return {
            "id": self.id,
            "node_name": self.node_name,
            "host_ip": self.host_ip,
            "port": self.port,
            "gpu_count": self.gpu_count,
            "gpus_info": json.loads(self.gpus_info) if self.gpus_info else [],
            "resources_info": json.loads(self.resources_info) if self.resources_info else {},
            "status": self.status.value if isinstance(self.status, WorkerNodeStatus) else self.status,
            "location": self.location,
            "tags": self.tags.split(",") if self.tags else [],
            "max_concurrent_tasks": self.max_concurrent_tasks,
            "current_tasks": self.current_tasks,
            "version": self.version,
            "metadata": json.loads(self.worker_metadata) if self.worker_metadata else {},
            "last_heartbeat": self.last_heartbeat.strftime("%Y-%m-%d %H:%M:%S") if self.last_heartbeat else None,
            "registered_at": self.registered_at.strftime("%Y-%m-%d %H:%M:%S") if self.registered_at else None,
            "updated_at": self.updated_at.strftime("%Y-%m-%d %H:%M:%S") if self.updated_at else None,
        }

    def __repr__(self):
        return f"<WorkerNodeRecord(id={self.id}, node_name={self.node_name}, status={self.status})>"


# ==================== 用户认证模型 ====================

class UserRole(str, enum.Enum):
    """用户角色"""
    ADMIN = "admin"
    USER = "user"
    GUEST = "guest"


class UserRecord(Base):
    """用户表"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=False, index=True, comment="邮箱地址")
    username = Column(String(100), unique=True, nullable=False, index=True, comment="用户名")
    password_hash = Column(String(255), nullable=False, comment="密码哈希")
    
    # 用户信息
    full_name = Column(String(100), nullable=True, comment="全名")
    avatar_url = Column(String(500), nullable=True, comment="头像URL")
    role = Column(SQLEnum(UserRole), default=UserRole.USER, nullable=False, comment="用户角色")
    
    # 账户状态
    is_active = Column(Boolean, default=True, nullable=False, comment="账户是否激活")
    is_verified = Column(Boolean, default=False, nullable=False, comment="邮箱是否验证")
    
    # 密码重置
    reset_token = Column(String(255), nullable=True, comment="密码重置令牌")
    reset_token_expires = Column(DateTime, nullable=True, comment="重置令牌过期时间")
    
    # 时间戳
    last_login = Column(DateTime, nullable=True, comment="最后登录时间")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False, comment="更新时间")

    def to_dict(self):
        """转换为字典（不包含敏感信息）"""
        return {
            "id": self.id,
            "email": self.email,
            "username": self.username,
            "full_name": self.full_name,
            "avatar_url": self.avatar_url,
            "role": self.role.value if isinstance(self.role, UserRole) else self.role,
            "is_active": self.is_active,
            "is_verified": self.is_verified,
            "last_login": self.last_login.strftime("%Y-%m-%d %H:%M:%S") if self.last_login else None,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
        }

    def __repr__(self):
        return f"<UserRecord(id={self.id}, email={self.email}, role={self.role})>"


class RefreshTokenRecord(Base):
    """刷新令牌表"""
    __tablename__ = "refresh_tokens"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token = Column(String(500), unique=True, nullable=False, index=True, comment="刷新令牌")
    expires_at = Column(DateTime, nullable=False, comment="过期时间")
    is_revoked = Column(Boolean, default=False, nullable=False, comment="是否已撤销")
    
    # 客户端信息
    user_agent = Column(String(500), nullable=True, comment="客户端标识")
    ip_address = Column(String(50), nullable=True, comment="IP地址")
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, comment="创建时间")

    def __repr__(self):
        return f"<RefreshTokenRecord(id={self.id}, user_id={self.user_id})>"
