"use client"

import { useState, useEffect } from "react"
import {
  Card,
  Button,
  Form,
  Select,
  Checkbox,
  Space,
  Table,
  Tag,
  Progress,
  Divider,
  Row,
  Col,
  Tabs,
  Modal,
  Input,
  Statistic,
  App,
} from "antd"
import { Rocket, Download, Eye, Zap, PlayCircle, StopCircle, Trash2 } from "lucide-react"
import type { ColumnsType } from "antd/es/table"
import { apiClient, EvaluationTask, ModelRecord } from "@/lib/api"

const { TextArea } = Input

const evalDimensions = [
  {
    category: "领域能力",
    items: [
      { value: "gsm8k", label: "GSM8K (数学)", description: "小学数学应用题" },
      { value: "math", label: "MATH (数学)", description: "高难度数学竞赛题" },
      { value: "theoremqa", label: "TheoremQA (数学)", description: "定理证明" },
      { value: "mbpp", label: "MBPP+ (代码)", description: "Python编程" },
      { value: "humaneval", label: "HumanEval (代码)", description: "代码生成" },
      { value: "mmlu", label: "MMLU (通用)", description: "多任务语言理解" },
      { value: "bbh", label: "BBH (推理)", description: "大规模推理" },
      { value: "arc", label: "ARC-C (推理)", description: "常识推理" },
    ],
  },
  {
    category: "偏好对齐",
    items: [
      { value: "mtbench", label: "MT-Bench", description: "多轮对话Win率" },
      { value: "ifeval", label: "IFEval", description: "指令跟随准确率" },
    ],
  },
  {
    category: "效率指标",
    items: [
      { value: "speed", label: "推理速度", description: "tokens/s" },
      { value: "memory", label: "显存占用", description: "GPU Memory" },
    ],
  },
]

export default function EvaluationPage() {
  const [form] = Form.useForm()
  const [selectedDimensions, setSelectedDimensions] = useState<string[]>([])
  const [activeTab, setActiveTab] = useState("create")
  const { message } = App.useApp()

  // Data states
  const [models, setModels] = useState<ModelRecord[]>([])
  const [evalTasks, setEvalTasks] = useState<EvaluationTask[]>([])
  const [loading, setLoading] = useState(false)
  const [submitting, setSubmitting] = useState(false)

  // Task detail modal
  const [taskDetailVisible, setTaskDetailVisible] = useState(false)
  const [selectedTask, setSelectedTask] = useState<EvaluationTask | null>(null)

  // Fetch models
  const fetchModels = async () => {
    try {
      const response = await apiClient.getModels({ limit: 100 })
      if (response.success) {
        setModels(response.data.filter((m) => m.status === "ready"))
      }
    } catch (error: any) {
      console.error("Failed to fetch models:", error)
      // Handle network errors or API server not running
      if (error?.status === 0 || error?.message?.includes('Network error')) {
        console.warn("API server not available, using mock data for models")
        // Use mock data when API is not available
        setModels([])
      } else {
        message.error("获取模型列表失败")
      }
    }
  }

  // Fetch evaluation tasks
  const fetchEvalTasks = async () => {
    setLoading(true)
    try {
      const response = await apiClient.getEvaluationTasks()
      if (response.success) {
        setEvalTasks(response.data)
      } else {
        message.error(response.message || "获取任务列表失败")
      }
    } catch (error: any) {
      console.error("Failed to fetch evaluation tasks:", error)
      // Handle network errors or API server not running
      if (error?.status === 0 || error?.message?.includes('Network error')) {
        console.warn("API server not available, using mock data")
        // Use mock data when API is not available
        setEvalTasks([])
      } else {
        message.error("获取任务列表失败")
      }
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchModels()
    fetchEvalTasks()
  }, [])

  const handleStartEval = async () => {
    if (selectedDimensions.length === 0) {
      message.error("请至少选择一个评估维度")
      return
    }

    try {
      const values = await form.validateFields()
      setSubmitting(true)

      const selectedModel = models.find((m) => m.id.toString() === values.model)
      if (!selectedModel) {
        message.error("请选择评估模型")
        setSubmitting(false)
        return
      }

      const response = await apiClient.createEvaluationTask({
        task_name: values.task_name || `eval-${Date.now()}`,
        model_id: selectedModel.id,
        model_name: selectedModel.name,
        selected_dimensions: selectedDimensions,
        eval_mode: values.eval_mode || "full",
        gpu_config: values.gpu_config || "1x A100 (40GB)",
      })

      if (response.success) {
        message.success("评估任务创建成功！")
        form.resetFields()
        setSelectedDimensions([])
        setActiveTab("tasks")
        fetchEvalTasks()
      } else {
        message.error(response.message || "创建任务失败")
      }
    } catch (error: any) {
      console.error("Failed to create evaluation task:", error)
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
      const response = await apiClient.startEvaluationTask(taskId)
      if (response.success) {
        message.success("任务已启动")
        fetchEvalTasks()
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
      content: "确定要取消这个评估任务吗？",
      okText: "确认",
      cancelText: "取消",
      onOk: async () => {
        try {
          const response = await apiClient.cancelEvaluationTask(taskId)
          if (response.success) {
            message.success("任务已取消")
            fetchEvalTasks()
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
      content: "确定要删除这个评估任务吗？此操作不可恢复。",
      okText: "确认删除",
      okType: "danger",
      cancelText: "取消",
      onOk: async () => {
        try {
          const response = await apiClient.deleteEvaluationTask(taskId)
          if (response.success) {
            message.success("任务已删除")
            fetchEvalTasks()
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

  const handleViewTask = async (task: EvaluationTask) => {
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

  const taskColumns: ColumnsType<EvaluationTask> = [
    {
      title: "任务名称",
      dataIndex: "task_name",
      key: "task_name",
      width: 200,
      render: (text) => <span className="font-medium text-foreground">{text}</span>,
    },
    {
      title: "模型名称",
      dataIndex: "model_name",
      key: "model_name",
      width: 180,
    },
    {
      title: "评估维度",
      dataIndex: "selected_dimensions",
      key: "selected_dimensions",
      width: 200,
      render: (dims: string[]) => (
        <Space size={[0, 4]} wrap>
          {dims.slice(0, 3).map((d) => (
            <Tag key={d} color="blue">
              {d.toUpperCase()}
            </Tag>
          ))}
          {dims.length > 3 && <Tag>+{dims.length - 3}</Tag>}
        </Space>
      ),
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
      render: (progress: number, record: EvaluationTask) => (
        <Progress
          percent={progress}
          size="small"
          status={record.status === "failed" ? "exception" : record.status === "completed" ? "success" : "active"}
        />
      ),
    },
    {
      title: "综合得分",
      dataIndex: "overall_score",
      key: "overall_score",
      width: 100,
      render: (score: number | undefined) => (score ? `${score.toFixed(1)}%` : "-"),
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
      render: (_: any, record: EvaluationTask) => (
        <Space size="small">
          <Button type="link" size="small" icon={<Eye size={14} />} onClick={() => handleViewTask(record)}>
            查看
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
          {record.status === "completed" && (
            <Button type="link" size="small" icon={<Download size={14} />}>
              报告
            </Button>
          )}
        </Space>
      ),
    },
  ]

  return (
    <div className="space-y-6 gradient-section">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold mb-2">
            <span className="gradient-text">模型评估</span>
          </h1>
          <p className="text-muted-foreground">全维度模型能力评估与分析</p>
        </div>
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
              label: `任务列表 (${evalTasks.length})`,
              children: null,
            },
          ]}
        />
      </Card>

      {activeTab === "create" && (
        <Card title="创建评估任务" className="gradient-card-wrapper">
          <Form form={form} layout="vertical">
            <Form.Item label="任务名称" name="task_name">
              <Input placeholder="输入任务名称（可选，留空自动生成）" size="large" />
            </Form.Item>

            <Form.Item label="选择模型" name="model" rules={[{ required: true, message: "请选择评估模型" }]}>
              <Select placeholder="选择要评估的模型" size="large" optionLabelProp="label">
                {models.map((m) => (
                  <Select.Option key={m.id} value={m.id.toString()} label={m.name}>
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

            <Divider />

            {evalDimensions.map((category) => (
              <div key={category.category} className="mb-6">
                <div className="text-foreground font-medium mb-3">{category.category}</div>
                <Checkbox.Group
                  value={selectedDimensions}
                  onChange={(values) => setSelectedDimensions(values as string[])}
                >
                  <Row gutter={[16, 16]}>
                    {category.items.map((item) => (
                      <Col span={12} key={item.value}>
                        <Checkbox value={item.value}>
                          <div>
                            <div className="text-foreground">{item.label}</div>
                            <div className="text-xs text-muted-foreground">{item.description}</div>
                          </div>
                        </Checkbox>
                      </Col>
                    ))}
                  </Row>
                </Checkbox.Group>
              </div>
            ))}

            <Divider />

            <Form.Item label="评估模式" name="eval_mode" initialValue="full">
              <Select optionLabelProp="label" size="large">
                <Select.Option value="full" label="全量评估">
                  <div className="py-1">
                    <div className="font-medium text-foreground text-sm leading-tight">全量评估</div>
                    <div className="text-xs text-muted-foreground mt-1 leading-tight">使用完整数据集，结果最准确</div>
                  </div>
                </Select.Option>
                <Select.Option value="fast" label="快速评估">
                  <div className="py-1">
                    <div className="font-medium text-foreground text-sm leading-tight">快速评估</div>
                    <div className="text-xs text-muted-foreground mt-1 leading-tight">采样10%数据，快速获得结果</div>
                  </div>
                </Select.Option>
              </Select>
            </Form.Item>

            <Form.Item label="GPU配置" name="gpu_config" initialValue="a100-1">
              <Select size="large">
                <Select.Option value="1x A100 (40GB)">1x A100 (40GB)</Select.Option>
                <Select.Option value="2x A100 (40GB)">2x A100 (40GB)</Select.Option>
                <Select.Option value="1x T4 (16GB)">1x T4 (16GB)</Select.Option>
              </Select>
            </Form.Item>

            <Button
              type="primary"
              size="large"
              icon={<Rocket size={18} />}
              onClick={handleStartEval}
              loading={submitting}
              block
            >
              开始评估
            </Button>
          </Form>
        </Card>
      )}

      {activeTab === "tasks" && (
        <Card title="评估任务列表" className="gradient-card-wrapper">
          <Table
            columns={taskColumns}
            dataSource={evalTasks.map((task) => ({ ...task, key: task.id }))}
            loading={loading}
            scroll={{ x: 1400 }}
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
                  <span className="text-muted-foreground">模型名称:</span>
                  <span>{selectedTask.model_name}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">评估模式:</span>
                  <span>{selectedTask.eval_mode === "full" ? "全量评估" : "快速评估"}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">GPU配置:</span>
                  <span>{selectedTask.gpu_config}</span>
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
              <h4 className="font-medium mb-2">评估维度</h4>
              <Space size={[8, 8]} wrap>
                {selectedTask.selected_dimensions?.map((dim) => (
                  <Tag key={dim} color="blue">
                    {dim.toUpperCase()}
                  </Tag>
                ))}
              </Space>
            </div>

            {selectedTask.results && (
              <>
                <Divider />
                <div>
                  <h4 className="font-medium mb-2">评估结果</h4>
                  <Row gutter={16}>
                    <Col span={8}>
                      <Card className="bg-[#141414] border-[#262626]">
                        <Statistic
                          title="综合得分"
                          value={selectedTask.overall_score?.toFixed(1) || 0}
                          suffix="%"
                          valueStyle={{ color: "#10b981", fontSize: "20px" }}
                        />
                      </Card>
                    </Col>
                  </Row>
                  <div className="mt-4 space-y-2 text-sm">
                    {selectedTask.results.dimension_scores &&
                      Object.entries(selectedTask.results.dimension_scores).map(([dim, score]) => (
                        <div key={dim} className="flex justify-between items-center">
                          <span className="text-muted-foreground">{dim.toUpperCase()}:</span>
                          <span className="text-foreground">{(score as number).toFixed(1)}%</span>
                        </div>
                      ))}
                  </div>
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

            {selectedTask.error_message && (
              <>
                <Divider />
                <div>
                  <h4 className="font-medium mb-2 text-red-500">错误信息</h4>
                  <div className="text-sm text-red-400 bg-red-950 p-3 rounded">{selectedTask.error_message}</div>
                </div>
              </>
            )}
          </div>
        )}
      </Modal>
    </div>
  )
}
