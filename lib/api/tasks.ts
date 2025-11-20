/**
 * 任务相关API服务
 */

import { apiClient } from './base'
import { ApiResponse } from '@/lib/types'
import { FusionTask, BaseTask, TaskStatus } from '@/lib/types'

export class TasksApiService {
  /**
   * 获取任务列表
   */
  async getTasks(params?: {
    status?: TaskStatus
    page?: number
    pageSize?: number
  }): Promise<ApiResponse<BaseTask[]>> {
    return apiClient.get<BaseTask[]>('/tasks', params)
  }

  /**
   * 获取任务详情
   */
  async getTask(id: number): Promise<ApiResponse<FusionTask>> {
    return apiClient.get<FusionTask>(`/tasks/${id}`)
  }

  /**
   * 创建融合任务
   */
  async createFusionTask(data: {
    pivot_model_id: number
    source_models: Array<{
      model_id: number
      model_name: string
      domain: string
      weight: number
    }>
    fusion_strategy: 'unified' | 'pairwise'
    dataset_id: string
    dataset_name: string
    parameters: {
      learning_rate: number
      epochs: number
      batch_size: number
      gradient_accumulation_steps: number
      sample_ratio: number
      max_length: number
      top_k: number
      logits_normalize: boolean
      offline_teacher: boolean
      temperature: number
      distill_weight: number
    }
    gpu_config: string
  }): Promise<ApiResponse<FusionTask>> {
    return apiClient.post<FusionTask>('/tasks/fusion', data)
  }

  /**
   * 取消任务
   */
  async cancelTask(id: number): Promise<ApiResponse<void>> {
    return apiClient.post<void>(`/tasks/${id}/cancel`)
  }

  /**
   * 删除任务
   */
  async deleteTask(id: number): Promise<ApiResponse<void>> {
    return apiClient.delete<void>(`/tasks/${id}`)
  }

  /**
   * 获取任务日志
   */
  async getTaskLogs(id: number): Promise<ApiResponse<{ logs: string }>> {
    return apiClient.get<{ logs: string }>(`/tasks/${id}/logs`)
  }

  /**
   * 获取任务统计信息
   */
  async getTaskStatistics(): Promise<ApiResponse<{
    total: number
    by_status: Record<TaskStatus, number>
    running_count: number
    pending_count: number
  }>> {
    return apiClient.get('/tasks/statistics')
  }

  /**
   * 重新启动失败的任务
   */
  async retryTask(id: number): Promise<ApiResponse<BaseTask>> {
    return apiClient.post<BaseTask>(`/tasks/${id}/retry`)
  }
}

export const tasksApi = new TasksApiService()