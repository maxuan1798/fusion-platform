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
  Alert,
  Divider,
  Switch,
  Row,
  Col,
  Checkbox,
  Upload,
  message,
  Statistic,
  Table,
  Tag,
  Tabs,
  Modal,
  Progress,
  Input,
} from "antd"
import { Rocket, Settings, Database, Zap, UploadIcon, ArrowUp, Eye, PlayCircle, StopCircle, Trash2 } from "lucide-react"
import type { ColumnsType } from "antd/es/table"
import { apiClient, FPOTask, SFTModel, PreferenceDataset } from "@/lib/api"

const { TextArea } = Input

const preferenceDatasets = [
  {
    value: "ultrafeedback",
    label: "UltraFeedback",
    size: "64K",
    type: "通用偏好",
  },
  {
    value: "math-preference",
    label: "数学偏好数据集",
    size: "20K",
    type: "数学任务",
  },
  {
    value: "code-preference",
    label: "代码偏好数据集",
    size: "15K",
    type: "代码任务",
  },
  {
    value: "auto-generate",
    label: "自动生成偏好对",
    size: "自定义",
    type: "基于源模型",
  },
]

export default function InfiFPOPage() {
  const [currentStep, setCurrentStep] = useState(0)
  const [form] = Form.useForm()
  const [activeTab, setActiveTab] = useState("create")

  // Data states
  const [sftModels, setSftModels] = useState<SFTModel[]>([])
  const [datasets, setDatasets] = useState<PreferenceDataset[]>([])
  const [fpoTasks, setFpoTasks] = useState<FPOTask[]>([])
  const [loading, setLoading] = useState(false)
  const [submitting, setSubmitting] = useState(false)

  // Selected data
  const [selectedSftModel, setSelectedSftModel] = useState<SFTModel | null>(null)
  const [selectedDataset, setSelectedDataset] = useState<PreferenceDataset | null>(null)

  // Task detail modal
  const [taskDetailVisible, setTaskDetailVisible] = useState(false)
  const [selectedTask, setSelectedTask] = useState<FPOTask | null>(null)

  // Fetch SFT models
  const fetchSftModels = async () => {
    try {
      const response = await apiClient.getSFTModels()
      if (response.success) {
        setSftModels(response.data)
      }
    } catch (error) {
      console.error("Failed to fetch SFT models:", error)
      message.error("获取SFT模型列表失败")
    }
  }

  // Fetch preference datasets
  const fetchDatasets = async () => {
    try {
      const response = await apiClient.getPreferenceDatasets()
      if (response.success) {
        setDatasets(response.data)
      }
    } catch (error) {
      console.error("Failed to fetch datasets:", error)
      message.error("获取数据集列表失败")
    }
  }

  // Fetch FPO tasks
  const fetchFpoTasks = async () => {
    setLoading(true)
    try {
      const response = await apiClient.getInfiFPOTasks()
      if (response.success) {
        setFpoTasks(response.data)
      } else {
        message.error(response.message || "获取任务列表失败")
      }
    } catch (error) {
      console.error("Failed to fetch FPO tasks:", error)
      message.error("获取任务列表失败")
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchSftModels()
    fetchDatasets()
    fetchFpoTasks()
  }, [])

  const handleCreateTask = async () => {
    try {
      const values = await form.validateFields()
      setSubmitting(true)

      if (!selectedSftModel) {
        message.error("请选择SFT模型")
        setSubmitting(false)
        return
      }

      const response = await apiClient.createInfiFPOTask({
        task_name: values.task_name || `fpo-${Date.now()}`,
        sft_model_id: selectedSftModel.id,
        sft_model_name: selectedSftModel.name,
        reference_mode: values.reference_mode || "auto",
        preference_dataset: values.preference_dataset || "ultrafeedback",
        dataset_name: values.preference_dataset || "UltraFeedback",
        dataset_size: "64K",
        parameters: {
          beta: values.beta || 2.5,
          learning_rate: values.learning_rate || 1e-7,
          epochs: values.epochs || 1,
          batch_size: values.batch_size || 4,
          length_normalize: values.length_normalize || false,
          prob_clipping: values.prob_clipping || false,
          max_margin_fusion: values.max_margin_fusion || false,
          val_ratio: values.val_ratio || 10,
          patience: values.patience || 3,
          data_size: values.data_size || 100,
          task_filters: values.task_filter || [],
        },
      })

      if (response.success) {
        message.success("InfiFPO优化任务创建成功！")
        form.resetFields()
        setCurrentStep(0)
        setActiveTab("tasks")
        fetchFpoTasks()
      } else {
        message.error(response.message || "创建任务失败")
      }
    } catch (error: any) {
      console.error("Failed to create FPO task:", error)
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
      const response = await apiClient.startInfiFPOTask(taskId)
      if (response.success) {
        message.success("任务已启动")
        fetchFpoTasks()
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
      content: "确定要取消这个优化任务吗？",
      okText: "确认",
      cancelText: "取消",
      onOk: async () => {
        try {
          const response = await apiClient.cancelInfiFPOTask(taskId)
          if (response.success) {
            message.success("任务已取消")
            fetchFpoTasks()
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
      content: "确定要删除这个优化任务吗？此操作不可恢复。",
      okText: "确认删除",
      okType: "danger",
      cancelText: "取消",
      onOk: async () => {
        try {
          const response = await apiClient.deleteInfiFPOTask(taskId)
          if (response.success) {
            message.success("任务已删除")
            fetchFpoTasks()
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

  const handleViewTask = async (task: FPOTask) => {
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

  const taskColumns: ColumnsType<FPOTask> = [
    {
      title: "任务名称",
      dataIndex: "task_name",
      key: "task_name",
      width: 200,
    },
    {
      title: "SFT模型",
      dataIndex: "sft_model_name",
      key: "sft_model_name",
      width: 180,
    },
    {
      title: "偏好数据集",
      dataIndex: "dataset_name",
      key: "dataset_name",
      width: 150,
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
      render: (progress: number, record: FPOTask) => (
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
      render: (_: any, record: FPOTask) => (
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
        </Space>
      ),
    },
  ]

  return (
    <div className="space-y-6 gradient-section">
      <div>
        <h1 className="text-2xl font-bold mb-2">
          <span className="gradient-text">InfiFPO 偏好优化</span>
        </h1>
        <p className="text-muted-foreground">基于DPO的多源模型偏好对齐优化</p>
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
              label: `任务列表 (${fpoTasks.length})`,
              children: null,
            },
          ]}
        />
      </Card>

      {activeTab === "create" && (
        <>
          <Card className="gradient-card-wrapper">
            <Steps
              current={currentStep}
              onChange={setCurrentStep}
              items={[
                { title: "选择SFT模型", icon: <Settings size={18} /> },
                { title: "偏好数据集", icon: <Database size={18} /> },
                { title: "优化参数", icon: <Zap size={18} /> },
                { title: "执行优化", icon: <Rocket size={18} /> },
              ]}
            />
          </Card>

          {currentStep === 0 && (
            <Card className="gradient-card-wrapper" title="选择初始SFT模型">
              <Alert
                message="模型关联说明"
                description="InfiFPO将在InfiFusion输出的SFT模型基础上进行偏好优化。您也可以选择历史融合模型。"
                type="info"
                showIcon
                className="mb-4"
              />

              <Form form={form} layout="vertical">
                <Form.Item label="任务名称" name="task_name">
                  <Input placeholder="输入任务名称（可选，留空自动生成）" size="large" />
                </Form.Item>

                <Form.Item label="SFT模型" name="sft_model" rules={[{ required: true, message: "请选择SFT模型" }]}>
                  <Select
                    placeholder="选择SFT模型"
                    size="large"
                    optionLabelProp="label"
                    onChange={(value) => {
                      const model = sftModels.find((m) => m.id.toString() === value)
                      setSelectedSftModel(model || null)
                    }}
                  >
                    {sftModels.map((m) => (
                      <Select.Option key={m.id} value={m.id.toString()} label={m.name}>
                        <div className="py-1">
                          <div className="font-medium text-foreground text-sm leading-tight">{m.name}</div>
                          <div className="text-xs text-muted-foreground mt-1 leading-tight">
                            来源: {m.source} | {m.parameters}
                          </div>
                        </div>
                      </Select.Option>
                    ))}
                  </Select>
                </Form.Item>

                <Form.Item label="参考模型构建方式" name="reference_mode" initialValue="auto">
                  <Select size="large" optionLabelProp="label">
                    <Select.Option value="auto" label="自动生成 (推荐)">
                      <div className="py-1">
                        <div className="font-medium text-foreground text-sm leading-tight">自动生成 (推荐)</div>
                        <div className="text-xs text-muted-foreground mt-1 leading-tight">
                          基于源模型自动构建融合参考模型
                        </div>
                      </div>
                    </Select.Option>
                    <Select.Option value="manual" label="手动配置">
                      <div className="py-1">
                        <div className="font-medium text-foreground text-sm leading-tight">手动配置</div>
                        <div className="text-xs text-muted-foreground mt-1 leading-tight">自定义参考模型权重分配</div>
                      </div>
                    </Select.Option>
                  </Select>
                </Form.Item>
              </Form>

              <div className="mt-4 flex justify-end">
                <Button type="primary" onClick={() => setCurrentStep(1)}>
                  下一步：配置偏好数据
                </Button>
              </div>
            </Card>
          )}

          {currentStep === 1 && (
            <Card className="gradient-card-wrapper" title="偏好数据集配置">
              <Alert
                message="偏好数据格式"
                description="偏好数据集包含 (x, y_w, y_l) 三元组，其中 x 为输入，y_w 为优质响应，y_l 为劣质响应。"
                type="info"
                showIcon
                className="mb-4"
              />

              <Form form={form} layout="vertical">
                <Form.Item label="偏好数据集" name="preference_dataset">
                  <Select placeholder="选择偏好数据集" size="large" optionLabelProp="label">
                    {preferenceDatasets.map((d) => (
                      <Select.Option key={d.value} value={d.value} label={d.label}>
                        <div className="py-1">
                          <div className="font-medium text-foreground text-sm leading-tight">{d.label}</div>
                          <div className="text-xs text-muted-foreground mt-1 leading-tight">
                            {d.size} | {d.type}
                          </div>
                        </div>
                      </Select.Option>
                    ))}
                  </Select>
                </Form.Item>

                <Divider>或上传自定义数据集</Divider>

                <Form.Item label="上传偏好数据" name="custom_dataset">
                  <Upload accept=".json,.jsonl,.csv" beforeUpload={() => false} maxCount={1}>
                    <Button icon={<UploadIcon size={16} />}>选择文件</Button>
                  </Upload>
                  <div className="text-xs text-muted-foreground mt-2">
                    支持JSON/JSONL/CSV格式，需包含 input, chosen, rejected 字段
                  </div>
                </Form.Item>

                <Row gutter={16}>
                  <Col span={12}>
                    <Form.Item label="任务类型筛选" name="task_filter">
                      <Checkbox.Group>
                        <Space direction="vertical">
                          <Checkbox value="math">数学任务</Checkbox>
                          <Checkbox value="code">代码任务</Checkbox>
                          <Checkbox value="general">通用对话</Checkbox>
                          <Checkbox value="reasoning">推理任务</Checkbox>
                        </Space>
                      </Checkbox.Group>
                    </Form.Item>
                  </Col>
                  <Col span={12}>
                    <Form.Item label="数据量" name="data_size" initialValue={100}>
                      <Slider min={10} max={100} marks={{ 10: "10%", 50: "50%", 100: "100%" }} />
                    </Form.Item>
                  </Col>
                </Row>
              </Form>

              <div className="flex justify-between mt-4">
                <Button onClick={() => setCurrentStep(0)}>上一步</Button>
                <Button type="primary" onClick={() => setCurrentStep(2)}>
                  下一步：优化参数
                </Button>
              </div>
            </Card>
          )}

          {currentStep === 2 && (
            <Card className="gradient-card-wrapper" title="优化参数配置">
              <Form form={form} layout="vertical">
                <Alert
                  message="核心参数说明"
                  description="β偏差系数控制模型与参考模型的偏差程度，β越大模型越接近参考模型，越小则优化幅度越大。"
                  type="info"
                  showIcon
                  className="mb-4"
                />

                <Row gutter={16}>
                  <Col span={12}>
                    <Form.Item
                      label={
                        <span>
                          β 偏差系数 <span className="text-muted-foreground text-xs">(推荐: 2.5)</span>
                        </span>
                      }
                      name="beta"
                      initialValue={2.5}
                    >
                      <Slider min={1} max={5} step={0.1} marks={{ 1: "1", 2.5: "2.5", 5: "5" }} />
                    </Form.Item>
                  </Col>
                  <Col span={12}>
                    <Form.Item label="学习率" name="learning_rate" initialValue={1e-7}>
                      <InputNumber
                        min={1e-8}
                        max={1e-5}
                        step={1e-8}
                        className="w-full"
                        formatter={(value) => `${value}`}
                      />
                    </Form.Item>
                  </Col>
                </Row>

                <Row gutter={16}>
                  <Col span={12}>
                    <Form.Item label="训练轮次" name="epochs" initialValue={1}>
                      <InputNumber min={1} max={5} className="w-full" />
                    </Form.Item>
                  </Col>
                  <Col span={12}>
                    <Form.Item label="Batch Size" name="batch_size" initialValue={4}>
                      <Select className="w-full">
                        <Select.Option value={2}>2</Select.Option>
                        <Select.Option value={4}>4</Select.Option>
                        <Select.Option value={8}>8</Select.Option>
                      </Select>
                    </Form.Item>
                  </Col>
                </Row>

                <Divider>增强策略</Divider>

                <Form.Item label="优化增强">
                  <Space direction="vertical" className="w-full">
                    <Form.Item name="length_normalize" valuePropName="checked" noStyle>
                      <Switch /> <span className="ml-2">长度归一化</span>
                    </Form.Item>
                    <Form.Item name="prob_clipping" valuePropName="checked" noStyle>
                      <Switch /> <span className="ml-2">概率裁剪</span>
                    </Form.Item>
                    <Form.Item name="max_margin_fusion" valuePropName="checked" noStyle>
                      <Switch /> <span className="ml-2">最大边际融合</span>
                    </Form.Item>
                  </Space>
                </Form.Item>

                <Divider>早停配置</Divider>

                <Row gutter={16}>
                  <Col span={12}>
                    <Form.Item label="验证集比例" name="val_ratio" initialValue={10}>
                      <Slider min={5} max={20} marks={{ 5: "5%", 10: "10%", 20: "20%" }} />
                    </Form.Item>
                  </Col>
                  <Col span={12}>
                    <Form.Item label="早停耐心值" name="patience" initialValue={3}>
                      <InputNumber min={1} max={10} className="w-full" />
                    </Form.Item>
                  </Col>
                </Row>
              </Form>

              <div className="flex justify-between mt-4">
                <Button onClick={() => setCurrentStep(1)}>上一步</Button>
                <Button type="primary" onClick={() => setCurrentStep(3)}>
                  下一步：执行优化
                </Button>
              </div>
            </Card>
          )}

          {currentStep === 3 && (
            <Card className="gradient-card-wrapper" title="执行偏好优化">
              <Alert
                message="优化配置确认"
                description={
                  <div className="space-y-2">
                    <div>初始模型: {selectedSftModel?.name || "未选择"}</div>
                    <div>偏好数据集: {form.getFieldValue("preference_dataset") || "UltraFeedback"}</div>
                    <div>β系数: {form.getFieldValue("beta") || 2.5}</div>
                    <div>训练轮次: {form.getFieldValue("epochs") || 1}</div>
                  </div>
                }
                type="success"
                showIcon
                className="mb-4"
              />

              <Row gutter={16}>
                <Col span={8}>
                  <Card className="bg-[#141414] border-[#262626]">
                    <Statistic
                      title="预计GPU使用"
                      value="2x A100"
                      valueStyle={{ color: "#6366f1", fontSize: "18px" }}
                    />
                  </Card>
                </Col>
                <Col span={8}>
                  <Card className="bg-[#141414] border-[#262626]">
                    <Statistic
                      title="预计时间"
                      value="3-5"
                      suffix="小时"
                      valueStyle={{ color: "#8b5cf6", fontSize: "18px" }}
                    />
                  </Card>
                </Col>
                <Col span={8}>
                  <Card className="bg-[#141414] border-[#262626]">
                    <Statistic
                      title="偏好提升"
                      value={12}
                      suffix="%"
                      prefix={<ArrowUp size={16} />}
                      valueStyle={{ color: "#10b981", fontSize: "18px" }}
                    />
                  </Card>
                </Col>
              </Row>

              <Card className="bg-card border-border mt-4">
                <div className="text-muted-foreground text-sm mb-4">预期效果</div>
                <div className="space-y-3">
                  <div className="flex justify-between items-center">
                    <span className="text-muted-foreground">MT-Bench Win率</span>
                    <span className="text-foreground">
                      68.5% → <span className="text-[#10b981]">76.2%</span>
                    </span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-muted-foreground">指令跟随准确率</span>
                    <span className="text-foreground">
                      82.1% → <span className="text-[#10b981]">89.3%</span>
                    </span>
                  </div>
                  <div className="flex justify-between items-center">
                    <span className="text-muted-foreground">知识保留率</span>
                    <span className="text-foreground">
                      <span className="text-[#6366f1]">96.8%</span>
                    </span>
                  </div>
                </div>
              </Card>

              <div className="flex justify-between mt-6">
                <Button onClick={() => setCurrentStep(2)}>上一步</Button>
                <Button
                  type="primary"
                  size="large"
                  icon={<Rocket size={18} />}
                  onClick={handleCreateTask}
                  loading={submitting}
                >
                  开始偏好优化
                </Button>
              </div>
            </Card>
          )}
        </>
      )}

      {activeTab === "tasks" && (
        <Card className="gradient-card-wrapper" title="InfiFPO 任务列表">
          <Table
            columns={taskColumns}
            dataSource={fpoTasks.map((task) => ({ ...task, key: task.id }))}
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
                  <span className="text-muted-foreground">SFT模型:</span>
                  <span>{selectedTask.sft_model_name}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">参考模式:</span>
                  <span>{selectedTask.reference_mode === "auto" ? "自动生成" : "手动配置"}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">偏好数据集:</span>
                  <span>
                    {selectedTask.dataset_name} ({selectedTask.dataset_size})
                  </span>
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
              <h4 className="font-medium mb-2">优化参数</h4>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-muted-foreground">β系数:</span>
                  <span>{selectedTask.parameters.beta}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">学习率:</span>
                  <span>{selectedTask.parameters.learning_rate}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">训练轮次:</span>
                  <span>{selectedTask.parameters.epochs}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Batch Size:</span>
                  <span>{selectedTask.parameters.batch_size}</span>
                </div>
              </div>
            </div>

            {selectedTask.output_model_path && (
              <>
                <Divider />
                <div>
                  <h4 className="font-medium mb-2">输出模型</h4>
                  <div className="text-sm">
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">模型名称:</span>
                      <span>{selectedTask.output_model_name}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">模型路径:</span>
                      <span className="text-xs">{selectedTask.output_model_path}</span>
                    </div>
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
                  <Alert message={selectedTask.error_message} type="error" />
                </div>
              </>
            )}
          </div>
        )}
      </Modal>
    </div>
  )
}
