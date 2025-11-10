# 架构设计文档

## 概览

本项目采用 **领域驱动设计（Domain-Driven Design, DDD）** 和 **六边形架构（Hexagonal Architecture）** 模式，实现了一个清晰、可维护、可测试的后端系统。

## 架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                         API Layer (HTTP)                         │
│                    Flask REST API Endpoints                      │
│                     /api/models/...                              │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Application Layer                            │
│                   Business Use Cases                             │
│                      ModelService                                │
│  - create_model()                                                │
│  - import_from_huggingface()                                     │
│  - list_models()                                                 │
│  - update_model()                                                │
│  - delete_model()                                                │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Domain Layer (Core)                         │
│                                                                   │
│  ┌───────────────────┐         ┌─────────────────────────┐      │
│  │     Entities      │         │  Repository Interface   │      │
│  │                   │         │     (Port)              │      │
│  │  - Model          │◄────────┤  IModelRepository       │      │
│  │  - ModelStatus    │         │                         │      │
│  │  - ModelSource    │         │  - create()             │      │
│  │  - Architecture   │         │  - get_by_id()          │      │
│  │                   │         │  - get_all()            │      │
│  │  Business Rules:  │         │  - update()             │      │
│  │  - is_ready()     │         │  - delete()             │      │
│  │  - mark_as_*()    │         │  - search()             │      │
│  └───────────────────┘         └─────────────────────────┘      │
└─────────────────────────────────────────────────────────────────┘
                             ▲
                             │ implements
                             │
┌─────────────────────────────────────────────────────────────────┐
│                  Infrastructure Layer                            │
│                                                                   │
│  ┌────────────────────────────────────────────────────────┐     │
│  │              Repository Implementation                  │     │
│  │                   (Adapter)                             │     │
│  │                                                          │     │
│  │            ModelRepository implements                   │     │
│  │              IModelRepository                           │     │
│  │                                                          │     │
│  │  - Translates between Domain and Database               │     │
│  │  - Handles SQLAlchemy ORM operations                    │     │
│  │  - Manages database transactions                        │     │
│  └────────────────────────────┬───────────────────────────┘     │
│                                │                                 │
│  ┌────────────────────────────▼───────────────────────────┐     │
│  │                  Database Layer                         │     │
│  │                                                          │     │
│  │  ┌──────────────┐          ┌────────────────────┐      │     │
│  │  │  ORM Models  │          │  Connection Pool   │      │     │
│  │  │              │          │                    │      │     │
│  │  │ ModelRecord  │◄─────────┤  SQLAlchemy       │      │     │
│  │  │              │          │  Session          │      │     │
│  │  └──────────────┘          └────────────────────┘      │     │
│  └──────────────────────────────────────────────────────┘     │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
                      ┌──────────────┐
                      │    MySQL     │
                      │   Database   │
                      └──────────────┘
```

## 分层职责

### 1. API Layer (API 层)

**位置**: `backend/api/routes/`

**职责**:
- 接收 HTTP 请求
- 验证请求参数
- 调用应用服务
- 格式化响应数据
- 处理 HTTP 错误

**示例**:
```python
@model_bp.route("", methods=["GET"])
def list_models():
    service, db = get_model_service()
    models = service.list_models()
    return jsonify(success_response(data=models_data))
```

**特点**:
- 不包含业务逻辑
- 只负责 HTTP 协议相关处理
- 薄薄的一层适配器

### 2. Application Layer (应用层)

**位置**: `backend/application/services/`

**职责**:
- 实现业务用例
- 协调领域对象
- 管理事务边界
- 编排领域服务

**示例**:
```python
class ModelService:
    def create_model(self, data: Dict[str, Any]) -> Model:
        # 1. 验证业务规则
        if self.repository.exists(data["name"]):
            raise ValueError("Model already exists")

        # 2. 创建领域对象
        model = Model(...)

        # 3. 保存到仓储
        return self.repository.create(model)
```

**特点**:
- 面向用例设计
- 无技术实现细节
- 依赖抽象接口

### 3. Domain Layer (领域层)

**位置**: `backend/domain/`

**职责**:
- 定义核心业务概念
- 实现业务规则
- 提供仓储接口（Port）
- 保持技术无关性

**组件**:

#### Entities (实体)
```python
@dataclass
class Model:
    id: Optional[int]
    name: str
    status: ModelStatus

    def mark_as_ready(self):
        self.status = ModelStatus.READY

    def is_ready(self) -> bool:
        return self.status == ModelStatus.READY
```

#### Repository Interface (仓储接口 - Port)
```python
class IModelRepository(ABC):
    @abstractmethod
    def create(self, model: Model) -> Model:
        pass

    @abstractmethod
    def get_by_id(self, model_id: int) -> Optional[Model]:
        pass
```

**特点**:
- 纯业务逻辑
- 不依赖任何框架
- 高度可测试

### 4. Infrastructure Layer (基础设施层)

**位置**: `backend/infrastructure/`

**职责**:
- 实现技术细节
- 实现仓储接口（Adapter）
- 数据库访问
- 外部服务集成

**组件**:

#### Repository Implementation (仓储实现 - Adapter)
```python
class ModelRepository(IModelRepository):
    def create(self, model: Model) -> Model:
        # 1. 转换为数据库模型
        db_model = self._to_db_model(model)

        # 2. 保存到数据库
        self.session.add(db_model)
        self.session.flush()

        # 3. 转换回领域模型
        return self._to_domain(db_model)
```

#### Database Models (ORM 模型)
```python
class ModelRecord(Base):
    __tablename__ = "model_records"

    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    # ...
```

**特点**:
- 包含技术实现
- 实现领域接口
- 可替换性强

## 核心设计原则

### 1. 依赖倒置原则 (Dependency Inversion Principle)

```
┌──────────────┐         ┌────────────────────┐
│   Domain     │◄────────│   Application      │
│              │         │                    │
│ IRepository  │         │  ModelService      │
└──────────────┘         └────────────────────┘
       ▲
       │ implements
       │
┌──────────────────┐
│  Infrastructure  │
│                  │
│ ModelRepository  │
└──────────────────┘
```

- 高层模块（Domain）不依赖低层模块（Infrastructure）
- 两者都依赖抽象（IRepository）
- 基础设施层实现领域层定义的接口

### 2. 端口与适配器模式 (Ports & Adapters)

**端口（Ports）**: 领域层定义的接口
- `IModelRepository` - 仓储端口

**适配器（Adapters）**: 基础设施层的实现
- `ModelRepository` - 数据库适配器
- `model_routes.py` - HTTP 适配器

### 3. 单一职责原则 (Single Responsibility Principle)

每一层只负责一件事：
- **API Layer**: HTTP 协议处理
- **Application Layer**: 业务用例编排
- **Domain Layer**: 核心业务规则
- **Infrastructure Layer**: 技术实现

## 数据流向

### 创建模型的完整流程

```
1. HTTP Request
   POST /api/models/import/huggingface
   Body: {"repoUrl": "...", "version": "main"}
   │
   ▼
2. API Layer (model_routes.py)
   - 解析请求参数
   - 创建 ModelService
   │
   ▼
3. Application Layer (ModelService)
   - 验证业务规则（模型是否已存在）
   - 创建 Model 领域对象
   │
   ▼
4. Domain Layer (Model)
   - 应用业务规则（状态设置为 IMPORTING）
   │
   ▼
5. Application Layer (ModelService)
   - 调用 repository.create(model)
   │
   ▼
6. Infrastructure Layer (ModelRepository)
   - 转换 Model -> ModelRecord
   - 保存到数据库
   - 转换 ModelRecord -> Model
   │
   ▼
7. Database (MySQL)
   - 持久化数据
   │
   ▼
8. 返回响应
   Model -> Application -> API -> HTTP Response
```

## 测试策略

### 单元测试

**测试领域层**:
```python
def test_model_mark_as_ready():
    model = Model(id=1, name="test", status=ModelStatus.IMPORTING)
    model.mark_as_ready()
    assert model.is_ready()
```

**测试应用层**:
```python
def test_create_model_duplicate_name():
    mock_repo = Mock(spec=IModelRepository)
    mock_repo.exists.return_value = True

    service = ModelService(mock_repo)

    with pytest.raises(ValueError):
        service.create_model({"name": "existing"})
```

### 集成测试

**测试仓储实现**:
```python
def test_repository_create_and_retrieve():
    with get_db_session() as session:
        repo = ModelRepository(session)

        # 创建
        model = Model(name="test", ...)
        created = repo.create(model)

        # 查询
        retrieved = repo.get_by_id(created.id)
        assert retrieved.name == "test"
```

### 端到端测试

**测试 API 端点**:
```python
def test_api_import_huggingface():
    response = client.post(
        "/api/models/import/huggingface",
        json={"repoUrl": "...", "version": "main"}
    )

    assert response.status_code == 200
    assert response.json["success"] is True
```

## 扩展性

### 添加新的数据源

只需实现 `IModelRepository` 接口：

```python
class S3ModelRepository(IModelRepository):
    """从 S3 存储的模型仓储"""

    def create(self, model: Model) -> Model:
        # 保存到 S3
        pass

    def get_by_id(self, model_id: int) -> Optional[Model]:
        # 从 S3 读取
        pass
```

### 添加新的 API 协议

创建新的适配器：

```python
# GraphQL 适配器
@graphql_bp.route("/graphql")
def graphql_handler():
    service = get_model_service()
    # GraphQL 处理逻辑
```

### 添加新的业务功能

1. 在领域层添加新的实体或方法
2. 在应用层添加新的服务方法
3. 在 API 层添加新的端点
4. 在基础设施层实现必要的适配器

## 优势

1. **可测试性**: 每层都可以独立测试
2. **可维护性**: 清晰的职责分离
3. **可扩展性**: 易于添加新功能
4. **技术独立**: 核心业务不依赖框架
5. **可替换性**: 基础设施层可以轻松替换

## 参考资料

- [Domain-Driven Design](https://martinfowler.com/bliki/DomainDrivenDesign.html)
- [Hexagonal Architecture](https://alistair.cockburn.us/hexagonal-architecture/)
- [Clean Architecture](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html)
