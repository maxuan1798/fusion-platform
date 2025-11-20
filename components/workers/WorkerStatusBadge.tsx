"use client"

import { Badge } from "antd"
import { WorkerStatus } from "@/lib/types"

interface WorkerStatusBadgeProps {
  status: WorkerStatus
  size?: 'default' | 'small'
}

export function WorkerStatusBadge({ status, size = 'default' }: WorkerStatusBadgeProps) {
  const statusConfig = {
    [WorkerStatus.ONLINE]: {
      color: 'success',
      text: '在线'
    },
    [WorkerStatus.OFFLINE]: {
      color: 'default',
      text: '离线'
    },
    [WorkerStatus.BUSY]: {
      color: 'processing',
      text: '忙碌'
    },
    [WorkerStatus.MAINTENANCE]: {
      color: 'warning',
      text: '维护中'
    },
    [WorkerStatus.ERROR]: {
      color: 'error',
      text: '错误'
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