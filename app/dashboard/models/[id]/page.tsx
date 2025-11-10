"use client"

import { useState, useEffect } from "react"
import { useParams, useRouter } from "next/navigation"
import { Card, Button, Descriptions, Tag, Space, Spin, Alert, App } from "antd"
import { ArrowLeft, Edit, Download, Eye, Trash2 } from "lucide-react"
import { apiClient, ModelRecord } from "@/lib/api"

export default function ModelDetailPage() {
  const params = useParams()
  const router = useRouter()
  const { message } = App.useApp()
  const [model, setModel] = useState<ModelRecord | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const modelId = parseInt(params.id as string)

  const fetchModelDetail = async () => {
    try {
      setLoading(true)
      const response = await apiClient.getModel(modelId)
      if (response.success) {
        setModel(response.data)
        setError(null)
      } else {
        setError(response.message || "获取模型详情失败")
      }
    } catch (error) {
      console.error("Failed to fetch model detail:", error)
      setError("获取模型详情失败")
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (modelId) {
      fetchModelDetail()
    }
  }, [modelId])

  const handleEdit = () => {
    router.push(`/dashboard/models/${modelId}/edit`)
  }

  const handleDelete = async () => {
    try {
      const response = await apiClient.deleteModel(modelId)
      if (response.success) {
        message.success("删除成功")
        router.push("/dashboard/models")
      } else {
        message.error(response.message || "删除失败")
      }
    } catch (error) {
      console.error("Failed to delete model:", error)
      message.error("删除失败")
    }
  }

  const getStatusColor = (status: string) => {
    const statusMap = {
      ready: "success",
      importing: "processing",
      error: "error",
    }
    return statusMap[status as keyof typeof statusMap] || "default"
  }

  const getSourceColor = (source: string) => {
    const colors: Record<string, string> = {
      "Hugging Face": "purple",
      本地上传: "cyan",
      私有仓库: "orange",
    }
    return colors[source] || "default"
  }

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <Spin size="large" />
      </div>
    )
  }

  if (error) {
    return (
      <div className="space-y-6">
        <div className="flex items-center space-x-4">
          <Button
            type="text"
            icon={<ArrowLeft size={18} />}
            onClick={() => router.push("/dashboard/models")}
          >
            返回模型列表
          </Button>
        </div>
        <Alert message={error} type="error" showIcon />
      </div>
    )
  }

  if (!model) {
    return (
      <div className="space-y-6">
        <div className="flex items-center space-x-4">
          <Button
            type="text"
            icon={<ArrowLeft size={18} />}
            onClick={() => router.push("/dashboard/models")}
          >
            返回模型列表
          </Button>
        </div>
        <Alert message="模型不存在" type="warning" showIcon />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* 头部导航 */}
      <div className="flex justify-between items-center">
        <div className="flex items-center space-x-4">
          <Button
            type="text"
            icon={<ArrowLeft size={18} />}
            onClick={() => router.push("/dashboard/models")}
          >
            返回模型列表
          </Button>
          <div>
            <h1 className="text-2xl font-bold gradient-text">{model.name}</h1>
            <p className="text-muted-foreground">模型详细信息</p>
          </div>
        </div>
        <Space>
          <Button
            type="primary"
            icon={<Edit size={16} />}
            onClick={handleEdit}
          >
            编辑
          </Button>
          <Button
            icon={<Download size={16} />}
          >
            下载
          </Button>
          <Button
            danger
            icon={<Trash2 size={16} />}
            onClick={handleDelete}
          >
            删除
          </Button>
        </Space>
      </div>

      {/* 基本信息卡片 */}
      <Card title="基本信息" className="gradient-card-wrapper">
        <Descriptions column={2} bordered>
          <Descriptions.Item label="模型名称">{model.name}</Descriptions.Item>
          <Descriptions.Item label="架构">
            <Tag color="blue">{model.architecture}</Tag>
          </Descriptions.Item>
          <Descriptions.Item label="参数量">{model.parameters}</Descriptions.Item>
          <Descriptions.Item label="来源">
            <Tag color={getSourceColor(model.source)}>{model.source}</Tag>
          </Descriptions.Item>
          <Descriptions.Item label="状态">
            <Tag color={getStatusColor(model.status)}>
              {model.status === "ready" ? "就绪" :
               model.status === "importing" ? "导入中" : "错误"}
            </Tag>
          </Descriptions.Item>
          <Descriptions.Item label="大小">{model.sizeDisplay}</Descriptions.Item>
          <Descriptions.Item label="创建时间" span={2}>
            {model.createdAt}
          </Descriptions.Item>
          <Descriptions.Item label="更新时间" span={2}>
            {model.updatedAt}
          </Descriptions.Item>
        </Descriptions>
      </Card>

      {/* 详细配置信息 */}
      <Card title="详细配置" className="gradient-card-wrapper">
        <Descriptions column={1} bordered>
          {model.description && (
            <Descriptions.Item label="描述">{model.description}</Descriptions.Item>
          )}
          {model.repoUrl && (
            <Descriptions.Item label="Hugging Face 仓库">
              <a href={model.repoUrl} target="_blank" rel="noopener noreferrer" className="text-blue-500 hover:underline">
                {model.repoUrl}
              </a>
            </Descriptions.Item>
          )}
          {model.version && (
            <Descriptions.Item label="版本">{model.version}</Descriptions.Item>
          )}
          {model.alias && (
            <Descriptions.Item label="别名">{model.alias}</Descriptions.Item>
          )}
          {model.privateUrl && (
            <Descriptions.Item label="私有仓库地址">{model.privateUrl}</Descriptions.Item>
          )}
          {model.filePath && (
            <Descriptions.Item label="文件路径">{model.filePath}</Descriptions.Item>
          )}
          {model.tags && model.tags.length > 0 && (
            <Descriptions.Item label="标签">
              <Space wrap>
                {model.tags.map((tag, index) => (
                  <Tag key={index} color="geekblue">{tag}</Tag>
                ))}
              </Space>
            </Descriptions.Item>
          )}
        </Descriptions>
      </Card>

      {/* 操作历史（预留） */}
      <Card title="操作历史" className="gradient-card-wrapper">
        <div className="text-center text-muted-foreground py-8">
          <Eye size={48} className="mx-auto mb-4 opacity-50" />
          <p>操作历史功能开发中...</p>
        </div>
      </Card>
    </div>
  )
}