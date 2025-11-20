"use client"

import { useState, useEffect, useCallback } from "react"
import { api } from "@/lib/api"
import { ModelRecord, ModelListParams, ModelStatistics } from "@/lib/types"

interface UseModelsResult {
  models: ModelRecord[]
  loading: boolean
  error: string | null
  statistics: ModelStatistics | null
  refetch: () => void
  createModel: (data: Partial<ModelRecord>) => Promise<void>
  updateModel: (id: number, data: Partial<ModelRecord>) => Promise<void>
  deleteModel: (id: number) => Promise<void>
}

export function useModels(params?: ModelListParams): UseModelsResult {
  const [models, setModels] = useState<ModelRecord[]>([])
  const [statistics, setStatistics] = useState<ModelStatistics | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetchModels = useCallback(async () => {
    try {
      setLoading(true)
      setError(null)
      const response = await api.models.getModels(params)

      if (response.success) {
        setModels(response.data)
      } else {
        setError(response.message)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '获取模型列表失败')
    } finally {
      setLoading(false)
    }
  }, [params])

  const fetchStatistics = useCallback(async () => {
    try {
      const response = await api.models.getModelStatistics()
      if (response.success) {
        setStatistics(response.data)
      }
    } catch (err) {
      console.error('Failed to fetch model statistics:', err)
    }
  }, [])

  const createModel = useCallback(async (data: Partial<ModelRecord>) => {
    try {
      const response = await api.models.createModel(data)
      if (response.success) {
        await fetchModels()
        await fetchStatistics()
      } else {
        throw new Error(response.message)
      }
    } catch (err) {
      throw err instanceof Error ? err : new Error('创建模型失败')
    }
  }, [fetchModels, fetchStatistics])

  const updateModel = useCallback(async (id: number, data: Partial<ModelRecord>) => {
    try {
      const response = await api.models.updateModel(id, data)
      if (response.success) {
        await fetchModels()
      } else {
        throw new Error(response.message)
      }
    } catch (err) {
      throw err instanceof Error ? err : new Error('更新模型失败')
    }
  }, [fetchModels])

  const deleteModel = useCallback(async (id: number) => {
    try {
      const response = await api.models.deleteModel(id)
      if (response.success) {
        await fetchModels()
        await fetchStatistics()
      } else {
        throw new Error(response.message)
      }
    } catch (err) {
      throw err instanceof Error ? err : new Error('删除模型失败')
    }
  }, [fetchModels, fetchStatistics])

  useEffect(() => {
    fetchModels()
    fetchStatistics()
  }, [fetchModels, fetchStatistics])

  return {
    models,
    loading,
    error,
    statistics,
    refetch: fetchModels,
    createModel,
    updateModel,
    deleteModel
  }
}