/**
 * 模型相关API服务
 */

import { apiClient } from './base'
import { ApiResponse } from '@/lib/types'
import { ModelRecord, ModelListParams, ModelStatistics } from '@/lib/types'

export class ModelsApiService {
  /**
   * 获取模型列表
   */
  async getModels(params?: ModelListParams): Promise<ApiResponse<ModelRecord[]>> {
    return apiClient.get<ModelRecord[]>('/models', params)
  }

  /**
   * 获取模型详情
   */
  async getModel(id: number): Promise<ApiResponse<ModelRecord>> {
    return apiClient.get<ModelRecord>(`/models/${id}`)
  }

  /**
   * 创建模型
   */
  async createModel(data: Partial<ModelRecord>): Promise<ApiResponse<ModelRecord>> {
    return apiClient.post<ModelRecord>('/models', data)
  }

  /**
   * 更新模型
   */
  async updateModel(id: number, data: Partial<ModelRecord>): Promise<ApiResponse<ModelRecord>> {
    return apiClient.put<ModelRecord>(`/models/${id}`, data)
  }

  /**
   * 删除模型
   */
  async deleteModel(id: number): Promise<ApiResponse<void>> {
    return apiClient.delete<void>(`/models/${id}`)
  }

  /**
   * 获取模型统计信息
   */
  async getModelStatistics(): Promise<ApiResponse<ModelStatistics>> {
    return apiClient.get<ModelStatistics>('/models/statistics')
  }

  /**
   * 从Hugging Face导入模型
   */
  async importFromHuggingFace(repoUrl: string, version?: string, alias?: string): Promise<ApiResponse<ModelRecord>> {
    return apiClient.post<ModelRecord>('/models/import/huggingface', {
      repoUrl,
      version,
      alias
    })
  }

  /**
   * 本地上传模型
   */
  async uploadLocalModel(filePath: string, modelName: string, architecture: string, parameters?: string): Promise<ApiResponse<ModelRecord>> {
    return apiClient.post<ModelRecord>('/models/import/local', {
      filePath,
      modelName,
      architecture,
      parameters
    })
  }

  /**
   * 从私有仓库导入模型
   */
  async importFromPrivateRepo(privateUrl: string, accessToken: string, alias?: string): Promise<ApiResponse<ModelRecord>> {
    return apiClient.post<ModelRecord>('/models/import/private', {
      privateUrl,
      accessToken,
      alias
    })
  }

  /**
   * 搜索模型
   */
  async searchModels(keyword: string, params?: ModelListParams): Promise<ApiResponse<ModelRecord[]>> {
    return apiClient.get<ModelRecord[]>('/models/search', {
      keyword,
      ...params
    })
  }
}

export const modelsApi = new ModelsApiService()