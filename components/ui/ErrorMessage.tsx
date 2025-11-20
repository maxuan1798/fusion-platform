"use client"

import { Alert, Button } from "antd"
import { RefreshCw } from "lucide-react"

interface ErrorMessageProps {
  message: string
  onRetry?: () => void
  showRetry?: boolean
}

export function ErrorMessage({
  message,
  onRetry,
  showRetry = true
}: ErrorMessageProps) {
  return (
    <div className="py-4">
      <Alert
        message="错误"
        description={message}
        type="error"
        showIcon
        action={
          showRetry && onRetry && (
            <Button
              size="small"
              type="primary"
              danger
              icon={<RefreshCw size={14} />}
              onClick={onRetry}
            >
              重试
            </Button>
          )
        }
      />
    </div>
  )
}