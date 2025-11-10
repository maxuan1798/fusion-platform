# Authentication API Documentation

完整的 OAuth 2.0 认证系统文档，包含 JWT Token 认证、用户管理和密码重置功能。

## 概述

本系统实现了基于 JWT (JSON Web Tokens) 的认证机制，支持：

- 用户注册和登录
- Access Token (短期) 和 Refresh Token (长期) 机制
- 密码重置
- Token 撤销
- 基于角色的访问控制 (RBAC)

## 认证流程

```
┌─────────┐                                        ┌─────────┐
│ Client  │                                        │ Backend │
└────┬────┘                                        └────┬────┘
     │                                                  │
     │  1. POST /v1/auth/login                         │
     │     {email, password}                           │
     ├─────────────────────────────────────────────────>
     │                                                  │
     │  2. Response: {access_token, refresh_token}     │
     <─────────────────────────────────────────────────┤
     │                                                  │
     │  3. GET /v1/auth/me                             │
     │     Authorization: Bearer <access_token>        │
     ├─────────────────────────────────────────────────>
     │                                                  │
     │  4. Response: {user}                            │
     <─────────────────────────────────────────────────┤
     │                                                  │
     │  (Access Token 过期)                            │
     │                                                  │
     │  5. POST /v1/auth/refresh                       │
     │     {refresh_token}                             │
     ├─────────────────────────────────────────────────>
     │                                                  │
     │  6. Response: {access_token}                    │
     <─────────────────────────────────────────────────┤
     │                                                  │
```

## API 端点

### 基础 URL

```
http://localhost:8000/v1/auth
```

---

## 1. 用户注册

注册新用户账户。

**URL**: `POST /v1/auth/register`

**请求头**:
```json
Content-Type: application/json
```

**请求体**:
```json
{
  "email": "user@example.com",
  "username": "username",
  "password": "password123",
  "full_name": "User Name" // 可选
}
```

**成功响应** (201 Created):
```json
{
  "success": true,
  "message": "User registered successfully",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "username": "username",
    "full_name": "User Name"
  }
}
```

**错误响应**:

- **400 Bad Request**: 缺少必需字段或密码太短
```json
{
  "success": false,
  "message": "Email, username and password are required"
}
```

- **409 Conflict**: 邮箱或用户名已存在
```json
{
  "success": false,
  "message": "邮箱已被注册"
}
```

**示例**:
```bash
curl -X POST http://localhost:8000/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "username": "myusername",
    "password": "securepass123",
    "full_name": "John Doe"
  }'
```

---

## 2. 用户登录

使用邮箱和密码登录，获取访问令牌。

**URL**: `POST /v1/auth/login`

**请求头**:
```json
Content-Type: application/json
```

**请求体**:
```json
{
  "email": "user@example.com",
  "password": "password123"
}
```

**成功响应** (200 OK):
```json
{
  "access_token": "eyJhbGci...",
  "refresh_token": "JrT5osf9...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "user": {
    "id": 1,
    "email": "user@example.com",
    "username": "username",
    "full_name": "User Name",
    "role": "user",
    "avatar_url": null
  }
}
```

**字段说明**:
- `access_token`: JWT 访问令牌，1小时有效
- `refresh_token`: 刷新令牌，30天有效
- `expires_in`: 访问令牌过期时间（秒）
- `user`: 用户基本信息

**错误响应**:

- **400 Bad Request**: 缺少必需字段
```json
{
  "success": false,
  "message": "Email and password are required"
}
```

- **401 Unauthorized**: 邮箱或密码错误
```json
{
  "success": false,
  "message": "Invalid email or password"
}
```

**示例**:
```bash
curl -X POST http://localhost:8000/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "password123"
  }'
```

---

## 3. 刷新访问令牌

使用 refresh token 获取新的 access token。

**URL**: `POST /v1/auth/refresh`

**请求头**:
```json
Content-Type: application/json
```

**请求体**:
```json
{
  "refresh_token": "JrT5osf9uCHxPM7b2gkC1Q..."
}
```

**成功响应** (200 OK):
```json
{
  "access_token": "eyJhbGci...",
  "token_type": "Bearer",
  "expires_in": 3600
}
```

**错误响应**:

- **400 Bad Request**: 缺少 refresh token
- **401 Unauthorized**: refresh token 无效或已过期

**示例**:
```bash
curl -X POST http://localhost:8000/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{
    "refresh_token": "YOUR_REFRESH_TOKEN"
  }'
```

---

## 4. 获取当前用户信息

获取当前登录用户的详细信息。

**URL**: `GET /v1/auth/me`

**请求头**:
```json
Authorization: Bearer <access_token>
```

**成功响应** (200 OK):
```json
{
  "success": true,
  "user": {
    "id": 1,
    "email": "user@example.com",
    "username": "username",
    "full_name": "User Name",
    "role": "user",
    "avatar_url": null,
    "is_active": true,
    "is_verified": false,
    "last_login": "2025-10-28 01:27:11",
    "created_at": "2025-10-28 01:26:18"
  }
}
```

**错误响应**:

- **401 Unauthorized**: Token 缺失、无效或已过期
- **404 Not Found**: 用户不存在

**示例**:
```bash
curl -X GET http://localhost:8000/v1/auth/me \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

---

## 5. 用户登出

撤销 refresh token，使其无法继续使用。

**URL**: `POST /v1/auth/logout`

**请求头**:
```json
Authorization: Bearer <access_token>
Content-Type: application/json
```

**请求体**:
```json
{
  "refresh_token": "JrT5osf9..."
}
```

**成功响应** (200 OK):
```json
{
  "success": true,
  "message": "Logged out successfully"
}
```

**错误响应**:

- **400 Bad Request**: 缺少 refresh token
- **401 Unauthorized**: access token 无效
- **404 Not Found**: refresh token 未找到

**示例**:
```bash
curl -X POST http://localhost:8000/v1/auth/logout \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "refresh_token": "YOUR_REFRESH_TOKEN"
  }'
```

---

## 6. 请求密码重置

生成密码重置令牌（生产环境应发送邮件）。

**URL**: `POST /v1/auth/reset-password/request`

**请求头**:
```json
Content-Type: application/json
```

**请求体**:
```json
{
  "email": "user@example.com"
}
```

**成功响应** (200 OK):
```json
{
  "success": true,
  "message": "Password reset token generated",
  "reset_token": "OwMUyhZ93sNTV7mU..." // 仅开发环境返回
}
```

**注意**:
- 生产环境应该通过邮件发送重置链接，不应直接返回 token
- 为了安全，即使邮箱不存在也返回成功响应

**示例**:
```bash
curl -X POST http://localhost:8000/v1/auth/reset-password/request \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com"
  }'
```

---

## 7. 确认密码重置

使用重置令牌设置新密码。

**URL**: `POST /v1/auth/reset-password/confirm`

**请求头**:
```json
Content-Type: application/json
```

**请求体**:
```json
{
  "reset_token": "OwMUyhZ93sNTV7mU...",
  "new_password": "newpassword123"
}
```

**成功响应** (200 OK):
```json
{
  "success": true,
  "message": "Password reset successfully"
}
```

**错误响应**:

- **400 Bad Request**: 缺少必需字段、密码太短或 token 无效/过期
```json
{
  "success": false,
  "message": "Invalid or expired reset token"
}
```

**注意**:
- 密码重置后，所有该用户的 refresh token 将被撤销
- 用户需要重新登录

**示例**:
```bash
curl -X POST http://localhost:8000/v1/auth/reset-password/confirm \
  -H "Content-Type: application/json" \
  -d '{
    "reset_token": "YOUR_RESET_TOKEN",
    "new_password": "mynewpassword123"
  }'
```

---

## 8. 修改密码

用户修改密码（需要旧密码验证）。

**URL**: `POST /v1/auth/change-password`

**请求头**:
```json
Authorization: Bearer <access_token>
Content-Type: application/json
```

**请求体**:
```json
{
  "old_password": "oldpassword123",
  "new_password": "newpassword456"
}
```

**成功响应** (200 OK):
```json
{
  "success": true,
  "message": "Password changed successfully. Please login again."
}
```

**错误响应**:

- **400 Bad Request**: 缺少必需字段或新密码太短
- **401 Unauthorized**: 旧密码错误或 token 无效
- **404 Not Found**: 用户不存在

**注意**:
- 修改密码后，所有该用户的 refresh token 将被撤销
- 用户需要重新登录

**示例**:
```bash
curl -X POST http://localhost:8000/v1/auth/change-password \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "old_password": "oldpass123",
    "new_password": "newpass456"
  }'
```

---

## 认证中间件

### Token 验证装饰器

保护需要认证的端点：

```python
from api.routes.auth_routes import token_required

@app.route('/protected', methods=['GET'])
@token_required
def protected_route(payload):
    """payload 包含 JWT 中的用户信息"""
    user_id = payload.get('sub')
    email = payload.get('email')
    role = payload.get('role')

    return jsonify({"message": "Protected resource"})
```

### 管理员权限装饰器

仅允许管理员访问：

```python
from api.routes.auth_routes import admin_required

@app.route('/admin-only', methods=['GET'])
@admin_required
def admin_route(payload):
    """仅管理员可访问"""
    return jsonify({"message": "Admin resource"})
```

---

## Token 格式

### Access Token (JWT)

**Header**:
```json
{
  "alg": "HS256",
  "typ": "JWT"
}
```

**Payload**:
```json
{
  "sub": "1",           // User ID
  "email": "user@example.com",
  "role": "user",       // 用户角色
  "type": "access",     // Token 类型
  "exp": 1761618431,    // 过期时间 (Unix timestamp)
  "iat": 1761614831     // 签发时间 (Unix timestamp)
}
```

### Refresh Token

- 格式: URL-safe base64 编码的随机字符串 (64字节)
- 存储: 数据库中
- 有效期: 30天
- 关联信息: user_id, user_agent, ip_address, is_revoked

---

## 用户角色

系统支持以下用户角色：

| 角色 | 说明 | 权限 |
|------|------|------|
| `admin` | 管理员 | 完全访问权限 |
| `user` | 普通用户 | 标准访问权限 |
| `guest` | 访客 | 受限访问权限 |

---

## 数据库模型

### UserRecord (用户表)

```python
{
  "id": Integer,              # 用户ID
  "email": String(255),       # 邮箱 (唯一)
  "username": String(100),    # 用户名 (唯一)
  "password_hash": String,    # 密码哈希
  "full_name": String,        # 全名
  "avatar_url": String,       # 头像URL
  "role": Enum,               # 用户角色
  "is_active": Boolean,       # 是否激活
  "is_verified": Boolean,     # 是否验证
  "reset_token": String,      # 密码重置令牌
  "reset_token_expires": DateTime, # 重置令牌过期时间
  "last_login": DateTime,     # 最后登录时间
  "created_at": DateTime,     # 创建时间
  "updated_at": DateTime      # 更新时间
}
```

### RefreshTokenRecord (刷新令牌表)

```python
{
  "id": Integer,
  "user_id": Integer,         # 用户ID (外键)
  "token": String(500),       # 刷新令牌 (唯一)
  "expires_at": DateTime,     # 过期时间
  "is_revoked": Boolean,      # 是否已撤销
  "user_agent": String,       # 客户端标识
  "ip_address": String,       # IP地址
  "created_at": DateTime      # 创建时间
}
```

---

## 安全配置

### JWT 配置

```python
JWT_SECRET_KEY = "your-secret-key-change-in-production"  # 必须修改！
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60    # 1小时
REFRESH_TOKEN_EXPIRE_DAYS = 30      # 30天
```

### 密码要求

- 最小长度: 6 字符
- 哈希算法: bcrypt
- Salt: 自动生成

---

## 创建管理员用户

使用提供的脚本创建管理员：

```bash
cd backend
python scripts/create_admin.py
```

**默认管理员账户**:
- Email: `admin@fusionplatform.com`
- Username: `admin`
- Password: `admin123`
- Role: `admin`

**重要**: 首次登录后立即修改密码！

---

## 前端集成示例

### 登录流程

```typescript
// 1. 登录
const login = async (email: string, password: string) => {
  const response = await fetch('/v1/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password })
  });

  const data = await response.json();

  // 保存 tokens
  localStorage.setItem('access_token', data.access_token);
  localStorage.setItem('refresh_token', data.refresh_token);

  return data.user;
};

// 2. 使用 access token 调用 API
const fetchProtectedResource = async () => {
  const token = localStorage.getItem('access_token');

  const response = await fetch('/api/protected', {
    headers: {
      'Authorization': `Bearer ${token}`
    }
  });

  if (response.status === 401) {
    // Token 过期，刷新
    await refreshToken();
    return fetchProtectedResource(); // 重试
  }

  return response.json();
};

// 3. 刷新 token
const refreshToken = async () => {
  const refreshToken = localStorage.getItem('refresh_token');

  const response = await fetch('/v1/auth/refresh', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: refreshToken })
  });

  const data = await response.json();
  localStorage.setItem('access_token', data.access_token);
};

// 4. 登出
const logout = async () => {
  const token = localStorage.getItem('access_token');
  const refreshToken = localStorage.getItem('refresh_token');

  await fetch('/v1/auth/logout', {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({ refresh_token: refreshToken })
  });

  // 清除本地存储
  localStorage.removeItem('access_token');
  localStorage.removeItem('refresh_token');
};
```

---

## 测试示例

### 1. 注册用户

```bash
curl -X POST http://localhost:8000/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "username": "testuser",
    "password": "test123456",
    "full_name": "Test User"
  }'
```

### 2. 登录

```bash
curl -X POST http://localhost:8000/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "test123456"
  }'
```

### 3. 访问受保护端点

```bash
curl -X GET http://localhost:8000/v1/auth/me \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### 4. 刷新 Token

```bash
curl -X POST http://localhost:8000/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{
    "refresh_token": "YOUR_REFRESH_TOKEN"
  }'
```

---

## 错误代码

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

## 注意事项

### 生产环境配置

1. **修改 JWT Secret Key**:
   - 在环境变量中设置: `JWT_SECRET_KEY=your-very-long-random-secret-key`

2. **启用 HTTPS**:
   - 所有认证端点必须通过 HTTPS 访问

3. **配置邮件服务**:
   - 密码重置功能需要邮件服务支持

4. **Token 安全**:
   - Access Token 存储在内存中（前端变量）
   - Refresh Token 可存储在 httpOnly cookie 中（更安全）

5. **修改默认密码**:
   - 立即修改管理员默认密码

6. **启用日志监控**:
   - 记录所有认证相关操作
   - 监控异常登录行为

---

## 故障排查

### Token 验证失败

1. 检查 token 是否已过期
2. 确认 JWT_SECRET_KEY 配置正确
3. 验证 token 格式: `Bearer <token>`

### 密码重置不工作

1. 检查 reset token 是否过期（1小时有效期）
2. 确认数据库中 token 存在且未使用

### 登录失败

1. 验证邮箱和密码是否正确
2. 检查用户是否被激活 (is_active)
3. 查看后端日志了解详细错误

---

## 更新日志

### v1.0.0 (2025-10-28)

- ✅ 完整的 OAuth 2.0 认证系统
- ✅ JWT Access Token 和 Refresh Token
- ✅ 用户注册、登录、登出
- ✅ 密码重置和修改
- ✅ 基于角色的访问控制
- ✅ 管理员用户创建脚本
- ✅ 完整的 API 文档

---

## 支持

如有问题或建议，请提交 Issue 到项目仓库。
