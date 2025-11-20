"use client"

import { useState, useEffect, useCallback } from "react"
import { api } from "@/lib/api"
import { WorkerNode, WorkerStatus } from "@/lib/types"

interface UseWorkersResult {
  workers: WorkerNode[]
  loading: boolean
  error: string | null
  statistics: {
    total: number
    by_status: Record<WorkerStatus, number>
    available_count: number
    busy_count: number
    offline_count: number
  } | null
  refetch: () => void
  registerWorker: (data: any) => Promise<void>
  updateWorkerStatus: (id: number, status: WorkerStatus) => Promise<void>
  deleteWorker: (id: number) => Promise<void>
}

export function useWorkers(params?: {
  status?: WorkerStatus
  page?: number
  pageSize?: number
}): UseWorkersResult {
  const [workers, setWorkers] = useState<WorkerNode[]>([])
  const [statistics, setStatistics] = useState<{
    total: number
    by_status: Record<WorkerStatus, number>
    available_count: number
    busy_count: number
    offline_count: number
  } | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetchWorkers = useCallback(async () => {
    try {
      setLoading(true)
      setError(null)
      const response = await api.workers.getWorkers(params)

      if (response.success) {
        setWorkers(response.data)
      } else {
        setError(response.message)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '获取工作节点列表失败')
    } finally {
      setLoading(false)
    }
  }, [params])

  const fetchStatistics = useCallback(async () => {
    try {
      const response = await api.workers.getWorkerStatistics()
      if (response.success) {
        setStatistics(response.data)
      }
    } catch (err) {
      console.error('Failed to fetch worker statistics:', err)
    }
  }, [])

  const registerWorker = useCallback(async (data: any) => {
    try {
      const response = await api.workers.registerWorker(data)
      if (response.success) {
        await fetchWorkers()
        await fetchStatistics()
      } else {
        throw new Error(response.message)
      }
    } catch (err) {
      throw err instanceof Error ? err : new Error('注册工作节点失败')
    }
  }, [fetchWorkers, fetchStatistics])

  const updateWorkerStatus = useCallback(async (id: number, status: WorkerStatus) => {
    try {
      const response = await api.workers.updateWorkerStatus(id, status)
      if (response.success) {
        await fetchWorkers()
        await fetchStatistics()
      } else {
        throw new Error(response.message)
      }
    } catch (err) {
      throw err instanceof Error ? err : new Error('更新工作节点状态失败')
    }
  }, [fetchWorkers, fetchStatistics])

  const deleteWorker = useCallback(async (id: number) => {
    try {
      const response = await api.workers.deleteWorker(id)
      if (response.success) {
        await fetchWorkers()
        await fetchStatistics()
      } else {
        throw new Error(response.message)
      }
    } catch (err) {
      throw err instanceof Error ? err : new Error('删除工作节点失败')
    }
  }, [fetchWorkers, fetchStatistics])

  useEffect(() => {
    fetchWorkers()
    fetchStatistics()
  }, [fetchWorkers, fetchStatistics])

  return {
    workers,
    loading,
    error,
    statistics,
    refetch: fetchWorkers,
    registerWorker,
    updateWorkerStatus,
    deleteWorker
  }
}