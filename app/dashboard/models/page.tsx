"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { useLanguage } from "@/components/providers/language-provider"
import { Card, Button, Table, Tag, Space, Modal, Form, Input, Select, Tabs, Row, Col, Typography, App } from "antd"
import { Plus, CloudUpload, Trash2, Eye, Download, Link, Inbox, Search, Filter, Star } from "lucide-react"
import type { ColumnsType } from "antd/es/table"
import { apiClient, ModelRecord } from "@/lib/api"
import ModelSearchModal from "./components/ModelSearchModal"

const { Title, Text, Paragraph } = Typography

export default function ModelsPage() {
  const { t } = useLanguage()
  const router = useRouter()
  const { message } = App.useApp()
  const [isImportModalOpen, setIsImportModalOpen] = useState(false)
  const [isSearchModalOpen, setIsSearchModalOpen] = useState(false)
  const [isDeleteModalOpen, setIsDeleteModalOpen] = useState(false)
  const [deletingModelId, setDeletingModelId] = useState<number | null>(null)
  const [form] = Form.useForm()
  const [models, setModels] = useState<ModelRecord[]>([])
  const [loading, setLoading] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [deleting, setDeleting] = useState(false)

  // 搜索过滤状态
  const [searchKeyword, setSearchKeyword] = useState<string>("")
  const [filterArchitecture, setFilterArchitecture] = useState<string>("")
  const [filterStatus, setFilterStatus] = useState<string>("")
  const [filterSource, setFilterSource] = useState<string>("")
  const [showFilters, setShowFilters] = useState(false)

  const columns: ColumnsType<ModelRecord> = [
    {
      title: "模型名称",
      dataIndex: "name",
      key: "name",
      render: (text) => <span className="font-medium text-foreground">{text}</span>,
    },
    {
      title: "架构",
      dataIndex: "architecture",
      key: "architecture",
      render: (arch) => <Tag color="blue">{arch}</Tag>,
    },
    {
      title: "参数量",
      dataIndex: "parameters",
      key: "parameters",
    },
    {
      title: "来源",
      dataIndex: "source",
      key: "source",
      render: (source) => {
        const colors: Record<string, string> = {
          "Hugging Face": "purple",
          本地上传: "cyan",
          私有仓库: "orange",
        }
        return <Tag color={colors[source]}>{source}</Tag>
      },
    },
    {
      title: "状态",
      dataIndex: "status",
      key: "status",
      render: (status) => {
        const statusMap = {
          ready: { text: "就绪", color: "success" },
          importing: { text: "导入中", color: "processing" },
          error: { text: "错误", color: "error" },
        }
        const { text, color } = statusMap[status as keyof typeof statusMap]
        return <Tag color={color}>{text}</Tag>
      },
    },
    {
      title: "大小",
      dataIndex: "sizeDisplay",
      key: "sizeDisplay",
    },
    {
      title: "创建时间",
      dataIndex: "createdAt",
      key: "createdAt",
      render: (date) => new Date(date).toLocaleString("zh-CN"),
    },
    {
      title: "操作",
      key: "action",
      render: (_, record) => (
        <Space size="small">
          <Button
            type="link"
            size="small"
            icon={<Eye size={14} />}
            onClick={() => router.push(`/dashboard/models/${record.id}`)}
          >
            详情
          </Button>
          <Button type="link" size="small" icon={<Download size={14} />}>
            下载
          </Button>
          <Button
            type="link"
            size="small"
            danger
            icon={<Trash2 size={14} />}
            onClick={() => handleDelete(record.id)}
          >
            删除
          </Button>
        </Space>
      ),
    },
  ]

  const fetchModels = async () => {
    setLoading(true)
    try {
      const params = {
        limit: 100,
        keyword: searchKeyword || undefined,
        architecture: filterArchitecture || undefined,
        status: filterStatus || undefined,
      }
      const response = await apiClient.getModels(params)
      if (response.success) {
        setModels(response.data)
      } else {
        message.error(response.message || "获取模型列表失败")
      }
    } catch (error) {
      console.error("Failed to fetch models:", error)
      message.error("获取模型列表失败")
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchModels()
  }, [searchKeyword, filterArchitecture, filterStatus])

  const showImportModal = () => {
    setIsImportModalOpen(true)
  }

  const showSearchModal = () => {
    setIsSearchModalOpen(true)
  }

  const handleDelete = async (modelId: number) => {
    setDeletingModelId(modelId)
    setIsDeleteModalOpen(true)
  }

  const handleDeleteConfirm = async () => {
    if (!deletingModelId) return

    setDeleting(true)
    try {
      const response = await apiClient.deleteModel(deletingModelId)
      if (response.success) {
        message.success("删除成功")
        fetchModels()
        setIsDeleteModalOpen(false)
        setDeletingModelId(null)
      } else {
        message.error(response.message || "删除失败")
      }
    } catch (error) {
      console.error("Failed to delete model:", error)
      message.error("删除失败")
    } finally {
      setDeleting(false)
    }
  }

  const handleDeleteCancel = () => {
    setIsDeleteModalOpen(false)
    setDeletingModelId(null)
  }

  const handleOk = async () => {
    try {
      const values = await form.validateFields()
      setSubmitting(true)

      const response = await apiClient.importFromHuggingFace({
        repoUrl: values.repoUrl,
        version: values.version || "main",
        alias: values.alias,
      })

      if (response.success) {
        message.success(t("models.importSuccess"))
        setIsImportModalOpen(false)
        form.resetFields()
        fetchModels()
      } else {
        message.error(response.message || "导入失败")
      }
    } catch (error) {
      console.error("Import failed:", error)
      message.error("导入失败")
    } finally {
      setSubmitting(false)
    }
  }

  const handleCancel = () => {
    setIsImportModalOpen(false)
    form.resetFields()
  }


  const filterModelsByArchitecture = (architecture: string) => {
    let filteredModels = models.filter((m) => m.architecture === architecture)

    // 应用来源过滤
    if (filterSource) {
      filteredModels = filteredModels.filter((m) => m.source === filterSource)
    }

    return filteredModels
  }

  // 获取所有模型（应用过滤条件）
  const getAllModels = () => {
    let filteredModels = models

    // 应用来源过滤
    if (filterSource) {
      filteredModels = filteredModels.filter((m) => m.source === filterSource)
    }

    return filteredModels
  }

  // 重置过滤条件
  const handleResetFilters = () => {
    setSearchKeyword("")
    setFilterArchitecture("")
    setFilterStatus("")
    setFilterSource("")
  }


  return (
    <div className="space-y-6 gradient-section">
      {/* 头部标题和操作 */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold mb-2">
            <span className="gradient-text">{t("models.title")}</span>
          </h1>
          <p className="text-muted-foreground">{t("models.description")}</p>
        </div>
        <Space>
          <Button
            type="primary"
            icon={<Search size={18} />}
            size="large"
            onClick={showSearchModal}
            className="gradient-button"
          >
            搜索模型
          </Button>
          <Button
            type="default"
            icon={<Plus size={18} />}
            size="large"
            onClick={showImportModal}
          >
            {t("models.importModel")}
          </Button>
        </Space>
      </div>

      {/* 模型搜索引导区域 */}
      <Card className="gradient-card-wrapper">
        <div className="text-center py-8">
          <Search size={48} className="mx-auto mb-4 text-blue-500" />
          <Title level={3} className="mb-2">
            发现和导入模型
          </Title>
          <Text type="secondary" className="mb-6 block">
            从 HuggingFace 和 ModelScope 搜索和导入最新的 AI 模型
          </Text>
          <Button
            type="primary"
            size="large"
            icon={<Search size={18} />}
            onClick={showSearchModal}
            className="gradient-button"
          >
            开始搜索模型
          </Button>
        </div>
      </Card>

      {/* 搜索和过滤区域 */}
      <Card className="gradient-card-wrapper">
        <div className="space-y-4">
          {/* 搜索栏 */}
          <Row gutter={[16, 16]} align="middle">
            <Col xs={24} sm={12} md={8}>
              <Input
                placeholder="搜索已导入的模型..."
                prefix={<Search size={16} />}
                value={searchKeyword}
                onChange={(e) => setSearchKeyword(e.target.value)}
                allowClear
              />
            </Col>
            <Col xs={24} sm={12} md={8}>
              <Button
                icon={<Filter size={16} />}
                onClick={() => setShowFilters(!showFilters)}
              >
                {showFilters ? "隐藏筛选" : "显示筛选"}
              </Button>
              {(searchKeyword || filterArchitecture || filterStatus) && (
                <Button type="link" onClick={handleResetFilters} className="ml-2">
                  重置
                </Button>
              )}
            </Col>
          </Row>

          {/* 高级筛选 */}
          {showFilters && (
            <Row gutter={[16, 16]}>
              <Col xs={24} sm={8} md={6}>
                <Select
                  placeholder="选择架构"
                  value={filterArchitecture || undefined}
                  onChange={setFilterArchitecture}
                  allowClear
                  style={{ width: "100%" }}
                >
                  <Select.Option value="Qwen">Qwen</Select.Option>
                  <Select.Option value="Llama">Llama</Select.Option>
                  <Select.Option value="Mistral">Mistral</Select.Option>
                  <Select.Option value="Phi">Phi</Select.Option>
                  <Select.Option value="GPT">GPT</Select.Option>
                  <Select.Option value="BERT">BERT</Select.Option>
                </Select>
              </Col>
              <Col xs={24} sm={8} md={6}>
                <Select
                  placeholder="选择状态"
                  value={filterStatus || undefined}
                  onChange={setFilterStatus}
                  allowClear
                  style={{ width: "100%" }}
                >
                  <Select.Option value="ready">就绪</Select.Option>
                  <Select.Option value="importing">导入中</Select.Option>
                  <Select.Option value="error">错误</Select.Option>
                </Select>
              </Col>
              <Col xs={24} sm={8} md={6}>
                <Select
                  placeholder="选择来源"
                  value={filterSource || undefined}
                  onChange={setFilterSource}
                  allowClear
                  style={{ width: "100%" }}
                >
                  <Select.Option value="Hugging Face">Hugging Face</Select.Option>
                  <Select.Option value="本地上传">本地上传</Select.Option>
                  <Select.Option value="私有仓库">私有仓库</Select.Option>
                </Select>
              </Col>
            </Row>
          )}
        </div>
      </Card>

      <Card className="gradient-card-wrapper">
        <Tabs
          defaultActiveKey="all"
          items={[
            {
              key: "all",
              label: t("models.allModels"),
              children: <Table columns={columns} dataSource={getAllModels()} pagination={{ pageSize: 10 }} loading={loading} />,
            },
            {
              key: "qwen",
              label: t("models.qwenSeries"),
              children: (
                <Table
                  columns={columns}
                  dataSource={filterModelsByArchitecture("Qwen")}
                  pagination={{ pageSize: 10 }}
                  loading={loading}
                />
              ),
            },
            {
              key: "llama",
              label: t("models.llamaSeries"),
              children: (
                <Table
                  columns={columns}
                  dataSource={filterModelsByArchitecture("Llama")}
                  pagination={{ pageSize: 10 }}
                  loading={loading}
                />
              ),
            },
            {
              key: "mistral",
              label: t("models.mistralSeries"),
              children: (
                <Table
                  columns={columns}
                  dataSource={filterModelsByArchitecture("Mistral")}
                  pagination={{ pageSize: 10 }}
                  loading={loading}
                />
              ),
            },
          ]}
        />
      </Card>

      <Modal
        title={t("models.importModel")}
        open={isImportModalOpen}
        onOk={handleOk}
        onCancel={handleCancel}
        width={600}
        okText={t("models.startImport")}
        cancelText={t("models.cancel")}
        confirmLoading={submitting}
      >
        <div className="space-y-4">
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <Text strong className="text-blue-800">
              推荐使用模型搜索功能
            </Text>
            <Paragraph className="text-blue-700 text-sm mt-1 mb-0">
              您可以在上方的搜索框中搜索 HuggingFace 和 ModelScope 上的模型，然后直接导入。
              手动导入仅适用于特殊情况。
            </Paragraph>
          </div>

          <Form form={form} layout="vertical" className="mt-4">
            <Form.Item
              label={t("models.repoUrl")}
              name="repoUrl"
              rules={[{ required: true, message: t("models.repoUrlRequired") }]}
            >
              <Input placeholder={t("models.repoUrlPlaceholder")} prefix={<Link size={14} />} />
            </Form.Item>
            <Form.Item label={t("models.version")} name="version">
              <Select placeholder={t("models.versionPlaceholder")}>
                <Select.Option value="main">{t("models.mainLatest")}</Select.Option>
                <Select.Option value="v1.0">v1.0</Select.Option>
                <Select.Option value="v2.0">v2.0</Select.Option>
              </Select>
            </Form.Item>
            <Form.Item label={t("models.alias")} name="alias">
              <Input placeholder={t("models.aliasPlaceholder")} />
            </Form.Item>
          </Form>
        </div>
      </Modal>

      {/* 删除确认模态框 */}
      <Modal
        title="确认删除"
        open={isDeleteModalOpen}
        onOk={handleDeleteConfirm}
        onCancel={handleDeleteCancel}
        okText="确认"
        cancelText="取消"
        okButtonProps={{ danger: true }}
        confirmLoading={deleting}
      >
        <p>确定要删除这个模型吗？此操作不可恢复。</p>
      </Modal>

      {/* 模型搜索模态框 */}
      <ModelSearchModal
        open={isSearchModalOpen}
        onClose={() => setIsSearchModalOpen(false)}
        onImportSuccess={fetchModels}
      />
    </div>
  )
}