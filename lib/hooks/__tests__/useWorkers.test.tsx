import { renderHook, waitFor } from '@testing-library/react';
import { useWorkers } from '../useWorkers';
import { WorkerStatus } from '@/lib/types';

// Mock the API
jest.mock('@/lib/api', () => ({
  api: {
    workers: {
      getWorkers: jest.fn(),
      getWorkerStatistics: jest.fn(),
      registerWorker: jest.fn(),
      updateWorkerStatus: jest.fn(),
      deleteWorker: jest.fn(),
    },
  },
}));

describe('useWorkers', () => {
  const mockGetWorkers = jest.requireMock('@/lib/api').api.workers.getWorkers;
  const mockGetWorkerStatistics = jest.requireMock('@/lib/api').api.workers.getWorkerStatistics;
  const mockRegisterWorker = jest.requireMock('@/lib/api').api.workers.registerWorker;
  const mockUpdateWorkerStatus = jest.requireMock('@/lib/api').api.workers.updateWorkerStatus;
  const mockDeleteWorker = jest.requireMock('@/lib/api').api.workers.deleteWorker;

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('fetches workers and statistics on mount', async () => {
    const mockWorkersResponse = {
      success: true,
      data: [
        {
          id: 1,
          node_name: 'Test Worker',
          host_ip: '192.168.1.100',
          port: 8080,
          gpu_count: 2,
          gpus_info: [
            {
              gpu_id: 0,
              gpu_name: 'NVIDIA RTX 4090',
              gpu_uuid: 'uuid-1',
              total_memory: 24576,
              used_memory: 1024,
              free_memory: 23552,
              temperature: 65,
              utilization: 10,
              power_usage: 150,
              status: 'available',
            },
          ],
          resources_info: {
            cpu_count: 16,
            cpu_usage: 25,
            total_memory: 64000,
            used_memory: 16000,
            free_memory: 48000,
            disk_total: 1000000,
            disk_used: 200000,
            disk_free: 800000,
            network_sent: 1024,
            network_recv: 2048,
          },
          status: WorkerStatus.ONLINE,
          location: 'Data Center A',
          tags: ['high-performance', 'gpu'],
          max_concurrent_tasks: 4,
          current_tasks: 1,
          version: '1.0.0',
          metadata: {},
          last_heartbeat: '2024-01-01T00:00:00Z',
          registered_at: '2024-01-01T00:00:00Z',
          updated_at: '2024-01-01T00:00:00Z',
        },
      ],
    };

    const mockStatisticsResponse = {
      success: true,
      data: {
        total: 1,
        by_status: {
          [WorkerStatus.ONLINE]: 1,
          [WorkerStatus.OFFLINE]: 0,
          [WorkerStatus.BUSY]: 0,
          [WorkerStatus.MAINTENANCE]: 0,
          [WorkerStatus.ERROR]: 0,
        },
        available_count: 1,
        busy_count: 0,
        offline_count: 0,
      },
    };

    mockGetWorkers.mockResolvedValue(mockWorkersResponse);
    mockGetWorkerStatistics.mockResolvedValue(mockStatisticsResponse);

    const { result } = renderHook(() => useWorkers());

    // Initial state
    expect(result.current.loading).toBe(true);
    expect(result.current.workers).toEqual([]);
    expect(result.current.statistics).toBe(null);

    // Wait for data to load
    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    expect(result.current.workers).toEqual(mockWorkersResponse.data);
    expect(result.current.statistics).toEqual(mockStatisticsResponse.data);
    expect(mockGetWorkers).toHaveBeenCalledTimes(1);
    expect(mockGetWorkerStatistics).toHaveBeenCalledTimes(1);
  });

  it('handles API errors gracefully', async () => {
    mockGetWorkers.mockResolvedValue({
      success: false,
      message: 'Failed to fetch workers',
    });
    mockGetWorkerStatistics.mockResolvedValue({
      success: false,
      message: 'Failed to fetch statistics',
    });

    const { result } = renderHook(() => useWorkers());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    expect(result.current.error).toBe('Failed to fetch workers');
    expect(result.current.workers).toEqual([]);
    expect(result.current.statistics).toBe(null);
  });

  it('handles network errors', async () => {
    mockGetWorkers.mockRejectedValue(new Error('Network error'));

    const { result } = renderHook(() => useWorkers());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    expect(result.current.error).toBe('Network error');
    expect(result.current.workers).toEqual([]);
  });

  it('refetches data when refetch is called', async () => {
    const mockWorkersResponse = {
      success: true,
      data: [],
    };

    const mockStatisticsResponse = {
      success: true,
      data: {
        total: 0,
        by_status: {
          [WorkerStatus.ONLINE]: 0,
          [WorkerStatus.OFFLINE]: 0,
          [WorkerStatus.BUSY]: 0,
          [WorkerStatus.MAINTENANCE]: 0,
          [WorkerStatus.ERROR]: 0,
        },
        available_count: 0,
        busy_count: 0,
        offline_count: 0,
      },
    };

    mockGetWorkers.mockResolvedValue(mockWorkersResponse);
    mockGetWorkerStatistics.mockResolvedValue(mockStatisticsResponse);

    const { result } = renderHook(() => useWorkers());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    // Call refetch
    result.current.refetch();

    expect(result.current.loading).toBe(true);

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    expect(mockGetWorkers).toHaveBeenCalledTimes(2);
    expect(mockGetWorkerStatistics).toHaveBeenCalledTimes(2);
  });

  it('registers a worker successfully', async () => {
    const mockRegisterResponse = {
      success: true,
      message: 'Worker registered successfully',
    };

    mockRegisterWorker.mockResolvedValue(mockRegisterResponse);
    mockGetWorkers.mockResolvedValue({ success: true, data: [] });
    mockGetWorkerStatistics.mockResolvedValue({
      success: true,
      data: {
        total: 0,
        by_status: {},
        available_count: 0,
        busy_count: 0,
        offline_count: 0,
      },
    });

    const { result } = renderHook(() => useWorkers());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    const workerData = {
      node_name: 'New Worker',
      host_ip: '192.168.1.101',
      port: 8081,
      gpu_count: 1,
      gpus_info: [
        {
          gpu_id: 0,
          gpu_name: 'NVIDIA RTX 3080',
          gpu_uuid: 'uuid-2',
          total_memory: 10240,
          used_memory: 0,
          free_memory: 10240,
          temperature: 45,
          utilization: 0,
          power_usage: 0,
          status: 'available',
        },
      ],
      resources_info: {
        cpu_count: 8,
        cpu_usage: 15,
        total_memory: 32000,
        used_memory: 8000,
        free_memory: 24000,
        disk_total: 500000,
        disk_used: 100000,
        disk_free: 400000,
        network_sent: 512,
        network_recv: 1024,
      },
      location: 'Office B',
      tags: ['medium-performance'],
      max_concurrent_tasks: 2,
      version: '1.0.0',
      metadata: {},
    };

    await expect(result.current.registerWorker(workerData)).resolves.not.toThrow();

    expect(mockRegisterWorker).toHaveBeenCalledWith(workerData);
    expect(mockGetWorkers).toHaveBeenCalledTimes(2); // Initial + after register
    expect(mockGetWorkerStatistics).toHaveBeenCalledTimes(2);
  });

  it('handles worker registration failure', async () => {
    const mockRegisterResponse = {
      success: false,
      message: 'Failed to register worker',
    };

    mockRegisterWorker.mockResolvedValue(mockRegisterResponse);
    mockGetWorkers.mockResolvedValue({ success: true, data: [] });

    const { result } = renderHook(() => useWorkers());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    const workerData = {
      node_name: 'New Worker',
      host_ip: '192.168.1.101',
      port: 8081,
      gpu_count: 1,
      gpus_info: [],
      resources_info: {
        cpu_count: 8,
        cpu_usage: 15,
        total_memory: 32000,
        used_memory: 8000,
        free_memory: 24000,
        disk_total: 500000,
        disk_used: 100000,
        disk_free: 400000,
        network_sent: 512,
        network_recv: 1024,
      },
    };

    await expect(result.current.registerWorker(workerData)).rejects.toThrow('Failed to register worker');
  });

  it('updates worker status successfully', async () => {
    const mockUpdateResponse = {
      success: true,
      message: 'Worker status updated successfully',
    };

    mockUpdateWorkerStatus.mockResolvedValue(mockUpdateResponse);
    mockGetWorkers.mockResolvedValue({ success: true, data: [] });
    mockGetWorkerStatistics.mockResolvedValue({
      success: true,
      data: {
        total: 0,
        by_status: {},
        available_count: 0,
        busy_count: 0,
        offline_count: 0,
      },
    });

    const { result } = renderHook(() => useWorkers());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    await expect(result.current.updateWorkerStatus(1, WorkerStatus.MAINTENANCE)).resolves.not.toThrow();

    expect(mockUpdateWorkerStatus).toHaveBeenCalledWith(1, WorkerStatus.MAINTENANCE);
    expect(mockGetWorkers).toHaveBeenCalledTimes(2); // Initial + after update
    expect(mockGetWorkerStatistics).toHaveBeenCalledTimes(2);
  });

  it('deletes a worker successfully', async () => {
    const mockDeleteResponse = {
      success: true,
      message: 'Worker deleted successfully',
    };

    mockDeleteWorker.mockResolvedValue(mockDeleteResponse);
    mockGetWorkers.mockResolvedValue({ success: true, data: [] });
    mockGetWorkerStatistics.mockResolvedValue({
      success: true,
      data: {
        total: 0,
        by_status: {},
        available_count: 0,
        busy_count: 0,
        offline_count: 0,
      },
    });

    const { result } = renderHook(() => useWorkers());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    await expect(result.current.deleteWorker(1)).resolves.not.toThrow();

    expect(mockDeleteWorker).toHaveBeenCalledWith(1);
    expect(mockGetWorkers).toHaveBeenCalledTimes(2); // Initial + after delete
    expect(mockGetWorkerStatistics).toHaveBeenCalledTimes(2);
  });

  it('accepts parameters for filtering', async () => {
    const mockWorkersResponse = {
      success: true,
      data: [],
    };

    mockGetWorkers.mockResolvedValue(mockWorkersResponse);
    mockGetWorkerStatistics.mockResolvedValue({
      success: true,
      data: {
        total: 0,
        by_status: {},
        available_count: 0,
        busy_count: 0,
        offline_count: 0,
      },
    });

    const params = {
      status: WorkerStatus.ONLINE,
      page: 1,
      pageSize: 10,
    };

    renderHook(() => useWorkers(params));

    await waitFor(() => {
      expect(mockGetWorkers).toHaveBeenCalledWith(params);
    });
  });
});