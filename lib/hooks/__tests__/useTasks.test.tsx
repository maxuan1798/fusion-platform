import { renderHook, waitFor } from '@testing-library/react';
import { useTasks } from '../useTasks';
import { TaskStatus } from '@/lib/types';

// Mock the API
jest.mock('@/lib/api', () => ({
  api: {
    tasks: {
      getTasks: jest.fn(),
      getTaskStatistics: jest.fn(),
      createFusionTask: jest.fn(),
      cancelTask: jest.fn(),
      deleteTask: jest.fn(),
      retryTask: jest.fn(),
    },
  },
}));

describe('useTasks', () => {
  const mockGetTasks = jest.requireMock('@/lib/api').api.tasks.getTasks;
  const mockGetTaskStatistics = jest.requireMock('@/lib/api').api.tasks.getTaskStatistics;
  const mockCreateFusionTask = jest.requireMock('@/lib/api').api.tasks.createFusionTask;
  const mockCancelTask = jest.requireMock('@/lib/api').api.tasks.cancelTask;
  const mockDeleteTask = jest.requireMock('@/lib/api').api.tasks.deleteTask;
  const mockRetryTask = jest.requireMock('@/lib/api').api.tasks.retryTask;

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('fetches tasks and statistics on mount', async () => {
    const mockTasksResponse = {
      success: true,
      data: [
        {
          id: 1,
          task_name: 'Test Fusion Task',
          status: TaskStatus.PENDING,
          progress: 0,
          created_at: '2024-01-01T00:00:00Z',
          updated_at: '2024-01-01T00:00:00Z',
          started_at: null,
          completed_at: null,
          error_message: null,
          logs: '',
        },
      ],
    };

    const mockStatisticsResponse = {
      success: true,
      data: {
        total: 1,
        by_status: {
          [TaskStatus.PENDING]: 1,
          [TaskStatus.RUNNING]: 0,
          [TaskStatus.COMPLETED]: 0,
          [TaskStatus.FAILED]: 0,
          [TaskStatus.CANCELLED]: 0,
        },
        running_count: 0,
        pending_count: 1,
      },
    };

    mockGetTasks.mockResolvedValue(mockTasksResponse);
    mockGetTaskStatistics.mockResolvedValue(mockStatisticsResponse);

    const { result } = renderHook(() => useTasks());

    // Initial state
    expect(result.current.loading).toBe(true);
    expect(result.current.tasks).toEqual([]);
    expect(result.current.statistics).toBe(null);

    // Wait for data to load
    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    expect(result.current.tasks).toEqual(mockTasksResponse.data);
    expect(result.current.statistics).toEqual(mockStatisticsResponse.data);
    expect(mockGetTasks).toHaveBeenCalledTimes(1);
    expect(mockGetTaskStatistics).toHaveBeenCalledTimes(1);
  });

  it('handles API errors gracefully', async () => {
    mockGetTasks.mockResolvedValue({
      success: false,
      message: 'Failed to fetch tasks',
    });
    mockGetTaskStatistics.mockResolvedValue({
      success: false,
      message: 'Failed to fetch statistics',
    });

    const { result } = renderHook(() => useTasks());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    expect(result.current.error).toBe('Failed to fetch tasks');
    expect(result.current.tasks).toEqual([]);
    expect(result.current.statistics).toBe(null);
  });

  it('handles network errors', async () => {
    mockGetTasks.mockRejectedValue(new Error('Network error'));

    const { result } = renderHook(() => useTasks());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    expect(result.current.error).toBe('Network error');
    expect(result.current.tasks).toEqual([]);
  });

  it('refetches data when refetch is called', async () => {
    const mockTasksResponse = {
      success: true,
      data: [],
    };

    const mockStatisticsResponse = {
      success: true,
      data: {
        total: 0,
        by_status: {
          [TaskStatus.PENDING]: 0,
          [TaskStatus.RUNNING]: 0,
          [TaskStatus.COMPLETED]: 0,
          [TaskStatus.FAILED]: 0,
          [TaskStatus.CANCELLED]: 0,
        },
        running_count: 0,
        pending_count: 0,
      },
    };

    mockGetTasks.mockResolvedValue(mockTasksResponse);
    mockGetTaskStatistics.mockResolvedValue(mockStatisticsResponse);

    const { result } = renderHook(() => useTasks());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    // Call refetch
    result.current.refetch();

    expect(result.current.loading).toBe(true);

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    expect(mockGetTasks).toHaveBeenCalledTimes(2);
    expect(mockGetTaskStatistics).toHaveBeenCalledTimes(2);
  });

  it('creates a fusion task successfully', async () => {
    const mockCreateResponse = {
      success: true,
      message: 'Fusion task created successfully',
    };

    mockCreateFusionTask.mockResolvedValue(mockCreateResponse);
    mockGetTasks.mockResolvedValue({ success: true, data: [] });
    mockGetTaskStatistics.mockResolvedValue({
      success: true,
      data: {
        total: 0,
        by_status: {},
        running_count: 0,
        pending_count: 0,
      },
    });

    const { result } = renderHook(() => useTasks());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    const taskData = {
      pivot_model_id: 1,
      source_models: [
        {
          model_id: 2,
          model_name: 'Source Model',
          domain: 'general',
          weight: 0.5,
        },
      ],
      fusion_strategy: 'unified',
      dataset_id: 'dataset-1',
      dataset_name: 'Test Dataset',
      parameters: {
        learning_rate: 0.001,
        epochs: 10,
        batch_size: 32,
        gradient_accumulation_steps: 1,
        sample_ratio: 1.0,
        max_length: 2048,
        top_k: 50,
        logits_normalize: true,
        offline_teacher: false,
        temperature: 1.0,
        distill_weight: 0.5,
      },
      gpu_config: 'single-gpu',
    };

    await expect(result.current.createFusionTask(taskData)).resolves.not.toThrow();

    expect(mockCreateFusionTask).toHaveBeenCalledWith(taskData);
    expect(mockGetTasks).toHaveBeenCalledTimes(2); // Initial + after create
    expect(mockGetTaskStatistics).toHaveBeenCalledTimes(2);
  });

  it('handles fusion task creation failure', async () => {
    const mockCreateResponse = {
      success: false,
      message: 'Failed to create fusion task',
    };

    mockCreateFusionTask.mockResolvedValue(mockCreateResponse);
    mockGetTasks.mockResolvedValue({ success: true, data: [] });

    const { result } = renderHook(() => useTasks());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    const taskData = {
      pivot_model_id: 1,
      source_models: [],
      fusion_strategy: 'unified',
      dataset_id: 'dataset-1',
      dataset_name: 'Test Dataset',
      parameters: {},
      gpu_config: 'single-gpu',
    };

    await expect(result.current.createFusionTask(taskData)).rejects.toThrow('Failed to create fusion task');
  });

  it('cancels a task successfully', async () => {
    const mockCancelResponse = {
      success: true,
      message: 'Task cancelled successfully',
    };

    mockCancelTask.mockResolvedValue(mockCancelResponse);
    mockGetTasks.mockResolvedValue({ success: true, data: [] });
    mockGetTaskStatistics.mockResolvedValue({
      success: true,
      data: {
        total: 0,
        by_status: {},
        running_count: 0,
        pending_count: 0,
      },
    });

    const { result } = renderHook(() => useTasks());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    await expect(result.current.cancelTask(1)).resolves.not.toThrow();

    expect(mockCancelTask).toHaveBeenCalledWith(1);
    expect(mockGetTasks).toHaveBeenCalledTimes(2); // Initial + after cancel
    expect(mockGetTaskStatistics).toHaveBeenCalledTimes(2);
  });

  it('deletes a task successfully', async () => {
    const mockDeleteResponse = {
      success: true,
      message: 'Task deleted successfully',
    };

    mockDeleteTask.mockResolvedValue(mockDeleteResponse);
    mockGetTasks.mockResolvedValue({ success: true, data: [] });
    mockGetTaskStatistics.mockResolvedValue({
      success: true,
      data: {
        total: 0,
        by_status: {},
        running_count: 0,
        pending_count: 0,
      },
    });

    const { result } = renderHook(() => useTasks());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    await expect(result.current.deleteTask(1)).resolves.not.toThrow();

    expect(mockDeleteTask).toHaveBeenCalledWith(1);
    expect(mockGetTasks).toHaveBeenCalledTimes(2); // Initial + after delete
    expect(mockGetTaskStatistics).toHaveBeenCalledTimes(2);
  });

  it('retries a task successfully', async () => {
    const mockRetryResponse = {
      success: true,
      message: 'Task retried successfully',
    };

    mockRetryTask.mockResolvedValue(mockRetryResponse);
    mockGetTasks.mockResolvedValue({ success: true, data: [] });
    mockGetTaskStatistics.mockResolvedValue({
      success: true,
      data: {
        total: 0,
        by_status: {},
        running_count: 0,
        pending_count: 0,
      },
    });

    const { result } = renderHook(() => useTasks());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    await expect(result.current.retryTask(1)).resolves.not.toThrow();

    expect(mockRetryTask).toHaveBeenCalledWith(1);
    expect(mockGetTasks).toHaveBeenCalledTimes(2); // Initial + after retry
    expect(mockGetTaskStatistics).toHaveBeenCalledTimes(2);
  });

  it('accepts parameters for filtering', async () => {
    const mockTasksResponse = {
      success: true,
      data: [],
    };

    mockGetTasks.mockResolvedValue(mockTasksResponse);
    mockGetTaskStatistics.mockResolvedValue({
      success: true,
      data: {
        total: 0,
        by_status: {},
        running_count: 0,
        pending_count: 0,
      },
    });

    const params = {
      status: TaskStatus.RUNNING,
      page: 1,
      pageSize: 20,
    };

    renderHook(() => useTasks(params));

    await waitFor(() => {
      expect(mockGetTasks).toHaveBeenCalledWith(params);
    });
  });
});