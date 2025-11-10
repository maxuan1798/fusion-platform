"use client"

import { useState, useEffect } from "react"
import {
  Card,
  Button,
  Steps,
  Form,
  Select,
  Slider,
  Switch,
  Space,
  Table,
  Tag,
  Alert,
  Divider,
  Row,
  Col,
  Tabs,
  Modal,
  Progress,
  Input,
  Statistic,
  App,
} from "antd"
import { Rocket, CheckCircle, Settings, Zap, Eye, PlayCircle, StopCircle, Trash2 } from "lucide-react"
import type { ColumnsType } from "antd/es/table"
import { apiClient, MergeTask, ModelRecord, SelectedMergeModel, WorkerNode } from "@/lib/api"

const { TextArea } = Input

interface SelectedModel {
  key: string
  name: string
  architecture: string
  parameters: string
  weight: number
}

export default function MergeKitPage() {
  const [currentStep, setCurrentStep] = useState(0)
  const [selectedModels, setSelectedModels] = useState<SelectedModel[]>([])
  const [mergeMethod, setMergeMethod] = useState<"slerp" | "ties" | "task-arithmetic" | "dare" | "linear">("slerp")
  const [form] = Form.useForm()
  const [activeTab, setActiveTab] = useState("create")
  const { modal, message } = App.useApp()

  // Data states
  const [models, setModels] = useState<ModelRecord[]>([])
  const [mergeTasks, setMergeTasks] = useState<MergeTask[]>([])
  const [loading, setLoading] = useState(false)
  const [submitting, setSubmitting] = useState(false)

  // Scaling coefficient state
  const [scalingCoefficient, setScalingCoefficient] = useState(0.5)

  // GPU acceleration state
  const [useGpu, setUseGpu] = useState(true)

  // Task detail modal
  const [taskDetailVisible, setTaskDetailVisible] = useState(false)
  const [selectedTask, setSelectedTask] = useState<MergeTask | null>(null)

  // Worker selection modal
  const [workerSelectionVisible, setWorkerSelectionVisible] = useState(false)
  const [selectedWorker, setSelectedWorker] = useState<number | null>(null)
  const [workers, setWorkers] = useState<WorkerNode[]>([])
  const [workersLoading, setWorkersLoading] = useState(false)
  const [pendingTaskId, setPendingTaskId] = useState<number | null>(null)

  // Fetch models
  const fetchModels = async () => {
    try {
      const response = await apiClient.getModels({ limit: 100 })
      if (response.success) {
        setModels(response.data.filter((m) => m.status === "ready"))
      }
    } catch (error: any) {
      console.error("Failed to fetch models:", {
        message: error?.message || 'Unknown error',
        status: error?.response?.status,
        data: error?.response?.data,
        fullError: error
      })

      let errorMessage = "获取模型列表失败"
      if (error.response?.data?.message) {
        errorMessage = error.response.data.message
      } else if (error.message) {
        errorMessage = error.message
      }

      message.error(errorMessage)
    }
  }

  // Fetch merge tasks
  const fetchMergeTasks = async () => {
    setLoading(true)
    try {
      const response = await apiClient.getMergeTasks()
      if (response.success) {
        setMergeTasks(response.data)
      } else {
        message.error(response.message || "获取任务列表失败")
      }
    } catch (error: any) {
      console.error("Failed to fetch merge tasks:", {
        message: error?.message || 'Unknown error',
        status: error?.response?.status,
        data: error?.response?.data,
        fullError: error
      })

      let errorMessage = "获取任务列表失败"
      if (error.response?.data?.message) {
        errorMessage = error.response.data.message
      } else if (error.message) {
        errorMessage = error.message
      }

      message.error(errorMessage)
    } finally {
      setLoading(false)
    }
  }

  // Fetch available workers
  const fetchWorkers = async () => {
    setWorkersLoading(true)
    try {
      const response = await apiClient.getWorkerNodes('online')
      if (response.success) {
        setWorkers(response.data)
      } else {
        message.error(response.message || "获取Worker节点列表失败")
      }
    } catch (error: any) {
      console.error("Failed to fetch workers:", {
        message: error?.message || 'Unknown error',
        status: error?.response?.status,
        data: error?.response?.data,
        fullError: error
      })
      message.error("获取Worker节点列表失败")
    } finally {
      setWorkersLoading(false)
    }
  }

  useEffect(() => {
    fetchModels()
    fetchMergeTasks()
  }, [])

  // 当选择的模型或融合方法改变时，自动更新输出模型名称
  useEffect(() => {
    if (selectedModels.length > 0) {
      const defaultName = generateDefaultOutputName(selectedModels, mergeMethod)
      form.setFieldsValue({
        output_name: defaultName
      })
    }
  }, [selectedModels, mergeMethod])

  // 当融合方法改变时，重置缩放系数到对应方法的默认值
  useEffect(() => {
    const defaultValues = {
      "slerp": 0.5,
      "ties": 0.8,
      "dare": 0.5,
      "task-arithmetic": 0.2,
      "linear": 0.5
    }
    setScalingCoefficient(defaultValues[mergeMethod] || 0.5)
    form.setFieldsValue({
      scaling_coefficient: defaultValues[mergeMethod] || 0.5
    })
  }, [mergeMethod])

  const handleAddModel = (value: string) => {
    const model = models.find((m) => m.id.toString() === value)
    if (model && !selectedModels.find((m) => m.key === value)) {
      // 检查架构兼容性
      if (selectedModels.length > 0) {
        const firstArchitecture = selectedModels[0].architecture
        if (model.architecture !== firstArchitecture) {
          message.error(`模型架构不兼容：已选模型为 ${firstArchitecture}，当前模型为 ${model.architecture}`)
          return
        }
      }

      setSelectedModels([
        ...selectedModels,
        {
          key: value,
          name: model.name,
          architecture: model.architecture,
          parameters: model.parameters,
          weight: 0.5,
        },
      ])
    }
  }

  const handleRemoveModel = (key: string) => {
    setSelectedModels(selectedModels.filter((m) => m.key !== key))
  }

  // 生成智能的默认输出模型名称
  const generateDefaultOutputName = (models: SelectedModel[], method: string) => {
    if (models.length === 0) return "merged-model"

    const modelNames = models.map(m => {
      // 提取模型名称的核心部分，处理 Hugging Face 格式
      let name = m.name

      // 如果是 Hugging Face 格式，提取模型名称部分
      if (name.includes('/')) {
        const parts = name.split('/')
        // 取最后一个部分作为模型名称
        name = parts[parts.length - 1]
      }

      // 清理模型名称：移除版本号、常见后缀，保留核心名称
      name = name
        .replace(/[-_]\d+(\.\d+)*/g, '') // 移除版本号
        .replace(/[-_](base|chat|instruct|code|math|unsloth|research)/gi, '') // 移除常见后缀
        .replace(/^[^a-zA-Z0-9]+|[^a-zA-Z0-9]+$/g, '') // 移除开头结尾的非字母数字字符
        .replace(/[^a-zA-Z0-9-_.]/g, '-') // 将其他特殊字符替换为连字符
        .toLowerCase()

      return name
    })

    // 去重并排序
    const uniqueNames = [...new Set(modelNames)].sort()

    let baseName: string
    // 如果只有一个模型，使用模型名称
    if (uniqueNames.length === 1) {
      baseName = uniqueNames[0]
    } else {
      // 多个模型时，使用前2-3个模型的名称组合
      const maxModels = Math.min(uniqueNames.length, 3)
      baseName = uniqueNames.slice(0, maxModels).join('-')
    }

    // 添加融合方法后缀
    const methodSuffix = {
      'slerp': 'slerp',
      'ties': 'ties',
      'task-arithmetic': 'task',
      'dare': 'dare',
      'linear': 'linear'
    }[method] || 'merged'

    // 确保名称符合 Hugging Face 格式要求
    const finalName = `${baseName}-${methodSuffix}`
      .replace(/--+/g, '-') // 移除连续的连字符
      .replace(/^[^a-zA-Z0-9]+|[^a-zA-Z0-9]+$/g, '') // 确保开头结尾是字母数字
      .toLowerCase()

    return finalName || "merged-model"
  }

  const handleWeightChange = (key: string, weight: number) => {
    setSelectedModels(selectedModels.map((m) => (m.key === key ? { ...m, weight } : m)))
  }

  const handleCreateTask = async () => {
    if (selectedModels.length < 2) {
      message.error("请至少选择2个模型进行融合")
      return
    }

    try {
      const values = await form.validateFields()
      setSubmitting(true)

      const selectedMergeModels: SelectedMergeModel[] = selectedModels.map((sm) => ({
        model_id: parseInt(sm.key),
        model_name: sm.name,
        architecture: sm.architecture,
        parameters: sm.parameters,
        weight: sm.weight,
      }))

      // 构建传统 MergeKit 参数（向后兼容）
      const parameters: any = {
        layers: values.layers || [],
        normalize: values.normalize || false,
        gradient_checkpointing: values.gradient_checkpointing || false,
        fp16: values.fp16 || false,
      }

      if (mergeMethod === "slerp") {
        parameters.t_value = values.t_value || 0.5
      } else if (mergeMethod === "ties") {
        parameters.prune_threshold = values.prune_threshold || 0.2
        parameters.merge_strategy = values.merge_strategy || "sum"
      }

      const response = await apiClient.createMergeTask({
        task_name: values.task_name || `merge-${Date.now()}`,
        selected_models: selectedMergeModels,
        merge_method: mergeMethod,
        output_model_name: values.output_name || generateDefaultOutputName(selectedModels, mergeMethod),
        parameters,
      })

      if (response.success) {
        message.success("融合任务创建成功！")
        form.resetFields()
        setSelectedModels([])
        setCurrentStep(0)
        setActiveTab("tasks")
        fetchMergeTasks()
      } else {
        message.error(response.message || "创建任务失败")
      }
    } catch (error: any) {
      console.error("Failed to create merge task:", {
        message: error?.message || 'Unknown error',
        status: error?.response?.status,
        data: error?.response?.data,
        fullError: error
      })

      // Extract error message from different error formats
      let errorMessage = "创建任务失败"

      if (error.validationErrors) {
        errorMessage = "请检查表单填写"
      } else if (error.response?.data?.message) {
        errorMessage = error.response.data.message
      } else if (error.message) {
        errorMessage = error.message
      } else if (typeof error === 'string') {
        errorMessage = error
      }

      message.error(errorMessage)
    } finally {
      setSubmitting(false)
    }
  }

  const handleStartTask = async (taskId: number) => {
    try {
      // Fetch available workers first
      await fetchWorkers()

      if (workers.length === 0) {
        message.error("没有可用的Worker节点，无法启动任务")
        return
      }

      // Set pending task and show worker selection modal
      setPendingTaskId(taskId)
      setWorkerSelectionVisible(true)

    } catch (error) {
      console.error("Failed to fetch workers:", {
        message: error instanceof Error ? error.message : 'Unknown error',
        stack: error instanceof Error ? error.stack : 'No stack trace',
        fullError: error
      })
      message.error("获取Worker节点失败")
    }
  }

  const handleConfirmWorkerSelection = async () => {
    if (!pendingTaskId) return

    try {
      // If no worker is selected, use automatic distribution
      let workerId: number | null = selectedWorker

      if (!workerId) {
        // Auto-select worker based on GPU requirements and worker status
        const suitableWorker = findSuitableWorker()
        if (!suitableWorker) {
          message.error("没有找到合适的Worker节点，请手动选择")
          return
        }
        workerId = suitableWorker.id
      }

      // Start the task with the selected worker
      const response = await apiClient.startMergeTask(pendingTaskId, workerId)
      if (response.success) {
        message.success(`任务已启动，分配到Worker: ${getWorkerName(workerId)}`)
        fetchMergeTasks()
        setWorkerSelectionVisible(false)
        setSelectedWorker(null)
        setPendingTaskId(null)
      } else {
        message.error(response.message || "启动任务失败")
      }
    } catch (error) {
      console.error("Failed to start task:", {
        message: error instanceof Error ? error.message : 'Unknown error',
        stack: error instanceof Error ? error.stack : 'No stack trace',
        fullError: error
      })
      message.error("启动任务失败")
    }
  }

  const findSuitableWorker = (): WorkerNode | null => {
    // Filter available workers based on GPU requirements and status
    const availableWorkers = workers.filter(worker =>
      worker.status === 'online' &&
      worker.current_tasks < worker.max_concurrent_tasks
    )

    if (availableWorkers.length === 0) return null

    // Sort workers by available GPU memory and current load
    const sortedWorkers = availableWorkers.sort((a, b) => {
      // Prefer workers with more available GPU memory
      const aGpuMemory = a.gpus_info.reduce((sum, gpu) => sum + (gpu.free_memory || 0), 0)
      const bGpuMemory = b.gpus_info.reduce((sum, gpu) => sum + (gpu.free_memory || 0), 0)

      // Also consider current task load
      const aLoad = a.current_tasks / a.max_concurrent_tasks
      const bLoad = b.current_tasks / b.max_concurrent_tasks

      return (bGpuMemory - aGpuMemory) || (aLoad - bLoad)
    })

    return sortedWorkers[0] || null
  }

  const getWorkerName = (workerId: number): string => {
    const worker = workers.find(w => w.id === workerId)
    return worker ? `${worker.node_name} (${worker.host_ip}:${worker.port})` : `Worker ${workerId}`
  }

  const handleCancelTask = async (taskId: number) => {
    modal.confirm({
      title: "确认取消",
      content: "确定要取消这个融合任务吗？",
      okText: "确认",
      cancelText: "取消",
      onOk: async () => {
        try {
          const response = await apiClient.cancelMergeTask(taskId)
          if (response.success) {
            message.success("任务已取消")
            fetchMergeTasks()
          } else {
            message.error(response.message || "取消任务失败")
          }
        } catch (error) {
          console.error("Failed to cancel task:", {
            message: error instanceof Error ? error.message : 'Unknown error',
            stack: error instanceof Error ? error.stack : 'No stack trace',
            name: error instanceof Error ? error.name : 'Unknown',
            fullError: error
          })
          message.error("取消任务失败")
        }
      },
    })
  }

  const handleDeleteTask = async (taskId: number) => {
    modal.confirm({
      title: "确认删除",
      content: "确定要删除这个融合任务吗？此操作不可恢复。",
      okText: "确认删除",
      okType: "danger",
      cancelText: "取消",
      onOk: async () => {
        try {
          const response = await apiClient.deleteMergeTask(taskId)
          if (response.success) {
            message.success("任务已删除")
            fetchMergeTasks()
          } else {
            message.error(response.message || "删除任务失败")
          }
        } catch (error) {
          console.error("Failed to delete task:", {
            message: error instanceof Error ? error.message : 'Unknown error',
            stack: error instanceof Error ? error.stack : 'No stack trace',
            name: error instanceof Error ? error.name : 'Unknown',
            fullError: error
          })
          message.error("删除任务失败")
        }
      },
    })
  }

  const handleViewTask = async (task: MergeTask) => {
    setSelectedTask(task)
    setTaskDetailVisible(true)
  }

  const getStatusColor = (status: string) => {
    const statusColors: Record<string, string> = {
      pending: "default",
      running: "processing",
      completed: "success",
      failed: "error",
      cancelled: "warning",
    }
    return statusColors[status] || "default"
  }

  const getStatusText = (status: string) => {
    const statusTexts: Record<string, string> = {
      pending: "等待中",
      running: "运行中",
      completed: "已完成",
      failed: "失败",
      cancelled: "已取消",
    }
    return statusTexts[status] || status
  }

  const modelColumns: ColumnsType<SelectedModel> = [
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
      title: "权重",
      dataIndex: "weight",
      key: "weight",
      render: (weight, record) => (
        <Slider
          min={0}
          max={1}
          step={0.1}
          value={weight}
          onChange={(value) => handleWeightChange(record.key, value)}
          className="w-32"
        />
      ),
    },
    {
      title: "操作",
      key: "action",
      render: (_, record) => (
        <Button type="link" danger size="small" onClick={() => handleRemoveModel(record.key)}>
          移除
        </Button>
      ),
    },
  ]

  const taskColumns: ColumnsType<MergeTask> = [
    {
      title: "任务名称",
      dataIndex: "task_name",
      key: "task_name",
      width: 200,
    },
    {
      title: "融合方法",
      dataIndex: "merge_method",
      key: "merge_method",
      width: 150,
      render: (method: string) => <Tag color="cyan">{method.toUpperCase()}</Tag>,
    },
    {
      title: "模型数量",
      dataIndex: "selected_models",
      key: "selected_models",
      width: 100,
      render: (models: SelectedMergeModel[]) => models?.length || 0,
    },
    {
      title: "状态",
      dataIndex: "status",
      key: "status",
      width: 100,
      render: (status: string) => <Tag color={getStatusColor(status)}>{getStatusText(status)}</Tag>,
    },
    {
      title: "进度",
      dataIndex: "progress",
      key: "progress",
      width: 150,
      render: (progress: number, record: MergeTask) => (
        <Progress
          percent={progress}
          size="small"
          status={record.status === "failed" ? "exception" : record.status === "completed" ? "success" : "active"}
        />
      ),
    },
    {
      title: "创建时间",
      dataIndex: "created_at",
      key: "created_at",
      width: 180,
      render: (text: string) => new Date(text).toLocaleString("zh-CN"),
    },
    {
      title: "操作",
      key: "action",
      width: 200,
      fixed: "right",
      render: (_: any, record: MergeTask) => (
        <Space size="small">
          <Button type="link" size="small" icon={<Eye size={14} />} onClick={() => handleViewTask(record)}>
            查看
          </Button>
          {record.status === "pending" && (
            <Button type="link" size="small" icon={<PlayCircle size={14} />} onClick={() => handleStartTask(record.id)}>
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
          {(record.status === "completed" || record.status === "failed" || record.status === "cancelled") && (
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

  return (
    <div className="space-y-6 gradient-section">
      <div>
        <h1 className="text-2xl font-bold mb-2">
          <span className="gradient-text">MergeKit 模型融合</span>
        </h1>
        <p className="text-muted-foreground">轻量级同架构模型合并工具</p>
      </div>

      <Card className="gradient-card-wrapper">
        <Tabs
          activeKey={activeTab}
          onChange={setActiveTab}
          items={[
            {
              key: "create",
              label: "创建任务",
              children: null,
            },
            {
              key: "tasks",
              label: `任务列表 (${mergeTasks.length})`,
              children: null,
            },
          ]}
        />
      </Card>

      {activeTab === "create" && (
        <>
          <Card className="gradient-card-wrapper mb-6">
            <Steps
              current={currentStep}
              onChange={setCurrentStep}
              items={[
                {
                  title: "选择模型",
                  description: "选择要融合的源模型",
                  icon: <Settings size={18} />,
                  status: currentStep === 0 ? "process" : currentStep > 0 ? "finish" : "wait",
                },
                {
                  title: "配置参数",
                  description: "设置融合方法和参数",
                  icon: <Zap size={18} />,
                  status: currentStep === 1 ? "process" : currentStep > 1 ? "finish" : "wait",
                },
                {
                  title: "执行融合",
                  description: "确认并开始融合",
                  icon: <Rocket size={18} />,
                  status: currentStep === 2 ? "process" : currentStep > 2 ? "finish" : "wait",
                },
              ]}
              size="default"
              className="custom-steps"
            />
          </Card>

          {currentStep === 0 && (
            <Card title="选择源模型" className="gradient-card-wrapper p-6">
              <Alert
                message="架构兼容性提示"
                description={
                  <div>
                    <div>MergeKit仅支持相同架构的模型融合。</div>
                    {selectedModels.length > 0 && (
                      <div className="mt-1 font-medium">
                        当前已选择 {selectedModels.length} 个 {selectedModels[0]?.architecture} 架构模型
                      </div>
                    )}
                  </div>
                }
                type="info"
                showIcon
                className="mb-4"
              />

              <Form form={form} layout="vertical">
                <Form.Item label="任务名称" name="task_name">
                  <Input placeholder="输入任务名称（可选，留空自动生成）" size="large" />
                </Form.Item>

                <Form.Item label="添加模型">
                  <Select
                    placeholder="选择要融合的模型"
                    onChange={handleAddModel}
                    value={undefined}
                    size="large"
                    optionLabelProp="label"
                  >
                    {models.map((m) => {
                      // 检查模型是否已选择
                      const isSelected = selectedModels.some((sm) => sm.key === m.id.toString())

                      // 检查架构兼容性
                      const isCompatible = selectedModels.length === 0 ||
                                         selectedModels[0].architecture === m.architecture

                      const isDisabled = isSelected || !isCompatible

                      return (
                        <Select.Option
                          key={m.id}
                          value={m.id.toString()}
                          label={m.name}
                          disabled={isDisabled}
                        >
                          <div className="py-1">
                            <div className="font-medium text-foreground text-sm leading-tight">{m.name}</div>
                            <div className="text-xs text-muted-foreground mt-1 leading-tight">
                              {m.architecture} | {m.parameters}
                              {!isCompatible && (
                                <span className="text-red-500 ml-2">(架构不兼容)</span>
                              )}
                              {isSelected && (
                                <span className="text-blue-500 ml-2">(已选择)</span>
                              )}
                            </div>
                          </div>
                        </Select.Option>
                      )
                    })}
                  </Select>
                </Form.Item>
              </Form>

              {selectedModels.length > 0 && (
                <>
                  <Divider />
                  <Table columns={modelColumns} dataSource={selectedModels} pagination={false} size="middle" />
                  <div className="mt-4 flex justify-end">
                    <Button type="primary" onClick={() => setCurrentStep(1)} disabled={selectedModels.length < 2}>
                      下一步：配置参数
                    </Button>
                  </div>
                </>
              )}
            </Card>
          )}

          {currentStep === 1 && (
            <Card
              title={
                <div className="flex items-center">
                  <span className="text-lg font-semibold text-foreground">融合参数配置</span>
                  <span className="ml-2 text-sm text-muted-foreground">设置融合方法和相关参数</span>
                </div>
              }
              className="gradient-card-wrapper p-6"
            >
              <Form form={form} layout="vertical">
                <Row gutter={16}>
                  <Col span={16}>
                    <Form.Item label="融合方法" name="method" initialValue="slerp" rules={[{ required: true, message: '请选择融合方法' }]}>
                      <Select value={mergeMethod} onChange={setMergeMethod} optionLabelProp="label" size="large">
                        <Select.Option value="slerp" label="SLERP">
                          <div className="py-2">
                            <div className="font-medium text-foreground text-sm leading-tight">SLERP</div>
                            <div className="text-xs text-muted-foreground mt-1 leading-tight">球面线性插值</div>
                          </div>
                        </Select.Option>
                        <Select.Option value="ties" label="TIES-Merging">
                          <div className="py-2">
                            <div className="font-medium text-foreground text-sm leading-tight">TIES-Merging</div>
                            <div className="text-xs text-muted-foreground mt-1 leading-tight">冲突解决</div>
                          </div>
                        </Select.Option>
                        <Select.Option value="task-arithmetic" label="Task Arithmetic">
                          <div className="py-2">
                            <div className="font-medium text-foreground text-sm leading-tight">Task Arithmetic</div>
                            <div className="text-xs text-muted-foreground mt-1 leading-tight">任务向量算术</div>
                          </div>
                        </Select.Option>
                        <Select.Option value="dare" label="DARE-TIES">
                          <div className="py-2">
                            <div className="font-medium text-foreground text-sm leading-tight">DARE-TIES</div>
                            <div className="text-xs text-muted-foreground mt-1 leading-tight">丢弃与重缩放</div>
                          </div>
                        </Select.Option>
                        <Select.Option value="linear" label="Linear">
                          <div className="py-2">
                            <div className="font-medium text-foreground text-sm leading-tight">Linear</div>
                            <div className="text-xs text-muted-foreground mt-1 leading-tight">线性插值</div>
                          </div>
                        </Select.Option>
                      </Select>
                    </Form.Item>
                  </Col>
                  <Col span={8}>
                    <Form.Item label=" " colon={false}>
                      <div className="flex items-center h-full space-x-2">
                        <Form.Item name="use_gpu" valuePropName="checked" initialValue={true} noStyle>
                          <Switch
                            checked={useGpu}
                            onChange={(checked) => setUseGpu(checked)}
                            checkedChildren="开启"
                            unCheckedChildren="关闭"
                          />
                        </Form.Item>
                        <div className="flex flex-col">
                          <span className="font-medium">使用GPU加速</span>
                          <span className={`text-xs ${useGpu ? 'text-green-500' : 'text-gray-500'}`}>
                            {useGpu ? '已启用 - 加速模型融合' : '已禁用 - 使用CPU处理'}
                          </span>
                        </div>
                      </div>
                    </Form.Item>
                  </Col>
                </Row>

                {mergeMethod === "slerp" && (
                  <Form.Item
                    label={
                      <div className="flex items-center justify-between">
                        <span>
                          缩放系数 <span className="text-muted-foreground text-xs ml-2">范围：0 到 1</span>
                        </span>
                        <span className="text-blue-500 font-medium">{scalingCoefficient.toFixed(2)}</span>
                      </div>
                    }
                    name="scaling_coefficient"
                    initialValue={0.5}
                    tooltip={
                      <div>
                        <div className="font-medium mb-1">缩放系数说明</div>
                        <div>控制模型融合的强度：</div>
                        <div>• 0: 完全偏向第一个模型</div>
                        <div>• 0.5: 均衡融合</div>
                        <div>• 1: 完全偏向第二个模型</div>
                      </div>
                    }
                  >
                    <Slider
                      min={0}
                      max={1}
                      step={0.01}
                      value={scalingCoefficient}
                      onChange={(value) => setScalingCoefficient(value)}
                      marks={{ 0: "0", 0.5: "0.5", 1: "1" }}
                    />
                  </Form.Item>
                )}

                {mergeMethod === "ties" && (
                  <Form.Item
                    label={
                      <div className="flex items-center justify-between">
                        <span>
                          缩放系数 <span className="text-muted-foreground text-xs ml-2">范围：0 到 1</span>
                        </span>
                        <span className="text-blue-500 font-medium">{scalingCoefficient.toFixed(2)}</span>
                      </div>
                    }
                    name="scaling_coefficient"
                    initialValue={0.8}
                    tooltip="控制模型融合的强度，值越大融合效果越强"
                  >
                    <Slider
                      min={0}
                      max={1}
                      step={0.01}
                      value={scalingCoefficient}
                      onChange={(value) => setScalingCoefficient(value)}
                      marks={{ 0: "0", 0.5: "0.5", 1: "1" }}
                    />
                  </Form.Item>
                )}

                {mergeMethod === "dare" && (
                  <Form.Item
                    label={
                      <div className="flex items-center justify-between">
                        <span>
                          缩放系数 <span className="text-muted-foreground text-xs ml-2">范围：0 到 1</span>
                        </span>
                        <span className="text-blue-500 font-medium">{scalingCoefficient.toFixed(2)}</span>
                      </div>
                    }
                    name="scaling_coefficient"
                    initialValue={0.5}
                    tooltip="控制DARE-TIES方法的融合强度"
                  >
                    <Slider
                      min={0}
                      max={1}
                      step={0.01}
                      value={scalingCoefficient}
                      onChange={(value) => setScalingCoefficient(value)}
                      marks={{ 0: "0", 0.5: "0.5", 1: "1" }}
                    />
                  </Form.Item>
                )}

                {mergeMethod === "task-arithmetic" && (
                  <Form.Item
                    label={
                      <div className="flex items-center justify-between">
                        <span>
                          缩放系数 <span className="text-muted-foreground text-xs ml-2">范围：0 到 1</span>
                        </span>
                        <span className="text-blue-500 font-medium">{scalingCoefficient.toFixed(2)}</span>
                      </div>
                    }
                    name="scaling_coefficient"
                    initialValue={0.2}
                    tooltip="控制任务向量算术的缩放强度"
                  >
                    <Slider
                      min={0}
                      max={1}
                      step={0.01}
                      value={scalingCoefficient}
                      onChange={(value) => setScalingCoefficient(value)}
                      marks={{ 0: "0", 0.5: "0.5", 1: "1" }}
                    />
                  </Form.Item>
                )}

                {mergeMethod === "linear" && (
                  <Form.Item
                    label={
                      <div className="flex items-center justify-between">
                        <span>
                          缩放系数 <span className="text-muted-foreground text-xs ml-2">范围：0 到 1</span>
                        </span>
                        <span className="text-blue-500 font-medium">{scalingCoefficient.toFixed(2)}</span>
                      </div>
                    }
                    name="scaling_coefficient"
                    initialValue={0.5}
                    tooltip="控制线性插值的融合强度"
                  >
                    <Slider
                      min={0}
                      max={1}
                      step={0.01}
                      value={scalingCoefficient}
                      onChange={(value) => setScalingCoefficient(value)}
                      marks={{ 0: "0", 0.5: "0.5", 1: "1" }}
                    />
                  </Form.Item>
                )}


                <Form.Item
                  label={
                    <div className="flex items-center justify-between">
                      <span>
                        输出模型名称
                        <span className="text-red-500 ml-1">*</span>
                      </span>
                      <Button
                        type="link"
                        size="small"
                        onClick={() => {
                          form.setFieldsValue({
                            output_name: generateDefaultOutputName(selectedModels, mergeMethod)
                          })
                        }}
                        className="text-xs"
                      >
                        重置为默认
                      </Button>
                    </div>
                  }
                  name="output_name"
                  initialValue={generateDefaultOutputName(selectedModels, mergeMethod)}
                  rules={[{ required: true, message: '请输入输出模型名称' }]}
                  tooltip="建议使用有意义的名称，便于后续识别和管理"
                >
                  <Input
                    placeholder={generateDefaultOutputName(selectedModels, mergeMethod)}
                    size="large"
                    addonAfter={
                      <span className="text-xs text-muted-foreground">
                        默认: {generateDefaultOutputName(selectedModels, mergeMethod)}
                      </span>
                    }
                  />
                </Form.Item>
              </Form>

              <div className="flex justify-between mt-4">
                <Button onClick={() => setCurrentStep(0)}>上一步</Button>
                <Button
                  type="primary"
                  onClick={() => setCurrentStep(2)}
                  className="primary-action-button"
                >
                  下一步：执行融合
                </Button>
              </div>
            </Card>
          )}

          {currentStep === 2 && (
            <Card title="执行融合" className="gradient-card-wrapper p-6">
              <Alert
                message="融合配置确认"
                description={
                  <div className="space-y-2">
                    <div>融合方法: {mergeMethod.toUpperCase()}</div>
                    <div>源模型数量: {selectedModels.length}</div>
                    <div>模型列表: {selectedModels.map((m) => m.name).join(", ")}</div>
                    <div>输出模型: {form.getFieldValue("output_name") || generateDefaultOutputName(selectedModels, mergeMethod)}</div>
                  </div>
                }
                type="success"
                showIcon
                icon={<CheckCircle size={18} />}
                className="mb-4"
              />

              <Row gutter={16}>
                <Col span={12}>
                  <Card className="bg-[#141414] border-[#262626]">
                    <Statistic
                      title="预计时间"
                      value="15-20"
                      suffix="分钟"
                      valueStyle={{ color: "#8b5cf6", fontSize: "18px" }}
                    />
                  </Card>
                </Col>
                <Col span={12}>
                  <Card className="bg-[#141414] border-[#262626]">
                    <Statistic
                      title="输出模型大小"
                      value="14.2"
                      suffix="GB"
                      valueStyle={{ color: "#10b981", fontSize: "18px" }}
                    />
                  </Card>
                </Col>
              </Row>

              <div className="flex justify-between mt-6">
                <Button onClick={() => setCurrentStep(1)}>上一步</Button>
                <Button
                  type="primary"
                  size="large"
                  icon={<Rocket size={18} />}
                  onClick={handleCreateTask}
                  loading={submitting}
                  className="primary-action-button"
                >
                  开始融合
                </Button>
              </div>
            </Card>
          )}
        </>
      )}

      {activeTab === "tasks" && (
        <Card className="gradient-card-wrapper" title="MergeKit 任务列表">
          <Table
            columns={taskColumns}
            dataSource={mergeTasks.map((task) => ({ ...task, key: task.id }))}
            loading={loading}
            scroll={{ x: 1200 }}
            pagination={{
              pageSize: 10,
              showSizeChanger: true,
              showTotal: (total) => `共 ${total} 个任务`,
            }}
          />
        </Card>
      )}

      <Modal
        title="任务详情"
        open={taskDetailVisible}
        onCancel={() => setTaskDetailVisible(false)}
        footer={[
          <Button key="close" onClick={() => setTaskDetailVisible(false)}>
            关闭
          </Button>,
        ]}
        width={800}
      >
        {selectedTask && (
          <div className="space-y-4">
            <div>
              <h4 className="font-medium mb-2">基本信息</h4>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-muted-foreground">任务名称:</span>
                  <span>{selectedTask.task_name}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">融合方法:</span>
                  <Tag color="cyan">{selectedTask.merge_method.toUpperCase()}</Tag>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">输出模型:</span>
                  <span>{selectedTask.output_model_name}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">状态:</span>
                  <Tag color={getStatusColor(selectedTask.status)}>{getStatusText(selectedTask.status)}</Tag>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">进度:</span>
                  <Progress percent={selectedTask.progress} style={{ width: 200 }} />
                </div>
              </div>
            </div>

            <Divider />

            <div>
              <h4 className="font-medium mb-2">源模型列表</h4>
              <div className="space-y-2 text-sm">
                {selectedTask.selected_models?.map((model, index) => (
                  <div key={index} className="flex justify-between items-center p-2 bg-[#141414] rounded">
                    <span>
                      {model.model_name} ({model.architecture} | {model.parameters})
                    </span>
                    <Tag>权重: {model.weight.toFixed(2)}</Tag>
                  </div>
                )) || <div className="text-muted-foreground">暂无模型信息</div>}
              </div>
            </div>

            <Divider />

            <div>
              <h4 className="font-medium mb-2">资源信息</h4>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-muted-foreground">GPU需求:</span>
                  <span>{selectedTask.gpu_required}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">预计时长:</span>
                  <span>{selectedTask.estimated_duration}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">预计大小:</span>
                  <span>{selectedTask.estimated_size}</span>
                </div>
              </div>
            </div>

            {selectedTask.output_model_path && (
              <>
                <Divider />
                <div>
                  <h4 className="font-medium mb-2">输出路径</h4>
                  <div className="text-xs bg-[#141414] p-2 rounded">{selectedTask.output_model_path}</div>
                </div>
              </>
            )}

            {selectedTask.logs && (
              <>
                <Divider />
                <div>
                  <h4 className="font-medium mb-2">运行日志</h4>
                  <TextArea
                    value={selectedTask.logs}
                    readOnly
                    rows={6}
                    className="font-mono text-xs"
                    style={{ backgroundColor: "#1a1a1a" }}
                  />
                </div>
              </>
            )}
          </div>
        )}
      </Modal>

      {/* Worker Selection Modal */}
      <Modal
        title="选择Worker节点"
        open={workerSelectionVisible}
        onCancel={() => {
          setWorkerSelectionVisible(false)
          setSelectedWorker(null)
          setPendingTaskId(null)
        }}
        footer={[
          <Button key="cancel" onClick={() => {
            setWorkerSelectionVisible(false)
            setSelectedWorker(null)
            setPendingTaskId(null)
          }}>
            取消
          </Button>,
          <Button
            key="auto"
            onClick={() => {
              setSelectedWorker(null)
              handleConfirmWorkerSelection()
            }}
          >
            自动分配
          </Button>,
          <Button
            key="confirm"
            type="primary"
            onClick={handleConfirmWorkerSelection}
            disabled={!selectedWorker}
          >
            确认选择
          </Button>,
        ]}
        width={600}
      >
        <div className="space-y-4">
          <Alert
            message="Worker节点选择"
            description="请选择一个Worker节点来执行融合任务，或选择自动分配由系统根据GPU资源和负载情况自动选择最优节点。"
            type="info"
            showIcon
          />

          <div>
            <h4 className="font-medium mb-3">可用Worker节点</h4>
            {workersLoading ? (
              <div className="text-center py-4">
                <Progress percent={50} status="active" />
                <div className="text-sm text-muted-foreground mt-2">正在加载Worker节点...</div>
              </div>
            ) : workers.length === 0 ? (
              <div className="text-center py-4 text-muted-foreground">
                没有可用的Worker节点
              </div>
            ) : (
              <div className="space-y-3 max-h-80 overflow-y-auto">
                {workers.map((worker) => (
                  <div
                    key={worker.id}
                    className={`p-3 border rounded-lg cursor-pointer transition-all ${
                      selectedWorker === worker.id
                        ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20'
                        : 'border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600'
                    }`}
                    onClick={() => setSelectedWorker(worker.id)}
                  >
                    <div className="flex justify-between items-start">
                      <div>
                        <div className="font-medium text-foreground">
                          {worker.node_name}
                        </div>
                        <div className="text-sm text-muted-foreground mt-1">
                          {worker.host_ip}:{worker.port}
                        </div>
                      </div>
                      <Tag color={worker.status === 'online' ? 'green' : 'orange'}>
                        {worker.status === 'online' ? '在线' : '离线'}
                      </Tag>
                    </div>

                    <div className="mt-2 grid grid-cols-2 gap-2 text-xs">
                      <div className="text-muted-foreground">
                        GPU数量: <span className="text-foreground">{worker.gpu_count}</span>
                      </div>
                      <div className="text-muted-foreground">
                        任务: <span className="text-foreground">{worker.current_tasks}/{worker.max_concurrent_tasks}</span>
                      </div>
                      <div className="text-muted-foreground">
                        可用内存: <span className="text-foreground">
                          {worker.gpus_info.reduce((sum, gpu) => sum + (gpu.free_memory || 0), 0).toLocaleString()} MB
                        </span>
                      </div>
                      <div className="text-muted-foreground">
                        位置: <span className="text-foreground">{worker.location || '未知'}</span>
                      </div>
                    </div>

                    {worker.gpus_info.length > 0 && (
                      <div className="mt-2">
                        <div className="text-xs text-muted-foreground mb-1">GPU信息:</div>
                        <div className="space-y-1">
                          {worker.gpus_info.map((gpu, index) => (
                            <div key={index} className="flex justify-between text-xs">
                              <span className="text-muted-foreground">GPU {gpu.gpu_id}: {gpu.gpu_name}</span>
                              <span className="text-foreground">
                                {gpu.free_memory?.toLocaleString() || 0} MB 可用
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          {selectedWorker && (
            <Alert
              message="已选择Worker节点"
              description={`${getWorkerName(selectedWorker)} - 将在此节点上执行融合任务`}
              type="success"
              showIcon
            />
          )}
        </div>
      </Modal>
    </div>
  )
}
