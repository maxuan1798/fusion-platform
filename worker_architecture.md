# Fusion Platform Worker Server/Client 架构

## 架构概述

Fusion Platform采用分布式Server/Client架构，支持多种AI任务在worker节点上并行执行，并生成可交付的产品输出。

```mermaid
graph TB
    %% 外部系统和用户
    User[End User]
    HF[HuggingFace Hub]
    MS[ModelScope]

    %% 产品输出层
    subgraph ProductLayer [产品输出层 - 可交付成果]
        subgraph ModelOutputs [模型输出]
            FusedModels[融合模型<br/>.safetensors/.bin]
            MergedModels[合并模型<br/>.safetensors/.bin]
            OptimizedModels[优化模型<br/>.safetensors/.bin]
            ModelRegistry[模型注册表<br/>版本管理]
        end

        subgraph EvaluationOutputs [评估输出]
            EvalReports[评估报告<br/>JSON/PDF]
            Leaderboard[排行榜<br/>性能对比]
            Metrics[性能指标<br/>Accuracy/Loss等]
            Visualizations[可视化图表<br/>性能趋势]
        end

        subgraph ArtifactOutputs [产出物输出]
            ModelFiles[模型文件<br/>完整模型包]
            ConfigFiles[配置文件<br/>训练/合并配置]
            LogFiles[日志文件<br/>执行过程记录]
            Checkpoints[检查点<br/>训练中间结果]
        end

        subgraph DeliveryMechanisms [交付机制]
            DownloadAPI[下载API<br/>模型文件下载]
            PushToHF[推送到HuggingFace<br/>模型发布]
            ModelDeploy[模型部署<br/>推理服务]
            ExportFormats[导出格式<br/>ONNX/TensorRT]
        end
    end

    %% 前端层
    subgraph FrontendLayer [前端层 - Next.js]
        UI[UI组件<br/>Ant Design]
        Pages[页面<br/>Dashboard, Models, Fusion等]
        APIClient[API客户端<br/>HTTP请求]
        subgraph UserInterface [用户界面]
            ModelBrowser[模型浏览器<br/>搜索/预览]
            TaskMonitor[任务监控<br/>实时进度]
            ResultViewer[结果查看器<br/>可视化展示]
            DownloadManager[下载管理器<br/>文件下载]
        end
    end

    %% 后端服务器层
    subgraph ServerLayer [后端服务器层 - Flask]
        subgraph APILayer [API层]
            Routes[API路由<br/>Models, Fusion, Workers等]
            WorkerAPI[Worker API<br/>任务分发/状态管理]
            DownloadAPI[下载API<br/>文件服务]
            ModelAPI[模型API<br/>模型管理]
        end

        subgraph ApplicationLayer [应用层]
            ModelService[ModelService<br/>模型管理]
            FusionService[FusionService<br/>模型融合]
            MergeService[MergeKitService<br/>模型合并]
            WorkerService[WorkerService<br/>工作节点管理]
            EvalService[EvaluationService<br/>模型评估]
            OutputService[OutputService<br/>输出管理]
        end

        subgraph TaskManagementLayer [任务管理层]
            TaskQueue[任务队列<br/>Pending/Running/Completed]
            TaskScheduler[任务调度器<br/>负载均衡]
            WorkerSelector[Worker选择器<br/>资源匹配]
        end

        subgraph DomainLayer [领域层]
            ModelEntity[Model实体]
            FusionTask[FusionTask实体]
            MergeTask[MergeTask实体]
            FPOTask[FPOTask实体]
            EvalTask[EvaluationTask实体]
            WorkerEntity[WorkerNode实体]
            OutputEntity[Output实体<br/>产品定义]
        end

        subgraph InfrastructureLayer [基础设施层]
            TaskRepos[任务仓储<br/>Fusion/Merge/FPO/Eval]
            WorkerRepo[Worker仓储<br/>节点状态管理]
            OutputRepo[输出仓储<br/>产品管理]
            FileStorage[文件存储<br/>模型/日志文件]
            DB[(数据库<br/>SQLite)]
        end
    end

    %% Worker客户端层
    subgraph WorkerClientLayer [Worker客户端层 - 异构节点集群]
        subgraph CPUNode [CPU节点 - Mac mini等]
            CPUWorker[Worker主程序<br/>CPU节点]
            CPUExecutor[TaskExecutor<br/>CPU任务执行器]
            subgraph CPUTaskExecutors [CPU任务执行器]
                CPUFusionExec[FusionExecutor<br/>轻量融合]
                CPUMergeExec[MergeExecutor<br/>模型合并]
                CPUEvalExec[EvalExecutor<br/>CPU评估]
            end
            CPUResources[CPU资源<br/>多核并行]
            subgraph CPUOutputGen [CPU输出生成]
                CPUModelGen[模型生成<br/>CPU优化]
                CPUEvalGen[评估生成<br/>CPU指标]
            end
        end

        subgraph EntryGPUNode [入门GPU节点 - RTX 3060/4060等]
            EntryGPUWorker[Worker主程序<br/>入门GPU]
            EntryGPUExecutor[TaskExecutor<br/>GPU任务执行器]
            subgraph EntryGPUTaskExecutors [入门GPU执行器]
                EntryFusionExec[FusionExecutor<br/>中小模型融合]
                EntryMergeExec[MergeExecutor<br/>模型合并]
                EntryFPOExec[FPOExecutor<br/>偏好优化]
                EntryEvalExec[EvalExecutor<br/>GPU评估]
            end
            EntryGPUResources[GPU资源<br/>8-12GB VRAM]
            subgraph EntryGPUOutputGen [入门GPU输出生成]
                EntryModelGen[模型生成<br/>中小模型]
                EntryEvalGen[评估生成<br/>GPU指标]
            end
        end

        subgraph MidGPUNode [中端GPU节点 - RTX 4090/A6000等]
            MidGPUWorker[Worker主程序<br/>中端GPU]
            MidGPUExecutor[TaskExecutor<br/>高性能执行器]
            subgraph MidGPUTaskExecutors [中端GPU执行器]
                MidFusionExec[FusionExecutor<br/>大模型融合]
                MidMergeExec[MergeExecutor<br/>复杂合并]
                MidFPOExec[FPOExecutor<br/>深度优化]
                MidEvalExec[EvalExecutor<br/>全面评估]
            end
            MidGPUResources[GPU资源<br/>24-48GB VRAM]
            subgraph MidGPUOutputGen [中端GPU输出生成]
                MidModelGen[模型生成<br/>大模型]
                MidEvalGen[评估生成<br/>深度指标]
            end
        end

        subgraph HighGPUNode [高端GPU节点 - H100/A100等]
            HighGPUWorker[Worker主程序<br/>高端GPU]
            HighGPUExecutor[TaskExecutor<br/>企业级执行器]
            subgraph HighGPUTaskExecutors [高端GPU执行器]
                HighFusionExec[FusionExecutor<br/>超大规模融合]
                HighMergeExec[MergeExecutor<br/>多模型合并]
                HighFPOExec[FPOExecutor<br/>企业级优化]
                HighEvalExec[EvalExecutor<br/>基准测试]
            end
            HighGPUResources[GPU资源<br/>80GB+ VRAM]
            subgraph HighGPUOutputGen [高端GPU输出生成]
                HighModelGen[模型生成<br/>企业级模型]
                HighEvalGen[评估生成<br/>基准报告]
            end
        end
    end

    %% 通信协议
    subgraph CommunicationProtocol [通信协议]
        HTTP[HTTP REST API<br/>任务分发/状态同步]
        Heartbeat[心跳机制<br/>健康检查]
        TaskPolling[任务轮询<br/>主动拉取]
        FileTransfer[文件传输<br/>模型/结果上传]
    end

    %% 数据流
    User --> Pages
    Pages --> APIClient
    APIClient --> Routes

    Routes --> ModelService
    Routes --> FusionService
    Routes --> MergeService
    Routes --> WorkerService
    Routes --> EvalService
    Routes --> OutputService

    %% 任务创建流程
    FusionService --> TaskQueue
    MergeService --> TaskQueue
    EvalService --> TaskQueue

    TaskQueue --> TaskScheduler
    TaskScheduler --> WorkerSelector
    WorkerSelector --> WorkerService

    %% Worker注册和心跳
    WorkerService --> WorkerRepo
    CPUWorker -.->|注册/心跳| WorkerService
    EntryGPUWorker -.->|注册/心跳| WorkerService
    MidGPUWorker -.->|注册/心跳| WorkerService
    HighGPUWorker -.->|注册/心跳| WorkerService

    %% 智能任务分发和执行
    WorkerService -.->|轻量任务| CPUWorker
    WorkerService -.->|中小模型任务| EntryGPUWorker
    WorkerService -.->|大模型任务| MidGPUWorker
    WorkerService -.->|企业级任务| HighGPUWorker

    CPUWorker --> CPUExecutor
    CPUExecutor --> CPUTaskExecutors
    CPUTaskExecutors --> CPUResources
    CPUTaskExecutors --> CPUOutputGen

    EntryGPUWorker --> EntryGPUExecutor
    EntryGPUExecutor --> EntryGPUTaskExecutors
    EntryGPUTaskExecutors --> EntryGPUResources
    EntryGPUTaskExecutors --> EntryGPUOutputGen

    MidGPUWorker --> MidGPUExecutor
    MidGPUExecutor --> MidGPUTaskExecutors
    MidGPUTaskExecutors --> MidGPUResources
    MidGPUTaskExecutors --> MidGPUOutputGen

    HighGPUWorker --> HighGPUExecutor
    HighGPUExecutor --> HighGPUTaskExecutors
    HighGPUTaskExecutors --> HighGPUResources
    HighGPUTaskExecutors --> HighGPUOutputGen

    %% 任务结果和输出返回
    CPUWorker -.->|CPU结果| WorkerService
    EntryGPUWorker -.->|入门GPU结果| WorkerService
    MidGPUWorker -.->|中端GPU结果| WorkerService
    HighGPUWorker -.->|高端GPU结果| WorkerService

    CPUOutputGen -.->|CPU输出| FileStorage
    EntryGPUOutputGen -.->|入门GPU输出| FileStorage
    MidGPUOutputGen -.->|中端GPU输出| FileStorage
    HighGPUOutputGen -.->|高端GPU输出| FileStorage

    WorkerService --> TaskRepos
    TaskRepos --> DB
    OutputService --> OutputRepo
    OutputRepo --> DB
    FileStorage --> OutputRepo

    %% 产品输出到用户
    OutputService --> ModelOutputs
    OutputService --> EvaluationOutputs
    OutputService --> ArtifactOutputs
    OutputService --> DeliveryMechanisms

    DeliveryMechanisms --> UserInterface
    ModelOutputs --> UserInterface
    EvaluationOutputs --> UserInterface
    ArtifactOutputs --> UserInterface

    %% 外部系统集成
    HF --> ModelService
    MS --> ModelService
    PushToHF --> HF

    %% 样式定义
    classDef product fill:#e8f5e8,stroke:#1b5e20,stroke-width:2px
    classDef frontend fill:#e1f5fe,stroke:#01579b,stroke-width:2px
    classDef server fill:#f3e5f5,stroke:#4a148c,stroke-width:2px
    classDef worker fill:#fff8e1,stroke:#ff6f00,stroke-width:2px
    classDef communication fill:#e8f5e8,stroke:#1b5e20,stroke-width:2px
    classDef external fill:#f5f5f5,stroke:#9e9e9e,stroke-width:2px
    classDef api fill:#e8f5e8,stroke:#1b5e20,stroke-width:2px
    classDef application fill:#fff3e0,stroke:#e65100,stroke-width:2px
    classDef task fill:#fce4ec,stroke:#880e4f,stroke-width:2px
    classDef domain fill:#fce4ec,stroke:#880e4f,stroke-width:2px
    classDef infrastructure fill:#e0f2f1,stroke:#004d40,stroke-width:2px

    class ProductLayer product
    class FrontendLayer frontend
    class ServerLayer server
    class WorkerClientLayer worker
    class CommunicationProtocol communication
    class HF,MS,User,DB external
    class APILayer api
    class ApplicationLayer application
    class TaskManagementLayer task
    class DomainLayer domain
    class InfrastructureLayer infrastructure
```

## Worker Server/Client 架构详解

### 1. 核心组件

#### **Server端 (后端服务器)**
- **WorkerService**: 工作节点管理，包括注册、心跳、状态监控
- **任务调度器**: 基于智能负载均衡算法分配任务到合适的worker节点
- **任务队列**: 管理pending/running/completed状态的任务
- **Worker选择器**: 根据硬件资源、当前负载、任务类型等条件选择最优worker

#### **Client端 (异构Worker节点集群)**

##### **CPU节点 (如Mac mini)**
- **硬件配置**: 多核CPU，大内存，无专用GPU
- **适用任务**:
  - 轻量级模型融合 (小模型)
  - 模型合并任务 (MergeKit)
  - CPU评估任务
  - 数据处理和预处理
- **优势**: 成本低，部署简单，适合测试和开发环境

##### **入门GPU节点 (RTX 3060/4060等)**
- **硬件配置**: 8-12GB VRAM，中等计算能力
- **适用任务**:
  - 中小模型融合 (7B-13B参数)
  - 模型合并任务
  - 偏好优化 (FPO)
  - GPU评估任务
- **优势**: 性价比高，适合个人用户和小团队

##### **中端GPU节点 (RTX 4090/A6000等)**
- **硬件配置**: 24-48GB VRAM，高性能计算
- **适用任务**:
  - 大模型融合 (13B-70B参数)
  - 复杂模型合并
  - 深度偏好优化
  - 全面模型评估
- **优势**: 性能强劲，适合专业用户和中等规模项目

##### **高端GPU节点 (H100/A100等)**
- **硬件配置**: 80GB+ VRAM，企业级计算能力
- **适用任务**:
  - 超大规模模型融合 (70B+参数)
  - 多模型复杂合并
  - 企业级优化任务
  - 基准测试和性能分析
- **优势**: 顶级性能，适合企业级应用和大规模生产环境

#### **通用组件**
- **Worker主程序**: 节点生命周期管理，注册到server，心跳维护
- **TaskExecutor**: 任务执行引擎，支持多种任务类型
- **任务执行器**: 具体的任务执行组件
  - FusionExecutor: 模型融合任务
  - MergeExecutor: 模型合并任务 (MergeKit)
  - FPOExecutor: InfiFPO偏好优化任务
  - EvalExecutor: 模型评估任务
- **资源管理**: 硬件资源检测和任务调度

### 2. 任务类型和执行模式

#### **支持的任务类型**
- **Fusion (模型融合)**: 多模型融合训练
- **Merge (模型合并)**: 使用MergeKit进行模型权重合并
- **FPO (偏好优化)**: InfiFPO算法进行模型偏好优化
- **Evaluation (模型评估)**: 多维度模型性能评估

#### **执行模式**
- **异步执行**: 所有任务在后台线程中执行
- **并行处理**: 支持多个任务同时在worker节点上运行
- **资源隔离**: 每个任务有独立的工作目录和资源
- **容错处理**: 任务失败自动重试和错误报告

### 3. 通信机制

#### **HTTP REST API**
- 任务分发: Server → Worker
- 状态同步: Worker → Server
- 心跳维护: Worker定期向Server发送健康状态

#### **任务轮询**
- Worker节点定期向Server拉取待执行任务
- 支持负载感知，避免过度分配

#### **心跳机制**
- 2分钟超时检测
- 自动标记离线节点
- 任务重新分配

### 4. 异构资源管理和智能调度

#### **硬件资源检测**
- **CPU节点**: 检测CPU核心数、内存大小、系统架构
- **GPU节点**: 检测GPU型号、VRAM大小、计算能力、CUDA版本
- **混合环境**: 支持CPU+GPU混合计算，自动选择最优执行路径

#### **智能任务调度**
- **模型大小匹配**: 根据模型参数规模自动选择合适节点
  - 小模型 (<7B): CPU节点或入门GPU
  - 中等模型 (7B-13B): 入门/中端GPU
  - 大模型 (13B-70B): 中端GPU
  - 超大模型 (>70B): 高端GPU
- **任务类型优化**:
  - 融合任务: 优先GPU节点，根据模型复杂度分配
  - 合并任务: CPU/GPU均可，根据模型大小选择
  - 评估任务: 根据评估复杂度选择合适硬件
  - 优化任务: 需要GPU加速，根据优化深度分配

#### **负载均衡策略**
- **基于硬件能力**: 考虑GPU VRAM、计算单元、内存带宽
- **实时负载监控**: 跟踪每个节点的当前任务数和资源使用率
- **成本优化**: 在满足性能要求的前提下优先使用成本更低的节点
- **故障转移**: 节点故障时自动重新分配任务到其他可用节点

#### **资源标签系统**
- **硬件标签**: cpu-only, gpu-entry, gpu-mid, gpu-high
- **能力标签**: small-models, medium-models, large-models, xlarge-models
- **地域标签**: local, cloud, edge
- **成本标签**: low-cost, standard, premium

### 5. 任务生命周期

```
任务创建 → 任务排队 → Worker选择 → 任务分发 → 任务执行 → 结果上报 → 状态更新
```

### 6. 容错和恢复

- **Worker故障检测**: 心跳超时自动标记离线
- **任务重分配**: 失败任务自动重新分配给其他worker
- **优雅关闭**: Worker支持优雅关闭和任务清理
- **状态持久化**: 所有任务状态持久化到数据库

这个架构支持大规模分布式AI任务执行，具有良好的可扩展性和容错能力。