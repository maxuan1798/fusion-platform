"use client"

import { Badge } from "antd"
import { TaskStatus } from "@/lib/types"

interface TaskStatusBadgeProps {
  status: TaskStatus
  size?: 'default' | 'small'
}

export function TaskStatusBadge({ status, size = 'default' }: TaskStatusBadgeProps) {
  const statusConfig = {
    [TaskStatus.PENDING]: {
      color: 'default',
      text: '等待中'
    },
    [TaskStatus.RUNNING]: {
      color: 'processing',
      text: '运行中'
    },
    [TaskStatus.COMPLETED]: {
      color: 'success',
      text: '已完成'
    },
    [TaskStatus.FAILED]: {
      color: 'error',
      text: '失败'
    },
    [TaskStatus.CANCELLED]: {
      color: 'default',
      text: '已取消'
    }
  }

  const config = statusConfig[status]

  return (
    <Badge
      status={config.color as any}
      text={config.text}
      size={size}
    />
  )
}