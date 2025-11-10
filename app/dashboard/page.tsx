"use client"

import { useLanguage } from "@/components/providers/language-provider"
import { Card, Row, Col, Statistic, Progress, Table, Tag, Space } from "antd"
import { ArrowUp, Zap, Server, FlaskConical, Trophy } from "lucide-react"
import type { ColumnsType } from "antd/es/table"

interface TaskRecord {
  key: string
  name: string
  type: string
  status: "running" | "completed" | "failed" | "pending"
  progress: number
  gpu: string
  time: string
}

export default function DashboardPage() {
  const { t } = useLanguage()

  const columns: ColumnsType<TaskRecord> = [
    {
      title: t("dashboard.taskName"),
      dataIndex: "name",
      key: "name",
      render: (text) => <span className="text-foreground font-semibold">{text}</span>,
    },
    {
      title: t("dashboard.type"),
      dataIndex: "type",
      key: "type",
      render: (type) => {
        const colors: Record<string, string> = {
          MergeKit: "blue",
          InfiFusion: "purple",
          InfiFPO: "cyan",
          [t("dashboard.evaluation")]: "green",
        }
        return <Tag color={colors[type]}>{type}</Tag>
      },
    },
    {
      title: t("dashboard.status"),
      dataIndex: "status",
      key: "status",
      render: (status) => {
        const statusMap = {
          running: { text: t("dashboard.running"), color: "processing" },
          completed: { text: t("dashboard.completed"), color: "success" },
          failed: { text: t("dashboard.failed"), color: "error" },
          pending: { text: t("dashboard.pending"), color: "default" },
        }
        const { text, color } = statusMap[status as keyof typeof statusMap]
        return <Tag color={color}>{text}</Tag>
      },
    },
    {
      title: t("dashboard.progress"),
      dataIndex: "progress",
      key: "progress",
      render: (progress) => (
        <div className="flex items-center gap-3">
          <Progress percent={progress} size="small" strokeColor="#6366f1" className="flex-1 max-w-[120px]" />
          <span className="text-muted-foreground text-sm min-w-[40px] font-medium">{progress}%</span>
        </div>
      ),
    },
    {
      title: "GPU",
      dataIndex: "gpu",
      key: "gpu",
      render: (text) => <span className="text-muted-foreground">{text}</span>,
    },
    {
      title: t("dashboard.runtime"),
      dataIndex: "time",
      key: "time",
      render: (text) => <span className="text-muted-foreground">{text}</span>,
    },
  ]

  const data: TaskRecord[] = [
    {
      key: "1",
      name: "Qwen-Math-7B + Phi-4 " + t("dashboard.fusion"),
      type: "InfiFusion",
      status: "running",
      progress: 67,
      gpu: "A100 x2",
      time: "2h 34m",
    },
    {
      key: "2",
      name: "Mistral-Small " + t("dashboard.preferenceOptimization"),
      type: "InfiFPO",
      status: "running",
      progress: 45,
      gpu: "H800 x1",
      time: "1h 12m",
    },
    {
      key: "3",
      name: "Llama-3-8B " + t("dashboard.evaluationTask"),
      type: t("dashboard.evaluation"),
      status: "completed",
      progress: 100,
      gpu: "T4 x1",
      time: "45m",
    },
    {
      key: "4",
      name: "CodeLlama + Qwen-Coder " + t("dashboard.merge"),
      type: "MergeKit",
      status: "pending",
      progress: 0,
      gpu: "-",
      time: "-",
    },
  ]

  return (
    <div className="space-y-8 p-1 gradient-section">
      <div className="mb-10">
        <h1 className="text-4xl font-bold mb-3 tracking-tight">
          <span className="gradient-text">{t("dashboard.title")}</span>
        </h1>
        <p className="text-muted-foreground text-lg">{t("dashboard.welcome")}</p>
      </div>

      <Row gutter={[24, 24]}>
        <Col xs={24} sm={12} lg={6}>
          <Card
            className="gradient-card-wrapper stat-card-gradient"
          >
            <Statistic
              title={<span className="text-muted-foreground text-sm font-medium">{t("dashboard.totalModels")}</span>}
              value={48}
              prefix={
                <div className="gradient-icon-bg">
                  <Server size={20} className="text-white" />
                </div>
              }
              valueStyle={{ color: "#6366f1", fontSize: "32px", fontWeight: 700 }}
              suffix={
                <span className="text-sm text-[#10b981] ml-2 font-semibold">
                  <ArrowUp size={14} className="inline" /> 12%
                </span>
              }
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card
            className="gradient-card-wrapper stat-card-gradient"
          >
            <Statistic
              title={<span className="text-muted-foreground text-sm font-medium">{t("dashboard.runningTasks")}</span>}
              value={8}
              prefix={
                <div className="gradient-icon-bg" style={{ background: "linear-gradient(135deg, #8b5cf6 0%, #6366f1 100%)" }}>
                  <Zap size={20} className="text-white" />
                </div>
              }
              valueStyle={{ color: "#8b5cf6", fontSize: "32px", fontWeight: 700 }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card
            className="gradient-card-wrapper stat-card-gradient"
          >
            <Statistic
              title={<span className="text-muted-foreground text-sm font-medium">{t("dashboard.completedTasks")}</span>}
              value={156}
              prefix={
                <div className="gradient-icon-bg" style={{ background: "linear-gradient(135deg, #10b981 0%, #059669 100%)" }}>
                  <FlaskConical size={20} className="text-white" />
                </div>
              }
              valueStyle={{ color: "#10b981", fontSize: "32px", fontWeight: 700 }}
              suffix={
                <span className="text-sm text-[#10b981] ml-2 font-semibold">
                  <ArrowUp size={14} className="inline" /> 8%
                </span>
              }
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card
            className="gradient-card-wrapper stat-card-gradient"
          >
            <Statistic
              title={<span className="text-muted-foreground text-sm font-medium">{t("dashboard.gpuUsage")}</span>}
              value={73}
              prefix={
                <div className="gradient-icon-bg" style={{ background: "linear-gradient(135deg, #f59e0b 0%, #d97706 100%)" }}>
                  <Trophy size={20} className="text-white" />
                </div>
              }
              suffix="%"
              valueStyle={{ color: "#f59e0b", fontSize: "32px", fontWeight: 700 }}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[24, 24]}>
        <Col xs={24} lg={16}>
          <Card
            title={<span className="text-lg font-semibold text-foreground">{t("dashboard.runningTasksTitle")}</span>}
            className="gradient-card-wrapper"
          >
            <Table columns={columns} dataSource={data} pagination={false} size="middle" className="dashboard-table gradient-progress" />
          </Card>
        </Col>
        <Col xs={24} lg={8}>
          <Card
            title={<span className="text-lg font-semibold text-foreground">{t("dashboard.resourceUsage")}</span>}
            className="mb-6 gradient-card-wrapper"
          >
            <Space direction="vertical" className="w-full" size={20}>
              <div>
                <div className="flex justify-between mb-3">
                  <span className="text-muted-foreground font-semibold text-sm">{t("dashboard.gpuCluster")}</span>
                  <span className="text-foreground font-bold text-base">73%</span>
                </div>
                <div className="gradient-progress">
                  <Progress percent={73} showInfo={false} strokeWidth={10} strokeLinecap="round" />
                </div>
              </div>
              <div>
                <div className="flex justify-between mb-3">
                  <span className="text-muted-foreground font-semibold text-sm">{t("dashboard.cpuUsage")}</span>
                  <span className="text-foreground font-bold text-base">45%</span>
                </div>
                <div className="gradient-progress">
                  <Progress percent={45} showInfo={false} strokeWidth={10} strokeLinecap="round" />
                </div>
              </div>
              <div>
                <div className="flex justify-between mb-3">
                  <span className="text-muted-foreground font-semibold text-sm">{t("dashboard.memoryUsage")}</span>
                  <span className="text-foreground font-bold text-base">62%</span>
                </div>
                <div className="gradient-progress">
                  <Progress percent={62} showInfo={false} strokeWidth={10} strokeLinecap="round" />
                </div>
              </div>
              <div>
                <div className="flex justify-between mb-3">
                  <span className="text-muted-foreground font-semibold text-sm">{t("dashboard.storageSpace")}</span>
                  <span className="text-foreground font-bold text-base">38%</span>
                </div>
                <div className="gradient-progress">
                  <Progress percent={38} showInfo={false} strokeWidth={10} strokeLinecap="round" />
                </div>
              </div>
            </Space>
          </Card>
          <Card
            title={<span className="text-lg font-semibold text-foreground">{t("dashboard.recentEvaluations")}</span>}
            className="gradient-card-wrapper"
          >
            <Space direction="vertical" className="w-full" size={16}>
              <div className="flex justify-between items-center py-4 px-3 border-b border-border hover:bg-muted rounded-lg transition-colors duration-200">
                <div>
                  <div className="text-foreground text-base font-semibold mb-2">Qwen-Math-Fusion-v1</div>
                  <div className="text-muted-foreground text-sm">GSM8K: 89.2%</div>
                </div>
                <Tag color="green" className="font-medium">
                  {t("dashboard.excellent")}
                </Tag>
              </div>
              <div className="flex justify-between items-center py-4 px-3 border-b border-border hover:bg-muted rounded-lg transition-colors duration-200">
                <div>
                  <div className="text-foreground text-base font-semibold mb-2">Phi-4-Code-Enhanced</div>
                  <div className="text-muted-foreground text-sm">HumanEval: 76.5%</div>
                </div>
                <Tag color="blue" className="font-medium">
                  {t("dashboard.good")}
                </Tag>
              </div>
              <div className="flex justify-between items-center py-4 px-3 hover:bg-muted rounded-lg transition-colors duration-200">
                <div>
                  <div className="text-foreground text-base font-semibold mb-2">Mistral-General-v2</div>
                  <div className="text-muted-foreground text-sm">MMLU: 82.1%</div>
                </div>
                <Tag color="green" className="font-medium">
                  {t("dashboard.excellent")}
                </Tag>
              </div>
            </Space>
          </Card>
        </Col>
      </Row>
    </div>
  )
}
