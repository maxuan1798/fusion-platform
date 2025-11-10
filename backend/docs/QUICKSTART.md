# 快速开始指南

## 方法一：Docker Compose（推荐）

最简单的方式，一键启动包含 MySQL 和 Backend 的完整环境。

```bash
# 进入 backend 目录
cd backend

# 启动服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 初始化数据库（创建示例数据）
docker-compose exec backend python scripts/init_db.py

# 停止服务
docker-compose down
```

访问 http://localhost:8000 查看 API

## 方法二：本地开发

### 1. 安装 MySQL

确保已安装 MySQL 5.7 或更高版本。

### 2. 创建虚拟环境

```bash
cd backend
python -m venv venv

# macOS/Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

### 4. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件，修改数据库配置：

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=fusion_platform
```

### 5. 创建数据库

```bash
mysql -u root -p < scripts/create_db.sql
```

或者手动创建：

```sql
CREATE DATABASE fusion_platform CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 6. 初始化数据库

```bash
python scripts/init_db.py
```

### 7. 启动服务

```bash
python app.py
```

服务将在 http://localhost:8000 启动。

## 测试 API

### 使用 curl

```bash
# 健康检查
curl http://localhost:8000/health

# 获取模型列表
curl http://localhost:8000/api/models

# 获取统计信息
curl http://localhost:8000/api/models/statistics

# 导入 Hugging Face 模型
curl -X POST http://localhost:8000/api/models/import/huggingface \
  -H "Content-Type: application/json" \
  -d '{
    "repoUrl": "https://huggingface.co/Qwen/Qwen-7B",
    "version": "main",
    "alias": "Qwen-7B"
  }'
```

### 使用 Postman

导入以下集合来测试所有 API：

```json
{
  "info": {
    "name": "Fusion Platform API",
    "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
  },
  "item": [
    {
      "name": "Get Models",
      "request": {
        "method": "GET",
        "url": "http://localhost:8000/api/models"
      }
    }
  ]
}
```

## 前端集成

### 修改前端 API 配置

在前端项目中，创建 API 客户端：

```typescript
// lib/api/models.ts
const API_BASE_URL = 'http://localhost:8000/api'

export async function getModels(params?: {
  skip?: number
  limit?: number
  architecture?: string
  status?: string
  keyword?: string
}) {
  const queryString = new URLSearchParams(params as any).toString()
  const response = await fetch(`${API_BASE_URL}/models?${queryString}`)
  return response.json()
}

export async function importFromHuggingFace(data: {
  repoUrl: string
  version?: string
  alias?: string
}) {
  const response = await fetch(`${API_BASE_URL}/models/import/huggingface`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  })
  return response.json()
}

// 更多 API 方法...
```

### 在组件中使用

```typescript
// app/dashboard/models/page.tsx
import { useEffect, useState } from 'react'
import { getModels } from '@/lib/api/models'

export default function ModelsPage() {
  const [models, setModels] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    async function fetchModels() {
      try {
        const result = await getModels()
        if (result.success) {
          setModels(result.data)
        }
      } catch (error) {
        console.error('Failed to fetch models:', error)
      } finally {
        setLoading(false)
      }
    }

    fetchModels()
  }, [])

  // 渲染逻辑...
}
```

## 常见问题

### 1. 数据库连接失败

**错误**: `Can't connect to MySQL server`

**解决方法**:
- 检查 MySQL 是否运行: `mysql -u root -p`
- 验证 .env 中的数据库配置
- 确保数据库 `fusion_platform` 已创建

### 2. 端口已被占用

**错误**: `Address already in use`

**解决方法**:
```bash
# 查找占用 8000 端口的进程
lsof -i :8000

# 杀死进程
kill -9 <PID>

# 或者修改 .env 中的端口
SERVER_PORT=8001
```

### 3. 导入路径错误

**错误**: `ModuleNotFoundError: No module named 'backend'`

**解决方法**:
```bash
# 确保在 backend 目录下运行
cd backend

# 或设置 PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
```

## 下一步

- 查看 [README.md](README.md) 了解完整文档
- 查看 API 接口文档了解所有端点
- 阅读架构设计了解代码结构
- 开始开发新功能

## 生产部署

### 使用 Gunicorn

```bash
pip install gunicorn

# 启动 4 个 worker
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

### 使用 Supervisor

创建 `/etc/supervisor/conf.d/fusion-backend.conf`:

```ini
[program:fusion-backend]
directory=/path/to/backend
command=/path/to/venv/bin/gunicorn -w 4 -b 0.0.0.0:8000 app:app
user=www-data
autostart=true
autorestart=true
stderr_logfile=/var/log/fusion-backend.err.log
stdout_logfile=/var/log/fusion-backend.out.log
```

### 使用 Nginx

创建 `/etc/nginx/sites-available/fusion-backend`:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```
