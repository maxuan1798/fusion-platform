# Fusion Platform Backend API 路由文档

完整的后端 REST API 路由文档，涵盖所有模块的端点、参数和响应格式。

## 目录

1. [认证模块 (Auth)](#1-认证模块-auth)
2. [Worker 节点管理](#2-worker-节点管理)
3. [模型管理 (Models)](#3-模型管理-models)
4. [模型融合 (Fusion)](#4-模型融合-fusion)
5. [模型合并 (MergeKit)](#5-模型合并-mergekit)
6. [FPO 优化](#6-fpo-优化)
7. [排行榜 (Leaderboard)](#7-排行榜-leaderboard)

---

## 通用响应格式

所有 API 端点都遵循统一的响应格式：

### 成功响应
```json
{
  "success": true,
  "message": "操作描述",
  "data": {
    // 具体数据
  }
}
```

### 错误响应
```json
{
  "success": false,
  "message": "错误信息",
  "data": null
}
```

### HTTP 状态码

| 状态码 | 说明 |
|--------|------|
| 200 | 成功 |
| 201 | 创建成功 |
| 400 | 请求参数错误 |
| 401 | 未授权/认证失败 |
| 403 | 权限不足 |
| 404 | 资源不存在 |
| 409 | 资源冲突 |
| 500 | 服务器内部错误 |

---

## 1. 认证模块 (Auth)

### 基础路径: `/v1/auth`

详细的认证 API 文档请参考: [AUTH_API.md](./AUTH_API.md)

#### 核心端点概览

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|------|
| POST | `/register` | 用户注册 | 否 |
| POST | `/login` | 用户登录 | 否 |
| POST | `/refresh` | 刷新令牌 | 否 |
| GET | `/me` | 获取当前用户信息 | 是 |
| POST | `/logout` | 用户登出 | 是 |
| POST | `/reset-password/request` | 请求密码重置 | 否 |
| POST | `/reset-password/confirm` | 确认密码重置 | 否 |
| POST | `/change-password` | 修改密码 | 是 |

---

## 2. Worker 节点管理

### 基础路径: `/api/workers`

Worker 节点管理用于分布式 GPU Worker 的注册、监控和任务分配。

### 2.1 获取 Worker 列表

**端点**: `GET /api/workers`

**描述**: 获取所有 Worker 节点列表，支持按状态筛选。

**Query Parameters**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| status | string | 否 | 按状态筛选: `online`, `busy`, `offline`, `maintenance`, `error` |

**响应示例**:
```json
{
  "success": true,
  "message": "Success",
  "data": [
    {
      "id": 1,
      "node_name": "gpu-node-01",
      "host_ip": "192.168.1.100",
      "port": 8000,
      "status": "online",
      "gpu_count": 4,
      "current_tasks": 1,
      "max_concurrent_tasks": 2,
      "location": "北京数据中心",
      "tags": ["production", "high-memory"],
      "last_heartbeat": "2025-10-28 10:00:00",
      "created_at": "2025-10-28 09:00:00"
    }
  ]
}
```

### 2.2 获取 Worker 详情

**端点**: `GET /api/workers/{worker_id}`

**描述**: 获取单个 Worker 节点的详细信息。

**Path Parameters**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| worker_id | integer | 是 | Worker ID |

**响应示例**:
```json
{
  "success": true,
  "message": "Success",
  "data": {
    "id": 1,
    "node_name": "gpu-node-01",
    "host_ip": "192.168.1.100",
    "port": 8000,
    "status": "online",
    "gpu_info": [
      {
        "index": 0,
        "name": "NVIDIA RTX 4090",
        "memory_total": 24576,
        "memory_used": 8192,
        "memory_free": 16384,
        "utilization": 65.2,
        "temperature": 72,
        "power_usage": 320,
        "compute_capability": "8.9"
      }
    ],
    "system_info": {
      "os": "Linux",
      "os_version": "Ubuntu 22.04",
      "cpu_count": 32,
      "cpu_model": "AMD EPYC 7763",
      "memory_total": 65536,
      "memory_used": 32768,
      "disk_total": 2048000,
      "disk_used": 512000
    },
    "system_resources": {
      "cpu_percent": 45.2,
      "memory_percent": 50.0,
      "disk_percent": 25.0,
      "network_sent": 1024000,
      "network_recv": 2048000
    },
    "version": "1.0.0",
    "location": "北京数据中心",
    "tags": ["production", "high-memory"],
    "current_tasks": 1,
    "max_concurrent_tasks": 2,
    "total_tasks_completed": 156,
    "last_heartbeat": "2025-10-28 10:00:00",
    "created_at": "2025-10-28 09:00:00",
    "updated_at": "2025-10-28 10:00:00"
  }
}
```

### 2.3 注册 Worker

**端点**: `POST /api/workers/register`

**描述**: Worker 客户端初次连接时注册，服务器分配 ID 和认证 token。

**Request Body**:
```json
{
  "node_name": "gpu-node-01",          // 必填: Worker节点名称
  "host_ip": "192.168.1.100",          // 必填: 主机IP地址
  "port": 8000,                        // 必填: 服务端口
  "gpu_info": [                        // 必填: GPU信息列表
    {
      "index": 0,
      "name": "NVIDIA RTX 4090",
      "memory_total": 24576,
      "compute_capability": "8.9"
    }
  ],
  "system_info": {                     // 必填: 系统信息
    "os": "Linux",
    "os_version": "Ubuntu 22.04",
    "cpu_count": 32,
    "cpu_model": "AMD EPYC 7763",
    "memory_total": 65536,
    "disk_total": 2048000
  },
  "version": "1.0.0",                  // 必填: Worker客户端版本
  "location": "北京数据中心",           // 可选: 物理位置
  "tags": ["production", "high-memory"], // 可选: 标签
  "max_concurrent_tasks": 2            // 可选: 最大并发任务数 (默认1)
}
```

**响应示例** (201):
```json
{
  "success": true,
  "message": "Worker registered successfully",
  "data": {
    "id": 1,
    "node_name": "gpu-node-01",
    "token": "eyJhbGci..."  // 认证令牌
  }
}
```

### 2.4 Worker 心跳

**端点**: `POST /api/workers/{worker_id}/heartbeat`

**描述**: Worker 客户端定期上报心跳，更新状态信息。

**Path Parameters**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| worker_id | integer | 是 | Worker ID |

**Request Body**:
```json
{
  "status": "online",              // online/busy/offline/error
  "current_tasks": 1,              // 当前执行的任务数
  "gpu_info": [                    // 最新的GPU状态
    {
      "index": 0,
      "memory_used": 8192,
      "utilization": 65.2,
      "temperature": 72
    }
  ],
  "system_resources": {            // 系统资源使用情况
    "cpu_percent": 45.2,
    "memory_percent": 50.0,
    "disk_percent": 25.0
  }
}
```

**响应示例**:
```json
{
  "success": true,
  "message": "Heartbeat received",
  "data": {
    "id": 1,
    "status": "online"
  }
}
```

### 2.5 更新 Worker 配置

**端点**: `PUT /api/workers/{worker_id}`

**描述**: 更新 Worker 节点的配置信息。

**Request Body**:
```json
{
  "location": "上海数据中心",
  "tags": ["production", "high-memory", "backup"],
  "max_concurrent_tasks": 3,
  "status": "maintenance"
}
```

### 2.6 删除 Worker

**端点**: `DELETE /api/workers/{worker_id}`

**描述**: 删除（下线）Worker 节点。

**响应示例**:
```json
{
  "success": true,
  "message": "Worker deleted successfully",
  "data": null
}
```

### 2.7 测试 Worker 连接

**端点**: `POST /api/workers/{worker_id}/test-connection`

**描述**: 测试与 Worker 节点的网络连接。

**响应示例**:
```json
{
  "success": true,
  "message": "Connection test successful",
  "data": {
    "reachable": true,
    "latency_ms": 15.3,
    "timestamp": "2025-10-28 10:00:00"
  }
}
```

### 2.8 Worker 任务管理

#### 2.8.1 获取 Worker 待执行任务

**端点**: `GET /api/workers/{worker_id}/tasks`

**描述**: Worker 客户端获取待执行的任务列表。

**响应示例**:
```json
{
  "success": true,
  "data": [
    {
      "task_id": 101,
      "task_type": "fusion",  // fusion/merge/fpo/evaluation
      "priority": 1,
      "config": {
        // 任务配置参数
      },
      "assigned_at": "2025-10-28 09:55:00"
    }
  ]
}
```

#### 2.8.2 任务开始通知

**端点**: `POST /api/workers/{worker_id}/tasks/{task_id}/start`

**描述**: Worker 通知服务器任务已开始执行。

**Request Body**:
```json
{
  "started_at": "2025-10-28 10:00:00"
}
```

#### 2.8.3 任务进度更新

**端点**: `POST /api/workers/{worker_id}/tasks/{task_id}/progress`

**描述**: Worker 上报任务执行进度。

**Request Body**:
```json
{
  "progress": 45.5,
  "stage": "模型加载中",
  "eta_seconds": 120
}
```

#### 2.8.4 任务完成通知

**端点**: `POST /api/workers/{worker_id}/tasks/{task_id}/complete`

**描述**: Worker 通知服务器任务已完成。

**Request Body**:
```json
{
  "success": true,
  "result": {
    "output_path": "/models/fused/model_123.pth",
    "metrics": {
      "loss": 0.234,
      "accuracy": 0.892
    }
  },
  "completed_at": "2025-10-28 10:05:00",
  "duration_seconds": 300
}
```

#### 2.8.5 任务失败通知

**端点**: `POST /api/workers/{worker_id}/tasks/{task_id}/fail`

**描述**: Worker 通知服务器任务执行失败。

**Request Body**:
```json
{
  "error": "CUDA out of memory",
  "error_details": "详细错误堆栈...",
  "failed_at": "2025-10-28 10:02:00"
}
```

---

## 3. 模型管理 (Models)

### 基础路径: `/api/dashboard/models`

### 3.1 获取模型列表

**端点**: `GET /api/dashboard/models`

**Query Parameters**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| skip | integer | 否 | 跳过的记录数 (默认: 0) |
| limit | integer | 否 | 返回的记录数 (默认: 100, 最大: 1000) |
| architecture | string | 否 | 按架构筛选 (llama/gpt/bert/t5/mistral/other) |
| status | string | 否 | 按状态筛选 (pending/downloading/ready/failed) |
| keyword | string | 否 | 搜索关键词 (搜索名称、描述) |

**响应示例**:
```json
{
  "success": true,
  "message": "Success",
  "data": [
    {
      "key": "1",
      "id": 1,
      "name": "llama-2-7b",
      "architecture": "llama",
      "parameters": "7B",
      "source": "huggingface",
      "status": "ready",
      "size": 13476838400,
      "sizeDisplay": "12.5 GB",
      "createdAt": "2025-10-28 09:00",
      "updatedAt": "2025-10-28 09:30"
    }
  ]
}
```

### 3.2 获取模型详情

**端点**: `GET /api/dashboard/models/{model_id}`

**响应示例**:
```json
{
  "success": true,
  "message": "Success",
  "data": {
    "id": 1,
    "name": "llama-2-7b",
    "architecture": "llama",
    "parameters": "7B",
    "source": "huggingface",
    "source_url": "meta-llama/Llama-2-7b-hf",
    "status": "ready",
    "size": 13476838400,
    "local_path": "/models/llama-2-7b",
    "config": {
      "hidden_size": 4096,
      "num_hidden_layers": 32,
      "num_attention_heads": 32,
      "vocab_size": 32000
    },
    "description": "LLaMA 2 7B 参数基础模型",
    "tags": ["llama", "base", "7b"],
    "license": "llama2",
    "download_progress": 100.0,
    "created_at": "2025-10-28 09:00:00",
    "updated_at": "2025-10-28 09:30:00"
  }
}
```

### 3.3 导入模型

**端点**: `POST /api/dashboard/models/import`

**Request Body**:
```json
{
  "name": "llama-2-7b",                    // 必填: 模型名称
  "architecture": "llama",                 // 必填: 架构类型
  "parameters": "7B",                      // 必填: 参数规模
  "source": "huggingface",                 // 必填: 来源
  "source_url": "meta-llama/Llama-2-7b-hf", // 必填: 源URL
  "description": "LLaMA 2 7B基础模型",      // 可选: 描述
  "tags": ["llama", "base"],               // 可选: 标签
  "auto_download": true                    // 可选: 是否自动下载
}
```

**响应示例** (201):
```json
{
  "success": true,
  "message": "Model imported successfully",
  "data": {
    "id": 1,
    "name": "llama-2-7b",
    "status": "downloading"
  }
}
```

### 3.4 删除模型

**端点**: `DELETE /api/dashboard/models/{model_id}`

**Query Parameters**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| delete_files | boolean | 否 | 是否删除本地文件 (默认: false) |

**响应示例**:
```json
{
  "success": true,
  "message": "Model deleted successfully",
  "data": null
}
```

### 3.5 更新模型信息

**端点**: `PUT /api/dashboard/models/{model_id}`

**Request Body**:
```json
{
  "description": "更新后的描述",
  "tags": ["llama", "base", "updated"],
  "config": {
    // 更新的配置参数
  }
}
```

---

## 4. 模型融合 (Fusion)

### 基础路径: `/api/dashboard/fusion`

### 4.1 获取融合任务列表

**端点**: `GET /api/dashboard/fusion`

**Query Parameters**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| skip | integer | 否 | 跳过的记录数 (默认: 0) |
| limit | integer | 否 | 返回的记录数 (默认: 100) |
| status | string | 否 | 按状态筛选 (pending/running/completed/failed) |

**响应示例**:
```json
{
  "success": true,
  "message": "Success",
  "data": [
    {
      "id": 1,
      "name": "Fusion Task 1",
      "method": "ties",
      "status": "completed",
      "source_models": [1, 2, 3],
      "progress": 100,
      "worker_id": 1,
      "created_at": "2025-10-28 09:00:00",
      "completed_at": "2025-10-28 09:30:00"
    }
  ]
}
```

### 4.2 创建融合任务

**端点**: `POST /api/dashboard/fusion`

**Request Body**:
```json
{
  "name": "My Fusion Task",            // 必填: 任务名称
  "description": "融合三个模型",        // 可选: 描述
  "method": "ties",                    // 必填: 融合方法 (ties/dare/slerp/linear)
  "source_models": [1, 2, 3],          // 必填: 源模型ID列表
  "weights": [0.4, 0.3, 0.3],          // 必填: 模型权重 (总和为1)
  "config": {                          // 可选: 融合配置
    "density": 0.5,
    "epsilon": 0.01
  },
  "worker_id": 1                       // 可选: 指定Worker (不指定则自动分配)
}
```

**响应示例** (201):
```json
{
  "success": true,
  "message": "Fusion task created successfully",
  "data": {
    "id": 1,
    "name": "My Fusion Task",
    "status": "pending"
  }
}
```

### 4.3 获取融合任务详情

**端点**: `GET /api/dashboard/fusion/{task_id}`

**响应示例**:
```json
{
  "success": true,
  "data": {
    "id": 1,
    "name": "My Fusion Task",
    "description": "融合三个模型",
    "method": "ties",
    "status": "running",
    "progress": 45.5,
    "source_models": [
      {
        "id": 1,
        "name": "llama-2-7b",
        "weight": 0.4
      },
      {
        "id": 2,
        "name": "llama-2-7b-chat",
        "weight": 0.3
      },
      {
        "id": 3,
        "name": "llama-2-7b-code",
        "weight": 0.3
      }
    ],
    "config": {
      "density": 0.5,
      "epsilon": 0.01
    },
    "worker_id": 1,
    "worker_name": "gpu-node-01",
    "output_model_id": null,
    "logs": [
      {
        "timestamp": "2025-10-28 10:00:00",
        "level": "info",
        "message": "开始加载模型..."
      }
    ],
    "error": null,
    "created_at": "2025-10-28 09:00:00",
    "started_at": "2025-10-28 09:01:00",
    "completed_at": null,
    "duration_seconds": null
  }
}
```

### 4.4 取消融合任务

**端点**: `POST /api/dashboard/fusion/{task_id}/cancel`

**响应示例**:
```json
{
  "success": true,
  "message": "Fusion task cancelled",
  "data": null
}
```

### 4.5 删除融合任务

**端点**: `DELETE /api/dashboard/fusion/{task_id}`

**Query Parameters**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| delete_output | boolean | 否 | 是否删除输出模型 (默认: false) |

---

## 5. 模型合并 (MergeKit)

### 基础路径: `/api/dashboard/mergekit`

MergeKit 模块提供更高级的模型合并功能，支持多种合并策略。

### 5.1 获取合并任务列表

**端点**: `GET /api/dashboard/mergekit`

类似 Fusion API，参数和响应格式相同。

### 5.2 创建合并任务

**端点**: `POST /api/dashboard/mergekit`

**Request Body**:
```json
{
  "name": "My Merge Task",
  "method": "task_arithmetic",  // task_arithmetic/linear/slerp/dare_ties
  "source_models": [1, 2],
  "base_model": 1,              // 基础模型ID (某些方法需要)
  "merge_config": {
    "weight": 0.5,
    "normalize": true
  }
}
```

---

## 6. FPO 优化

### 基础路径: `/api/dashboard/infifpo`

FPO (Fine-tuning with Parameter Optimization) 模块用于模型微调和优化。

### 6.1 获取 FPO 任务列表

**端点**: `GET /api/dashboard/infifpo`

### 6.2 创建 FPO 任务

**端点**: `POST /api/dashboard/infifpo`

**Request Body**:
```json
{
  "name": "My FPO Task",
  "model_id": 1,                 // 要优化的模型
  "dataset": "alpaca",           // 数据集名称
  "optimization_config": {
    "learning_rate": 0.0001,
    "batch_size": 8,
    "epochs": 3,
    "lora_r": 8,
    "lora_alpha": 16
  }
}
```

---

## 7. 排行榜 (Leaderboard)

### 基础路径: `/api/dashboard/leaderboard`

### 7.1 获取排行榜

**端点**: `GET /api/dashboard/leaderboard`

**Query Parameters**:
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| metric | string | 否 | 按指标排序 (accuracy/loss/speed) |
| architecture | string | 否 | 按架构筛选 |
| limit | integer | 否 | 返回数量 (默认: 100) |

**响应示例**:
```json
{
  "success": true,
  "data": [
    {
      "rank": 1,
      "model_id": 5,
      "model_name": "fused-llama-expert",
      "architecture": "llama",
      "parameters": "7B",
      "metrics": {
        "accuracy": 0.892,
        "loss": 0.234,
        "perplexity": 5.67,
        "throughput": 1234.5
      },
      "fusion_method": "ties",
      "created_at": "2025-10-28 10:00:00",
      "updated_at": "2025-10-28 11:00:00"
    }
  ]
}
```

### 7.2 提交评测结果

**端点**: `POST /api/dashboard/leaderboard/submit`

**Request Body**:
```json
{
  "model_id": 5,
  "benchmark": "mmlu",           // 评测基准
  "metrics": {
    "accuracy": 0.892,
    "loss": 0.234
  },
  "hardware": "A100-40GB",
  "notes": "使用默认推理参数"
}
```

---

## 认证和授权

### 使用 Access Token

对于需要认证的端点，在请求头中包含 JWT token:

```bash
Authorization: Bearer <access_token>
```

### Token 过期处理

当 access token 过期 (401 错误)，使用 refresh token 获取新的 access token:

```bash
POST /v1/auth/refresh
Content-Type: application/json

{
  "refresh_token": "your_refresh_token"
}
```

### 权限级别

| 角色 | 权限 |
|------|------|
| admin | 完全访问所有端点 |
| user | 访问模型、任务创建和查看 |
| guest | 仅查看公开内容 |

---

## 错误处理

### 常见错误响应

#### 参数验证错误 (400)
```json
{
  "success": false,
  "message": "Invalid parameters: 'weights' must sum to 1.0",
  "data": null
}
```

#### 资源不存在 (404)
```json
{
  "success": false,
  "message": "Model with ID 999 not found",
  "data": null
}
```

#### 权限不足 (403)
```json
{
  "success": false,
  "message": "Admin permission required",
  "data": null
}
```

#### 服务器错误 (500)
```json
{
  "success": false,
  "message": "Internal server error",
  "data": null
}
```

---

## 分页和筛选

大多数列表端点支持分页和筛选：

### 分页参数
- `skip`: 跳过的记录数 (默认: 0)
- `limit`: 返回的记录数 (默认: 100, 最大: 1000)

### 排序参数
- `sort_by`: 排序字段 (created_at/updated_at/name)
- `order`: 排序方向 (asc/desc)

### 示例
```
GET /api/dashboard/models?skip=20&limit=10&sort_by=created_at&order=desc&architecture=llama
```

---

## WebSocket 实时通信

对于长时间运行的任务（如模型融合、训练），可以使用 WebSocket 获取实时进度更新。

### 连接端点
```
ws://localhost:8000/ws/tasks/{task_id}
```

### 消息格式
```json
{
  "type": "progress",
  "data": {
    "task_id": 1,
    "progress": 45.5,
    "stage": "模型加载中",
    "eta_seconds": 120
  }
}
```

---

## 批量操作

某些端点支持批量操作：

### 批量删除模型
**端点**: `POST /api/dashboard/models/batch-delete`

**Request Body**:
```json
{
  "model_ids": [1, 2, 3, 4],
  "delete_files": false
}
```

### 批量更新状态
**端点**: `POST /api/dashboard/workers/batch-update-status`

**Request Body**:
```json
{
  "worker_ids": [1, 2, 3],
  "status": "maintenance"
}
```

---

## 速率限制

API 实施速率限制以防止滥用：

- **认证端点**: 每分钟 10 次请求
- **一般端点**: 每分钟 60 次请求
- **批量操作**: 每分钟 5 次请求

超过限制将返回 429 Too Many Requests。

---

## API 版本控制

当前 API 版本: **v1**

认证端点使用 `/v1/auth/*` 路径
其他端点使用 `/api/dashboard/*` 或 `/api/workers/*` 路径

未来版本将使用 `/v2/` 前缀，旧版本将保持向后兼容。

---

## 健康检查

### 端点: `GET /health`

检查 API 服务健康状态。

**响应示例**:
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2025-10-28T10:00:00Z",
  "services": {
    "database": "connected",
    "workers": "online",
    "storage": "available"
  }
}
```

---

## 联系和支持

- **文档**: [完整文档](https://docs.fusionplatform.com)
- **API 问题**: 提交 Issue 到项目仓库
- **认证文档**: [AUTH_API.md](./AUTH_API.md)

---

## 更新日志

### v1.0.0 (2025-10-28)
- ✅ 完整的 REST API 实现
- ✅ OAuth 2.0 认证系统
- ✅ Worker 节点管理
- ✅ 模型管理和融合
- ✅ 任务调度和监控
- ✅ 实时进度更新
- ✅ 排行榜系统

---

**最后更新**: 2025-10-28
**API 版本**: v1.0.0
