/**
 * 错误处理工具函数
 */

import { ApiError } from '@/lib/types'

/**
 * 检查是否为API错误
 */
export function isApiError(error: unknown): error is ApiError {
  return (
    typeof error === 'object' &&
    error !== null &&
    'message' in error &&
    'status' in error
  )
}

/**
 * 获取错误消息
 */
export function getErrorMessage(error: unknown): string {
  if (isApiError(error)) {
    return error.message
  }

  if (error instanceof Error) {
    return error.message
  }

  if (typeof error === 'string') {
    return error
  }

  return '发生未知错误'
}

/**
 * 获取错误状态码
 */
export function getErrorStatus(error: unknown): number {
  if (isApiError(error)) {
    return error.status
  }

  return 0
}

/**
 * 处理网络错误
 */
export function handleNetworkError(error: unknown): string {
  const message = getErrorMessage(error)

  if (message.includes('Network') || message.includes('network')) {
    return '网络连接失败，请检查网络连接后重试'
  }

  if (message.includes('timeout') || message.includes('Timeout')) {
    return '请求超时，请稍后重试'
  }

  return message
}

/**
 * 处理HTTP状态码错误
 */
export function handleHttpError(status: number): string {
  switch (status) {
    case 400:
      return '请求参数错误'
    case 401:
      return '未授权，请重新登录'
    case 403:
      return '权限不足'
    case 404:
      return '请求的资源不存在'
    case 409:
      return '资源冲突'
    case 422:
      return '数据验证失败'
    case 429:
      return '请求过于频繁，请稍后重试'
    case 500:
      return '服务器内部错误'
    case 502:
      return '网关错误'
    case 503:
      return '服务暂时不可用'
    default:
      return `服务器错误 (${status})`
  }
}

/**
 * 统一错误处理
 */
export function handleError(error: unknown): {
  message: string
  status: number
  shouldRetry: boolean
} {
  const status = getErrorStatus(error)
  let message = getErrorMessage(error)

  // 处理网络错误
  if (status === 0) {
    message = handleNetworkError(error)
  } else {
    // 处理HTTP错误
    message = handleHttpError(status)
  }

  const shouldRetry = status === 0 || status >= 500

  return {
    message,
    status,
    shouldRetry
  }
}

/**
 * 错误重试机制
 */
export async function withRetry<T>(
  operation: () => Promise<T>,
  maxRetries = 3,
  delay = 1000
): Promise<T> {
  let lastError: unknown

  for (let attempt = 1; attempt <= maxRetries; attempt++) {
    try {
      return await operation()
    } catch (error) {
      lastError = error

      if (attempt < maxRetries) {
        const { shouldRetry } = handleError(error)
        if (!shouldRetry) {
          break
        }

        // 指数退避
        await new Promise(resolve => setTimeout(resolve, delay * Math.pow(2, attempt - 1)))
      }
    }
  }

  throw lastError
}