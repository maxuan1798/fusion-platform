/**
 * API服务统一导出
 */

export { apiClient } from './base'
export { modelsApi } from './models'
export { tasksApi } from './tasks'
export { workersApi } from './workers'

// 统一API服务实例
export const api = {
  models: modelsApi,
  tasks: tasksApi,
  workers: workersApi,
  client: apiClient
}