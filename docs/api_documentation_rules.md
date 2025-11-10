# API 文档规范

本文档定义了 Fusion Platform 项目中 API 文档的编写规范和最佳实践。

## 规则 1: 所有公开 API 必须有文档

每个对外暴露的 API 端点都必须包含 Swagger/OpenAPI 文档注释。

**示例**:
```python
@app.route("/api/models", methods=["GET"])
def get_models():
    """
    获取模型列表
    ---
    tags:
      - Models
    parameters:
      - name: page
        in: query
        type: integer
        required: false
        default: 1
        description: 页码
    responses:
      200:
        description: 成功返回模型列表
        schema:
          type: object
          properties:
            success:
              type: boolean
            data:
              type: array
    """
    pass
```

## 规则 2: 使用统一的标签分组

API 端点应按功能模块使用标签分组：

- **Models**: 模型管理相关
- **Fusion**: 模型融合相关
- **Leaderboard**: 排行榜相关
- **Workers**: 工作节点管理
- **Auth**: 认证授权相关
- **Health**: 健康检查
- **Info**: 系统信息

## 规则 3: 完整的参数说明

每个参数必须包含：
- `name`: 参数名称
- `in`: 参数位置 (query/path/header/body)
- `type`: 数据类型
- `required`: 是否必需
- `description`: 参数说明
- `default`: 默认值（如适用）

## 规则 4: 详细的响应定义

响应定义应包含：
- HTTP 状态码
- 响应说明
- 完整的 schema 定义
- 示例数据（推荐）

**示例**:
```python
responses:
  200:
    description: 成功
    schema:
      type: object
      properties:
        success:
          type: boolean
          example: true
        message:
          type: string
          example: "操作成功"
        data:
          type: object
  400:
    description: 请求参数错误
  401:
    description: 未授权
  500:
    description: 服务器内部错误
```

## 规则 5: 认证说明

需要认证的接口必须标注安全要求：

```python
security:
  - Bearer: []
```

## 规则 6: 使用中文描述

所有描述字段使用中文，确保文档易于理解。

## 规则 7: 示例值

在 schema 中提供 example 字段，展示实际的数据格式。

## 规则 8: 错误响应标准化

所有错误响应遵循统一格式：

```json
{
  "success": false,
  "message": "错误描述",
  "data": null
}
```

## 规则 9: 版本控制

API 端点应包含版本信息（如 /v1/、/v2/）。

## 规则 10: 文档可访问性

确保文档在开发环境中可通过 `/docs` 路径访问。

## 配置示例

### app.py 配置

```python
swagger_config = {
    "headers": [],
    "specs": [
        {
            "endpoint": "apispec",
            "route": "/apispec.json",
            "rule_filter": lambda rule: True,
            "model_filter": lambda tag: True,
        }
    ],
    "static_url_path": "/flasgger_static",
    "swagger_ui": True,
    "specs_route": "/docs"
}

swagger_template = {
    "info": {
        "title": "Fusion Platform Backend API",
        "description": "API documentation for Fusion Platform Backend",
        "version": "1.0.0"
    },
    "securityDefinitions": {
        "Bearer": {
            "type": "apiKey",
            "name": "Authorization",
            "in": "header",
            "description": "JWT Authorization header using the Bearer scheme. Example: 'Bearer {token}'"
        }
    }
}
```

## 文档维护

1. **及时更新**: API 变更时同步更新文档
2. **代码审查**: PR 中包含 API 变更时必须检查文档更新
3. **定期检查**: 定期验证文档与实际 API 的一致性

## 工具和资源

- **Flasgger**: Flask 的 Swagger 集成库
- **Swagger UI**: 交互式 API 文档界面
- **OpenAPI Specification**: API 文档标准规范
