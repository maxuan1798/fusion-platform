"use client"

import { useState, useEffect } from "react"
import { Modal, Input, Tabs, Card, Button, Typography, Tag, Space, Row, Col, Divider, App } from "antd"
import { Search, ExternalLink, Star, Download, X } from "lucide-react"
import { api } from "@/lib/api"

const { Title, Text, Paragraph } = Typography

interface ModelSearchModalProps {
  open: boolean
  onClose: () => void
  onImportSuccess: () => void
}

interface RepositoryModel {
  id: string
  name: string
  description?: string
  repo_url: string
  repository: string
  tags?: string[]
  downloads?: number
  likes?: number
}

interface SearchResults {
  huggingface?: RepositoryModel[]
  modelscope?: RepositoryModel[]
}

export default function ModelSearchModal({ open, onClose, onImportSuccess }: ModelSearchModalProps) {
  const { message } = App.useApp()
  const [searchQuery, setSearchQuery] = useState<string>("")
  const [searchResults, setSearchResults] = useState<SearchResults>({})
  const [searchLoading, setSearchLoading] = useState(false)
  const [activeTab, setActiveTab] = useState<string>("search")
  const [popularModels, setPopularModels] = useState<SearchResults>({})
  const [popularLoading, setPopularLoading] = useState(false)

  useEffect(() => {
    if (open && activeTab === "popular" && !popularLoading) {
      fetchPopularModels()
    }
  }, [open, activeTab])

  const handleSearch = async () => {
    if (!searchQuery.trim()) {
      message.warning("请输入搜索关键词")
      return
    }

    setSearchLoading(true)
    try {
      // TODO: Implement actual search functionality
      // For now, we'll simulate search results
      const mockResults: SearchResults = {
        huggingface: [
          {
            id: "1",
            name: "Qwen2.5-7B-Instruct",
            description: "Qwen2.5系列7B参数模型，支持中文对话",
            repo_url: "https://huggingface.co/Qwen/Qwen2.5-7B-Instruct",
            repository: "huggingface",
            tags: ["chat", "chinese", "7b"],
            downloads: 15000,
            likes: 450
          }
        ]
      }
      setSearchResults(mockResults)
    } catch (error) {
      console.error("Search failed:", error)
      message.error("搜索失败")
    } finally {
      setSearchLoading(false)
    }
  }

  const handleImportFromSearch = async (model: RepositoryModel) => {
    try {
      const response = await api.models.importFromHuggingFace(
        model.repo_url,
        "main",
        model.name
      )

      if (response.success) {
        message.success(`模型 ${model.name} 导入成功`)
        onImportSuccess()
        onClose()
      } else {
        message.error(response.message || "导入失败")
      }
    } catch (error) {
      console.error("Import failed:", error)
      message.error("导入失败")
    }
  }

  const fetchPopularModels = async () => {
    setPopularLoading(true)
    try {
      // TODO: Implement actual popular models fetch
      // For now, we'll simulate popular models
      const mockPopular: SearchResults = {
        huggingface: [
          {
            id: "1",
            name: "Llama-3-8B-Instruct",
            description: "Meta Llama 3 8B参数指令调优模型",
            repo_url: "https://huggingface.co/meta-llama/Meta-Llama-3-8B-Instruct",
            repository: "huggingface",
            tags: ["chat", "english", "8b"],
            downloads: 89000,
            likes: 1200
          },
          {
            id: "2",
            name: "Mistral-7B-Instruct-v0.3",
            description: "Mistral AI 7B参数指令模型",
            repo_url: "https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3",
            repository: "huggingface",
            tags: ["chat", "multilingual", "7b"],
            downloads: 67000,
            likes: 890
          }
        ]
      }
      setPopularModels(mockPopular)
    } catch (error) {
      console.error("Failed to fetch popular models:", error)
      message.error("获取热门模型失败")
    } finally {
      setPopularLoading(false)
    }
  }

  const renderModelCard = (model: RepositoryModel) => (
    <Card
      key={`${model.repository}-${model.id}`}
      size="small"
      className="mb-3 hover:shadow-md transition-shadow"
      styles={{
        body: { padding: "12px" }
      }}
    >
      <div className="flex justify-between items-start">
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-1">
            <Title level={5} className="mb-0">
              {model.name}
            </Title>
            <Tag color={model.repository === "huggingface" ? "purple" : "blue"}>
              {model.repository === "huggingface" ? "HuggingFace" : "ModelScope"}
            </Tag>
          </div>

          {model.description && (
            <Paragraph ellipsis={{ rows: 2 }} className="text-xs mt-1 mb-2 text-gray-600">
              {model.description}
            </Paragraph>
          )}

          <div className="flex flex-wrap gap-1 mb-2">
            {model.tags?.slice(0, 3).map((tag) => (
              <Tag key={tag} color="blue">
                {tag}
              </Tag>
            ))}
          </div>

          <div className="flex gap-4 text-xs text-gray-500">
            {model.downloads && (
              <span>下载: {model.downloads.toLocaleString()}</span>
            )}
            {model.likes && <span>点赞: {model.likes.toLocaleString()}</span>}
          </div>
        </div>

        <Space direction="vertical" size="small">
          <Button
            type="primary"
            size="small"
            onClick={() => handleImportFromSearch(model)}
            className="gradient-button"
          >
            导入
          </Button>
          <Button
            type="link"
            size="small"
            icon={<ExternalLink size={12} />}
            onClick={() => window.open(model.repo_url, "_blank")}
          >
            查看
          </Button>
        </Space>
      </div>
    </Card>
  )

  const renderSearchResults = () => {
    const hasResults =
      (searchResults.huggingface && searchResults.huggingface.length > 0) ||
      (searchResults.modelscope && searchResults.modelscope.length > 0)

    return (
      <div className="mt-4">
        {searchResults.huggingface && searchResults.huggingface.length > 0 && (
          <div className="mb-6">
            <Title level={4} className="mb-3">
              HuggingFace 模型
            </Title>
            <div className="max-h-64 overflow-y-auto pr-2">
              {searchResults.huggingface.map(renderModelCard)}
            </div>
          </div>
        )}

        {searchResults.modelscope && searchResults.modelscope.length > 0 && (
          <div>
            <Title level={4} className="mb-3">
              ModelScope 模型
            </Title>
            <div className="max-h-64 overflow-y-auto pr-2">
              {searchResults.modelscope.map(renderModelCard)}
            </div>
          </div>
        )}

        {searchLoading && (
          <div className="text-center py-8">
            <Text type="secondary">搜索中...</Text>
          </div>
        )}

        {!searchLoading && !hasResults && searchQuery && (
          <div className="text-center py-8">
            <Text type="secondary">未找到相关模型</Text>
          </div>
        )}
      </div>
    )
  }

  const renderPopularModels = () => {
    const hasResults =
      (popularModels.huggingface && popularModels.huggingface.length > 0) ||
      (popularModels.modelscope && popularModels.modelscope.length > 0)

    return (
      <div className="mt-4">
        {popularModels.huggingface && popularModels.huggingface.length > 0 && (
          <div className="mb-6">
            <Title level={4} className="mb-3">
              HuggingFace 热门模型
            </Title>
            <div className="max-h-64 overflow-y-auto pr-2">
              {popularModels.huggingface.map(renderModelCard)}
            </div>
          </div>
        )}

        {popularModels.modelscope && popularModels.modelscope.length > 0 && (
          <div>
            <Title level={4} className="mb-3">
              ModelScope 热门模型
            </Title>
            <div className="max-h-64 overflow-y-auto pr-2">
              {popularModels.modelscope.map(renderModelCard)}
            </div>
          </div>
        )}

        {popularLoading && (
          <div className="text-center py-8">
            <Text type="secondary">加载热门模型中...</Text>
          </div>
        )}

        {!popularLoading && !hasResults && (
          <div className="text-center py-8">
            <Star size={48} className="mx-auto mb-4 text-gray-300" />
            <Title level={4} className="text-gray-500">
              暂无热门模型数据
            </Title>
            <Text type="secondary">
              请稍后重试或使用搜索功能
            </Text>
          </div>
        )}
      </div>
    )
  }

  return (
    <Modal
      title={
        <div className="flex items-center gap-2">
          <Search size={20} />
          <span>搜索和导入模型</span>
        </div>
      }
      open={open}
      onCancel={onClose}
      width={800}
      footer={null}
      className="model-search-modal"
      styles={{
        body: {
          padding: "16px 0",
          maxHeight: "70vh",
          overflow: "auto"
        }
      }}
    >
      <div className="space-y-4">
        {/* 搜索栏 */}
        <Row gutter={[16, 16]} align="middle">
          <Col xs={24} sm={18}>
            <Input.Search
              placeholder="搜索 HuggingFace 或 ModelScope 上的模型..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onSearch={handleSearch}
              loading={searchLoading}
              enterButton="搜索"
              size="large"
              allowClear
            />
          </Col>
          <Col xs={24} sm={6}>
            <Button
              type="link"
              icon={<Star size={16} />}
              onClick={() => setActiveTab("popular")}
              className="w-full"
            >
              热门模型
            </Button>
          </Col>
        </Row>

        <Divider className="my-2" />

        {/* 内容区域 */}
        <Tabs
          activeKey={activeTab}
          onChange={setActiveTab}
          items={[
            {
              key: "search",
              label: "搜索",
              children: renderSearchResults(),
            },
            {
              key: "popular",
              label: "热门",
              children: renderPopularModels(),
            },
          ]}
        />
      </div>
    </Modal>
  )
}