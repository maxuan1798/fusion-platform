# API Reference

完整的 REST API 接口文档。

## Base URL

```
http://localhost:8000/api
```

## 响应格式

所有 API 响应都遵循统一格式：

### 成功响应

```json
{
  "success": true,
  "message": "Success",
  "data": { ... }
}
```

### 错误响应

```json
{
  "success": false,
  "message": "Error message",
  "data": null
}
```

## 接口列表

### 1. 健康检查

检查服务是否运行正常。

```http
GET /health
```

**响应示例**:
```json
{
  "status": "healthy",
  "service": "fusion-platform-backend"
}
```

---

### 2. 获取模型列表

获取所有模型，支持筛选和分页。

```http
GET /api/models
```

**Query Parameters**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `skip` | integer | 否 | 跳过的记录数，默认 0 |
| `limit` | integer | 否 | 返回的记录数，默认 100 |
| `architecture` | string | 否 | 按架构筛选（Qwen, Llama, Mistral, Phi, Other） |
| `status` | string | 否 | 按状态筛选（ready, importing, error） |
| `keyword` | string | 否 | 搜索关键词（搜索名称、描述、标签） |

**请求示例**:
```bash
curl "http://localhost:8000/api/models?skip=0&limit=10&architecture=Qwen"
```

**响应示例**:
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

---

### 3. 获取模型详情

获取单个模型的详细信息。

```http
GET /api/models/{model_id}
```

**Path Parameters**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `model_id` | integer | 是 | 模型 ID |

**请求示例**:
```bash
curl "http://localhost:8000/api/models/1"
```

**响应示例**:
```json
{
  "success": true,
  "message": "Success",
  "data": {
    "key": "1",
    "id": 1,
    "name": "Qwen-Math-7B",
    "architecture": "Qwen",
    "parameters": "7B",
    "source": "Hugging Face",
    "status": "ready",
    "size": 15248179200,
    "sizeDisplay": "14.2 GB",
    "repoUrl": "https://huggingface.co/Qwen/Qwen-Math-7B",
    "version": "main",
    "alias": null,
    "privateUrl": null,
    "filePath": null,
    "description": "Qwen Math 7B 模型",
    "tags": ["math", "reasoning"],
    "createdAt": "2025-01-10 14:23",
    "updatedAt": "2025-01-10 14:23"
  }
}
```

---

### 4. 从 Hugging Face 导入模型

从 Hugging Face 仓库导入模型。

```http
POST /api/models/import/huggingface
Content-Type: application/json
```

**Request Body**:

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `repoUrl` | string | 是 | Hugging Face 仓库 URL |
| `version` | string | 否 | 版本号，默认 "main" |
| `alias` | string | 否 | 别名 |

**请求示例**:
```bash
curl -X POST "http://localhost:8000/api/models/import/huggingface" \
  -H "Content-Type: application/json" \
  -d '{
    "repoUrl": "https://huggingface.co/Qwen/Qwen-7B",
    "version": "main",
    "alias": "Qwen-7B"
  }'
```

**响应示例**:
```json
{
  "success": true,
  "message": "Model import started",
  "data": {
    "id": 5,
    "name": "Qwen-7B"
  }
}
```

---

### 5. 从本地上传导入模型

从本地文件导入模型。

```http
POST /api/models/import/local
Content-Type: application/json
```

**Request Body**:

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `filePath` | string | 是 | 文件路径 |
| `modelName` | string | 是 | 模型名称 |
| `architecture` | string | 是 | 模型架构 |
| `parameters` | string | 否 | 参数量，默认 "Unknown" |

**请求示例**:
```bash
curl -X POST "http://localhost:8000/api/models/import/local" \
  -H "Content-Type: application/json" \
  -d '{
    "filePath": "/models/llama-13b",
    "modelName": "Llama-13B",
    "architecture": "Llama",
    "parameters": "13B"
  }'
```

**响应示例**:
```json
{
  "success": true,
  "message": "Model import started",
  "data": {
    "id": 6,
    "name": "Llama-13B"
  }
}
```

---

### 6. 从私有仓库导入模型

从私有 Git 仓库导入模型。

```http
POST /api/models/import/private
Content-Type: application/json
```

**Request Body**:

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `privateUrl` | string | 是 | 私有仓库 URL |
| `accessToken` | string | 是 | 访问令牌 |
| `alias` | string | 否 | 别名 |

**请求示例**:
```bash
curl -X POST "http://localhost:8000/api/models/import/private" \
  -H "Content-Type: application/json" \
  -d '{
    "privateUrl": "https://private-repo.example.com/model",
    "accessToken": "ghp_xxxxxxxxxxxx",
    "alias": "Private-Model"
  }'
```

**响应示例**:
```json
{
  "success": true,
  "message": "Model import started",
  "data": {
    "id": 7,
    "name": "Private-Model"
  }
}
```

---

### 7. 更新模型信息

更新模型的元数据信息。

```http
PUT /api/models/{model_id}
Content-Type: application/json
```

**Path Parameters**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `model_id` | integer | 是 | 模型 ID |

**Request Body** (所有字段都是可选的):

| 字段 | 类型 | 说明 |
|------|------|------|
| `name` | string | 模型名称 |
| `architecture` | string | 模型架构 |
| `parameters` | string | 参数量 |
| `description` | string | 描述 |
| `tags` | array | 标签列表 |
| `status` | string | 状态 |

**请求示例**:
```bash
curl -X PUT "http://localhost:8000/api/models/1" \
  -H "Content-Type: application/json" \
  -d '{
    "description": "更新后的描述",
    "tags": ["math", "reasoning", "updated"]
  }'
```

**响应示例**:
```json
{
  "success": true,
  "message": "Model updated successfully",
  "data": {
    "id": 1,
    "name": "Qwen-Math-7B"
  }
}
```

---

### 8. 更新模型状态

更新模型的状态。

```http
PATCH /api/models/{model_id}/status
Content-Type: application/json
```

**Path Parameters**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `model_id` | integer | 是 | 模型 ID |

**Request Body**:

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `status` | string | 是 | 新状态（ready, importing, error） |

**请求示例**:
```bash
curl -X PATCH "http://localhost:8000/api/models/4/status" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "ready"
  }'
```

**响应示例**:
```json
{
  "success": true,
  "message": "Model status updated",
  "data": {
    "id": 4,
    "status": "ready"
  }
}
```

---

### 9. 删除模型

删除指定的模型。

```http
DELETE /api/models/{model_id}
```

**Path Parameters**:

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `model_id` | integer | 是 | 模型 ID |

**请求示例**:
```bash
curl -X DELETE "http://localhost:8000/api/models/1"
```

**响应示例**:
```json
{
  "success": true,
  "message": "Model deleted successfully",
  "data": null
}
```

---

### 10. 获取统计信息

获取模型的统计信息。

```http
GET /api/models/statistics
```

**请求示例**:
```bash
curl "http://localhost:8000/api/models/statistics"
```

**响应示例**:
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

---

## 错误代码

| HTTP Status Code | 说明 |
|------------------|------|
| 200 | 成功 |
| 400 | 请求参数错误 |
| 404 | 资源不存在 |
| 500 | 服务器内部错误 |

## 常见错误响应

### 模型不存在

```json
{
  "success": false,
  "message": "Model with id 999 not found",
  "data": null
}
```

### 模型名称已存在

```json
{
  "success": false,
  "message": "Model with name 'Qwen-7B' already exists",
  "data": null
}
```

### 缺少必填参数

```json
{
  "success": false,
  "message": "repoUrl is required",
  "data": null
}
```

## 枚举值

### ModelArchitecture (模型架构)

- `Qwen` - 通义千问系列
- `Llama` - Llama 系列
- `Mistral` - Mistral 系列
- `Phi` - Microsoft Phi 系列
- `Other` - 其他

### ModelStatus (模型状态)

- `ready` - 就绪，可以使用
- `importing` - 导入中
- `error` - 错误

### ModelSource (模型来源)

- `Hugging Face` - 来自 Hugging Face
- `本地上传` - 本地文件上传
- `私有仓库` - 私有 Git 仓库

## 使用示例

### JavaScript / TypeScript

```typescript
// 获取模型列表
async function getModels() {
  const response = await fetch('http://localhost:8000/api/models')
  const result = await response.json()

  if (result.success) {
    console.log('Models:', result.data)
  } else {
    console.error('Error:', result.message)
  }
}

// 导入模型
async function importModel() {
  const response = await fetch('http://localhost:8000/api/models/import/huggingface', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      repoUrl: 'https://huggingface.co/Qwen/Qwen-7B',
      version: 'main',
    }),
  })

  const result = await response.json()
  console.log('Import result:', result)
}
```

### Python

```python
import requests

# 获取模型列表
response = requests.get('http://localhost:8000/api/models')
result = response.json()

if result['success']:
    print('Models:', result['data'])
else:
    print('Error:', result['message'])

# 导入模型
response = requests.post(
    'http://localhost:8000/api/models/import/huggingface',
    json={
        'repoUrl': 'https://huggingface.co/Qwen/Qwen-7B',
        'version': 'main',
    }
)

result = response.json()
print('Import result:', result)
```

### cURL

```bash
# 获取模型列表
curl http://localhost:8000/api/models

# 按架构筛选
curl "http://localhost:8000/api/models?architecture=Qwen"

# 搜索模型
curl "http://localhost:8000/api/models?keyword=math"

# 导入模型
curl -X POST http://localhost:8000/api/models/import/huggingface \
  -H "Content-Type: application/json" \
  -d '{"repoUrl": "https://huggingface.co/Qwen/Qwen-7B"}'

# 更新模型
curl -X PUT http://localhost:8000/api/models/1 \
  -H "Content-Type: application/json" \
  -d '{"description": "New description"}'

# 删除模型
curl -X DELETE http://localhost:8000/api/models/1
```

## 速率限制

目前没有速率限制，但建议在生产环境中添加。

## 版本控制

API 版本通过 URL 路径管理：

- v1: `/api/models` (当前版本)
- v2: `/api/v2/models` (未来版本)

## 支持的内容类型

- Request: `application/json`
- Response: `application/json`

## CORS

开发环境下允许所有来源的跨域请求。生产环境请根据需要配置 CORS 策略。
