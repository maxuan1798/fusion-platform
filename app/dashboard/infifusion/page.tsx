"use client"

import { useState, useEffect } from "react"
import {
  Card,
  Button,
  Steps,
  Form,
  Select,
  Slider,
  InputNumber,
  Space,
  Table,
  Tag,
  Alert,
  Divider,
  Switch,
  Row,
  Col,
  Tabs,
  message,
  Modal,
  Input,
  Progress,
} from "antd"
import { Rocket, Zap, Database, Settings, Flame, Eye, PlayCircle, StopCircle, Trash2 } from "lucide-react"
import type { ColumnsType } from "antd/es/table"
import { apiClient, FusionTask, SourceModelConfig, ModelRecord } from "@/lib/api"

const { TextArea } = Input

interface SourceModel {
  key: string
  name: string
  domain: string
  weight: number
}

interface Dataset {
  id: string
  name: string
  size: string
  domains: string
}

export default function InfiFusionPage() {
  const [currentStep, setCurrentStep] = useState(0)
  const [selectedSources, setSelectedSources] = useState<SourceModel[]>([])
  const [fusionStrategy, setFusionStrategy] = useState<"pairwise" | "unified">("unified")
  const [form] = Form.useForm()

  // 数据状态
  const [models, setModels] = useState<ModelRecord[]>([])
  const [datasets, setDatasets] = useState<Dataset[]>([])
  const [fusionTasks, setFusionTasks] = useState<FusionTask[]>([])
  const [loading, setLoading] = useState(false)
  const [submitting, setSubmitting] = useState(false)

  // 选中的模型和数据集
  const [selectedPivotModel, setSelectedPivotModel] = useState<ModelRecord | null>(null)
  const [selectedDataset, setSelectedDataset] = useState<Dataset | null>(null)

  // 任务详情模态框
  const [taskDetailVisible, setTaskDetailVisible] = useState(false)
  const [selectedTask, setSelectedTask] = useState<FusionTask | null>(null)

  // 获取模型列表
  const fetchModels = async () => {
    try {
      const response = await apiClient.getModels({ limit: 100 })
      if (response.success) {
        setModels(response.data)
      }
    } catch (error) {
      console.error("Failed to fetch models:", error)
      message.error("获取模型列表失败")
    }
  }

  // 获取数据集列表
  const fetchDatasets = async () => {
    try {
      const response = await apiClient.getDatasets()
      if (response.success) {
        setDatasets(response.data)
      }
    } catch (error) {
      console.error("Failed to fetch datasets:", error)
      message.error("获取数据集列表失败")
    }
  }

  // 获取融合任务列表
  const fetchFusionTasks = async () => {
    setLoading(true)
    try {
      const response = await apiClient.getFusionTasks()
      if (response.success) {
        setFusionTasks(response.data)
      } else {
        message.error(response.message || "获取任务列表失败")
      }
    } catch (error) {
      console.error("Failed to fetch fusion tasks:", error)
      message.error("获取任务列表失败")
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchModels()
    fetchDatasets()
    fetchFusionTasks()
  }, [])

  const handleAddSource = (value: string) => {
    const model = models.find((m) => m.id.toString() === value)
    if (model && !selectedSources.find((m) => m.key === value)) {
      setSelectedSources([
        ...selectedSources,
        {
          key: value,
          name: model.name,
          domain: model.architecture,
          weight: 1.0,
        },
      ])
    }
  }

  const handleRemoveSource = (key: string) => {
    setSelectedSources(selectedSources.filter((m) => m.key !== key))
  }

  const handleWeightChange = (key: string, weight: number) => {
    setSelectedSources(selectedSources.map((m) => (m.key === key ? { ...m, weight } : m)))
  }

  const handleCreateTask = async () => {
    try {
      const values = await form.validateFields()
      setSubmitting(true)

      if (!selectedPivotModel) {
        message.error("请选择Pivot模型")
        setSubmitting(false)
        return
      }

      if (selectedSources.length === 0) {
        message.error("请至少添加一个源模型")
        setSubmitting(false)
        return
      }

      if (!selectedDataset) {
        message.error("请选择数据集")
        setSubmitting(false)
        return
      }

      const sourceModels: SourceModelConfig[] = selectedSources.map((sm) => ({
        model_id: parseInt(sm.key),
        model_name: sm.name,
        domain: sm.domain,
        weight: sm.weight,
      }))

      const response = await apiClient.createFusionTask({
        task_name: values.task_name || `fusion-${Date.now()}`,
        pivot_model_id: selectedPivotModel.id,
        pivot_model_name: selectedPivotModel.name,
        source_models: sourceModels,
        fusion_strategy: fusionStrategy,
        dataset_id: selectedDataset.id,
        dataset_name: selectedDataset.name,
        parameters: {
          learning_rate: values.learning_rate,
          epochs: values.epochs,
          batch_size: values.batch_size,
          gradient_accumulation_steps: values.gradient_steps,
          sample_ratio: values.sample_ratio / 100,
          max_length: values.max_length,
          top_k: values.top_k,
          logits_normalize: values.logits_normalize || false,
          offline_teacher: values.offline_teacher || false,
          temperature: values.temperature,
          distill_weight: values.distill_weight,
        },
      })

      if (response.success) {
        message.success("融合任务创建成功！")
        form.resetFields()
        setSelectedSources([])
        setCurrentStep(0)
        fetchFusionTasks()
      } else {
        message.error(response.message || "创建任务失败")
      }
    } catch (error: any) {
      console.error("Failed to create fusion task:", error)
      if (error.validationErrors) {
        message.error("请检查表单填写")
      } else {
        message.error("创建任务失败")
      }
    } finally {
      setSubmitting(false)
    }
  }

  const handleStartTask = async (taskId: number) => {
    try {
      const response = await apiClient.startFusionTask(taskId)
      if (response.success) {
        message.success("任务已启动")
        fetchFusionTasks()
      } else {
        message.error(response.message || "启动任务失败")
      }
    } catch (error) {
      console.error("Failed to start task:", error)
      message.error("启动任务失败")
    }
  }

  const handleCancelTask = async (taskId: number) => {
    Modal.confirm({
      title: "确认取消",
      content: "确定要取消这个融合任务吗？",
      okText: "确认",
      cancelText: "取消",
      onOk: async () => {
        try {
          const response = await apiClient.cancelFusionTask(taskId)
          if (response.success) {
            message.success("任务已取消")
            fetchFusionTasks()
          } else {
            message.error(response.message || "取消任务失败")
          }
        } catch (error) {
          console.error("Failed to cancel task:", error)
          console.error("Error details:", {
            message: error instanceof Error ? error.message : 'Unknown error',
            stack: error instanceof Error ? error.stack : 'No stack trace',
            name: error instanceof Error ? error.name : 'Unknown'
          })
          message.error("取消任务失败")
        }
      },
    })
  }

  const handleDeleteTask = async (taskId: number) => {
    Modal.confirm({
      title: "确认删除",
      content: "确定要删除这个融合任务吗？此操作不可恢复。",
      okText: "确认",
      cancelText: "取消",
      okButtonProps: { danger: true },
      onOk: async () => {
        try {
          const response = await apiClient.deleteFusionTask(taskId)
          if (response.success) {
            message.success("任务已删除")
            fetchFusionTasks()
          } else {
            message.error(response.message || "删除任务失败")
          }
        } catch (error) {
          console.error("Failed to delete task:", error)
          console.error("Error details:", {
            message: error instanceof Error ? error.message : 'Unknown error',
            stack: error instanceof Error ? error.stack : 'No stack trace',
            name: error instanceof Error ? error.name : 'Unknown'
          })
          message.error("删除任务失败")
        }
      },
    })
  }

  const handleViewTask = async (task: FusionTask) => {
    setSelectedTask(task)
    setTaskDetailVisible(true)
  }

  const sourceColumns: ColumnsType<SourceModel> = [
    {
      title: "源模型",
      dataIndex: "name",
      key: "name",
      render: (text) => <span className="font-medium text-foreground">{text}</span>,
    },
    {
      title: "领域",
      dataIndex: "domain",
      key: "domain",
      render: (domain) => {
        const colors: Record<string, string> = {
          Qwen: "purple",
          Llama: "cyan",
          Mistral: "blue",
          Phi: "orange",
        }
        return <Tag color={colors[domain] || "blue"}>{domain}</Tag>
      },
    },
    {
      title: "贡献权重 (γ)",
      dataIndex: "weight",
      key: "weight",
      render: (weight, record) => (
        <div className="flex items-center gap-4">
          <Slider
            min={0}
            max={2}
            step={0.1}
            value={weight}
            onChange={(value) => handleWeightChange(record.key, value)}
            className="w-32"
          />
          <InputNumber
            min={0}
            max={2}
            step={0.1}
            value={weight}
            onChange={(value) => handleWeightChange(record.key, value || 1)}
            size="small"
            className="w-16"
          />
        </div>
      ),
    },
    {
      title: "操作",
      key: "action",
      render: (_, record) => (
        <Button type="link" danger size="small" onClick={() => handleRemoveSource(record.key)}>
          移除
        </Button>
      ),
    },
  ]

  const taskColumns: ColumnsType<FusionTask> = [
    {
      title: "任务名称",
      dataIndex: "task_name",
      key: "task_name",
      render: (text) => <span className="font-medium text-foreground">{text}</span>,
    },
    {
      title: "Pivot模型",
      dataIndex: "pivot_model_name",
      key: "pivot_model_name",
    },
    {
      title: "源模型数量",
      dataIndex: "source_models",
      key: "source_models",
      render: (sources: SourceModelConfig[]) => sources.length,
    },
    {
      title: "融合策略",
      dataIndex: "fusion_strategy",
      key: "fusion_strategy",
      render: (strategy) => (
        <Tag color={strategy === "unified" ? "blue" : "cyan"}>{strategy === "unified" ? "Unified" : "Pairwise"}</Tag>
      ),
    },
    {
      title: "状态",
      dataIndex: "status",
      key: "status",
      render: (status) => {
        const statusMap = {
          pending: { text: "等待中", color: "default" },
          running: { text: "运行中", color: "processing" },
          completed: { text: "已完成", color: "success" },
          failed: { text: "失败", color: "error" },
          cancelled: { text: "已取消", color: "warning" },
        }
        const { text, color } = statusMap[status as keyof typeof statusMap] || { text: status, color: "default" }
        return <Tag color={color}>{text}</Tag>
      },
    },
    {
      title: "进度",
      dataIndex: "progress",
      key: "progress",
      render: (progress) => <Progress percent={Math.round(progress)} size="small" />,
    },
    {
      title: "创建时间",
      dataIndex: "created_at",
      key: "created_at",
      render: (date) => new Date(date).toLocaleString("zh-CN"),
    },
    {
      title: "操作",
      key: "action",
      render: (_, record) => (
        <Space size="small">
          <Button type="link" size="small" icon={<Eye size={14} />} onClick={() => handleViewTask(record)}>
            详情
          </Button>
          {record.status === "pending" && (
            <Button
              type="link"
              size="small"
              icon={<PlayCircle size={14} />}
              onClick={() => handleStartTask(record.id)}
            >
              启动
            </Button>
          )}
          {record.status === "running" && (
            <Button
              type="link"
              size="small"
              danger
              icon={<StopCircle size={14} />}
              onClick={() => handleCancelTask(record.id)}
            >
              取消
            </Button>
          )}
          {record.status !== "running" && (
            <Button
              type="link"
              size="small"
              danger
              icon={<Trash2 size={14} />}
              onClick={() => handleDeleteTask(record.id)}
            >
              删除
            </Button>
          )}
        </Space>
      ),
    },
  ]

  const pivotModels = models.filter((m) => m.status === "ready")
  const sourceModelOptions = models.filter((m) => m.status === "ready" && m.id !== selectedPivotModel?.id)

  return (
    <div className="space-y-6 gradient-section">
      <div>
        <h1 className="text-2xl font-bold mb-2">
          <span className="gradient-text">InfiFusion 深度融合</span>
        </h1>
        <p className="text-muted-foreground">基于知识蒸馏的多源模型深度融合</p>
      </div>

      <Tabs
        defaultActiveKey="create"
        items={[
          {
            key: "create",
            label: "创建融合任务",
            children: (
              <>
                <Card className="gradient-card-wrapper mb-6">
                  <Steps
                    current={currentStep}
                    onChange={setCurrentStep}
                    items={[
                      { title: "Pivot模型", icon: <Settings size={18} /> },
                      { title: "源模型配置", icon: <Zap size={18} /> },
                      { title: "数据集选择", icon: <Database size={18} /> },
                      { title: "融合参数", icon: <Flame size={18} /> },
                      { title: "执行融合", icon: <Rocket size={18} /> },
                    ]}
                  />
                </Card>

                {currentStep === 0 && (
                  <Card className="gradient-card-wrapper" title="选择Pivot模型">
                    <Alert
                      message="Pivot模型说明"
                      description="Pivot模型作为融合的基础模型，将吸收多个源模型的知识。建议选择参数量适中、通用能力强的模型。"
                      type="info"
                      showIcon
                      className="mb-4"
                    />

                    <Form layout="vertical">
                      <Form.Item label="Pivot模型">
                        <Select
                          placeholder="选择Pivot模型"
                          size="large"
                          value={selectedPivotModel?.id}
                          onChange={(value) => {
                            const model = models.find((m) => m.id === value)
                            setSelectedPivotModel(model || null)
                          }}
                        >
                          {pivotModels.map((m) => (
                            <Select.Option key={m.id} value={m.id}>
                              <div className="py-1">
                                <div className="font-medium text-foreground text-sm leading-tight">{m.name}</div>
                                <div className="text-xs text-muted-foreground mt-1 leading-tight">
                                  {m.architecture} | {m.parameters}
                                </div>
                              </div>
                            </Select.Option>
                          ))}
                        </Select>
                      </Form.Item>
                    </Form>

                    <div className="mt-4 flex justify-end">
                      <Button
                        type="primary"
                        onClick={() => setCurrentStep(1)}
                        disabled={!selectedPivotModel}
                      >
                        下一步：配置源模型
                      </Button>
                    </div>
                  </Card>
                )}

                {currentStep === 1 && (
                  <Card className="gradient-card-wrapper" title="配置源模型">
                    <Alert
                      message="融合策略"
                      description={
                        <div className="space-y-2">
                          <div>
                            <strong>Pairwise (逐个蒸馏):</strong> 依次将每个源模型知识蒸馏到Pivot模型
                          </div>
                          <div>
                            <strong>Unified (统一蒸馏):</strong> 同时从多个源模型蒸馏知识，效率更高
                          </div>
                        </div>
                      }
                      type="info"
                      showIcon
                      className="mb-4"
                    />

                    <Form layout="vertical">
                      <Form.Item label="融合策略">
                        <Select value={fusionStrategy} onChange={setFusionStrategy} size="large">
                          <Select.Option value="unified">Unified (推荐)</Select.Option>
                          <Select.Option value="pairwise">Pairwise</Select.Option>
                        </Select>
                      </Form.Item>

                      <Form.Item label="添加源模型">
                        <Select
                          placeholder="选择源模型"
                          onChange={handleAddSource}
                          value={undefined}
                        >
                          {sourceModelOptions.map((m) => (
                            <Select.Option
                              key={m.id}
                              value={m.id.toString()}
                              disabled={selectedSources.some((sm) => sm.key === m.id.toString())}
                            >
                              {m.name} ({m.architecture})
                            </Select.Option>
                          ))}
                        </Select>
                      </Form.Item>
                    </Form>

                    {selectedSources.length > 0 && (
                      <>
                        <Divider />
                        <Table columns={sourceColumns} dataSource={selectedSources} pagination={false} size="middle" />
                      </>
                    )}

                    <div className="flex justify-between mt-4">
                      <Button onClick={() => setCurrentStep(0)}>上一步</Button>
                      <Button
                        type="primary"
                        onClick={() => setCurrentStep(2)}
                        disabled={selectedSources.length === 0}
                      >
                        下一步：选择数据集
                      </Button>
                    </div>
                  </Card>
                )}

                {currentStep === 2 && (
                  <Card className="gradient-card-wrapper" title="选择训练数据集">
                    <Form form={form} layout="vertical">
                      <Form.Item label="数据集" name="dataset">
                        <Select
                          placeholder="选择数据集"
                          size="large"
                          onChange={(value) => {
                            const ds = datasets.find((d) => d.id === value)
                            setSelectedDataset(ds || null)
                          }}
                        >
                          {datasets.map((d) => (
                            <Select.Option key={d.id} value={d.id}>
                              <div className="py-1">
                                <div className="font-medium text-foreground text-sm leading-tight">{d.name}</div>
                                <div className="text-xs text-muted-foreground mt-1 leading-tight">
                                  {d.size} 样本 | {d.domains}
                                </div>
                              </div>
                            </Select.Option>
                          ))}
                        </Select>
                      </Form.Item>

                      <Row gutter={16}>
                        <Col span={12}>
                          <Form.Item label="数据采样比例" name="sample_ratio" initialValue={100}>
                            <Slider min={10} max={100} marks={{ 10: "10%", 50: "50%", 100: "100%" }} />
                          </Form.Item>
                        </Col>
                        <Col span={12}>
                          <Form.Item label="最大序列长度" name="max_length" initialValue={2048}>
                            <Select>
                              <Select.Option value={512}>512</Select.Option>
                              <Select.Option value={1024}>1024</Select.Option>
                              <Select.Option value={2048}>2048</Select.Option>
                              <Select.Option value={4096}>4096</Select.Option>
                            </Select>
                          </Form.Item>
                        </Col>
                      </Row>
                    </Form>

                    <div className="flex justify-between mt-4">
                      <Button onClick={() => setCurrentStep(1)}>上一步</Button>
                      <Button type="primary" onClick={() => setCurrentStep(3)}>
                        下一步：融合参数
                      </Button>
                    </div>
                  </Card>
                )}

                {currentStep === 3 && (
                  <Card className="gradient-card-wrapper" title="融合参数配置">
                    <Tabs
                      items={[
                        {
                          key: "basic",
                          label: "基础参数",
                          children: (
                            <Form form={form} layout="vertical" className="mt-4">
                              <Row gutter={16}>
                                <Col span={12}>
                                  <Form.Item label="学习率" name="learning_rate" initialValue={2e-5}>
                                    <InputNumber
                                      min={1e-6}
                                      max={1e-3}
                                      step={1e-6}
                                      className="w-full"
                                      formatter={(value) => `${value}`}
                                    />
                                  </Form.Item>
                                </Col>
                                <Col span={12}>
                                  <Form.Item label="训练轮次" name="epochs" initialValue={3}>
                                    <InputNumber min={1} max={10} className="w-full" />
                                  </Form.Item>
                                </Col>
                              </Row>

                              <Row gutter={16}>
                                <Col span={12}>
                                  <Form.Item label="Batch Size" name="batch_size" initialValue={8}>
                                    <Select>
                                      <Select.Option value={4}>4</Select.Option>
                                      <Select.Option value={8}>8</Select.Option>
                                      <Select.Option value={16}>16</Select.Option>
                                      <Select.Option value={32}>32</Select.Option>
                                    </Select>
                                  </Form.Item>
                                </Col>
                                <Col span={12}>
                                  <Form.Item label="梯度累积步数" name="gradient_steps" initialValue={4}>
                                    <InputNumber min={1} max={16} className="w-full" />
                                  </Form.Item>
                                </Col>
                              </Row>
                            </Form>
                          ),
                        },
                        {
                          key: "advanced",
                          label: "增强技术",
                          children: (
                            <Form form={form} layout="vertical" className="mt-4">
                              <Form.Item
                                label={
                                  <span>
                                    Top-K 过滤 <span className="text-[#a3a3a3] text-xs">(仅保留概率最高的K个token)</span>
                                  </span>
                                }
                                name="top_k"
                                initialValue={10}
                              >
                                <Slider min={5} max={25} marks={{ 5: "5", 10: "10", 15: "15", 25: "25" }} />
                              </Form.Item>

                              <Form.Item name="logits_normalize" valuePropName="checked">
                                <Space>
                                  <Switch />
                                  <span>Logits 标准化 (Z-Score归一化)</span>
                                </Space>
                              </Form.Item>

                              <Form.Item name="offline_teacher" valuePropName="checked">
                                <Space>
                                  <Switch />
                                  <span>离线教师加载 (预提取隐藏状态)</span>
                                </Space>
                              </Form.Item>

                              <Divider />

                              <Form.Item label="温度系数" name="temperature" initialValue={1.0}>
                                <Slider min={0.5} max={2.0} step={0.1} marks={{ 0.5: "0.5", 1.0: "1.0", 2.0: "2.0" }} />
                              </Form.Item>

                              <Form.Item label="蒸馏损失权重" name="distill_weight" initialValue={0.5}>
                                <Slider min={0} max={1} step={0.1} marks={{ 0: "0", 0.5: "0.5", 1: "1" }} />
                              </Form.Item>
                            </Form>
                          ),
                        },
                      ]}
                    />

                    <div className="flex justify-between mt-4">
                      <Button onClick={() => setCurrentStep(2)}>上一步</Button>
                      <Button type="primary" onClick={() => setCurrentStep(4)}>
                        下一步：执行融合
                      </Button>
                    </div>
                  </Card>
                )}

                {currentStep === 4 && (
                  <Card className="gradient-card-wrapper" title="执行深度融合">
                    <Alert
                      message="融合配置确认"
                      description={
                        <div className="space-y-2">
                          <div>Pivot模型: {selectedPivotModel?.name}</div>
                          <div>源模型数量: {selectedSources.length}</div>
                          <div>融合策略: {fusionStrategy === "unified" ? "Unified" : "Pairwise"}</div>
                          <div>数据集: {selectedDataset?.name}</div>
                        </div>
                      }
                      type="success"
                      showIcon
                      className="mb-4"
                    />

                    <Form form={form} layout="vertical" className="mb-4">
                      <Form.Item
                        label="任务名称"
                        name="task_name"
                        rules={[{ required: true, message: "请输入任务名称" }]}
                      >
                        <Input placeholder="例如: phi4-math-code-fusion" />
                      </Form.Item>
                    </Form>

                    <Row gutter={16}>
                      <Col span={12}>
                        <Card className="bg-card border-border">
                          <div className="space-y-4">
                            <div className="text-muted-foreground text-sm mb-2">资源需求</div>
                            <div className="flex justify-between items-center">
                              <span className="text-muted-foreground">GPU配置</span>
                              <span className="text-foreground">4x A100 (80GB)</span>
                            </div>
                            <div className="flex justify-between items-center">
                              <span className="text-muted-foreground">预计时间</span>
                              <span className="text-foreground">8-12 小时</span>
                            </div>
                            <div className="flex justify-between items-center">
                              <span className="text-muted-foreground">存储需求</span>
                              <span className="text-foreground">约 60 GB</span>
                            </div>
                          </div>
                        </Card>
                      </Col>
                      <Col span={12}>
                        <Card className="bg-card border-border">
                          <div className="space-y-4">
                            <div className="text-muted-foreground text-sm mb-2">预期效果</div>
                            <div className="flex justify-between items-center">
                              <span className="text-muted-foreground">数学能力提升</span>
                              <span className="text-[#10b981]">+15-20%</span>
                            </div>
                            <div className="flex justify-between items-center">
                              <span className="text-muted-foreground">代码能力提升</span>
                              <span className="text-[#10b981]">+12-18%</span>
                            </div>
                            <div className="flex justify-between items-center">
                              <span className="text-muted-foreground">通用能力保持</span>
                              <span className="text-[#6366f1]">95%+</span>
                            </div>
                          </div>
                        </Card>
                      </Col>
                    </Row>

                    <div className="flex justify-between mt-6">
                      <Button onClick={() => setCurrentStep(3)}>上一步</Button>
                      <Button
                        type="primary"
                        size="large"
                        icon={<Rocket size={18} />}
                        onClick={handleCreateTask}
                        loading={submitting}
                      >
                        创建融合任务
                      </Button>
                    </div>
                  </Card>
                )}
              </>
            ),
          },
          {
            key: "tasks",
            label: "任务列表",
            children: (
              <Card className="gradient-card-wrapper">
                <div className="mb-4 flex justify-between items-center">
                  <h3 className="text-lg font-semibold">融合任务列表</h3>
                  <Button onClick={fetchFusionTasks} loading={loading}>
                    刷新
                  </Button>
                </div>
                <Table
                  columns={taskColumns}
                  dataSource={fusionTasks}
                  rowKey="id"
                  loading={loading}
                  pagination={{ pageSize: 10 }}
                />
              </Card>
            ),
          },
        ]}
      />

      {/* 任务详情模态框 */}
      <Modal
        title="任务详情"
        open={taskDetailVisible}
        onCancel={() => setTaskDetailVisible(false)}
        width={800}
        footer={[
          <Button key="close" onClick={() => setTaskDetailVisible(false)}>
            关闭
          </Button>,
        ]}
      >
        {selectedTask && (
          <div className="space-y-4">
            <div>
              <h4 className="font-semibold mb-2">基本信息</h4>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <span className="text-muted-foreground">任务名称:</span>
                  <span className="ml-2">{selectedTask.task_name}</span>
                </div>
                <div>
                  <span className="text-muted-foreground">状态:</span>
                  <Tag className="ml-2" color={selectedTask.status === "completed" ? "success" : "processing"}>
                    {selectedTask.status}
                  </Tag>
                </div>
                <div>
                  <span className="text-muted-foreground">Pivot模型:</span>
                  <span className="ml-2">{selectedTask.pivot_model_name}</span>
                </div>
                <div>
                  <span className="text-muted-foreground">融合策略:</span>
                  <span className="ml-2">{selectedTask.fusion_strategy}</span>
                </div>
              </div>
            </div>

            <Divider />

            <div>
              <h4 className="font-semibold mb-2">源模型配置</h4>
              <Table
                dataSource={selectedTask.source_models}
                columns={[
                  { title: "模型名称", dataIndex: "model_name", key: "model_name" },
                  { title: "领域", dataIndex: "domain", key: "domain" },
                  { title: "权重", dataIndex: "weight", key: "weight" },
                ]}
                pagination={false}
                size="small"
              />
            </div>

            <Divider />

            <div>
              <h4 className="font-semibold mb-2">进度</h4>
              <Progress percent={Math.round(selectedTask.progress)} />
            </div>

            {selectedTask.error_message && (
              <>
                <Divider />
                <div>
                  <h4 className="font-semibold mb-2 text-red-500">错误信息</h4>
                  <Alert message={selectedTask.error_message} type="error" />
                </div>
              </>
            )}

            {selectedTask.logs && (
              <>
                <Divider />
                <div>
                  <h4 className="font-semibold mb-2">日志</h4>
                  <TextArea
                    value={selectedTask.logs}
                    rows={8}
                    readOnly
                    style={{ fontFamily: "monospace", fontSize: "12px" }}
                  />
                </div>
              </>
            )}

            {Object.keys(selectedTask.metrics).length > 0 && (
              <>
                <Divider />
                <div>
                  <h4 className="font-semibold mb-2">评估指标</h4>
                  <pre className="bg-gray-100 p-4 rounded text-sm overflow-auto">
                    {JSON.stringify(selectedTask.metrics, null, 2)}
                  </pre>
                </div>
              </>
            )}
          </div>
        )}
      </Modal>
    </div>
  )
}
