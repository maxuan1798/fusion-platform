"use client"

import { Card, Form, Input, Select, Button, Space, Switch, App } from "antd"
import { Save } from "lucide-react"

export default function SettingsPage() {
  const { message } = App.useApp()
  
  return (
    <div className="space-y-6 gradient-section">
      <div>
        <h1 className="text-2xl font-bold mb-2"><span className="gradient-text">系统设置</span></h1>
        <p className="text-muted-foreground">配置平台参数和资源管理</p>
      </div>

      <Card className="gradient-card-wrapper" title="资源配置" >
        <Form layout="vertical">
          <Form.Item label="默认GPU类型" name="default_gpu">
            <Select defaultValue="a100">
              <Select.Option value="a100">A100 (80GB)</Select.Option>
              <Select.Option value="h800">H800 (80GB)</Select.Option>
              <Select.Option value="t4">T4 (16GB)</Select.Option>
            </Select>
          </Form.Item>
          <Form.Item label="最大并发任务数" name="max_tasks">
            <Select defaultValue={5}>
              <Select.Option value={3}>3</Select.Option>
              <Select.Option value={5}>5</Select.Option>
              <Select.Option value={10}>10</Select.Option>
            </Select>
          </Form.Item>
          <Form.Item label="自动扩容">
            <Switch defaultChecked /> <span className="ml-2">启用弹性伸缩</span>
          </Form.Item>
        </Form>
      </Card>

      <Card className="gradient-card-wrapper" title="通知设置" >
        <Form layout="vertical">
          <Form.Item label="邮箱通知" name="email">
            <Input placeholder="接收通知的邮箱地址" />
          </Form.Item>
          <Form.Item label="通知类型">
            <Space direction="vertical">
              <div>
                <Switch defaultChecked /> <span className="ml-2">任务完成通知</span>
              </div>
              <div>
                <Switch defaultChecked /> <span className="ml-2">任务失败告警</span>
              </div>
              <div>
                <Switch /> <span className="ml-2">资源超配告警</span>
              </div>
            </Space>
          </Form.Item>
        </Form>
      </Card>

      <div className="flex justify-end">
        <Button type="primary" size="large" icon={<Save size={18} />} onClick={() => message.success("设置已保存")}>
          保存设置
        </Button>
      </div>
    </div>
  )
}
