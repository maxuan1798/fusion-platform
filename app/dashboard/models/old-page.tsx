"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { useLanguage } from "@/components/providers/language-provider"
import { Card, Button, Table, Tag, Space, Modal, Form, Input, Select, Upload, Tabs, message, Row, Col } from "antd"
import { Plus, CloudUpload, Trash2, Eye, Download, Link, Inbox, Search, Filter } from "lucide-react"
import type { ColumnsType } from "antd/es/table"
import { apiClient, ModelRecord } from "@/lib/api"
import type { UploadFile } from "antd/es/upload/interface"

const { Dragger } = Upload

export default function ModelsPage() {
  const { t } = useLanguage()
  const router = useRouter()
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [importMethod, setImportMethod] = useState<"huggingface" | "upload" | "private">("huggingface")
  const [form] = Form.useForm()
  const [models, setModels] = useState<ModelRecord[]>([])
  const [loading, setLoading] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)
  const [uploadedFile, setUploadedFile] = useState<UploadFile | null>(null)
  const [uploadedFilePath, setUploadedFilePath] = useState<string>("")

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

  const showModal = () => {
    setIsModalOpen(true)
  }

  const handleDelete = async (modelId: number) => {
    Modal.confirm({
      title: "确认删除",
      content: "确定要删除这个模型吗？此操作不可恢复。",
      okText: "确认",
      cancelText: "取消",
      okButtonProps: { danger: true },
      onOk: async () => {
        try {
          const response = await apiClient.deleteModel(modelId)
          if (response.success) {
            message.success("删除成功")
            fetchModels()
          } else {
            message.error(response.message || "删除失败")
          }
        } catch (error) {
          console.error("Failed to delete model:", error)
          message.error("删除失败")
        }
      },
    })
  }

  const handleOk = async () => {
    try {
      const values = await form.validateFields()
      setSubmitting(true)

      let response

      if (importMethod === "huggingface") {
        response = await apiClient.importFromHuggingFace({
          repoUrl: values.repoUrl,
          version: values.version || "main",
          alias: values.alias,
        })
      } else if (importMethod === "upload") {
        if (!uploadedFilePath) {
          message.error("请先上传文件")
          setSubmitting(false)
          return
        }
        response = await apiClient.importFromLocal({
          filePath: uploadedFilePath,
          modelName: values.modelName,
          architecture: values.architecture,
          parameters: values.parameters,
        })
      } else {
        response = await apiClient.importFromPrivate({
          privateUrl: values.privateUrl,
          accessToken: values.accessToken,
          alias: values.alias,
        })
      }

      if (response.success) {
        message.success(t("models.importSuccess"))
        setIsModalOpen(false)
        form.resetFields()
        setUploadedFile(null)
        setUploadedFilePath("")
        setUploadProgress(0)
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
    setIsModalOpen(false)
    form.resetFields()
    setUploadedFile(null)
    setUploadedFilePath("")
    setUploadProgress(0)
  }

  const uploadProps = {
    name: "file",
    multiple: false,
    accept: ".bin,.safetensors,.gguf",
    fileList: uploadedFile ? [uploadedFile] : [],
    beforeUpload: async (file: File) => {
      try {
        setUploadProgress(0)
        const filePath = await apiClient.uploadModelFile(file, (progress) => {
          setUploadProgress(progress)
        })
        setUploadedFilePath(filePath)
        setUploadedFile({
          uid: `${Date.now()}-${file.name}`,
          name: file.name,
          status: "done",
          url: filePath,
        } as UploadFile)
        message.success(`${file.name} 上传成功`)
      } catch (error) {
        console.error("Upload failed:", error)
        message.error(`${file.name} 上传失败`)
        setUploadedFile({
          uid: `${Date.now()}-${file.name}`,
          name: file.name,
          status: "error",
        } as UploadFile)
      }
      return false
    },
    onRemove: () => {
      setUploadedFile(null)
      setUploadedFilePath("")
      setUploadProgress(0)
    },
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
        <Button type="primary" icon={<Plus size={18} />} size="large" onClick={showModal} className="gradient-button">
          {t("models.importModel")}
        </Button>
      </div>

      {/* 搜索和过滤区域 */}
      <Card className="gradient-card-wrapper">
        <div className="space-y-4">
          {/* 搜索栏 */}
          <Row gutter={[16, 16]} align="middle">
            <Col xs={24} sm={12} md={8}>
              <Input
                placeholder="搜索模型名称、架构、参数量..."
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
        open={isModalOpen}
        onOk={handleOk}
        onCancel={handleCancel}
        width={700}
        okText={t("models.startImport")}
        cancelText={t("models.cancel")}
        confirmLoading={submitting}
      >
        <Tabs
          activeKey={importMethod}
          onChange={(key) => setImportMethod(key as any)}
          items={[
            {
              key: "huggingface",
              label: (
                <span>
                  <Link size={14} className="inline mr-1" /> Hugging Face
                </span>
              ),
              children: (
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
              ),
            },
            {
              key: "upload",
              label: (
                <span>
                  <CloudUpload size={14} className="inline mr-1" /> {t("models.localUpload")}
                </span>
              ),
              children: (
                <Form form={form} layout="vertical" className="mt-4">
                  <Form.Item
                    label={t("models.modelFiles")}
                    name="files"
                    rules={[{ required: true, message: t("models.filesRequired") }]}
                  >
                    <Dragger {...uploadProps}>
                      <p className="ant-upload-drag-icon">
                        <Inbox size={48} className="mx-auto text-[#6366f1]" />
                      </p>
                      <p className="ant-upload-text">{t("models.uploadText")}</p>
                      <p className="ant-upload-hint">{t("models.uploadHint")}</p>
                      {uploadProgress > 0 && uploadProgress < 100 && (
                        <p className="text-sm text-gray-500">上传进度: {uploadProgress}%</p>
                      )}
                    </Dragger>
                  </Form.Item>
                  <Form.Item
                    label={t("models.modelName")}
                    name="modelName"
                    rules={[{ required: true, message: t("models.modelNameRequired") }]}
                  >
                    <Input placeholder={t("models.modelNamePlaceholder")} />
                  </Form.Item>
                  <Form.Item
                    label={t("models.architecture")}
                    name="architecture"
                    rules={[{ required: true, message: t("models.architectureRequired") }]}
                  >
                    <Select placeholder={t("models.architecturePlaceholder")}>
                      <Select.Option value="Qwen">Qwen</Select.Option>
                      <Select.Option value="Llama">Llama</Select.Option>
                      <Select.Option value="Mistral">Mistral</Select.Option>
                      <Select.Option value="Phi">Phi</Select.Option>
                    </Select>
                  </Form.Item>
                  <Form.Item label={t("models.parameters")} name="parameters">
                    <Input placeholder="例如: 7B, 13B, 70B" />
                  </Form.Item>
                </Form>
              ),
            },
            {
              key: "private",
              label: (
                <span>
                  <Inbox size={14} className="inline mr-1" /> {t("models.privateRepo")}
                </span>
              ),
              children: (
                <Form form={form} layout="vertical" className="mt-4">
                  <Form.Item
                    label={t("models.privateUrl")}
                    name="privateUrl"
                    rules={[{ required: true, message: t("models.privateUrlRequired") }]}
                  >
                    <Input placeholder={t("models.privateUrlPlaceholder")} />
                  </Form.Item>
                  <Form.Item
                    label={t("models.accessToken")}
                    name="accessToken"
                    rules={[{ required: true, message: t("models.accessTokenRequired") }]}
                  >
                    <Input.Password placeholder={t("models.accessTokenPlaceholder")} />
                  </Form.Item>
                  <Form.Item label={t("models.alias")} name="alias">
                    <Input placeholder={t("models.aliasPlaceholder")} />
                  </Form.Item>
                </Form>
              ),
            },
          ]}
        />
      </Modal>
    </div>
  )
}
