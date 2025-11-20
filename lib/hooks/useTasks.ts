"use client"

import { useState, useEffect, useCallback } from "react"
import { api } from "@/lib/api"
import { FusionTask, BaseTask, TaskStatus } from "@/lib/types"

interface UseTasksResult {
  tasks: BaseTask[]
  loading: boolean
  error: string | null
  statistics: {
    total: number
    by_status: Record<TaskStatus, number>
    running_count: number
    pending_count: number
  } | null
  refetch: () => void
  createFusionTask: (data: any) => Promise<void>
  cancelTask: (id: number) => Promise<void>
  deleteTask: (id: number) => Promise<void>
  retryTask: (id: number) => Promise<void>
}

export function useTasks(params?: {
  status?: TaskStatus
  page?: number
  pageSize?: number
}): UseTasksResult {
  const [tasks, setTasks] = useState<BaseTask[]>([])
  const [statistics, setStatistics] = useState<{
    total: number
    by_status: Record<TaskStatus, number>
    running_count: number
    pending_count: number
  } | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetchTasks = useCallback(async () => {
    try {
      setLoading(true)
      setError(null)
      const response = await api.tasks.getTasks(params)

      if (response.success) {
        setTasks(response.data)
      } else {
        setError(response.message)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '获取任务列表失败')
    } finally {
      setLoading(false)
    }
  }, [params])

  const fetchStatistics = useCallback(async () => {
    try {
      const response = await api.tasks.getTaskStatistics()
      if (response.success) {
        setStatistics(response.data)
      }
    } catch (err) {
      console.error('Failed to fetch task statistics:', err)
    }
  }, [])

  const createFusionTask = useCallback(async (data: any) => {
    try {
      const response = await api.tasks.createFusionTask(data)
      if (response.success) {
        await fetchTasks()
        await fetchStatistics()
      } else {
        throw new Error(response.message)
      }
    } catch (err) {
      throw err instanceof Error ? err : new Error('创建融合任务失败')
    }
  }, [fetchTasks, fetchStatistics])

  const cancelTask = useCallback(async (id: number) => {
    try {
      const response = await api.tasks.cancelTask(id)
      if (response.success) {
        await fetchTasks()
        await fetchStatistics()
      } else {
        throw new Error(response.message)
      }
    } catch (err) {
      throw err instanceof Error ? err : new Error('取消任务失败')
    }
  }, [fetchTasks, fetchStatistics])

  const deleteTask = useCallback(async (id: number) => {
    try {
      const response = await api.tasks.deleteTask(id)
      if (response.success) {
        await fetchTasks()
        await fetchStatistics()
      } else {
        throw new Error(response.message)
      }
    } catch (err) {
      throw err instanceof Error ? err : new Error('删除任务失败')
    }
  }, [fetchTasks, fetchStatistics])

  const retryTask = useCallback(async (id: number) => {
    try {
      const response = await api.tasks.retryTask(id)
      if (response.success) {
        await fetchTasks()
        await fetchStatistics()
      } else {
        throw new Error(response.message)
      }
    } catch (err) {
      throw err instanceof Error ? err : new Error('重试任务失败')
    }
  }, [fetchTasks, fetchStatistics])

  useEffect(() => {
    fetchTasks()
    fetchStatistics()
  }, [fetchTasks, fetchStatistics])

  return {
    tasks,
    loading,
    error,
    statistics,
    refetch: fetchTasks,
    createFusionTask,
    cancelTask,
    deleteTask,
    retryTask
  }
}