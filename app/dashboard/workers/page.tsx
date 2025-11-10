"use client"

import { useState, useEffect } from "react"
import {
  Card,
  Row,
  Col,
  Statistic,
  Table,
  Tag,
  Space,
  Button,
  Progress,
  Modal,
  Form,
  Input,
  InputNumber,
  Select,
  message,
  Divider,
  Tooltip,
  Tabs,
  List,
  Spin,
} from "antd"
import {
  Server,
  Cpu,
  HardDrive,
  Activity,
  Thermometer,
  Zap,
  Plus,
  Eye,
  Trash2,
  Settings,
  RefreshCw,
} from "lucide-react"
import type { ColumnsType } from "antd/es/table"
import { apiClient, WorkerNode, GPUInfo } from "@/lib/api"

export default function WorkersPage() {
  const [workers, setWorkers] = useState<WorkerNode[]>([])
  const [loading, setLoading] = useState(false)
  const [stats, setStats] = useState({
    total: 0,
    online: 0,
    busy: 0,
    offline: 0,
    total_gpus: 0,
    available_gpus: 0,
  })

  const [detailModalVisible, setDetailModalVisible] = useState(false)
  const [registerModalVisible, setRegisterModalVisible] = useState(false)
  const [selectedWorker, setSelectedWorker] = useState<WorkerNode | null>(null)
  const [form] = Form.useForm()

  // Fetch workers
  const fetchWorkers = async () => {
    setLoading(true)
    try {
      const response = await apiClient.getWorkerNodes()
      if (response.success) {
        setWorkers(response.data)
      } else {
        message.error(response.message || "获取Worker列表失败")
      }
    } catch (error) {
      console.error("Failed to fetch workers:", error)
      message.error("获取Worker列表失败")
    } finally {
      setLoading(false)
    }
  }

  // Fetch stats
  const fetchStats = async () => {
    try {
      const response = await apiClient.getWorkerStats()
      if (response.success) {
        setStats(response.data)
      }
    } catch (error) {
      console.error("Failed to fetch stats:", error)
    }
  }

  useEffect(() => {
    fetchWorkers()
    fetchStats()
    // Auto refresh every 30 seconds
    const interval = setInterval(() => {
      fetchWorkers()
      fetchStats()
    }, 30000)
    return () => clearInterval(interval)
  }, [])

  const handleRefresh = () => {
    fetchWorkers()
    fetchStats()
    message.success("数据已刷新")
  }

  const handleRegisterWorker = async () => {
    try {
      const values = await form.validateFields()
      const response = await apiClient.registerWorker({
        node_name: values.node_name,
        host_ip: values.host_ip,
        port: values.port || 8000,
        gpu_info: [],
        system_info: {},
        location: values.location,
        tags: values.tags ? values.tags.split(",").map((t: string) => t.trim()) : [],
        max_concurrent_tasks: values.max_concurrent_tasks || 2,
      })

      if (response.success) {
        message.success("Worker注册成功！")
        setRegisterModalVisible(false)
        form.resetFields()
        fetchWorkers()
        fetchStats()
      } else {
        message.error(response.message || "注册Worker失败")
      }
    } catch (error: any) {
      console.error("Failed to register worker:", error)
      if (error.validationErrors) {
        message.error("请检查表单填写")
      } else {
        message.error("注册Worker失败")
      }
    }
  }

  const handleDeleteWorker = (workerId: number, workerName: string) => {
    Modal.confirm({
      title: "确认删除",
      content: `确定要删除Worker节点 "${workerName}" 吗？此操作不可恢复。`,
      okText: "确认删除",
      okType: "danger",
      cancelText: "取消",
      onOk: async () => {
        try {
          const response = await apiClient.deleteWorker(workerId)
          if (response.success) {
            message.success("Worker已删除")
            fetchWorkers()
            fetchStats()
          } else {
            message.error(response.message || "删除Worker失败")
          }
        } catch (error) {
          console.error("Failed to delete worker:", error)
          message.error("删除Worker失败")
        }
      },
    })
  }

  const handleViewWorker = (worker: WorkerNode) => {
    setSelectedWorker(worker)
    setDetailModalVisible(true)
  }

  const handleUpdateStatus = async (workerId: number, newStatus: string) => {
    try {
      const response = await apiClient.updateWorkerStatus(workerId, newStatus)
      if (response.success) {
        message.success("状态已更新")
        fetchWorkers()
        fetchStats()
      } else {
        message.error(response.message || "更新状态失败")
      }
    } catch (error) {
      console.error("Failed to update status:", error)
      message.error("更新状态失败")
    }
  }

  const getStatusColor = (status: string) => {
    const colors: Record<string, string> = {
      online: "success",
      busy: "processing",
      offline: "default",
      maintenance: "warning",
      error: "error",
    }
    return colors[status] || "default"
  }

  const getStatusText = (status: string) => {
    const texts: Record<string, string> = {
      online: "在线",
      busy: "繁忙",
      offline: "离线",
      maintenance: "维护中",
      error: "错误",
    }
    return texts[status] || status
  }

  const formatBytes = (bytes: number, decimals = 2) => {
    if (bytes === 0) return "0 Bytes"
    const k = 1024
    const dm = decimals < 0 ? 0 : decimals
    const sizes = ["Bytes", "KB", "MB", "GB", "TB"]
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + " " + sizes[i]
  }

  const columns: ColumnsType<WorkerNode> = [
    {
      title: "节点名称",
      dataIndex: "node_name",
      key: "node_name",
      width: 180,
      render: (text) => <span className="font-medium text-foreground">{text}</span>,
    },
    {
      title: "主机地址",
      key: "host",
      width: 200,
      render: (_, record) => `${record.host_ip}:${record.port}`,
    },
    {
      title: "状态",
      dataIndex: "status",
      key: "status",
      width: 100,
      render: (status: string) => <Tag color={getStatusColor(status)}>{getStatusText(status)}</Tag>,
    },
    {
      title: "GPU",
      key: "gpu",
      width: 120,
      render: (_, record) => {
        const availableGpus = record.gpus_info?.filter((g) => g.status === "available").length || 0
        return (
          <div>
            <div className="text-sm">
              {availableGpus}/{record.gpu_count} 可用
            </div>
          </div>
        )
      },
    },
    {
      title: "GPU利用率",
      key: "gpu_util",
      width: 150,
      render: (_, record) => {
        if (!record.gpus_info || record.gpus_info.length === 0) return "-"
        const avgUtil =
          record.gpus_info.reduce((sum, gpu) => sum + (gpu.utilization || 0), 0) / record.gpus_info.length
        return <Progress percent={Math.round(avgUtil)} size="small" strokeColor="#6366f1" />
      },
    },
    {
      title: "GPU显存",
      key: "gpu_memory",
      width: 150,
      render: (_, record) => {
        if (!record.gpus_info || record.gpus_info.length === 0) return "-"
        const totalMemory = record.gpus_info.reduce((sum, gpu) => sum + gpu.total_memory, 0)
        const usedMemory = record.gpus_info.reduce((sum, gpu) => sum + gpu.used_memory, 0)
        const percent = totalMemory > 0 ? (usedMemory / totalMemory) * 100 : 0
        return (
          <Tooltip title={`${formatBytes(usedMemory * 1024 * 1024)} / ${formatBytes(totalMemory * 1024 * 1024)}`}>
            <Progress percent={Math.round(percent)} size="small" strokeColor="#8b5cf6" />
          </Tooltip>
        )
      },
    },
    {
      title: "任务",
      key: "tasks",
      width: 100,
      render: (_, record) => `${record.current_tasks}/${record.max_concurrent_tasks}`,
    },
    {
      title: "位置",
      dataIndex: "location",
      key: "location",
      width: 120,
      render: (location) => location || "-",
    },
    {
      title: "最后心跳",
      dataIndex: "last_heartbeat",
      key: "last_heartbeat",
      width: 180,
      render: (text: string) => (text ? new Date(text).toLocaleString("zh-CN") : "-"),
    },
    {
      title: "操作",
      key: "action",
      width: 200,
      fixed: "right",
      render: (_, record) => (
        <Space size="small">
          <Button type="link" size="small" icon={<Eye size={14} />} onClick={() => handleViewWorker(record)}>
            详情
          </Button>
          <Button
            type="link"
            size="small"
            danger
            icon={<Trash2 size={14} />}
            onClick={() => handleDeleteWorker(record.id, record.node_name)}
          >
            删除
          </Button>
        </Space>
      ),
    },
  ]

  return (
    <div className="space-y-6 gradient-section">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold mb-2">
            <span className="gradient-text">GPU Worker 节点管理</span>
          </h1>
          <p className="text-muted-foreground">管理和监控GPU计算资源集群</p>
        </div>
        <Space>
          <Button icon={<RefreshCw size={18} />} onClick={handleRefresh}>
            刷新
          </Button>
          <Button type="primary" icon={<Plus size={18} />} onClick={() => setRegisterModalVisible(true)}>
            注册Worker
          </Button>
        </Space>
      </div>

      {/* Statistics Cards */}
      <Row gutter={16}>
        <Col span={4}>
          <Card className="gradient-card-wrapper stat-card-gradient">
            <Statistic
              title="总节点数"
              value={stats.total}
              prefix={<Server size={20} />}
              valueStyle={{ color: "#6366f1" }}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card className="gradient-card-wrapper stat-card-gradient">
            <Statistic
              title="在线节点"
              value={stats.online}
              prefix={<Activity size={20} />}
              valueStyle={{ color: "#10b981" }}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card className="gradient-card-wrapper stat-card-gradient">
            <Statistic
              title="繁忙节点"
              value={stats.busy}
              prefix={<Zap size={20} />}
              valueStyle={{ color: "#f59e0b" }}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card className="gradient-card-wrapper stat-card-gradient">
            <Statistic
              title="离线节点"
              value={stats.offline}
              prefix={<Server size={20} />}
              valueStyle={{ color: "#6b7280" }}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card className="gradient-card-wrapper stat-card-gradient">
            <Statistic
              title="总GPU数"
              value={stats.total_gpus}
              prefix={<Cpu size={20} />}
              valueStyle={{ color: "#8b5cf6" }}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card className="gradient-card-wrapper stat-card-gradient">
            <Statistic
              title="可用GPU"
              value={stats.available_gpus}
              prefix={<Cpu size={20} />}
              valueStyle={{ color: "#06b6d4" }}
            />
          </Card>
        </Col>
      </Row>

      {/* Worker List */}
      <Card title="Worker节点列表" className="gradient-card-wrapper">
        <Table
          columns={columns}
          dataSource={workers.map((w) => ({ ...w, key: w.id }))}
          loading={loading}
          scroll={{ x: 1600 }}
          pagination={{
            pageSize: 10,
            showSizeChanger: true,
            showTotal: (total) => `共 ${total} 个节点`,
          }}
        />
      </Card>

      {/* Register Worker Modal */}
      <Modal
        title="注册Worker节点"
        open={registerModalVisible}
        onCancel={() => {
          setRegisterModalVisible(false)
          form.resetFields()
        }}
        onOk={handleRegisterWorker}
        okText="注册"
        cancelText="取消"
        width={600}
      >
        <Form form={form} layout="vertical" className="mt-4">
          <Form.Item label="节点名称" name="node_name" rules={[{ required: true, message: "请输入节点名称" }]}>
            <Input placeholder="例如: gpu-node-01" size="large" />
          </Form.Item>

          <Row gutter={16}>
            <Col span={16}>
              <Form.Item label="主机IP" name="host_ip" rules={[{ required: true, message: "请输入主机IP" }]}>
                <Input placeholder="例如: 192.168.1.100" size="large" />
              </Form.Item>
            </Col>
            <Col span={8}>
              <Form.Item label="端口" name="port" initialValue={8000}>
                <InputNumber placeholder="8000" min={1} max={65535} className="w-full" size="large" />
              </Form.Item>
            </Col>
          </Row>

          <Form.Item label="物理位置" name="location">
            <Input placeholder="例如: 北京数据中心-A区" size="large" />
          </Form.Item>

          <Form.Item label="最大并发任务数" name="max_concurrent_tasks" initialValue={2}>
            <InputNumber min={1} max={10} className="w-full" size="large" />
          </Form.Item>

          <Form.Item label="标签" name="tags" help="多个标签用逗号分隔">
            <Input placeholder="例如: production, high-memory" size="large" />
          </Form.Item>
        </Form>
      </Modal>

      {/* Worker Detail Modal */}
      <Modal
        title="Worker节点详情"
        open={detailModalVisible}
        onCancel={() => setDetailModalVisible(false)}
        footer={[
          <Button key="close" onClick={() => setDetailModalVisible(false)}>
            关闭
          </Button>,
        ]}
        width={900}
      >
        {selectedWorker && (
          <Tabs
            defaultActiveKey="info"
            items={[
              {
                key: "info",
                label: "基本信息",
                children: <WorkerInfoTab worker={selectedWorker} />,
              },
              {
                key: "tasks",
                label: "任务历史",
                children: <WorkerTasksTab workerId={selectedWorker.id} />,
              },
            ]}
          />
        )}
      </Modal>
    </div>
  )
}

// Worker Info Tab Component
function WorkerInfoTab({ worker }: { worker: WorkerNode }) {
  const getStatusColor = (status: string) => {
    const colors: Record<string, string> = {
      online: "success",
      busy: "processing",
      offline: "default",
      maintenance: "warning",
      error: "error",
    }
    return colors[status] || "default"
  }

  const getStatusText = (status: string) => {
    const texts: Record<string, string> = {
      online: "在线",
      busy: "繁忙",
      offline: "离线",
      maintenance: "维护中",
      error: "错误",
    }
    return texts[status] || status
  }

  const formatBytes = (bytes: number, decimals = 2) => {
    if (bytes === 0) return "0 Bytes"
    const k = 1024
    const dm = decimals < 0 ? 0 : decimals
    const sizes = ["Bytes", "KB", "MB", "GB", "TB"]
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + " " + sizes[i]
  }

  return (
    <div className="space-y-4">
      <div>
        <h4 className="font-medium mb-2">基本信息</h4>
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div className="flex justify-between">
            <span className="text-muted-foreground">节点名称:</span>
            <span>{worker.node_name}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-muted-foreground">主机地址:</span>
            <span>
              {worker.host_ip}:{worker.port}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-muted-foreground">状态:</span>
            <Tag color={getStatusColor(worker.status)}>{getStatusText(worker.status)}</Tag>
          </div>
          <div className="flex justify-between">
            <span className="text-muted-foreground">位置:</span>
            <span>{worker.location || "-"}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-muted-foreground">版本:</span>
            <span>{worker.version || "-"}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-muted-foreground">最后心跳:</span>
            <span>
              {worker.last_heartbeat
                ? new Date(worker.last_heartbeat).toLocaleString("zh-CN")
                : "-"}
            </span>
          </div>
        </div>
      </div>

      <Divider />

      <div>
        <h4 className="font-medium mb-2">GPU信息 ({worker.gpu_count} 个)</h4>
        <div className="space-y-3">
          {worker.gpus_info?.map((gpu: GPUInfo, index: number) => (
            <Card key={index} size="small" className="bg-[#141414] border-[#262626]">
              <div className="space-y-2">
                <div className="flex justify-between items-center">
                  <span className="font-medium">
                    GPU {gpu.gpu_id}: {gpu.gpu_name}
                  </span>
                  <Tag color={gpu.status === "available" ? "success" : "processing"}>
                    {gpu.status === "available" ? "可用" : "使用中"}
                  </Tag>
                </div>
                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">显存:</span>
                    <span>
                      {formatBytes(gpu.used_memory * 1024 * 1024)} / {formatBytes(gpu.total_memory * 1024 * 1024)}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">利用率:</span>
                    <span>{gpu.utilization?.toFixed(1) || 0}%</span>
                  </div>
                  {gpu.temperature && (
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">温度:</span>
                      <span>{gpu.temperature.toFixed(1)}°C</span>
                    </div>
                  )}
                  {gpu.power_usage && (
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">功耗:</span>
                      <span>{gpu.power_usage.toFixed(1)}W</span>
                    </div>
                  )}
                </div>
                <Progress
                  percent={Math.round((gpu.used_memory / gpu.total_memory) * 100)}
                  size="small"
                  strokeColor="#8b5cf6"
                />
              </div>
            </Card>
          ))}
        </div>
      </div>

      <Divider />

      <div>
        <h4 className="font-medium mb-2">系统资源</h4>
        <div className="grid grid-cols-2 gap-4">
          <Card size="small" className="bg-[#141414] border-[#262626]">
            <div className="space-y-2">
              <div className="flex justify-between items-center">
                <span className="text-sm font-medium">CPU</span>
                <Cpu size={16} />
              </div>
              <div className="text-xs text-muted-foreground">
                核心数: {worker.resources_info?.cpu_count || 0}
              </div>
              <Progress
                percent={Math.round(worker.resources_info?.cpu_usage || 0)}
                size="small"
                strokeColor="#6366f1"
              />
            </div>
          </Card>

          <Card size="small" className="bg-[#141414] border-[#262626]">
            <div className="space-y-2">
              <div className="flex justify-between items-center">
                <span className="text-sm font-medium">内存</span>
                <HardDrive size={16} />
              </div>
              <div className="text-xs text-muted-foreground">
                {formatBytes((worker.resources_info?.used_memory || 0) * 1024 * 1024)} /{" "}
                {formatBytes((worker.resources_info?.total_memory || 0) * 1024 * 1024)}
              </div>
              <Progress
                percent={Math.round(
                  ((worker.resources_info?.used_memory || 0) /
                    (worker.resources_info?.total_memory || 1)) *
                    100
                )}
                size="small"
                strokeColor="#10b981"
              />
            </div>
          </Card>

          <Card size="small" className="bg-[#141414] border-[#262626]">
            <div className="space-y-2">
              <div className="flex justify-between items-center">
                <span className="text-sm font-medium">磁盘</span>
                <HardDrive size={16} />
              </div>
              <div className="text-xs text-muted-foreground">
                {worker.resources_info?.disk_used || 0} GB /{" "}
                {worker.resources_info?.disk_total || 0} GB
              </div>
              <Progress
                percent={Math.round(
                  ((worker.resources_info?.disk_used || 0) /
                    (worker.resources_info?.disk_total || 1)) *
                    100
                )}
                size="small"
                strokeColor="#f59e0b"
              />
            </div>
          </Card>

          <Card size="small" className="bg-[#141414] border-[#262626]">
            <div className="space-y-2">
              <div className="flex justify-between items-center">
                <span className="text-sm font-medium">任务</span>
                <Activity size={16} />
              </div>
              <div className="text-xs text-muted-foreground">
                {worker.current_tasks} / {worker.max_concurrent_tasks} 并发
              </div>
              <Progress
                percent={Math.round(
                  (worker.current_tasks / worker.max_concurrent_tasks) * 100
                )}
                size="small"
                strokeColor="#06b6d4"
              />
            </div>
          </Card>
        </div>
      </div>

      {worker.tags && worker.tags.length > 0 && (
        <>
          <Divider />
          <div>
            <h4 className="font-medium mb-2">标签</h4>
            <Space size={[8, 8]} wrap>
              {worker.tags.map((tag, index) => (
                <Tag key={index}>{tag}</Tag>
              ))}
            </Space>
          </div>
        </>
      )}
    </div>
  )
}

// Worker Tasks Tab Component
function WorkerTasksTab({ workerId }: { workerId: number }) {
  const [tasks, setTasks] = useState<WorkerTask[]>([])
  const [loading, setLoading] = useState(false)

  const fetchTasks = async () => {
    setLoading(true)
    try {
      const response = await apiClient.getWorkerTaskHistory(workerId, 50)
      if (response.success) {
        setTasks(response.data)
      } else {
        message.error(response.message || "获取任务历史失败")
      }
    } catch (error) {
      console.error("Failed to fetch worker tasks:", error)
      message.error("获取任务历史失败")
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (workerId) {
      fetchTasks()
    }
  }, [workerId])

  const getStatusColor = (status: string) => {
    const colors: Record<string, string> = {
      running: "processing",
      completed: "success",
      failed: "error",
      cancelled: "warning",
      pending: "default",
    }
    return colors[status] || "default"
  }

  const getStatusText = (status: string) => {
    const texts: Record<string, string> = {
      running: "执行中",
      completed: "已完成",
      failed: "失败",
      cancelled: "已取消",
      pending: "等待中",
    }
    return texts[status] || status
  }

  const getTaskTypeText = (taskType: string) => {
    const texts: Record<string, string> = {
      fusion: "模型融合",
      merge: "模型合并",
      fpo: "偏好优化",
      evaluation: "模型评估",
    }
    return texts[taskType] || taskType
  }

  const formatDuration = (seconds?: number) => {
    if (!seconds) return "-"
    if (seconds < 60) return `${seconds.toFixed(1)}秒`
    if (seconds < 3600) return `${(seconds / 60).toFixed(1)}分钟`
    return `${(seconds / 3600).toFixed(1)}小时`
  }

  const formatDateTime = (dateString?: string) => {
    if (!dateString) return "-"
    return new Date(dateString).toLocaleString("zh-CN")
  }

  if (loading) {
    return (
      <div className="flex justify-center py-8">
        <Spin size="large" />
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h4 className="font-medium">任务历史</h4>
        <Button icon={<RefreshCw size={16} />} onClick={fetchTasks} size="small">
          刷新
        </Button>
      </div>

      {tasks.length === 0 ? (
        <div className="text-center py-8 text-muted-foreground">
          暂无任务记录
        </div>
      ) : (
        <List
          dataSource={tasks}
          renderItem={(task) => (
            <List.Item>
              <div className="w-full">
                <div className="flex justify-between items-start mb-2">
                  <div>
                    <div className="font-medium">{task.task_name}</div>
                    <div className="text-sm text-muted-foreground">
                      {getTaskTypeText(task.task_type)} • ID: {task.task_id}
                    </div>
                  </div>
                  <Tag color={getStatusColor(task.status)}>
                    {getStatusText(task.status)}
                  </Tag>
                </div>

                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <span className="text-muted-foreground">创建时间:</span>
                    <span className="ml-2">{formatDateTime(task.created_at)}</span>
                  </div>
                  <div>
                    <span className="text-muted-foreground">开始时间:</span>
                    <span className="ml-2">{formatDateTime(task.started_at)}</span>
                  </div>
                  <div>
                    <span className="text-muted-foreground">完成时间:</span>
                    <span className="ml-2">{formatDateTime(task.completed_at)}</span>
                  </div>
                  <div>
                    <span className="text-muted-foreground">持续时间:</span>
                    <span className="ml-2">{formatDuration(task.duration)}</span>
                  </div>
                </div>

                {task.progress > 0 && (
                  <div className="mt-2">
                    <Progress percent={task.progress} size="small" />
                  </div>
                )}

                {task.error_message && (
                  <div className="mt-2">
                    <div className="text-sm text-red-500">错误信息: {task.error_message}</div>
                  </div>
                )}
              </div>
            </List.Item>
          )}
        />
      )}
    </div>
  )
}
