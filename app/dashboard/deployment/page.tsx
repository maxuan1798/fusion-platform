"use client"

import { Card, Button, Table, Tag, Space, Form, Select, InputNumber, Switch, App } from "antd"
import { Rocket, PauseCircle, Trash2, Settings } from "lucide-react"
import type { ColumnsType } from "antd/es/table"

interface Deployment {
  key: string
  name: string
  model: string
  status: "running" | "stopped" | "deploying"
  instances: number
  qps: number
  latency: number
  gpu: string
}

const columns: ColumnsType<Deployment> = [
  {
    title: "服务名称",
    dataIndex: "name",
    key: "name",
    render: (text) => <span className="font-medium text-foreground">{text}</span>,
  },
  {
    title: "模型",
    dataIndex: "model",
    key: "model",
  },
  {
    title: "状态",
    dataIndex: "status",
    key: "status",
    render: (status) => {
      const statusMap = {
        running: { text: "运行中", color: "success" },
        stopped: { text: "已停止", color: "default" },
        deploying: { text: "部署中", color: "processing" },
      }
      const { text, color } = statusMap[status as keyof typeof statusMap]
      return <Tag color={color}>{text}</Tag>
    },
  },
  {
    title: "实例数",
    dataIndex: "instances",
    key: "instances",
  },
  {
    title: "QPS",
    dataIndex: "qps",
    key: "qps",
  },
  {
    title: "延迟",
    dataIndex: "latency",
    key: "latency",
    render: (latency) => `${latency}ms`,
  },
  {
    title: "GPU",
    dataIndex: "gpu",
    key: "gpu",
  },
  {
    title: "操作",
    key: "action",
    render: (_, record) => (
      <Space size="small">
        <Button type="link" size="small" icon={<Settings size={14} />}>
          配置
        </Button>
        <Button type="link" size="small" icon={<PauseCircle size={14} />}>
          暂停
        </Button>
        <Button type="link" size="small" danger icon={<Trash2 size={14} />}>
          删除
        </Button>
      </Space>
    ),
  },
]

const mockData: Deployment[] = [
  {
    key: "1",
    name: "qwen-math-api",
    model: "Qwen-Math-Fusion-v1",
    status: "running",
    instances: 2,
    qps: 45,
    latency: 120,
    gpu: "A100 x2",
  },
  {
    key: "2",
    name: "phi-4-demo",
    model: "Phi-4-Enhanced",
    status: "running",
    instances: 1,
    qps: 12,
    latency: 95,
    gpu: "T4 x1",
  },
]

export default function DeploymentPage() {
  const { message } = App.useApp()
  
  return (
    <div className="space-y-6 gradient-section">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold mb-2"><span className="gradient-text">模型部署</span></h1>
          <p className="text-muted-foreground">一键部署融合模型为推理服务</p>
        </div>
      </div>

      <Card className="gradient-card-wrapper" title="创建部署" >
        <Form layout="vertical" initialValues={{ instances: 1 }}>
          <Form.Item label="选择模型" name="model">
            <Select placeholder="选择要部署的模型" size="large">
              <Select.Option value="qwen-math">Qwen-Math-Fusion-v1</Select.Option>
              <Select.Option value="phi-4">Phi-4-Enhanced</Select.Option>
            </Select>
          </Form.Item>
          <Form.Item label="部署环境" name="environment">
            <Select size="large">
              <Select.Option value="gpu">GPU (推荐)</Select.Option>
              <Select.Option value="cpu">CPU</Select.Option>
            </Select>
          </Form.Item>
          <Form.Item label="实例数量" name="instances">
            <InputNumber min={1} max={10} className="w-full" />
          </Form.Item>
          <Form.Item label="推理优化" name="optimization">
            <Space direction="vertical">
              <Switch /> <span className="ml-2">启用量化 (INT8)</span>
              <Switch /> <span className="ml-2">动态批处理</span>
            </Space>
          </Form.Item>
          <Button
            type="primary"
            size="large"
            icon={<Rocket size={18} />}
            onClick={() => message.success("部署任务已创建")}
            block
          >
            开始部署
          </Button>
        </Form>
      </Card>

      <Card className="gradient-card-wrapper" title="部署列表" >
        <Table columns={columns} dataSource={mockData} pagination={false} />
      </Card>
    </div>
  )
}
