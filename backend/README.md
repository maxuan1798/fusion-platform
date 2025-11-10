# Fusion Platform Backend - Model Management System

基于 Flask + MySQL 的模型管理后端服务，采用领域驱动设计（DDD）和六边形架构（Hexagonal Architecture）。

## 架构设计

本项目采用清晰的分层架构：

```
backend/
├── domain/              # 领域层（核心业务逻辑）
│   ├── entities.py      # 领域实体
│   └── repository_interface.py  # 仓储接口（Port）
├── application/         # 应用层（用例和服务）
│   └── services/
│       └── model_service.py  # 模型服务
├── infrastructure/      # 基础设施层（外部适配器）
│   ├── database/        # 数据库相关
│   │   ├── models.py    # SQLAlchemy ORM 模型
│   │   └── connection.py  # 数据库连接
│   └── repositories/    # 仓储实现（Adapter）
│       └── model_repository.py
├── api/                 # API 层（HTTP 接口）
│   └── routes/
│       └── model_routes.py  # REST API 路由
├── scripts/             # 工具脚本
│   ├── init_db.py       # 数据库初始化
│   └── create_db.sql    # 创建数据库 SQL
├── app.py               # Flask 应用入口
├── config.py            # 配置文件
└── requirements.txt     # 依赖包
```

## 功能特性

- ✅ 模型列表查询（支持分页、筛选、搜索）
- ✅ 模型详情查询
- ✅ 从 Hugging Face 导入模型
- ✅ 从本地上传导入模型
- ✅ 从私有仓库导入模型
- ✅ 更新模型信息
- ✅ 更新模型状态
- ✅ 删除模型
- ✅ 统计信息查询

## API 接口文档

### 📚 完整文档

- **[完整 API 路由文档](./API_ROUTES_DOCUMENTATION.md)** - 所有模块的详细 API 文档
- **[API 快速参考](./API_QUICK_REFERENCE.md)** - 所有端点的快速查找表
- **[认证 API 文档](./AUTH_API.md)** - OAuth 2.0 认证系统完整文档

### 核心功能模块

1. **认证系统** (`/v1/auth/*`) - OAuth 2.0 + JWT 认证
2. **Worker 管理** (`/api/workers/*`) - GPU Worker 节点管理
3. **模型管理** (`/api/dashboard/models/*`) - 模型导入、查询、管理
4. **模型融合** (`/api/dashboard/fusion/*`) - 模型融合任务
5. **模型合并** (`/api/dashboard/mergekit/*`) - MergeKit 高级合并
6. **FPO 优化** (`/api/dashboard/infifpo/*`) - 模型微调优化
7. **排行榜** (`/api/dashboard/leaderboard/*`) - 模型评测排行

### API 端点概览

#### 认证端点
- `POST /v1/auth/register` - 用户注册
- `POST /v1/auth/login` - 用户登录
- `POST /v1/auth/refresh` - 刷新令牌
- `GET /v1/auth/me` - 获取当前用户

#### Worker 管理
- `GET /api/workers` - Worker 列表
- `POST /api/workers/register` - 注册 Worker
- `POST /api/workers/{id}/heartbeat` - 心跳上报
- `GET /api/workers/{id}/tasks` - 获取待执行任务

#### 模型管理示例

### 1. 获取模型列表

```http
GET /api/models?skip=0&limit=100&architecture=Qwen&status=ready&keyword=math
```

**Query Parameters:**
- `skip`: 跳过的记录数（默认: 0）
- `limit`: 返回的记录数（默认: 100）
- `architecture`: 按架构筛选（可选: Qwen, Llama, Mistral, Phi, Other）
- `status`: 按状态筛选（可选: ready, importing, error）
- `keyword`: 搜索关键词（可选）

**Response:**
```json
{
  "success": true,
  "message": "Success",
  "data": [
    {
      "key": "1",
      "id": 1,
      "name": "Qwen-Math-7B",
      "architecture": "Qwen",
      "parameters": "7B",
      "source": "Hugging Face",
      "status": "ready",
      "size": 15248179200,
      "sizeDisplay": "14.2 GB",
      "createdAt": "2025-01-10 14:23",
      "updatedAt": "2025-01-10 14:23"
    }
  ]
}
```

### 2. 获取模型详情

```http
GET /api/models/{model_id}
```

### 3. 从 Hugging Face 导入模型

```http
POST /api/models/import/huggingface
Content-Type: application/json

{
  "repoUrl": "https://huggingface.co/Qwen/Qwen-Math-7B",
  "version": "main",
  "alias": "Qwen-Math-7B"
}
```

### 4. 从本地上传导入模型

```http
POST /api/models/import/local
Content-Type: application/json

{
  "filePath": "/path/to/model",
  "modelName": "CodeLlama-13B",
  "architecture": "Llama",
  "parameters": "13B"
}
```

### 5. 从私有仓库导入模型

```http
POST /api/models/import/private
Content-Type: application/json

{
  "privateUrl": "https://private-repo.example.com/model",
  "accessToken": "your-access-token",
  "alias": "Private-Model"
}
```

### 6. 更新模型信息

```http
PUT /api/models/{model_id}
Content-Type: application/json

{
  "name": "New Model Name",
  "description": "Updated description",
  "tags": ["tag1", "tag2"]
}
```

### 7. 更新模型状态

```http
PATCH /api/models/{model_id}/status
Content-Type: application/json

{
  "status": "ready"
}
```

### 8. 删除模型

```http
DELETE /api/models/{model_id}
```

### 9. 获取统计信息

```http
GET /api/models/statistics
```

**Response:**
```json
{
  "success": true,
  "message": "Success",
  "data": {
    "total": 4,
    "by_architecture": {
      "Qwen": 1,
      "Phi": 1,
      "Mistral": 1,
      "Llama": 1
    },
    "by_status": {
      "ready": 3,
      "importing": 1
    }
  }
}
```

## 快速开始

### 1. 安装依赖

```bash
cd backend
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env` 并修改配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=fusion_platform
```

### 3. 创建数据库

```bash
# 方法一：使用 SQL 脚本
mysql -u root -p < scripts/create_db.sql

# 方法二：手动创建
mysql -u root -p
CREATE DATABASE fusion_platform CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 4. 初始化数据库表和示例数据

```bash
python scripts/init_db.py
```

### 5. 启动服务

```bash
python app.py
```

服务将在 `http://localhost:8000` 启动。

## 开发指南

### 项目结构说明

1. **领域层（Domain Layer）**
   - 包含核心业务实体和仓储接口
   - 不依赖任何外部框架
   - 定义业务规则和逻辑

2. **应用层（Application Layer）**
   - 实现业务用例和服务
   - 协调领域对象完成业务操作
   - 事务边界管理

3. **基础设施层（Infrastructure Layer）**
   - 实现技术细节（数据库、文件系统等）
   - 实现仓储接口（Adapter）
   - ORM 映射

4. **API 层（API Layer）**
   - HTTP 接口暴露
   - 请求验证和响应格式化
   - 路由定义

### 添加新功能

1. 在 `domain/entities.py` 中定义新的领域实体
2. 在 `domain/repository_interface.py` 中定义仓储接口
3. 在 `infrastructure/repositories/` 中实现仓储
4. 在 `application/services/` 中实现业务服务
5. 在 `api/routes/` 中创建 REST API 端点

### 运行测试

```bash
# 安装测试依赖
pip install pytest pytest-cov

# 运行测试
pytest

# 运行测试并生成覆盖率报告
pytest --cov=backend --cov-report=html
```

## 数据库设计

### model_records 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键，自增 |
| name | VARCHAR(255) | 模型名称 |
| architecture | ENUM | 模型架构（Qwen, Llama, Mistral, Phi, Other） |
| parameters | VARCHAR(50) | 参数量（如 7B, 13B） |
| source | ENUM | 模型来源（Hugging Face, 本地上传, 私有仓库） |
| status | ENUM | 模型状态（ready, importing, error） |
| size | BIGINT | 模型大小（字节） |
| size_display | VARCHAR(50) | 大小显示（如 14.2 GB） |
| repo_url | VARCHAR(500) | HuggingFace 仓库 URL |
| version | VARCHAR(100) | 版本号 |
| alias | VARCHAR(255) | 别名 |
| private_url | VARCHAR(500) | 私有仓库 URL |
| file_path | VARCHAR(500) | 本地文件路径 |
| description | VARCHAR(1000) | 模型描述 |
| tags | VARCHAR(500) | 标签（逗号分隔） |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

## 技术栈

- **Web 框架**: Flask 3.0.0
- **数据库**: MySQL 5.7+
- **ORM**: SQLAlchemy 2.0.23
- **数据库驱动**: PyMySQL 1.1.0
- **CORS**: flask-cors 4.0.0

## 部署

### Docker 部署（推荐）

```bash
# 构建镜像
docker build -t fusion-backend .

# 运行容器
docker run -d \
  -p 8000:8000 \
  -e DB_HOST=your-db-host \
  -e DB_PASSWORD=your-password \
  --name fusion-backend \
  fusion-backend
```

### 生产环境部署

1. 使用 Gunicorn 作为 WSGI 服务器：

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

2. 使用 Nginx 作为反向代理

3. 配置 SSL 证书

## 故障排查

### 数据库连接失败

1. 检查 MySQL 服务是否运行
2. 验证数据库配置（主机、端口、用户名、密码）
3. 确保数据库已创建

### 导入错误

1. 检查数据库连接
2. 查看日志文件
3. 验证数据格式

## License

MIT License

## 联系方式

如有问题，请提交 Issue 或 Pull Request。
