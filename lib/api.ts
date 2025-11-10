// API 基础配置
const API_BASE_URL = '/api'

export interface LoginRequest {
  email: string
  password: string
}

export interface LoginResponse {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
}

export interface RegisterRequest {
  email: string
  username: string
  password: string
  full_name?: string
}

export interface RegisterResponse {
  success: boolean
  message: string
  user: {
    id: number
    email: string
    username: string
    full_name: string
  }
}

export interface ApiError {
  message: string
  status: number
}

// Model related interfaces
export interface ModelRecord {
  key: string
  id: number
  name: string
  architecture: string
  parameters: string
  source: string
  status: "ready" | "importing" | "error"
  size: number | null
  sizeDisplay: string
  repoUrl: string | null
  version: string | null
  alias: string | null
  privateUrl: string | null
  filePath: string | null
  description: string | null
  tags: string[]
  createdAt: string
  updatedAt: string
}

export interface ApiResponse<T> {
  success: boolean
  message: string
  data: T
}

export interface ModelListParams {
  skip?: number
  limit?: number
  architecture?: string
  status?: string
  keyword?: string
}

export interface ImportHuggingFaceRequest {
  repoUrl: string
  version?: string
  alias?: string
}

export interface ImportLocalRequest {
  filePath: string
  modelName: string
  architecture: string
  parameters?: string
}

export interface ImportPrivateRequest {
  privateUrl: string
  accessToken: string
  alias?: string
}

export interface UpdateModelRequest {
  name?: string
  architecture?: string
  parameters?: string
  description?: string
  tags?: string[]
}

export interface UpdateStatusRequest {
  status: "ready" | "importing" | "error"
}

export interface ModelStatistics {
  total: number
  by_architecture: Record<string, number>
  by_status: Record<string, number>
}

// Model Search related interfaces
export interface SearchModelParams {
  q: string
  limit?: number
  repositories?: string
  task?: string
  library?: string
}

export interface RepositoryModel {
  id: string
  name: string
  repository: string
  repo_url: string
  downloads?: number
  likes?: number
  tags?: string[]
  pipeline_tag?: string
  library_name?: string
  last_modified?: string
  safetensors?: Record<string, any>
  size?: number
  description?: string
  task?: string
  framework?: string
  author?: string
}

export interface SearchResults {
  huggingface?: RepositoryModel[]
  modelscope?: RepositoryModel[]
}

// Fusion related interfaces
export interface SourceModelConfig {
  model_id: number
  model_name: string
  domain: string
  weight: number
}

export interface FusionParameters {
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

export interface FusionTask {
  id: number
  task_name: string
  pivot_model_id: number
  pivot_model_name: string
  source_models: SourceModelConfig[]
  fusion_strategy: "unified" | "pairwise"
  dataset_id: string
  dataset_name: string
  parameters: FusionParameters
  status: "pending" | "running" | "completed" | "failed" | "cancelled"
  progress: number
  mlflow_run_id?: string
  mlflow_experiment_id?: string
  output_model_path?: string
  metrics: Record<string, any>
  logs: string
  error_message?: string
  created_at: string
  updated_at: string
  started_at?: string
  completed_at?: string
  gpu_config: string
  estimated_duration: string
  storage_required: string
}

export interface CreateFusionTaskRequest {
  task_name: string
  pivot_model_id: number
  pivot_model_name: string
  source_models: SourceModelConfig[]
  fusion_strategy: "unified" | "pairwise"
  dataset_id: string
  dataset_name: string
  parameters?: Partial<FusionParameters>
}

export interface Dataset {
  id: string
  name: string
  size: string
  domains: string
}

// Leaderboard related interfaces
export interface LeaderboardModel {
  key: string
  rank?: number
  id: number
  name: string
  parameters: string
  strategy: string
  mathScore: number
  codeScore: number
  reasoningScore: number
  preferenceScore: number
  overallScore: number
  efficiency: number
  creator: string
  createdAt: string
  fusionTaskId?: number
  modelPath?: string
  configPath?: string
  // Detailed scores (optional)
  gsm8kScore?: number
  mathDatasetScore?: number
  theoremqaScore?: number
  mbppScore?: number
  humanevalScore?: number
  mmluScore?: number
  bbhScore?: number
  arcScore?: number
  mtbenchScore?: number
  ifevalScore?: number
}

export interface LeaderboardStats {
  totalModels: number
  weeklyNewModels: number
  averageScore: number
  highestScore: number
  topModelName: string
}

export interface SubmitLeaderboardModelRequest {
  name: string
  parameters: string
  strategy: string
  math_score: number
  code_score: number
  reasoning_score: number
  preference_score: number
  efficiency: number
  creator: string
  fusion_task_id?: number
  model_path?: string
  detailed_scores?: {
    gsm8k?: number
    math?: number
    theoremqa?: number
    mbpp?: number
    humaneval?: number
    mmlu?: number
    bbh?: number
    arc?: number
    mtbench?: number
    ifeval?: number
  }
}

export interface ModelScores {
  math_score: number
  code_score: number
  reasoning_score: number
  preference_score: number
  efficiency: number
}

// InfiFPO related interfaces
export interface FPOTask {
  id: number
  task_name: string
  sft_model_id: number
  sft_model_name: string
  reference_mode: 'auto' | 'manual'
  reference_model_config?: Record<string, any>
  preference_dataset: string
  dataset_name: string
  dataset_size: string
  custom_dataset_path?: string
  parameters: FPOParameters
  status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'
  progress: number
  error_message?: string
  mlflow_run_id?: string
  mlflow_experiment_id?: string
  output_model_name?: string
  output_model_path?: string
  metrics?: Record<string, any>
  expected_improvement?: Record<string, any>
  gpu_config: string
  estimated_duration: string
  logs: string
  created_at: string
  updated_at: string
  started_at?: string
  completed_at?: string
}

export interface FPOParameters {
  beta: number
  learning_rate: number
  epochs: number
  batch_size: number
  length_normalize: boolean
  prob_clipping: boolean
  max_margin_fusion: boolean
  val_ratio: number
  patience: number
  data_size: number
  task_filters: string[]
}

export interface CreateFPOTaskRequest {
  task_name: string
  sft_model_id: number
  sft_model_name: string
  reference_mode: 'auto' | 'manual'
  preference_dataset: string
  dataset_name: string
  dataset_size?: string
  parameters: FPOParameters
  reference_model_config?: Record<string, any>
  custom_dataset_path?: string
}

export interface PreferenceDataset {
  id: string
  name: string
  size: string
  type: string
  domains: string
  description: string
}

export interface SFTModel {
  id: number
  name: string
  source: string
  parameters: string
  created_at: string
}

// MergeKit related interfaces
export interface MergeTask {
  id: number
  task_name: string
  selected_models: SelectedMergeModel[]
  merge_method: 'slerp' | 'ties' | 'task-arithmetic' | 'dare' | 'linear'
  parameters: MergeParameters
  merging_eval_parameters?: MergingEVALParameters
  output_model_name: string
  output_model_path?: string
  status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'
  progress: number
  mlflow_run_id?: string
  mlflow_experiment_id?: string
  gpu_required: string
  estimated_duration: string
  estimated_size: string
  logs: string
  created_at: string
  updated_at: string
  started_at?: string
  completed_at?: string
}

export interface SelectedMergeModel {
  model_id: number
  model_name: string
  architecture: string
  parameters: string
  weight: number
}

export interface MergeParameters {
  t_value?: number // For SLERP
  prune_threshold?: number // For TIES
  merge_strategy?: 'sum' | 'mean' // For TIES
  drop_rate?: number // For DARE
  rescale_factor?: number // For DARE
  layers?: string[] // Which layers to merge
  normalize?: boolean
  gradient_checkpointing?: boolean
  fp16?: boolean
}

export interface MergingEVALParameters {
  merge_method: 'task_arithmetic' | 'ties_merging' | 'dare_ties' | 'slerp' | 'linear'
  scaling_coefficient: number
  use_gpu: boolean
  gpu_device?: number
  base_model_path: string
  models_to_merge: string[]
  output_dir: string
  protocol_buffers_python_implementation?: string
}

export interface CreateMergeTaskRequest {
  task_name: string
  selected_models: SelectedMergeModel[]
  merge_method: 'slerp' | 'ties' | 'task-arithmetic' | 'dare' | 'linear'
  output_model_name: string
  parameters?: Partial<MergeParameters>
}

// Evaluation related interfaces
export interface EvaluationTask {
  id: number
  task_name: string
  model_id: number
  model_name: string
  selected_dimensions: string[]
  eval_mode: 'full' | 'fast'
  gpu_config: string
  status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'
  progress: number
  mlflow_run_id?: string
  mlflow_experiment_id?: string
  results?: EvaluationResults
  overall_score?: number
  logs: string
  error_message?: string
  estimated_duration?: string
  created_at: string
  updated_at: string
  started_at?: string
  completed_at?: string
}

export interface EvaluationResults {
  overall_score: number
  dimension_scores: Record<string, number>
  detailed_results: Record<string, any>
}

export interface CreateEvaluationTaskRequest {
  task_name: string
  model_id: number
  model_name: string
  selected_dimensions: string[]
  eval_mode: 'full' | 'fast'
  gpu_config: string
}

export interface EvaluationDimension {
  dimension_id: string
  name: string
  category: string
  dataset: string
  description?: string
}

// GPU Worker related interfaces
export interface GPUInfo {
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
}

export interface WorkerResources {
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

export interface WorkerNode {
  id: number
  node_name: string
  host_ip: string
  port: number
  gpu_count: number
  gpus_info: GPUInfo[]
  resources_info: WorkerResources
  status: 'online' | 'offline' | 'busy' | 'maintenance' | 'error'
  location?: string
  tags: string[]
  max_concurrent_tasks: number
  current_tasks: number
  version?: string
  metadata: Record<string, any>
  last_heartbeat?: string
  registered_at: string
  updated_at: string
}

export interface WorkerTask {
  task_id: number
  task_type: 'fusion' | 'merge' | 'fpo' | 'evaluation'
  task_name: string
  status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'
  created_at?: string
  started_at?: string
  completed_at?: string
  duration?: number
  progress: number
  error_message?: string
  result?: Record<string, any>
}

export interface RegisterWorkerRequest {
  node_name: string
  host_ip: string
  port: number
  gpu_info: Partial<GPUInfo>[]
  system_info: Partial<WorkerResources>
  version?: string
  location?: string
  tags?: string[]
  max_concurrent_tasks?: number
}

export interface WorkerHeartbeatRequest {
  node_name: string
  status: string
  current_tasks: number
  gpu_info: Partial<GPUInfo>[]
  system_resources: Partial<WorkerResources>
}

class ApiClient {
  private baseURL: string

  constructor(baseURL: string) {
    this.baseURL = baseURL
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const url = `${this.baseURL}${endpoint}`

    const config: RequestInit = {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        ...options.headers,
      },
    }

    try {
      const response = await fetch(url, config)

      if (!response.ok) {
        const error: ApiError = {
          message: `HTTP error! status: ${response.status}`,
          status: response.status,
        }
        throw error
      }

      const data = await response.json()
      return data as T
    } catch (error) {
      if (error && typeof error === 'object' && 'status' in error) {
        throw error
      }
      throw {
        message: error instanceof Error ? error.message : 'Network error',
        status: 0,
      } as ApiError
    }
  }

  async login(credentials: LoginRequest): Promise<LoginResponse> {
    return this.request<LoginResponse>('/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify(credentials),
    })
  }

  async register(data: RegisterRequest): Promise<RegisterResponse> {
    return this.request<RegisterResponse>('/v1/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  }

  // Model API methods
  async getModels(params?: ModelListParams): Promise<ApiResponse<ModelRecord[]>> {
    const queryParams = new URLSearchParams()
    if (params?.skip) queryParams.append('skip', params.skip.toString())
    if (params?.limit) queryParams.append('limit', params.limit.toString())
    if (params?.architecture) queryParams.append('architecture', params.architecture)
    if (params?.status) queryParams.append('status', params.status)
    if (params?.keyword) queryParams.append('keyword', params.keyword)

    const query = queryParams.toString()
    return this.request<ApiResponse<ModelRecord[]>>(`/models${query ? `?${query}` : ''}`)
  }

  async getModel(modelId: number): Promise<ApiResponse<ModelRecord>> {
    return this.request<ApiResponse<ModelRecord>>(`/models/${modelId}`)
  }

  async importFromHuggingFace(data: ImportHuggingFaceRequest): Promise<ApiResponse<{ id: number; name: string }>> {
    return this.request<ApiResponse<{ id: number; name: string }>>('/models/import/huggingface', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  }

  async importFromLocal(data: ImportLocalRequest): Promise<ApiResponse<{ id: number; name: string }>> {
    return this.request<ApiResponse<{ id: number; name: string }>>('/models/import/local', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  }

  async importFromPrivate(data: ImportPrivateRequest): Promise<ApiResponse<{ id: number; name: string }>> {
    return this.request<ApiResponse<{ id: number; name: string }>>('/models/import/private', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  }

  async updateModel(modelId: number, data: UpdateModelRequest): Promise<ApiResponse<{ id: number; name: string }>> {
    return this.request<ApiResponse<{ id: number; name: string }>>(`/models/${modelId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    })
  }

  async updateModelStatus(modelId: number, data: UpdateStatusRequest): Promise<ApiResponse<{ id: number; status: string }>> {
    return this.request<ApiResponse<{ id: number; status: string }>>(`/models/${modelId}/status`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    })
  }

  async deleteModel(modelId: number): Promise<ApiResponse<string>> {
    return this.request<ApiResponse<string>>(`/models/${modelId}`, {
      method: 'DELETE',
    })
  }

  async getModelStatistics(): Promise<ApiResponse<ModelStatistics>> {
    return this.request<ApiResponse<ModelStatistics>>('/models/statistics')
  }

  // Model Search API methods
  async searchModels(params: SearchModelParams): Promise<ApiResponse<SearchResults>> {
    const queryParams = new URLSearchParams()
    queryParams.append('q', params.q)
    if (params.limit) queryParams.append('limit', params.limit.toString())
    if (params.repositories) queryParams.append('repositories', params.repositories)
    if (params.task) queryParams.append('task', params.task)
    if (params.library) queryParams.append('library', params.library)

    const query = queryParams.toString()
    return this.request<ApiResponse<SearchResults>>(`/model-search/search${query ? `?${query}` : ''}`)
  }

  async getPopularModels(limit?: number): Promise<ApiResponse<SearchResults>> {
    const query = limit ? `?limit=${limit}` : ''
    return this.request<ApiResponse<SearchResults>>(`/model-search/popular${query}`)
  }

  async getModelDetails(repository: string, modelId: string): Promise<ApiResponse<RepositoryModel>> {
    const queryParams = new URLSearchParams()
    queryParams.append('repository', repository)
    queryParams.append('model_id', modelId)

    const query = queryParams.toString()
    return this.request<ApiResponse<RepositoryModel>>(`/model-search/details${query ? `?${query}` : ''}`)
  }

  async searchHuggingFaceModels(params: {
    q: string
    limit?: number
    sort?: string
    task?: string
    library?: string
  }): Promise<ApiResponse<RepositoryModel[]>> {
    const queryParams = new URLSearchParams()
    queryParams.append('q', params.q)
    if (params.limit) queryParams.append('limit', params.limit.toString())
    if (params.sort) queryParams.append('sort', params.sort)
    if (params.task) queryParams.append('task', params.task)
    if (params.library) queryParams.append('library', params.library)

    const query = queryParams.toString()
    return this.request<ApiResponse<RepositoryModel[]>>(`/model-search/huggingface/search${query ? `?${query}` : ''}`)
  }

  async searchModelScopeModels(params: {
    q: string
    limit?: number
    task?: string
  }): Promise<ApiResponse<RepositoryModel[]>> {
    const queryParams = new URLSearchParams()
    queryParams.append('q', params.q)
    if (params.limit) queryParams.append('limit', params.limit.toString())
    if (params.task) queryParams.append('task', params.task)

    const query = queryParams.toString()
    return this.request<ApiResponse<RepositoryModel[]>>(`/model-search/modelscope/search${query ? `?${query}` : ''}`)
  }

  async uploadModelFile(file: File, onProgress?: (progress: number) => void): Promise<string> {
    const formData = new FormData()
    formData.append('file', file)

    const xhr = new XMLHttpRequest()

    return new Promise((resolve, reject) => {
      xhr.upload.addEventListener('progress', (event) => {
        if (event.lengthComputable && onProgress) {
          const progress = Math.round((event.loaded / event.total) * 100)
          onProgress(progress)
        }
      })

      xhr.addEventListener('load', () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          try {
            const response = JSON.parse(xhr.responseText)
            resolve(response.data.filePath)
          } catch (error) {
            reject(new Error('Invalid response from server'))
          }
        } else {
          reject(new Error(`Upload failed with status ${xhr.status}`))
        }
      })

      xhr.addEventListener('error', () => {
        reject(new Error('Network error during upload'))
      })

      xhr.open('POST', `${this.baseURL}/models/upload`)
      xhr.send(formData)
    })
  }

  // Fusion API methods
  async getFusionTasks(status?: string): Promise<ApiResponse<FusionTask[]>> {
    const query = status ? `?status=${status}` : ''
    return this.request<ApiResponse<FusionTask[]>>(`/fusion/tasks${query}`)
  }

  async getFusionTask(taskId: number): Promise<ApiResponse<FusionTask>> {
    return this.request<ApiResponse<FusionTask>>(`/fusion/tasks/${taskId}`)
  }

  async createFusionTask(data: CreateFusionTaskRequest): Promise<ApiResponse<{ id: number; task_name: string; status: string }>> {
    return this.request<ApiResponse<{ id: number; task_name: string; status: string }>>('/fusion/tasks', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  }

  async startFusionTask(taskId: number): Promise<ApiResponse<{ id: number; task_name: string; status: string }>> {
    return this.request<ApiResponse<{ id: number; task_name: string; status: string }>>(`/fusion/tasks/${taskId}/start`, {
      method: 'POST',
    })
  }

  async cancelFusionTask(taskId: number): Promise<ApiResponse<{ id: number; task_name: string; status: string }>> {
    return this.request<ApiResponse<{ id: number; task_name: string; status: string }>>(`/fusion/tasks/${taskId}/cancel`, {
      method: 'POST',
    })
  }

  async deleteFusionTask(taskId: number): Promise<ApiResponse<string>> {
    return this.request<ApiResponse<string>>(`/fusion/tasks/${taskId}`, {
      method: 'DELETE',
    })
  }

  async getFusionTaskLogs(taskId: number): Promise<ApiResponse<{ logs: string }>> {
    return this.request<ApiResponse<{ logs: string }>>(`/fusion/tasks/${taskId}/logs`)
  }

  async getFusionTaskMetrics(taskId: number): Promise<ApiResponse<Record<string, any>>> {
    return this.request<ApiResponse<Record<string, any>>>(`/fusion/tasks/${taskId}/metrics`)
  }

  async updateFusionTaskProgress(taskId: number, progress: number, logs?: string): Promise<ApiResponse<{ id: number; progress: number }>> {
    return this.request<ApiResponse<{ id: number; progress: number }>>(`/fusion/tasks/${taskId}/progress`, {
      method: 'PATCH',
      body: JSON.stringify({ progress, logs }),
    })
  }

  async getDatasets(): Promise<ApiResponse<Dataset[]>> {
    return this.request<ApiResponse<Dataset[]>>('/fusion/datasets')
  }

  // Leaderboard API methods
  async getLeaderboard(params?: {
    sort_by?: string
    parameters?: string
    strategy?: string
    search?: string
    limit?: number
  }): Promise<ApiResponse<LeaderboardModel[]>> {
    const query = new URLSearchParams()
    if (params?.sort_by) query.append('sort_by', params.sort_by)
    if (params?.parameters) query.append('parameters', params.parameters)
    if (params?.strategy) query.append('strategy', params.strategy)
    if (params?.search) query.append('search', params.search)
    if (params?.limit) query.append('limit', params.limit.toString())

    const queryString = query.toString()
    return this.request<ApiResponse<LeaderboardModel[]>>(`/leaderboard/models${queryString ? '?' + queryString : ''}`)
  }

  async getLeaderboardModel(modelId: number): Promise<ApiResponse<LeaderboardModel>> {
    return this.request<ApiResponse<LeaderboardModel>>(`/leaderboard/models/${modelId}`)
  }

  async submitModelToLeaderboard(data: SubmitLeaderboardModelRequest): Promise<ApiResponse<{ id: number; name: string; overall_score: number }>> {
    return this.request<ApiResponse<{ id: number; name: string; overall_score: number }>>('/leaderboard/models', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  }

  async deleteLeaderboardModel(modelId: number): Promise<ApiResponse<null>> {
    return this.request<ApiResponse<null>>(`/leaderboard/models/${modelId}`, {
      method: 'DELETE',
    })
  }

  async updateLeaderboardModelScores(modelId: number, scores: Partial<ModelScores>): Promise<ApiResponse<{ id: number; overall_score: number }>> {
    return this.request<ApiResponse<{ id: number; overall_score: number }>>(`/leaderboard/models/${modelId}/scores`, {
      method: 'PATCH',
      body: JSON.stringify(scores),
    })
  }

  async getLeaderboardStats(): Promise<ApiResponse<LeaderboardStats>> {
    return this.request<ApiResponse<LeaderboardStats>>('/leaderboard/stats')
  }

  // InfiFPO API methods
  async getInfiFPOTasks(status?: string): Promise<ApiResponse<FPOTask[]>> {
    const query = status ? `?status=${status}` : ''
    return this.request<ApiResponse<FPOTask[]>>(`/infifpo/tasks${query}`)
  }

  async getInfiFPOTask(taskId: number): Promise<ApiResponse<FPOTask>> {
    return this.request<ApiResponse<FPOTask>>(`/infifpo/tasks/${taskId}`)
  }

  async createInfiFPOTask(data: CreateFPOTaskRequest): Promise<ApiResponse<{ id: number; task_name: string; status: string }>> {
    return this.request<ApiResponse<{ id: number; task_name: string; status: string }>>('/infifpo/tasks', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  }

  async startInfiFPOTask(taskId: number): Promise<ApiResponse<{ id: number; task_name: string; status: string }>> {
    return this.request<ApiResponse<{ id: number; task_name: string; status: string }>>(`/infifpo/tasks/${taskId}/start`, {
      method: 'POST',
    })
  }

  async cancelInfiFPOTask(taskId: number): Promise<ApiResponse<{ id: number; task_name: string; status: string }>> {
    return this.request<ApiResponse<{ id: number; task_name: string; status: string }>>(`/infifpo/tasks/${taskId}/cancel`, {
      method: 'POST',
    })
  }

  async deleteInfiFPOTask(taskId: number): Promise<ApiResponse<null>> {
    return this.request<ApiResponse<null>>(`/infifpo/tasks/${taskId}`, {
      method: 'DELETE',
    })
  }

  async getInfiFPOTaskLogs(taskId: number): Promise<ApiResponse<{ logs: string }>> {
    return this.request<ApiResponse<{ logs: string }>>(`/infifpo/tasks/${taskId}/logs`)
  }

  async getInfiFPOTaskMetrics(taskId: number): Promise<ApiResponse<Record<string, any>>> {
    return this.request<ApiResponse<Record<string, any>>>(`/infifpo/tasks/${taskId}/metrics`)
  }

  async updateInfiFPOTaskProgress(taskId: number, progress: number, logs?: string): Promise<ApiResponse<{ id: number; progress: number; status: string }>> {
    return this.request<ApiResponse<{ id: number; progress: number; status: string }>>(`/infifpo/tasks/${taskId}/progress`, {
      method: 'PATCH',
      body: JSON.stringify({ progress, logs }),
    })
  }

  async getPreferenceDatasets(): Promise<ApiResponse<PreferenceDataset[]>> {
    return this.request<ApiResponse<PreferenceDataset[]>>('/infifpo/datasets')
  }

  async getSFTModels(): Promise<ApiResponse<SFTModel[]>> {
    return this.request<ApiResponse<SFTModel[]>>('/infifpo/sft-models')
  }

  // MergeKit API methods
  async getMergeTasks(status?: string): Promise<ApiResponse<MergeTask[]>> {
    const query = status ? `?status=${status}` : ''
    return this.request<ApiResponse<MergeTask[]>>(`/mergekit/tasks${query}`)
  }

  async getMergeTask(taskId: number): Promise<ApiResponse<MergeTask>> {
    return this.request<ApiResponse<MergeTask>>(`/mergekit/tasks/${taskId}`)
  }

  async createMergeTask(data: CreateMergeTaskRequest): Promise<ApiResponse<{ id: number; task_name: string; status: string }>> {
    return this.request<ApiResponse<{ id: number; task_name: string; status: string }>>('/mergekit/tasks', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  }

  async startMergeTask(taskId: number, workerId?: number): Promise<ApiResponse<{ id: number; task_name: string; status: string }>> {
    return this.request<ApiResponse<{ id: number; task_name: string; status: string }>>(`/mergekit/tasks/${taskId}/start`, {
      method: 'POST',
      body: workerId ? JSON.stringify({ worker_id: workerId }) : undefined,
    })
  }

  async cancelMergeTask(taskId: number): Promise<ApiResponse<{ id: number; task_name: string; status: string }>> {
    return this.request<ApiResponse<{ id: number; task_name: string; status: string }>>(`/mergekit/tasks/${taskId}/cancel`, {
      method: 'POST',
    })
  }

  async deleteMergeTask(taskId: number): Promise<ApiResponse<null>> {
    return this.request<ApiResponse<null>>(`/mergekit/tasks/${taskId}`, {
      method: 'DELETE',
    })
  }

  async getMergeTaskLogs(taskId: number): Promise<ApiResponse<{ logs: string }>> {
    return this.request<ApiResponse<{ logs: string }>>(`/mergekit/tasks/${taskId}/logs`)
  }

  async updateMergeTaskProgress(taskId: number, progress: number, logs?: string): Promise<ApiResponse<{ id: number; progress: number; status: string }>> {
    return this.request<ApiResponse<{ id: number; progress: number; status: string }>>(`/mergekit/tasks/${taskId}/progress`, {
      method: 'PATCH',
      body: JSON.stringify({ progress, logs }),
    })
  }

  // Evaluation API methods
  async getEvaluationTasks(status?: string): Promise<ApiResponse<EvaluationTask[]>> {
    const query = status ? `?status=${status}` : ''
    return this.request<ApiResponse<EvaluationTask[]>>(`/evaluation/tasks${query}`)
  }

  async getEvaluationTask(taskId: number): Promise<ApiResponse<EvaluationTask>> {
    return this.request<ApiResponse<EvaluationTask>>(`/evaluation/tasks/${taskId}`)
  }

  async createEvaluationTask(data: CreateEvaluationTaskRequest): Promise<ApiResponse<{ id: number; task_name: string; status: string }>> {
    return this.request<ApiResponse<{ id: number; task_name: string; status: string }>>('/evaluation/tasks', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  }

  async startEvaluationTask(taskId: number): Promise<ApiResponse<{ id: number; task_name: string; status: string }>> {
    return this.request<ApiResponse<{ id: number; task_name: string; status: string }>>(`/evaluation/tasks/${taskId}/start`, {
      method: 'POST',
    })
  }

  async cancelEvaluationTask(taskId: number): Promise<ApiResponse<{ id: number; task_name: string; status: string }>> {
    return this.request<ApiResponse<{ id: number; task_name: string; status: string }>>(`/evaluation/tasks/${taskId}/cancel`, {
      method: 'POST',
    })
  }

  async deleteEvaluationTask(taskId: number): Promise<ApiResponse<null>> {
    return this.request<ApiResponse<null>>(`/evaluation/tasks/${taskId}`, {
      method: 'DELETE',
    })
  }

  async getEvaluationTaskLogs(taskId: number): Promise<ApiResponse<{ logs: string }>> {
    return this.request<ApiResponse<{ logs: string }>>(`/evaluation/tasks/${taskId}/logs`)
  }

  async updateEvaluationTaskProgress(taskId: number, progress: number, logs?: string): Promise<ApiResponse<{ id: number; progress: number; status: string }>> {
    return this.request<ApiResponse<{ id: number; progress: number; status: string }>>(`/evaluation/tasks/${taskId}/progress`, {
      method: 'PATCH',
      body: JSON.stringify({ progress, logs }),
    })
  }

  async getEvaluationDimensions(): Promise<ApiResponse<EvaluationDimension[]>> {
    return this.request<ApiResponse<EvaluationDimension[]>>('/evaluation/dimensions')
  }

  // GPU Worker API methods
  async getWorkerNodes(status?: string): Promise<ApiResponse<WorkerNode[]>> {
    const query = status ? `?status=${status}` : ''
    return this.request<ApiResponse<WorkerNode[]>>(`/workers${query}`)
  }

  async getWorkerNode(nodeId: number): Promise<ApiResponse<WorkerNode>> {
    return this.request<ApiResponse<WorkerNode>>(`/workers/${nodeId}`)
  }

  async registerWorker(data: RegisterWorkerRequest): Promise<ApiResponse<{ id: number; node_name: string }>> {
    return this.request<ApiResponse<{ id: number; node_name: string }>>('/workers/register', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  }

  async updateWorkerHeartbeat(nodeId: number, data: WorkerHeartbeatRequest): Promise<ApiResponse<{ id: number; status: string }>> {
    return this.request<ApiResponse<{ id: number; status: string }>>(`/workers/${nodeId}/heartbeat`, {
      method: 'POST',
      body: JSON.stringify(data),
    })
  }

  async updateWorkerStatus(nodeId: number, status: string): Promise<ApiResponse<{ id: number; status: string }>> {
    return this.request<ApiResponse<{ id: number; status: string }>>(`/workers/${nodeId}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    })
  }

  async deleteWorker(nodeId: number): Promise<ApiResponse<null>> {
    return this.request<ApiResponse<null>>(`/workers/${nodeId}`, {
      method: 'DELETE',
    })
  }

  async getWorkerStats(): Promise<ApiResponse<{ total: number; online: number; busy: number; offline: number; total_gpus: number; available_gpus: number }>> {
    return this.request<ApiResponse<{ total: number; online: number; busy: number; offline: number; total_gpus: number; available_gpus: number }>>('/workers/stats')
  }

  async getWorkerTaskHistory(workerId: number, limit?: number): Promise<ApiResponse<WorkerTask[]>> {
    const query = limit ? `?limit=${limit}` : ''
    return this.request<ApiResponse<WorkerTask[]>>(`/workers/${workerId}/tasks/history${query}`)
  }
}

export const apiClient = new ApiClient(API_BASE_URL)
