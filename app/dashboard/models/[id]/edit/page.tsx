"use client"

import { useState, useEffect } from "react"
import { useParams, useRouter } from "next/navigation"
import { Card, Button, Form, Input, Select, Space, Spin, Alert, App } from "antd"
import { ArrowLeft, Save } from "lucide-react"
import { apiClient, ModelRecord } from "@/lib/api"

const { TextArea } = Input

interface EditModelForm {
  name: string
  architecture: string
  parameters: string
  description?: string
  tags?: string[]
}

export default function EditModelPage() {
  const params = useParams()
  const router = useRouter()
  const { message } = App.useApp()
  const [form] = Form.useForm<EditModelForm>()
  const [model, setModel] = useState<ModelRecord | null>(null)
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const modelId = parseInt(params.id as string)

  const fetchModelDetail = async () => {
    try {
      setLoading(true)
      const response = await apiClient.getModel(modelId)
      if (response.success) {
        setModel(response.data)

        // 设置表单初始值
        form.setFieldsValue({
          name: response.data.name,
          architecture: response.data.architecture,
          parameters: response.data.parameters,
          description: response.data.description || '',
          tags: response.data.tags || [],
        })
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

  const handleSubmit = async (values: EditModelForm) => {
    try {
      setSubmitting(true)

      // 准备更新数据
      const updateData = {
        name: values.name,
        architecture: values.architecture,
        parameters: values.parameters,
        description: values.description || undefined,
        tags: values.tags || [],
      }

      const response = await apiClient.updateModel(modelId, updateData)
      if (response.success) {
        message.success("模型信息更新成功")
        router.push(`/dashboard/models/${modelId}`)
      } else {
        message.error(response.message || "更新失败")
      }
    } catch (error) {
      console.error("Failed to update model:", error)
      message.error("更新失败")
    } finally {
      setSubmitting(false)
    }
  }

  const handleCancel = () => {
    router.push(`/dashboard/models/${modelId}`)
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
            onClick={() => router.push(`/dashboard/models/${modelId}`)}
          >
            返回详情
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
            onClick={() => router.push(`/dashboard/models/${modelId}`)}
          >
            返回详情
          </Button>
          <div>
            <h1 className="text-2xl font-bold gradient-text">编辑模型</h1>
            <p className="text-muted-foreground">修改模型的基本信息</p>
          </div>
        </div>
      </div>

      <Card className="gradient-card-wrapper">
        <Form
          form={form}
          layout="vertical"
          onFinish={handleSubmit}
          initialValues={{
            name: model.name,
            architecture: model.architecture,
            parameters: model.parameters,
            description: model.description || '',
            tags: model.tags || [],
          }}
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* 基本信息 */}
            <div className="space-y-4">
              <Form.Item
                label="模型名称"
                name="name"
                rules={[{ required: true, message: "请输入模型名称" }]}
              >
                <Input placeholder="请输入模型名称" />
              </Form.Item>

              <Form.Item
                label="架构"
                name="architecture"
                rules={[{ required: true, message: "请选择架构" }]}
              >
                <Select placeholder="请选择架构">
                  <Select.Option value="Qwen">Qwen</Select.Option>
                  <Select.Option value="Llama">Llama</Select.Option>
                  <Select.Option value="Mistral">Mistral</Select.Option>
                  <Select.Option value="Phi">Phi</Select.Option>
                  <Select.Option value="GPT">GPT</Select.Option>
                  <Select.Option value="BERT">BERT</Select.Option>
                </Select>
              </Form.Item>

              <Form.Item
                label="参数量"
                name="parameters"
                rules={[{ required: true, message: "请输入参数量" }]}
              >
                <Input placeholder="例如: 7B, 13B, 70B" />
              </Form.Item>
            </div>

            {/* 附加信息 */}
            <div className="space-y-4">
              <Form.Item
                label="描述"
                name="description"
              >
                <TextArea
                  rows={4}
                  placeholder="请输入模型描述"
                  showCount
                  maxLength={500}
                />
              </Form.Item>

              <Form.Item
                label="标签"
                name="tags"
              >
                <Select
                  mode="tags"
                  placeholder="请输入标签（按回车添加）"
                  tokenSeparators={[',']}
                />
              </Form.Item>
            </div>
          </div>

          {/* 只读信息 */}
          <div className="mt-6 p-4 bg-gray-50 rounded-lg">
            <h4 className="font-medium mb-2">只读信息</h4>
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div>
                <span className="text-muted-foreground">来源：</span>
                <span>{model.source}</span>
              </div>
              <div>
                <span className="text-muted-foreground">状态：</span>
                <span className={`${
                  model.status === 'ready' ? 'text-green-600' :
                  model.status === 'importing' ? 'text-blue-600' : 'text-red-600'
                }`}>
                  {model.status === "ready" ? "就绪" :
                   model.status === "importing" ? "导入中" : "错误"}
                </span>
              </div>
              <div>
                <span className="text-muted-foreground">大小：</span>
                <span>{model.sizeDisplay}</span>
              </div>
              <div>
                <span className="text-muted-foreground">创建时间：</span>
                <span>{model.createdAt}</span>
              </div>
            </div>
          </div>

          {/* 操作按钮 */}
          <div className="mt-8 flex justify-end space-x-4">
            <Button onClick={handleCancel}>
              取消
            </Button>
            <Button
              type="primary"
              htmlType="submit"
              loading={submitting}
              icon={<Save size={16} />}
            >
              保存修改
            </Button>
          </div>
        </Form>
      </Card>
    </div>
  )
}