/**
 * 工作节点相关API服务
 */

import { apiClient } from './base'
import { ApiResponse } from '@/lib/types'
import { WorkerNode, WorkerStatus } from '@/lib/types'

export class WorkersApiService {
  /**
   * 获取工作节点列表
   */
  async getWorkers(params?: {
    status?: WorkerStatus
    page?: number
    pageSize?: number
  }): Promise<ApiResponse<WorkerNode[]>> {
    return apiClient.get<WorkerNode[]>('/workers', params)
  }

  /**
   * 获取工作节点详情
   */
  async getWorker(id: number): Promise<ApiResponse<WorkerNode>> {
    return apiClient.get<WorkerNode>(`/workers/${id}`)
  }

  /**
   * 注册工作节点
   */
  async registerWorker(data: {
    node_name: string
    host_ip: string
    port: number
    gpu_count: number
    gpus_info: Array<{
      gpu_id: number
      gpu_name: string
      gpu_uuid: string
      total_memory: number
      used_memory: number
      free_memory: number
      temperature?: number
      utilization?: number
      power_usage?: number
      status: 'available' | 'in_use' | 'error'
    }>
    resources_info: {
      cpu_count: number
      cpu_usage: number
      total_memory: number
      used_memory: number
      free_memory: number
      disk_total: number
      disk_used: number
      disk_free: number
      network_sent: number
      network_recv: number
    }
    location?: string
    tags?: string[]
    max_concurrent_tasks?: number
    version?: string
    metadata?: Record<string, any>
  }): Promise<ApiResponse<WorkerNode>> {
    return apiClient.post<WorkerNode>('/workers/register', data)
  }

  /**
   * 更新工作节点状态
   */
  async updateWorkerStatus(id: number, status: WorkerStatus): Promise<ApiResponse<WorkerNode>> {
    return apiClient.patch<WorkerNode>(`/workers/${id}/status`, { status })
  }

  /**
   * 删除工作节点
   */
  async deleteWorker(id: number): Promise<ApiResponse<void>> {
    return apiClient.delete<void>(`/workers/${id}`)
  }

  /**
   * 获取工作节点统计信息
   */
  async getWorkerStatistics(): Promise<ApiResponse<{
    total: number
    by_status: Record<WorkerStatus, number>
    available_count: number
    busy_count: number
    offline_count: number
  }>> {
    return apiClient.get('/workers/statistics')
  }

  /**
   * 获取可用工作节点
   */
  async getAvailableWorkers(): Promise<ApiResponse<WorkerNode[]>> {
    return apiClient.get<WorkerNode[]>('/workers/available')
  }

  /**
   * 发送心跳
   */
  async sendHeartbeat(id: number, resources?: {
    gpus_info?: Array<{
      gpu_id: number
      used_memory: number
      free_memory: number
      temperature?: number
      utilization?: number
      power_usage?: number
      status: 'available' | 'in_use' | 'error'
    }>
    resources_info?: {
      cpu_usage: number
      used_memory: number
      free_memory: number
      disk_used: number
      disk_free: number
      network_sent: number
      network_recv: number
    }
  }): Promise<ApiResponse<void>> {
    return apiClient.post<void>(`/workers/${id}/heartbeat`, resources)
  }
}

export const workersApi = new WorkersApiService()