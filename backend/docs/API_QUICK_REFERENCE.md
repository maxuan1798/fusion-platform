# API Quick Reference

快速查找所有 API 端点的简明参考指南。

## 认证端点 (Authentication)

| 方法 | 端点 | 说明 | 认证 |
|------|------|------|------|
| POST | `/v1/auth/register` | 用户注册 | ❌ |
| POST | `/v1/auth/login` | 用户登录 | ❌ |
| POST | `/v1/auth/refresh` | 刷新访问令牌 | ❌ |
| GET | `/v1/auth/me` | 获取当前用户信息 | ✅ |
| POST | `/v1/auth/logout` | 用户登出 | ✅ |
| POST | `/v1/auth/reset-password/request` | 请求密码重置 | ❌ |
| POST | `/v1/auth/reset-password/confirm` | 确认密码重置 | ❌ |
| POST | `/v1/auth/change-password` | 修改密码 | ✅ |

## Worker 管理 (GPU Workers)

| 方法 | 端点 | 说明 | 认证 |
|------|------|------|------|
| GET | `/api/workers` | 获取 Worker 列表 | ✅ |
| GET | `/api/workers/{id}` | 获取 Worker 详情 | ✅ |
| POST | `/api/workers/register` | 注册新 Worker | ❌ |
| PUT | `/api/workers/{id}` | 更新 Worker 配置 | ✅ |
| DELETE | `/api/workers/{id}` | 删除 Worker | ✅ |
| POST | `/api/workers/{id}/heartbeat` | Worker 心跳上报 | ❌ |
| POST | `/api/workers/{id}/test-connection` | 测试 Worker 连接 | ✅ |

### Worker 任务管理

| 方法 | 端点 | 说明 |
|------|------|------|
| GET | `/api/workers/{id}/tasks` | 获取待执行任务 |
| POST | `/api/workers/{id}/tasks/{task_id}/start` | 任务开始通知 |
| POST | `/api/workers/{id}/tasks/{task_id}/progress` | 任务进度更新 |
| POST | `/api/workers/{id}/tasks/{task_id}/complete` | 任务完成通知 |
| POST | `/api/workers/{id}/tasks/{task_id}/fail` | 任务失败通知 |

## 模型管理 (Models)

| 方法 | 端点 | 说明 | 认证 |
|------|------|------|------|
| GET | `/api/dashboard/models` | 获取模型列表 | ✅ |
| GET | `/api/dashboard/models/{id}` | 获取模型详情 | ✅ |
| POST | `/api/dashboard/models/import` | 导入新模型 | ✅ |
| PUT | `/api/dashboard/models/{id}` | 更新模型信息 | ✅ |
| DELETE | `/api/dashboard/models/{id}` | 删除模型 | ✅ |
| POST | `/api/dashboard/models/batch-delete` | 批量删除模型 | ✅ |

## 模型融合 (Fusion)

| 方法 | 端点 | 说明 | 认证 |
|------|------|------|------|
| GET | `/api/dashboard/fusion` | 获取融合任务列表 | ✅ |
| GET | `/api/dashboard/fusion/{id}` | 获取任务详情 | ✅ |
| POST | `/api/dashboard/fusion` | 创建融合任务 | ✅ |
| POST | `/api/dashboard/fusion/{id}/cancel` | 取消任务 | ✅ |
| DELETE | `/api/dashboard/fusion/{id}` | 删除任务 | ✅ |

## 模型合并 (MergeKit)

| 方法 | 端点 | 说明 | 认证 |
|------|------|------|------|
| GET | `/api/dashboard/mergekit` | 获取合并任务列表 | ✅ |
| GET | `/api/dashboard/mergekit/{id}` | 获取任务详情 | ✅ |
| POST | `/api/dashboard/mergekit` | 创建合并任务 | ✅ |
| POST | `/api/dashboard/mergekit/{id}/cancel` | 取消任务 | ✅ |
| DELETE | `/api/dashboard/mergekit/{id}` | 删除任务 | ✅ |

## FPO 优化 (Fine-tuning)

| 方法 | 端点 | 说明 | 认证 |
|------|------|------|------|
| GET | `/api/dashboard/infifpo` | 获取 FPO 任务列表 | ✅ |
| GET | `/api/dashboard/infifpo/{id}` | 获取任务详情 | ✅ |
| POST | `/api/dashboard/infifpo` | 创建 FPO 任务 | ✅ |
| POST | `/api/dashboard/infifpo/{id}/cancel` | 取消任务 | ✅ |
| DELETE | `/api/dashboard/infifpo/{id}` | 删除任务 | ✅ |

## 排行榜 (Leaderboard)

| 方法 | 端点 | 说明 | 认证 |
|------|------|------|------|
| GET | `/api/dashboard/leaderboard` | 获取排行榜 | ❌ |
| POST | `/api/dashboard/leaderboard/submit` | 提交评测结果 | ✅ |

## 系统端点

| 方法 | 端点 | 说明 | 认证 |
|------|------|------|------|
| GET | `/health` | 健康检查 | ❌ |

## 常用查询参数

### 分页参数
- `skip`: 跳过记录数 (默认: 0)
- `limit`: 返回记录数 (默认: 100)
- `sort_by`: 排序字段
- `order`: 排序方向 (asc/desc)

### 筛选参数
- `status`: 按状态筛选
- `architecture`: 按架构筛选
- `keyword`: 关键词搜索

## 响应格式

### 成功响应
```json
{
  "success": true,
  "message": "操作描述",
  "data": { /* 数据 */ }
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

## HTTP 状态码

- `200` - 成功
- `201` - 创建成功
- `400` - 参数错误
- `401` - 未认证
- `403` - 权限不足
- `404` - 资源不存在
- `409` - 资源冲突
- `500` - 服务器错误

## 认证方式

使用 JWT Bearer Token:

```bash
Authorization: Bearer <access_token>
```

## 基础 URL

- 生产环境: `https://api.fusionplatform.com`
- 开发环境: `http://localhost:8000`

## 详细文档

- [完整 API 文档](./API_ROUTES_DOCUMENTATION.md)
- [认证 API 文档](./AUTH_API.md)

---

**版本**: v1.0.0
**更新**: 2025-10-28
