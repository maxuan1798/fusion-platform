/**
 * 加载状态管理工具
 */

import { useState, useCallback } from 'react'

/**
 * 异步操作加载状态
 */
export interface AsyncState<T> {
  loading: boolean
  error: string | null
  data: T | null
}

/**
 * 使用异步操作的状态管理
 */
export function useAsyncState<T>(initialData: T | null = null) {
  const [state, setState] = useState<AsyncState<T>>({
    loading: false,
    error: null,
    data: initialData
  })

  const setLoading = useCallback((loading: boolean) => {
    setState(prev => ({
      ...prev,
      loading,
      error: loading ? null : prev.error
    }))
  }, [])

  const setError = useCallback((error: string | null) => {
    setState(prev => ({
      ...prev,
      error,
      loading: false
    }))
  }, [])

  const setData = useCallback((data: T | null) => {
    setState({
      loading: false,
      error: null,
      data
    })
  }, [])

  const reset = useCallback(() => {
    setState({
      loading: false,
      error: null,
      data: initialData
    })
  }, [initialData])

  const execute = useCallback(async (
    operation: () => Promise<T>,
    options: {
      onSuccess?: (data: T) => void
      onError?: (error: string) => void
    } = {}
  ) => {
    setLoading(true)
    try {
      const result = await operation()
      setData(result)
      options.onSuccess?.(result)
      return result
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : '操作失败'
      setError(errorMessage)
      options.onError?.(errorMessage)
      throw error
    }
  }, [setLoading, setData, setError])

  return {
    ...state,
    setLoading,
    setError,
    setData,
    reset,
    execute
  }
}

/**
 * 批量操作加载状态
 */
export function useBatchAsyncState<T>() {
  const [states, setStates] = useState<Record<string, AsyncState<T>>>({})

  const setState = useCallback((key: string, state: Partial<AsyncState<T>>) => {
    setStates(prev => ({
      ...prev,
      [key]: {
        loading: false,
        error: null,
        data: null,
        ...prev[key],
        ...state
      }
    }))
  }, [])

  const setLoading = useCallback((key: string, loading: boolean) => {
    setState(key, {
      loading,
      error: loading ? null : states[key]?.error || null
    })
  }, [setState, states])

  const setError = useCallback((key: string, error: string | null) => {
    setState(key, {
      error,
      loading: false
    })
  }, [setState])

  const setData = useCallback((key: string, data: T | null) => {
    setState(key, {
      loading: false,
      error: null,
      data
    })
  }, [setState])

  const reset = useCallback((key?: string) => {
    if (key) {
      setStates(prev => ({
        ...prev,
        [key]: {
          loading: false,
          error: null,
          data: null
        }
      }))
    } else {
      setStates({})
    }
  }, [])

  const execute = useCallback(async (
    key: string,
    operation: () => Promise<T>,
    options: {
      onSuccess?: (data: T) => void
      onError?: (error: string) => void
    } = {}
  ) => {
    setLoading(key, true)
    try {
      const result = await operation()
      setData(key, result)
      options.onSuccess?.(result)
      return result
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : '操作失败'
      setError(key, errorMessage)
      options.onError?.(errorMessage)
      throw error
    }
  }, [setLoading, setData, setError])

  return {
    states,
    setState,
    setLoading,
    setError,
    setData,
    reset,
    execute
  }
}

/**
 * 防抖加载状态
 */
export function useDebouncedLoading(delay = 300) {
  const [loading, setLoading] = useState(false)
  const [timer, setTimer] = useState<NodeJS.Timeout | null>(null)

  const setDebouncedLoading = useCallback((value: boolean) => {
    if (timer) {
      clearTimeout(timer)
    }

    if (value) {
      setLoading(true)
    } else {
      const newTimer = setTimeout(() => {
        setLoading(false)
      }, delay)
      setTimer(newTimer)
    }
  }, [delay, timer])

  return {
    loading,
    setLoading: setDebouncedLoading
  }
}