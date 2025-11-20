/**
 * 前端类型定义
 * 集中管理所有TypeScript类型和接口
 */

// 基础响应类型
export interface ApiResponse<T = any> {
  success: boolean
  message: string
  data: T
}

export interface ApiError {
  message: string
  status: number
}

// 分页参数
export interface PaginationParams {
  page?: number
  pageSize?: number
  skip?: number
  limit?: number
}

// 排序参数
export interface SortParams {
  sortBy?: string
  sortOrder?: 'asc' | 'desc'
}

// 过滤参数
export interface FilterParams {
  [key: string]: string | number | boolean | undefined
}

// 通用查询参数
export interface QueryParams extends PaginationParams, SortParams, FilterParams {
  keyword?: string
}

// 枚举类型
export enum ModelStatus {
  READY = 'ready',
  IMPORTING = 'importing',
  ERROR = 'error'
}

export enum ModelSource {
  HUGGING_FACE = 'Hugging Face',
  LOCAL_UPLOAD = '本地上传',
  PRIVATE_REPO = '私有仓库'
}

export enum ModelArchitecture {
  QWEN = 'Qwen',
  LLAMA = 'Llama',
  MISTRAL = 'Mistral',
  PHI = 'Phi',
  OTHER = 'Other'
}

export enum TaskStatus {
  PENDING = 'pending',
  RUNNING = 'running',
  COMPLETED = 'completed',
  FAILED = 'failed',
  CANCELLED = 'cancelled'
}

export enum WorkerStatus {
  ONLINE = 'online',
  OFFLINE = 'offline',
  BUSY = 'busy',
  MAINTENANCE = 'maintenance',
  ERROR = 'error'
}

// 模型相关类型
export interface ModelRecord {
  key: string
  id: number
  name: string
  architecture: ModelArchitecture
  parameters: string
  source: ModelSource
  status: ModelStatus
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

export interface ModelListParams extends QueryParams {
  architecture?: ModelArchitecture
  status?: ModelStatus
}

export interface ModelStatistics {
  total: number
  by_architecture: Record<ModelArchitecture, number>
  by_status: Record<ModelStatus, number>
}

// 任务相关类型
export interface BaseTask {
  id: number
  task_name: string
  status: TaskStatus
  progress: number
  created_at: string
  updated_at: string
  started_at?: string
  completed_at?: string
  error_message?: string
  logs: string
}

export interface FusionTask extends BaseTask {
  pivot_model_id: number
  pivot_model_name: string
  source_models: SourceModelConfig[]
  fusion_strategy: 'unified' | 'pairwise'
  dataset_id: string
  dataset_name: string
  parameters: FusionParameters
  mlflow_run_id?: string
  mlflow_experiment_id?: string
  output_model_path?: string
  metrics: Record<string, any>
  gpu_config: string
  estimated_duration: string
  storage_required: string
}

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

// 工作节点相关类型
export interface WorkerNode {
  id: number
  node_name: string
  host_ip: string
  port: number
  gpu_count: number
  gpus_info: GPUInfo[]
  resources_info: WorkerResources
  status: WorkerStatus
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

// 表单相关类型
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

// UI状态类型
export interface LoadingState {
  isLoading: boolean
  error: string | null
}

export interface TableState<T> extends LoadingState {
  data: T[]
  total: number
  pagination: {
    current: number
    pageSize: number
    total: number
  }
}

// 组件Props类型
export interface ModalProps {
  open: boolean
  onCancel: () => void
  onSuccess?: () => void
}

export interface FormModalProps<T> extends ModalProps {
  initialValues?: Partial<T>
  onSubmit: (values: T) => Promise<void>
}

// Hook返回类型
export interface UseQueryResult<T> extends LoadingState {
  data: T | null
  refetch: () => void
}

export interface UseMutationResult<T, V> extends LoadingState {
  mutate: (variables: V) => Promise<T>
  reset: () => void
}

// 通用工具类型
export type Optional<T, K extends keyof T> = Omit<T, K> & Partial<Pick<T, K>>
export type RequiredKeys<T, K extends keyof T> = T & Required<Pick<T, K>>
export type DeepPartial<T> = {
  [P in keyof T]?: T[P] extends object ? DeepPartial<T[P]> : T[P]
}

// 表单相关类型
export interface FormFieldError {
  name: string
  errors: string[]
}

export interface FormValidationResult {
  isValid: boolean
  errors: FormFieldError[]
}

// API请求参数类型
export interface CreateModelRequest {
  name: string
  architecture: ModelArchitecture
  parameters: string
  source: ModelSource
  repoUrl?: string
  filePath?: string
  privateUrl?: string
  accessToken?: string
  alias?: string
  description?: string
  tags?: string[]
}

export interface UpdateModelRequest extends Partial<CreateModelRequest> {
  id: number
}

// 任务参数类型
export interface CreateFusionTaskRequest {
  pivot_model_id: number
  source_models: SourceModelConfig[]
  fusion_strategy: 'unified' | 'pairwise'
  dataset_id: string
  dataset_name: string
  parameters: FusionParameters
  gpu_config: string
}

// 工作节点参数类型
export interface RegisterWorkerRequest {
  node_name: string
  host_ip: string
  port: number
  gpu_count: number
  gpus_info: GPUInfo[]
  resources_info: WorkerResources
  location?: string
  tags?: string[]
  max_concurrent_tasks?: number
  version?: string
  metadata?: Record<string, any>
}

// 文件上传类型
export interface FileUploadProgress {
  file: File
  progress: number
  status: 'uploading' | 'success' | 'error'
  error?: string
}

// 搜索相关类型
export interface SearchResult<T> {
  items: T[]
  total: number
  page: number
  pageSize: number
  hasMore: boolean
}

// 图表数据相关类型
export interface ChartDataPoint {
  label: string
  value: number
  color?: string
}

export interface TimeSeriesDataPoint {
  timestamp: string
  value: number
}

// 系统配置类型
export interface SystemConfig {
  theme: 'light' | 'dark' | 'auto'
  language: 'zh-CN' | 'en-US'
  autoRefresh: boolean
  refreshInterval: number
  notifications: {
    email: boolean
    push: boolean
    taskCompletion: boolean
    errorAlerts: boolean
  }
}

// 权限相关类型
export interface UserPermission {
  canRead: boolean
  canWrite: boolean
  canDelete: boolean
  canExecute: boolean
}

export interface Role {
  id: number
  name: string
  permissions: {
    models: UserPermission
    tasks: UserPermission
    workers: UserPermission
    system: UserPermission
  }
}