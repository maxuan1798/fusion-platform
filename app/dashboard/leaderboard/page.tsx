"use client"

import { useState, useEffect } from "react"
import {
  Card,
  Table,
  Space,
  Button,
  Select,
  Input,
  Tabs,
  Progress,
  Tooltip,
  Modal,
  Descriptions,
  Row,
  Col,
  Statistic,
  message,
  Spin,
} from "antd"
import { Trophy, Flame, Zap, Search, Eye, Copy } from "lucide-react"
import type { ColumnsType } from "antd/es/table"
import { apiClient, type LeaderboardModel, type LeaderboardStats } from "@/lib/api"

export default function LeaderboardPage() {
  const [leaderboardData, setLeaderboardData] = useState<LeaderboardModel[]>([])
  const [stats, setStats] = useState<LeaderboardStats | null>(null)
  const [selectedModel, setSelectedModel] = useState<LeaderboardModel | null>(null)
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [loading, setLoading] = useState(false)

  // 筛选条件
  const [selectedParameters, setSelectedParameters] = useState<string | undefined>()
  const [selectedStrategy, setSelectedStrategy] = useState<string | undefined>()
  const [searchKeyword, setSearchKeyword] = useState<string>("")
  const [currentTab, setCurrentTab] = useState<string>("overall")

  // 获取排行榜数据
  const fetchLeaderboard = async (sortBy: string = "overall") => {
    setLoading(true)
    try {
      const response = await apiClient.getLeaderboard({
        sort_by: sortBy,
        parameters: selectedParameters,
        strategy: selectedStrategy,
        search: searchKeyword || undefined,
        limit: 100,
      })

      if (response.success) {
        setLeaderboardData(response.data)
      } else {
        message.error(response.message || "获取排行榜数据失败")
      }
    } catch (error) {
      message.error("获取排行榜数据失败")
      console.error(error)
    } finally {
      setLoading(false)
    }
  }

  // 获取统计信息
  const fetchStats = async () => {
    try {
      const response = await apiClient.getLeaderboardStats()
      if (response.success) {
        setStats(response.data)
      }
    } catch (error) {
      console.error("Failed to fetch stats:", error)
    }
  }

  useEffect(() => {
    fetchLeaderboard(currentTab === "overall" ? "overall" : currentTab)
    fetchStats()
  }, [selectedParameters, selectedStrategy, searchKeyword, currentTab])

  const showModelDetail = async (model: LeaderboardModel) => {
    try {
      const response = await apiClient.getLeaderboardModel(model.id)
      if (response.success) {
        setSelectedModel(response.data)
        setIsModalOpen(true)
      } else {
        message.error("获取模型详情失败")
      }
    } catch (error) {
      message.error("获取模型详情失败")
    }
  }

  const handleCopyConfig = (model: LeaderboardModel) => {
    // TODO: 实现复用配置功能
    message.info("复用配置功能开发中")
  }

  const overallColumns: ColumnsType<LeaderboardModel> = [
    {
      title: "排名",
      dataIndex: "rank",
      key: "rank",
      width: 80,
      render: (rank) => {
        const colors = ["#ffd700", "#c0c0c0", "#cd7f32"]
        return (
          <div
            className="flex items-center justify-center w-8 h-8 rounded-full font-bold"
            style={{
              backgroundColor: rank <= 3 ? colors[rank - 1] : "#262626",
              color: rank <= 3 ? "#000" : "#fff",
            }}
          >
            {rank}
          </div>
        )
      },
    },
    {
      title: "模型名称",
      dataIndex: "name",
      key: "name",
      render: (text, record) => (
        <div>
          <div className="font-medium text-foreground">{text}</div>
          <div className="text-xs text-muted-foreground">
            {record.parameters} | {record.strategy}
          </div>
        </div>
      ),
    },
    {
      title: "数学",
      dataIndex: "mathScore",
      key: "mathScore",
      render: (score) => (
        <Tooltip title="GSM8K + MATH + TheoremQA 平均分">
          <span className="text-[#8b5cf6]">{score.toFixed(1)}%</span>
        </Tooltip>
      ),
    },
    {
      title: "代码",
      dataIndex: "codeScore",
      key: "codeScore",
      render: (score) => (
        <Tooltip title="MBPP+ + HumanEval 平均分">
          <span className="text-[#06b6d4]">{score.toFixed(1)}%</span>
        </Tooltip>
      ),
    },
    {
      title: "推理",
      dataIndex: "reasoningScore",
      key: "reasoningScore",
      render: (score) => (
        <Tooltip title="MMLU + BBH + ARC-C 平均分">
          <span className="text-[#6366f1]">{score.toFixed(1)}%</span>
        </Tooltip>
      ),
    },
    {
      title: "偏好",
      dataIndex: "preferenceScore",
      key: "preferenceScore",
      render: (score) => (
        <Tooltip title="MT-Bench + IFEval 平均分">
          <span className="text-[#10b981]">{score.toFixed(1)}%</span>
        </Tooltip>
      ),
    },
    {
      title: "综合得分",
      dataIndex: "overallScore",
      key: "overallScore",
      render: (score) => <div className="font-bold text-foreground text-lg">{score.toFixed(1)}%</div>,
    },
    {
      title: "创建者",
      dataIndex: "creator",
      key: "creator",
    },
    {
      title: "操作",
      key: "action",
      render: (_, record) => (
        <Space size="small">
          <Button type="link" size="small" icon={<Eye size={14} />} onClick={() => showModelDetail(record)}>
            详情
          </Button>
          <Button type="link" size="small" icon={<Copy size={14} />} onClick={() => handleCopyConfig(record)}>
            复用
          </Button>
        </Space>
      ),
    },
  ]

  const efficiencyColumns: ColumnsType<LeaderboardModel> = [
    {
      title: "排名",
      dataIndex: "rank",
      key: "rank",
      width: 80,
      render: (rank) => rank,
    },
    {
      title: "模型名称",
      dataIndex: "name",
      key: "name",
      render: (text, record) => (
        <div>
          <div className="font-medium text-foreground">{text}</div>
          <div className="text-xs text-muted-foreground">{record.parameters}</div>
        </div>
      ),
    },
    {
      title: "综合得分",
      dataIndex: "overallScore",
      key: "overallScore",
      render: (score) => `${score.toFixed(1)}%`,
    },
    {
      title: "效率指标",
      dataIndex: "efficiency",
      key: "efficiency",
      render: (efficiency) => (
        <div>
          <Progress percent={efficiency} size="small" strokeColor="#10b981" format={(percent) => `${percent?.toFixed(1)}%`} />
        </div>
      ),
    },
    {
      title: "性价比",
      key: "costEfficiency",
      render: (_, record) => {
        const ratio = (record.overallScore / (100 - record.efficiency + 1)).toFixed(2)
        return <span className="text-[#f59e0b] font-medium">{ratio}</span>
      },
    },
    {
      title: "操作",
      key: "action",
      render: (_, record) => (
        <Space size="small">
          <Button type="link" size="small" icon={<Eye size={14} />} onClick={() => showModelDetail(record)}>
            详情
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
            <Trophy size={24} className="inline mr-2 gradient-text" />
            <span className="gradient-text">模型排行榜</span>
          </h1>
          <p className="text-muted-foreground">多维度模型能力排名与对比</p>
        </div>
      </div>

      <Row gutter={[16, 16]}>
        <Col span={6}>
          <Card className="gradient-card-wrapper stat-card-gradient">
            <Statistic
              title="总模型数"
              value={stats?.totalModels || 0}
              prefix={<Flame size={20} />}
              valueStyle={{ color: "#6366f1" }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card className="gradient-card-wrapper stat-card-gradient">
            <Statistic
              title="本周新增"
              value={stats?.weeklyNewModels || 0}
              prefix={<Zap size={20} />}
              valueStyle={{ color: "#10b981" }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card className="gradient-card-wrapper stat-card-gradient">
            <Statistic
              title="平均得分"
              value={stats?.averageScore || 0}
              suffix="%"
              valueStyle={{ color: "#8b5cf6" }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card className="gradient-card-wrapper stat-card-gradient">
            <Statistic
              title="最高得分"
              value={stats?.highestScore || 0}
              suffix="%"
              prefix={<Trophy size={20} />}
              valueStyle={{ color: "#f59e0b" }}
            />
          </Card>
        </Col>
      </Row>

      <Card className="gradient-card-wrapper">
        <Space className="mb-4 w-full justify-between">
          <Space>
            <Select
              placeholder="参数量"
              style={{ width: 120 }}
              allowClear
              value={selectedParameters}
              onChange={setSelectedParameters}
            >
              <Select.Option value="7B">7B</Select.Option>
              <Select.Option value="8B">8B</Select.Option>
              <Select.Option value="14B">14B</Select.Option>
              <Select.Option value="22B">22B</Select.Option>
            </Select>
            <Select
              placeholder="融合策略"
              style={{ width: 180 }}
              allowClear
              value={selectedStrategy}
              onChange={setSelectedStrategy}
            >
              <Select.Option value="MergeKit">MergeKit</Select.Option>
              <Select.Option value="InfiFusion">InfiFusion</Select.Option>
              <Select.Option value="InfiFPO">InfiFPO</Select.Option>
            </Select>
          </Space>
          <Input
            placeholder="搜索模型名称"
            prefix={<Search size={16} />}
            style={{ width: 250 }}
            value={searchKeyword}
            onChange={(e) => setSearchKeyword(e.target.value)}
            allowClear
          />
        </Space>

        <Tabs
          activeKey={currentTab}
          onChange={setCurrentTab}
          items={[
            {
              key: "overall",
              label: "综合能力榜",
              children: (
                <Spin spinning={loading}>
                  <Table
                    columns={overallColumns}
                    dataSource={leaderboardData}
                    pagination={{ pageSize: 10 }}
                    rowKey="key"
                  />
                </Spin>
              ),
            },
            {
              key: "math",
              label: "数学专项榜",
              children: (
                <Spin spinning={loading}>
                  <Table
                    columns={overallColumns}
                    dataSource={leaderboardData}
                    pagination={{ pageSize: 10 }}
                    rowKey="key"
                  />
                </Spin>
              ),
            },
            {
              key: "code",
              label: "代码专项榜",
              children: (
                <Spin spinning={loading}>
                  <Table
                    columns={overallColumns}
                    dataSource={leaderboardData}
                    pagination={{ pageSize: 10 }}
                    rowKey="key"
                  />
                </Spin>
              ),
            },
            {
              key: "efficiency",
              label: "效率优先榜",
              children: (
                <Spin spinning={loading}>
                  <Table
                    columns={efficiencyColumns}
                    dataSource={leaderboardData}
                    pagination={{ pageSize: 10 }}
                    rowKey="key"
                  />
                </Spin>
              ),
            },
          ]}
        />
      </Card>

      <Modal
        title="模型详情"
        open={isModalOpen}
        onCancel={() => setIsModalOpen(false)}
        footer={[
          <Button key="copy" icon={<Copy size={16} />} onClick={() => selectedModel && handleCopyConfig(selectedModel)}>
            复用配置
          </Button>,
          <Button key="close" type="primary" onClick={() => setIsModalOpen(false)}>
            关闭
          </Button>,
        ]}
        width={800}
      >
        {selectedModel && (
          <div className="space-y-4">
            <Descriptions column={2} bordered>
              <Descriptions.Item label="模型名称">{selectedModel.name}</Descriptions.Item>
              <Descriptions.Item label="参数量">{selectedModel.parameters}</Descriptions.Item>
              <Descriptions.Item label="融合策略">{selectedModel.strategy}</Descriptions.Item>
              <Descriptions.Item label="创建者">{selectedModel.creator}</Descriptions.Item>
              <Descriptions.Item label="创建时间">{selectedModel.createdAt}</Descriptions.Item>
              <Descriptions.Item label="综合排名">#{selectedModel.rank || "-"}</Descriptions.Item>
            </Descriptions>

            <Card title="能力雷达图" className="bg-card border-border">
              <Row gutter={[16, 16]}>
                <Col span={12}>
                  <div className="space-y-3">
                    <div>
                      <div className="flex justify-between mb-1">
                        <span className="text-muted-foreground">数学能力</span>
                        <span className="text-foreground">{selectedModel.mathScore.toFixed(1)}%</span>
                      </div>
                      <Progress percent={selectedModel.mathScore} strokeColor="#8b5cf6" showInfo={false} />
                    </div>
                    <div>
                      <div className="flex justify-between mb-1">
                        <span className="text-muted-foreground">代码能力</span>
                        <span className="text-foreground">{selectedModel.codeScore.toFixed(1)}%</span>
                      </div>
                      <Progress percent={selectedModel.codeScore} strokeColor="#06b6d4" showInfo={false} />
                    </div>
                  </div>
                </Col>
                <Col span={12}>
                  <div className="space-y-3">
                    <div>
                      <div className="flex justify-between mb-1">
                        <span className="text-muted-foreground">推理能力</span>
                        <span className="text-foreground">{selectedModel.reasoningScore.toFixed(1)}%</span>
                      </div>
                      <Progress percent={selectedModel.reasoningScore} strokeColor="#6366f1" showInfo={false} />
                    </div>
                    <div>
                      <div className="flex justify-between mb-1">
                        <span className="text-muted-foreground">偏好对齐</span>
                        <span className="text-foreground">{selectedModel.preferenceScore.toFixed(1)}%</span>
                      </div>
                      <Progress percent={selectedModel.preferenceScore} strokeColor="#10b981" showInfo={false} />
                    </div>
                  </div>
                </Col>
              </Row>
            </Card>
          </div>
        )}
      </Modal>
    </div>
  )
}
