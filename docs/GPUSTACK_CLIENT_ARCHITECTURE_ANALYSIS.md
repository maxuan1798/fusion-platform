# GPUStack Client 端架构深度分析

基于 GPUStack 源码的 Worker (Client) 端实现逻辑和架构分析。

## 📋 目录

1. [整体架构](#整体架构)
2. [核心组件](#核心组件)
3. [启动流程](#启动流程)
4. [状态收集机制](#状态收集机制)
5. [模型实例管理](#模型实例管理)
6. [推理后端集成](#推理后端集成)
7. [设计模式](#设计模式)
8. [关键实现细节](#关键实现细节)

---

## 🏗️ 整体架构

### 分层架构

```
┌──────────────────────────────────────────────────┐
│              Worker (Main Class)                  │
│  - 初始化管理器和收集器                          │
│  - 协调所有子组件                                 │
│  - 暴露 FastAPI 服务                             │
└────────────────┬─────────────────────────────────┘
                 │
    ┌────────────┼────────────────────┐
    │            │                    │
┌───▼───────┐ ┌─▼──────────┐ ┌───────▼────────┐
│ Worker    │ │  Worker     │ │ Status         │
│ Manager   │ │  Status     │ │ Collector      │
│           │ │  Collector  │ │                │
│- 注册     │ │- GPU检测    │ │- 收集状态      │
│- 心跳     │ │- 系统检测   │ │- 计算资源      │
└───────────┘ └─────────────┘ └────────────────┘
                 │
    ┌────────────┼────────────────────┐
    │            │                    │
┌───▼───────┐ ┌─▼──────────┐ ┌───────▼────────┐
│ Serve     │ │  Model File │ │ Runtime        │
│ Manager   │ │  Manager    │ │ Metrics        │
│           │ │             │ │ Aggregator     │
│- 启动推理 │ │- 下载模型   │ │- 收集指标      │
│- 健康检查 │ │- 缓存管理   │ │- 聚合数据      │
└───────────┘ └─────────────┘ └────────────────┘
     │
     ▼
┌──────────────────────────────────────┐
│      Inference Backends               │
│                                       │
│  ┌────────┐ ┌─────┐ ┌──────────┐   │
│  │llama-box│ │vLLM │ │Ascend    │   │
│  │(llama.cpp)│     │ │MindIE    │   │
│  └────────┘ └─────┘ └──────────┘   │
└──────────────────────────────────────┘
```

---

## 🧩 核心组件

### 1. Worker 主类 ([worker.py:38-285](file:///Users/kelly/Downloads/gpustack-main/gpustack/worker/worker.py#L38-L285))

**职责**:
- Worker 生命周期管理
- 协调所有子组件
- 暴露 Worker API 服务

**核心属性**:
```python
class Worker:
    _clientset: ClientSet              # HTTP 客户端,与 Server 通信
    _status_collector: WorkerStatusCollector  # 状态收集器
    _worker_manager: WorkerManager     # Worker 管理器
    _config: Config                    # 配置对象
    _worker_id: Optional[int]          # Worker ID (注册后获得)
    _worker_ip: Optional[str]          # Worker IP 地址
    _worker_ifname: Optional[str]      # 网络接口名称
```

**核心方法**:
- `__init__()`: 初始化所有管理器和收集器
- `_register()`: 注册到 Server 并获取 Worker ID
- `start_async()`: 异步启动 Worker
- `_serve_apis()`: 启动 FastAPI 服务暴露 API
- `_check_worker_ip_change()`: 检测 IP 变化

### 2. WorkerStatusCollector ([collector.py:25-232](file:///Users/kelly/Downloads/gpustack-main/gpustack/worker/collector.py#L25-L232))

**职责**:
- 收集 Worker 状态信息
- 检测 GPU 设备
- 收集系统信息
- 计算资源分配

**核心方法**:
```python
def collect(self, clientset: ClientSet = None, initial: bool = False) -> WorkerStatusPublic:
    """
    收集 Worker 状态

    流程:
    1. 检测系统信息 (CPU, 内存, 磁盘)
    2. 检测 GPU 设备 (型号, 显存, 温度)
    3. 注入统一内存标记
    4. 注入文件系统使用情况
    5. 注入已分配资源
    6. 返回完整的 WorkerStatusPublic 对象
    """
```

**使用的检测器**:
- `DetectorFactory`: 工厂模式,创建不同的检测器
  - `Runtime`: 运行时检测 (支持 NVIDIA, AMD, 昇腾等)
  - `Fastfetch`: 系统信息检测
  - `Custom`: 自定义检测器

### 3. WorkerManager ([worker_manager.py:25-140](file:///Users/kelly/Downloads/gpustack-main/gpustack/worker/worker_manager.py#L25-L140))

**职责**:
- Worker 注册
- 状态同步
- Token 管理

**核心方法**:
```python
def register_with_server(self) -> ClientSet:
    """
    注册 Worker 到 Server

    流程:
    1. 收集 Worker 状态 (initial=True, 耗时操作)
    2. 创建 WorkerCreate 对象
    3. 调用注册 API
    4. 保存 Token 到本地文件
    5. 返回 ClientSet (已配置 Token)
    """

def sync_worker_status(self):
    """
    同步 Worker 状态到 Server

    每 30 秒调用一次:
    1. 收集当前状态
    2. POST 到 /workers/{id}/status
    3. 更新 Server 端的 Worker 状态
    """
```

### 4. ServeManager ([serve_manager.py:57-650+](file:///Users/kelly/Downloads/gpustack-main/gpustack/worker/serve_manager.py#L57))

**职责**:
- 管理模型实例的生命周期
- 启动/停止推理进程
- 健康检查
- 错误恢复

**核心数据结构**:
```python
class ServeManager:
    _serving_model_instances: Dict[int, multiprocessing.Process]  # 运行中的实例
    _serving_model_instance_ports: Dict[int, Set[int]]            # 实例端口映射
    _starting_model_instances: Dict[int, ModelInstance]           # 正在启动的实例
    _error_model_instances: Dict[int, ModelInstance]              # 错误实例
    _model_cache_by_instance: Dict[int, Model]                    # 模型缓存
    _ready_failures: Dict[int, int]                               # 健康检查失败计数
```

**核心方法**:
```python
async def watch_model_instances(self):
    """
    监听模型实例事件

    通过 WebSocket 监听 Server 端的模型实例变化:
    - CREATED: 启动新实例
    - UPDATED: 更新实例配置
    - DELETED: 停止并清理实例
    """

def _start_serve_process(self, mi: ModelInstance):
    """
    启动模型实例推理进程

    流程:
    1. 选择推理后端 (vLLM, llama-box, Ascend MindIE)
    2. 分配端口 (从 service_port_range 中选择)
    3. 创建多进程 (multiprocessing.Process)
    4. 启动推理服务
    5. 更新实例状态为 INITIALIZING
    6. 记录 PID 和端口
    """

def health_check_serving_instances(self):
    """
    健康检查

    每 3 秒检查一次:
    1. 检查进程是否存活
    2. 调用 /health 端点
    3. 更新实例状态
    4. 处理失败实例
    """
```

### 5. ModelFileManager ([model_file_manager.py](file:///Users/kelly/Downloads/gpustack-main/gpustack/worker/model_file_manager.py))

**职责**:
- 监听模型文件下载任务
- 从 HuggingFace 下载模型
- 管理模型文件缓存
- 验证文件完整性

**工作流程**:
```
Server 创建 ModelFile
    ↓
Worker 监听到事件
    ↓
开始下载 (使用 HuggingFace API)
    ↓
保存到 cache_dir
    ↓
更新下载进度
    ↓
完成后标记状态
```

### 6. RuntimeMetricsAggregator ([runtime_metrics_aggregator.py](file:///Users/kelly/Downloads/gpustack-main/gpustack/worker/runtime_metrics_aggregator.py))

**职责**:
- 收集运行时指标
- 聚合多个实例的指标
- 缓存指标数据

**收集的指标**:
- Token 生成速率
- 请求延迟
- GPU 利用率
- 内存使用

### 7. MetricExporter ([exporter.py](file:///Users/kelly/Downloads/gpustack-main/gpustack/worker/exporter.py))

**职责**:
- 导出 Prometheus 格式指标
- 启动 HTTP 服务器暴露指标
- 定期更新指标

---

## 🚀 启动流程

### 完整启动流程 ([worker.py:160-216](file:///Users/kelly/Downloads/gpustack-main/gpustack/worker/worker.py#L160-L216))

```python
async def start_async(self):
    """启动 Worker 的完整流程"""

    # 1. 注册到 Server
    self._register()  # 重试 5 次,每次间隔 2 秒

    # 2. 启动运行时指标聚合器
    if self._exporter_enabled:
        _runtime_metrics_aggregator = RuntimeMetricsAggregator(...)
        run_periodically_in_thread(
            _runtime_metrics_aggregator.aggregate,
            interval=3,      # 每 3 秒聚合一次
            initial_delay=30 # 首次延迟 30 秒
        )

        # 启动指标导出器
        run_periodically_in_thread(
            self._exporter.start,
            interval=15  # 每 15 秒导出一次
        )

    # 3. 监听 IP 变化
    if not self._config.worker_ip:
        run_periodically_in_thread(
            self._check_worker_ip_change,
            interval=15  # 每 15 秒检查一次
        )

    # 4. 定期上报状态
    run_periodically_in_thread(
        self._worker_manager.sync_worker_status,
        interval=30  # 每 30 秒上报一次
    )

    # 5. 启动 Worker API 服务
    self._create_async_task(self._serve_apis())

    # 6. 启动 ServeManager
    serve_manager = ServeManager(...)

    # 健康检查
    run_periodically_in_thread(
        serve_manager.health_check_serving_instances,
        interval=3  # 每 3 秒检查一次
    )

    # 监听模型实例事件
    self._create_async_task(serve_manager.watch_model_instances())

    # 监听错误实例
    self._create_async_task(serve_manager.monitor_error_instances())

    # 7. 启动 ModelFileManager
    model_file_manager = ModelFileManager(...)
    self._create_async_task(model_file_manager.watch_model_files())

    # 8. 启动 InferenceBackend 监听器
    self._create_async_task(
        serve_manager.inference_backend_manager.start_listener()
    )

    # 等待所有异步任务
    await asyncio.gather(*self._async_tasks)
```

### 注册流程详解 ([worker.py:113-129](file:///Users/kelly/Downloads/gpustack-main/gpustack/worker/worker.py#L113-L129))

```python
@tenacity.retry(
    stop=tenacity.stop_after_attempt(5),
    wait=tenacity.wait_fixed(2),
    reraise=True,
)
def _register(self):
    """
    注册流程:

    1. 调用 WorkerManager.register_with_server()
       - 收集系统信息 (耗时,可能需要 10+ 秒)
       - 检测 GPU 设备
       - 创建 WorkerCreate 对象
       - POST /workers (注册 API)
       - 获取 Token
       - 保存 Token 到 data_dir/token

    2. 获取 Worker ID
       - GET /workers?me=true
       - 解析返回的 Worker 对象
       - 提取 Worker ID

    3. 构建 ClientSet
       - 使用 Token 创建 HTTP 客户端
       - 配置认证头: Authorization: Bearer {token}

    如果失败,自动重试 5 次,每次间隔 2 秒
    """
    self._clientset = self._worker_manager.register_with_server()

    worker_list = self._clientset.workers.list(params={"me": 'true'})
    if len(worker_list.items) != 1:
        raise Exception(f"Worker {self._worker_name} not registered.")

    self._worker_id = worker_list.items[0].id
```

---

## 📊 状态收集机制

### GPU 检测架构 ([detector_factory.py:15-52](file:///Users/kelly/Downloads/gpustack-main/gpustack/detectors/detector_factory.py#L15-L52))

```python
class DetectorFactory:
    """
    检测器工厂

    支持的检测器:
    - Runtime: 运行时检测 (pynvml, rocm, cann, etc.)
    - Fastfetch: 系统信息检测
    - Custom: 自定义检测器 (用户提供 GPU 信息)
    """

    def __init__(
        self,
        device: Optional[str] = None,
        gpu_detectors: Optional[Dict[str, List[GPUDetector]]] = None,
        system_info_detector: Optional[SystemInfoDetector] = None,
    ):
        # 默认使用 Fastfetch 检测系统信息
        self.system_info_detector = system_info_detector or Fastfetch()

        # 如果指定了 device,使用自定义检测器
        if device:
            self.gpu_detectors = gpu_detectors.get(device) or []
        else:
            # 默认使用 Runtime 检测器
            self.gpu_detectors = [Runtime()]

    def detect_gpus(self) -> GPUDevicesInfo:
        """检测 GPU 设备"""
        for detector in self.gpu_detectors:
            if detector.is_available():
                gpus = detector.gather_gpu_info()
                if gpus:
                    return self._filter_gpu_devices(gpus)
        return []

    def detect_system_info(self) -> SystemInfo:
        """检测系统信息"""
        return self.system_info_detector.gather_system_info()
```

### 状态收集完整流程 ([collector.py:94-134](file:///Users/kelly/Downloads/gpustack-main/gpustack/worker/collector.py#L94-L134))

```python
def collect(self, clientset: ClientSet = None, initial: bool = False) -> WorkerStatusPublic:
    """
    收集 Worker 状态

    参数:
    - clientset: HTTP 客户端,用于查询已分配的模型实例
    - initial: 是否是初始化收集 (注册时),初始化时跳过 GPU 检测以加快速度

    返回: WorkerStatusPublic 对象
    """

    status = WorkerStatus()
    state_message = None

    # 1. 检测系统信息
    try:
        system_info = self._detector_factory.detect_system_info()
        status = WorkerStatus.model_validate({**system_info.model_dump()})
    except Exception as e:
        logger.error(f"Failed to detect system info: {e}")

    # 2. 检测 GPU 设备 (非初始化时)
    if not initial:
        try:
            gpu_devices = self._detector_factory.detect_gpus()
            status.gpu_devices = gpu_devices
        except GPUDetectExepction as e:
            state_message = str(e)
        except Exception as e:
            logger.error(f"Failed to detect GPU devices: {e}")

    # 3. 注入统一内存标记
    self._inject_unified_memory(status)

    # 4. 注入文件系统使用情况 (Windows 特殊处理)
    self._inject_computed_filesystem_usage(status)

    # 5. 注入已分配资源
    self._inject_allocated_resource(clientset, status)

    # 6. 返回公开状态
    return WorkerStatusPublic(
        hostname=socket.gethostname(),
        ip=self._worker_ip_getter(),
        ifname=self._worker_ifname_getter(),
        port=self._cfg.worker_port,
        metrics_port=self._cfg.worker_metrics_port,
        system_reserved=self._system_reserved,
        state_message=state_message,
        status=status,
        worker_uuid=self._system_uuid,
        machine_id=self._machine_id,
    )
```

### 资源分配计算 ([collector.py:172-218](file:///Users/kelly/Downloads/gpustack-main/gpustack/worker/collector.py#L172-L218))

```python
def _inject_allocated_resource(self, clientset: ClientSet, status: WorkerStatus):
    """
    计算已分配的资源

    流程:
    1. 列出所有模型实例
    2. 筛选分配给当前 Worker 的实例
    3. 聚合每个实例的资源声明 (ComputedResourceClaim)
    4. 计算总的 RAM 和 VRAM 分配
    5. 注入到 status 对象
    """

    worker_id = self._worker_id_getter()
    allocated = Allocated(ram=0, vram={})  # ram: bytes, vram: {gpu_index: bytes}

    try:
        # 获取所有模型实例
        model_instances = clientset.model_instances.list()

        for model_instance in model_instances.items:
            # 处理分布式实例的子 Worker
            if (model_instance.distributed_servers
                and model_instance.distributed_servers.subordinate_workers):
                for subworker in model_instance.distributed_servers.subordinate_workers:
                    if subworker.worker_id == worker_id:
                        # 聚合子 Worker 的资源
                        aggregate_computed_resource_claim_allocated(
                            allocated,
                            subworker.computed_resource_claim
                        )

            # 处理主 Worker
            if model_instance.worker_id == worker_id:
                aggregate_computed_resource_claim_allocated(
                    allocated,
                    model_instance.computed_resource_claim
                )

        # 注入分配的 RAM
        if status.memory is not None:
            status.memory.allocated = allocated.ram

        # 注入分配的 VRAM (按 GPU 索引)
        if status.gpu_devices is not None:
            for i, device in enumerate(status.gpu_devices):
                if device.index in allocated.vram:
                    status.gpu_devices[i].memory.allocated = allocated.vram[device.index]
                else:
                    status.gpu_devices[i].memory.allocated = 0

    except Exception as e:
        logger.error(f"Failed to inject allocated resources: {e}")
```

---

## 🎯 模型实例管理

### 事件驱动模型 ([serve_manager.py:81-203](file:///Users/kelly/Downloads/gpustack-main/gpustack/worker/serve_manager.py#L81-L203))

```python
async def watch_model_instances(self):
    """
    监听模型实例事件

    通过 WebSocket 连接到 Server,接收实时事件:
    - CREATED: 新建模型实例
    - UPDATED: 更新模型实例
    - DELETED: 删除模型实例
    - HEARTBEAT: 心跳事件
    """
    while True:
        try:
            logger.info("Started watching model instances.")

            # 建立 WebSocket 连接,监听事件
            await self._clientset.model_instances.awatch(
                callback=self._handle_model_instance_event
            )
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error(f"Failed watching model instances: {e}")
            await asyncio.sleep(5)  # 重试前等待 5 秒

def _handle_model_instance_event(self, event: Event):
    """
    处理模型实例事件

    决策逻辑:
    1. 检查是否是主 Worker 或子 Worker
    2. 检查分布式配置 (RUN_FIRST, INITIALIZE_LATER, DELEGATED)
    3. 根据事件类型和实例状态执行相应操作
    """
    mi = ModelInstance.model_validate(event.data)

    is_main_worker = mi.worker_id == self._worker_id

    # 主 Worker 逻辑
    if is_main_worker:
        # 等待所有子 Worker 就绪 (RUN_FIRST 模式)
        if (mi.distributed_servers
            and mi.distributed_servers.mode == DistributedServerCoordinateModeEnum.RUN_FIRST
            and mi.distributed_servers.subordinate_workers):

            ready = all(
                sw.state == ModelInstanceStateEnum.RUNNING
                for sw in mi.distributed_servers.subordinate_workers
            )
            if not ready:
                logger.info(f"Model instance {mi.name} waits for subordinate workers")
                return

    # 子 Worker 逻辑
    else:
        # 检查是否是分布式实例
        if not mi.distributed_servers:
            return

        # 检查是否是委托模式 (主 Worker 负责)
        if mi.distributed_servers.mode == DistributedServerCoordinateModeEnum.DELEGATED:
            return

        # 检查是否是该子 Worker
        joined = any(
            sw.worker_id == self._worker_id
            for sw in mi.distributed_servers.subordinate_workers or []
        )
        if not joined:
            return

    # 执行操作
    if mi.state == ModelInstanceStateEnum.ERROR and event.type == EventType.DELETED:
        self._error_model_instances.pop(mi.id, None)
    elif mi.state == ModelInstanceStateEnum.ERROR:
        m = self._get_model_with_cache(mi)
        if m.restart_on_error:
            self._error_model_instances[mi.id] = mi
    elif mi.id in self._serving_model_instances and event.type == EventType.DELETED:
        self._stop_model_instance(mi)
    elif (mi.id in self._serving_model_instances
          and mi.state == ModelInstanceStateEnum.SCHEDULED):
        # Worker 离线后重连,重启实例
        self._restart_serve_process(mi)
    elif (event.type in {EventType.CREATED, EventType.UPDATED}
          and not self._serving_model_instances.get(mi.id)):
        self._start_serve_process(mi)
```

### 启动推理进程 ([serve_manager.py:204-299](file:///Users/kelly/Downloads/gpustack-main/gpustack/worker/serve_manager.py#L204-L299))

```python
def _start_serve_process(self, mi: ModelInstance):
    """
    启动模型实例推理进程

    流程:
    1. 确定主 Worker 或子 Worker
    2. 删除旧日志文件
    3. 获取模型对象
    4. 选择推理后端 (vLLM, llama-box, Ascend MindIE)
    5. 分配端口 (从 service_port_range 中选择未使用的)
    6. 创建多进程 (multiprocessing.Process)
    7. 启动推理服务
    8. 更新实例状态为 INITIALIZING
    9. 记录 PID 和端口
    """

    is_main_worker = mi.worker_id == self._worker_id

    # 清理日志文件
    log_file_path = f"{self._serve_log_dir}/{mi.id}.log"
    if os.path.exists(log_file_path) and platform.system() != "windows":
        os.remove(log_file_path)

    # 获取子 Worker 位置 (如果是子 Worker)
    sw_pos: Optional[int] = None
    sw: Optional[ModelInstanceSubordinateWorker] = None
    if not is_main_worker:
        sw_pos = next(
            i for i, sw in enumerate(mi.distributed_servers.subordinate_workers)
            if sw.worker_id == self._worker_id
        )
        sw = mi.distributed_servers.subordinate_workers[sw_pos]

    try:
        model = self._get_model_with_cache(mi)
        backend = get_backend(model)

        # 分配端口
        if not mi.port:
            if self._serving_model_instance_ports:
                unavailable_ports = set.union(*self._serving_model_instance_ports.values())
            else:
                unavailable_ports = set()

            mi.port = network.get_free_port(
                port_range=self._config.service_port_range,
                unavailable_ports=unavailable_ports,
            )
            mi.ports = [mi.port]

            # Ascend MindIE 需要额外的连接端口
            if (mi.distributed_servers
                and mi.distributed_servers.subordinate_workers
                and backend == BackendEnum.ASCEND_MINDIE):
                unavailable_ports.add(mi.port)
                connecting_port = network.get_free_port(
                    port_range=self._config.service_port_range,
                    unavailable_ports=unavailable_ports,
                )
                mi.ports.append(connecting_port)

        logger.info(f"Starting model instance {mi.name} on port {mi.port}")

        # 创建多进程
        process = multiprocessing.Process(
            target=ServeManager.serve_model_instance,
            args=(
                mi,
                backend,
                self._clientset.headers,
                log_file_path,
                self._config,
                self._worker_id,
                self.inference_backend_manager.get_backend_by_name(backend),
            ),
        )
        process.daemon = False
        process.start()

        # 记录进程信息
        self._serving_model_instances[mi.id] = process
        self._serving_model_instance_ports[mi.id] = set(mi.ports)
        self._starting_model_instances[mi.id] = mi

        # 更新实例状态
        if is_main_worker:
            patch_dict = {
                "state": ModelInstanceStateEnum.INITIALIZING,
                "port": mi.port,
                "ports": mi.ports,
                "pid": process.pid,
            }
        else:
            sw.state = ModelInstanceStateEnum.INITIALIZING
            if backend == BackendEnum.ASCEND_MINDIE:
                sw.state = ModelInstanceStateEnum.RUNNING
            sw.pid = process.pid
            patch_dict = {
                f"distributed_servers.subordinate_workers.{sw_pos}": sw,
            }

        self._update_model_instance(mi.id, **patch_dict)
        logger.info(f"Started model instance {mi.name} with PID {process.pid}")

    except Exception as e:
        logger.error(f"Failed to start model instance {mi.name}: {e}")
        self._update_model_instance(
            mi.id,
            state=ModelInstanceStateEnum.ERROR,
            state_message=str(e),
        )
```

### 健康检查机制 ([serve_manager.py](file:///Users/kelly/Downloads/gpustack-main/gpustack/worker/serve_manager.py))

```python
def health_check_serving_instances(self):
    """
    健康检查

    每 3 秒执行一次:
    1. 检查进程是否存活
    2. 调用 /health 端点
    3. 更新实例状态
    4. 处理失败实例
    """

    for mi_id, process in list(self._serving_model_instances.items()):
        try:
            # 1. 检查进程是否存活
            if not process.is_alive():
                logger.error(f"Model instance {mi_id} process is dead")
                self._mark_instance_error(mi_id, "Process exited unexpectedly")
                continue

            # 2. 获取实例信息
            mi = self._starting_model_instances.get(mi_id)
            if not mi:
                continue

            # 3. 调用健康检查端点
            response = requests.get(
                f"http://localhost:{mi.port}/health",
                timeout=5
            )

            if response.status_code == 200:
                # 健康检查成功
                if mi.state == ModelInstanceStateEnum.INITIALIZING:
                    # 从 INITIALIZING 转换为 RUNNING
                    self._update_model_instance(
                        mi_id,
                        state=ModelInstanceStateEnum.RUNNING
                    )
                    self._starting_model_instances.pop(mi_id)

                # 重置失败计数
                self._ready_failures[mi_id] = 0
            else:
                # 健康检查失败
                self._ready_failures[mi_id] = self._ready_failures.get(mi_id, 0) + 1

                # 连续失败 10 次 (30秒) 后标记为 ERROR
                if self._ready_failures[mi_id] >= 10:
                    logger.error(f"Model instance {mi_id} health check failed 10 times")
                    self._mark_instance_error(mi_id, "Health check failed")

        except Exception as e:
            logger.error(f"Error checking health for instance {mi_id}: {e}")
            self._ready_failures[mi_id] = self._ready_failures.get(mi_id, 0) + 1

            if self._ready_failures[mi_id] >= 10:
                self._mark_instance_error(mi_id, str(e))
```

---

## 🔌 推理后端集成

### 后端抽象 ([backends/base.py](file:///Users/kelly/Downloads/gpustack-main/gpustack/worker/backends/base.py))

```python
class InferenceServer(ABC):
    """推理服务器抽象基类"""

    def __init__(
        self,
        model_instance: ModelInstance,
        model: Model,
        model_path: str,
        clientset: ClientSet,
        clientset_headers: dict,
        config: Config,
        worker_id: int,
        inference_backend: InferenceBackend,
    ):
        self._model_instance = model_instance
        self._model = model
        self._model_path = model_path
        self._clientset = clientset
        self._clientset_headers = clientset_headers
        self._config = config
        self._worker_id = worker_id
        self._inference_backend = inference_backend

    @abstractmethod
    def start(self):
        """启动推理服务"""
        pass

    def health_check(self) -> bool:
        """健康检查"""
        pass

    def stop(self):
        """停止推理服务"""
        pass
```

### llama-box 实现 ([backends/llama_box.py](file:///Users/kelly/Downloads/gpustack-main/gpustack/worker/backends/llama_box.py))

```python
class LlamaBoxServer(InferenceServer):
    """
    llama-box 推理服务器
    基于 llama.cpp 和 stable-diffusion.cpp
    """

    def start(self):
        """
        启动 llama-box

        流程:
        1. 确定 llama-box 可执行文件路径
           - 内置版本: third_party/bin/llama-box/llama-box-default
           - 自定义版本: bin_dir/llama-box/llama-box-{version}

        2. 构建命令行参数
           - --host 0.0.0.0
           - --port {port}
           - --model {model_path}
           - --gpu-layers {layers}
           - --ctx-size 8192
           - --parallel 4
           - --tensor-split {gpu_vram_split}
           - 用户自定义参数

        3. 处理分布式推理
           - 检测 RPC 服务器 (其他 Worker)
           - 配置 tensor-split (多 GPU 显存分配)

        4. 启动子进程
           - 使用 subprocess.Popen
           - 重定向日志到文件
           - 设置环境变量
        """

        # 1. 获取可执行文件路径
        version = (
            self._model.backend_version
            if self._model.backend_version
            else BUILTIN_LLAMA_BOX_VERSION
        )
        command_path = get_llama_box_command(base_path)

        # 2. 计算 GPU 层数 (根据资源声明)
        layers = -1  # -1 表示全部卸载到 GPU
        claim = self._model_instance.computed_resource_claim
        if claim and claim.offload_layers is not None:
            layers = claim.offload_layers

        # 3. 获取 RPC 服务器 (分布式推理)
        workers = self._clientset.workers.list()
        worker_map = {worker.id: worker for worker in workers.items}
        rpc_servers, rpc_server_tensor_split = get_rpc_servers(
            self._model_instance,
            worker_map
        )

        # 4. 构建参数
        arguments = [
            "--host", "0.0.0.0",
            "--port", str(self._model_instance.port),
            "--model", self._model_path,
            "--gpu-layers", str(layers),
            "--ctx-size", "8192",
            "--parallel", "4",
        ]

        # 5. 添加 RPC 配置
        if rpc_servers:
            rpc_servers_argument = ",".join(rpc_servers)
            arguments.extend(["--rpc", rpc_servers_argument])

        # 6. 计算 tensor-split
        tensor_split = []
        if self._model_instance.gpu_indexes:
            vram_claims = claim.vram.values()
            tensor_split = [
                str(int(vram / (1024 * 1024)))  # 转换为 MiB
                for vram in vram_claims
            ]

        if tensor_split:
            arguments.extend(["--tensor-split", ",".join(tensor_split)])

        # 7. 添加用户参数
        if self._model.backend_parameters:
            for param in self._model.backend_parameters:
                if "=" in param:
                    key, value = param.split("=", 1)
                    arguments.extend([key, value])
                else:
                    arguments.append(param)

        # 8. 启动子进程
        env = os.environ.copy()
        env.update(self._get_env_vars())

        process = subprocess.Popen(
            [command_path] + arguments,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            env=env,
        )

        logger.info(f"Started llama-box with PID {process.pid}")
        process.wait()
```

### vLLM 实现 ([backends/vllm.py](file:///Users/kelly/Downloads/gpustack-main/gpustack/worker/backends/vllm.py))

```python
class VLLMServer(InferenceServer):
    """
    vLLM 推理服务器
    高性能推理引擎
    """

    def start(self):
        """
        启动 vLLM

        参数:
        - --host 0.0.0.0
        - --port {port}
        - --model {model_path}
        - --tensor-parallel-size {gpu_count}
        - --gpu-memory-utilization 0.9
        - --trust-remote-code
        """

        version = self._model.backend_version or BUILTIN_VLLM_VERSION

        # 使用 Python 模块方式启动
        arguments = [
            sys.executable,
            "-m", "vllm.entrypoints.openai.api_server",
            "--host", "0.0.0.0",
            "--port", str(self._model_instance.port),
            "--model", self._model_path,
            "--served-model-name", self._model.name,
        ]

        # Tensor Parallelism (多 GPU)
        if len(self._model_instance.gpu_indexes) > 1:
            arguments.extend([
                "--tensor-parallel-size",
                str(len(self._model_instance.gpu_indexes))
            ])

        # GPU 显存利用率
        arguments.extend(["--gpu-memory-utilization", "0.9"])

        # 启动子进程
        env = os.environ.copy()
        env["CUDA_VISIBLE_DEVICES"] = ",".join(
            str(idx) for idx in self._model_instance.gpu_indexes
        )

        process = subprocess.Popen(
            arguments,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            env=env,
        )

        process.wait()
```

---

## 🎨 设计模式

### 1. **工厂模式 (Factory Pattern)**

**DetectorFactory**:
```python
class DetectorFactory:
    """
    根据配置创建不同的检测器
    - Runtime: 运行时检测 (pynvml, rocm, etc.)
    - Fastfetch: 系统信息检测
    - Custom: 自定义检测器
    """

    def __init__(self, device: Optional[str] = None):
        if device == "custom":
            self.gpu_detectors = [Custom(...)]
        else:
            self.gpu_detectors = [Runtime()]
```

### 2. **策略模式 (Strategy Pattern)**

**Inference Backends**:
```python
_SERVER_CLASS_MAPPING = {
    BackendEnum.LLAMA_BOX: LlamaBoxServer,
    BackendEnum.VLLM: VLLMServer,
    BackendEnum.VOX_BOX: VoxBoxServer,
    BackendEnum.ASCEND_MINDIE: AscendMindIEServer,
}

# 动态选择后端
backend = get_backend(model)
server_class = _SERVER_CLASS_MAPPING[backend]
server = server_class(...)
server.start()
```

### 3. **观察者模式 (Observer Pattern)**

**Event Watching**:
```python
# Worker 监听 Server 端的事件
await self._clientset.model_instances.awatch(
    callback=self._handle_model_instance_event
)

# 当 Server 创建/更新/删除模型实例时,Worker 收到事件
def _handle_model_instance_event(self, event: Event):
    if event.type == EventType.CREATED:
        self._start_serve_process(event.data)
    elif event.type == EventType.DELETED:
        self._stop_model_instance(event.data)
```

### 4. **单例模式 (Singleton Pattern)**

**Worker Name 持久化**:
```python
def _get_worker_name(self):
    """
    Worker 名称存储在文件中,避免重复注册
    """
    worker_name_path = os.path.join(self._config.data_dir, "worker_name")
    if os.path.exists(worker_name_path):
        with open(worker_name_path, "r") as file:
            worker_name = file.read().strip()
    else:
        worker_name = socket.gethostname()
        with open(worker_name_path, "w") as file:
            file.write(worker_name)

    return worker_name
```

### 5. **依赖注入 (Dependency Injection)**

**组件初始化**:
```python
class Worker:
    def __init__(self, cfg: Config, is_embedded: bool = False):
        # 注入配置
        self._config = cfg

        # 注入状态收集器
        self._status_collector = WorkerStatusCollector(
            cfg=cfg,
            worker_ip_getter=self.worker_ip,  # 回调函数注入
            worker_ifname_getter=self.worker_ifname,
            worker_id_getter=self.worker_id,
        )

        # 注入 Worker 管理器
        self._worker_manager = WorkerManager(
            cfg=cfg,
            collector=self._status_collector,  # 依赖注入
            worker_name=self._worker_name,
        )
```

### 6. **命令模式 (Command Pattern)**

**定期任务执行**:
```python
# 将方法封装为命令,定期执行
run_periodically_in_thread(
    self._worker_manager.sync_worker_status,  # 命令
    interval=30  # 执行间隔
)

run_periodically_in_thread(
    serve_manager.health_check_serving_instances,
    interval=3
)
```

---

## 🔑 关键实现细节

### 1. **Worker 名称持久化**

**问题**: 主机名可能变化,导致重复注册

**解决**:
```python
# 首次启动:生成名称并保存到文件
worker_name = socket.gethostname()
with open("data_dir/worker_name", "w") as f:
    f.write(worker_name)

# 后续启动:从文件读取
with open("data_dir/worker_name", "r") as f:
    worker_name = f.read().strip()
```

### 2. **重试机制**

**注册重试**:
```python
@tenacity.retry(
    stop=tenacity.stop_after_attempt(5),  # 最多 5 次
    wait=tenacity.wait_fixed(2),          # 间隔 2 秒
    reraise=True,
)
def _register(self):
    self._clientset = self._worker_manager.register_with_server()
```

### 3. **IP 变化检测**

**问题**: Worker IP 变化导致连接失败

**解决**:
```python
def _check_worker_ip_change(self):
    new_ip, new_ifname = get_first_non_loopback_ip()
    old_ip, old_ifname = self.worker_ip(), self.worker_ifname()

    if new_ip != old_ip or new_ifname != old_ifname:
        logger.info(f"Worker IP changed from {old_ip} to {new_ip}")
        self._worker_ip = new_ip
        self._worker_ifname = new_ifname

        # 同步新状态
        self._worker_manager.sync_worker_status()

        # 删除旧实例 (它们使用旧 IP)
        for instance in self._clientset.model_instances.list(
            params={"worker_id": str(self._worker_id)}
        ).items:
            self._clientset.model_instances.delete(instance.id)
```

### 4. **端口分配**

**问题**: 多个实例需要不同端口

**解决**:
```python
# 维护已使用端口集合
self._serving_model_instance_ports: Dict[int, Set[int]] = {}

# 分配端口时排除已使用的
if self._serving_model_instance_ports:
    unavailable_ports = set.union(*self._serving_model_instance_ports.values())
else:
    unavailable_ports = set()

port = network.get_free_port(
    port_range="40000-40063",  # 可配置范围
    unavailable_ports=unavailable_ports
)

# 记录端口
self._serving_model_instance_ports[mi.id] = {port}
```

### 5. **多进程管理**

**问题**: 需要隔离推理进程

**解决**:
```python
# 创建独立进程
process = multiprocessing.Process(
    target=ServeManager.serve_model_instance,
    args=(mi, backend, headers, log_path, config, worker_id, inference_backend),
)
process.daemon = False  # 不使用守护进程,手动管理生命周期
process.start()

# 记录进程
self._serving_model_instances[mi.id] = process

# 健康检查
if not process.is_alive():
    logger.error(f"Process {process.pid} is dead")
```

### 6. **分布式推理**

**问题**: 模型太大,需要多 Worker 协作

**解决**:
```python
# 主 Worker
if mi.worker_id == self._worker_id:
    # 等待所有子 Worker 启动
    if mi.distributed_servers:
        ready = all(
            sw.state == ModelInstanceStateEnum.RUNNING
            for sw in mi.distributed_servers.subordinate_workers
        )
        if not ready:
            return  # 等待

    # 启动主进程 (连接到子 Worker)
    self._start_serve_process(mi)

# 子 Worker
else:
    # 检查是否是该子 Worker
    joined = any(
        sw.worker_id == self._worker_id
        for sw in mi.distributed_servers.subordinate_workers
    )
    if joined:
        # 启动子进程
        self._start_serve_process(mi)
```

### 7. **初始化优化**

**问题**: 注册时 GPU 检测耗时过长

**解决**:
```python
def collect(self, clientset: ClientSet = None, initial: bool = False):
    """
    初始化时跳过 GPU 检测
    """
    # 检测系统信息 (快速)
    system_info = self._detector_factory.detect_system_info()

    # 非初始化时才检测 GPU (耗时)
    if not initial:
        gpu_devices = self._detector_factory.detect_gpus()
```

---

## 📚 总结

### GPUStack Client 端的核心设计原则

1. **模块化**: 每个管理器负责特定功能
2. **事件驱动**: 通过 WebSocket 监听 Server 事件
3. **异步优先**: 使用 asyncio 处理并发任务
4. **容错性**: 重试机制、健康检查、自动恢复
5. **可扩展性**: 插件化的推理后端、检测器
6. **分布式**: 支持多 Worker 协作推理

### 关键技术栈

- **Web 框架**: FastAPI + Uvicorn
- **HTTP 客户端**: httpx + aiohttp
- **多进程**: multiprocessing
- **GPU 检测**: pynvml (NVIDIA), rocm (AMD)
- **推理引擎**: llama.cpp, vLLM, Ascend MindIE
- **指标导出**: Prometheus

### 适用场景

- ✅ GPU 集群管理
- ✅ 分布式推理
- ✅ 多租户环境
- ✅ 异构 GPU 支持
- ✅ 动态扩缩容

这个架构设计充分考虑了生产环境的各种需求,具有高可用、高性能、易扩展的特点,非常适合大规模 AI 推理服务部署。
