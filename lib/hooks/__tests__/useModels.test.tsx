import { renderHook, waitFor } from '@testing-library/react';
import { useModels } from '../useModels';

// Mock the API
jest.mock('@/lib/api', () => ({
  api: {
    models: {
      getModels: jest.fn(),
      getModelStatistics: jest.fn(),
      createModel: jest.fn(),
      updateModel: jest.fn(),
      deleteModel: jest.fn(),
    },
  },
}));

describe('useModels', () => {
  const mockGetModels = jest.requireMock('@/lib/api').api.models.getModels;
  const mockGetModelStatistics = jest.requireMock('@/lib/api').api.models.getModelStatistics;
  const mockCreateModel = jest.requireMock('@/lib/api').api.models.createModel;
  const mockUpdateModel = jest.requireMock('@/lib/api').api.models.updateModel;
  const mockDeleteModel = jest.requireMock('@/lib/api').api.models.deleteModel;

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('fetches models and statistics on mount', async () => {
    const mockModelsResponse = {
      success: true,
      data: [
        {
          key: '1',
          id: 1,
          name: 'Test Model',
          architecture: 'Qwen',
          parameters: '7B',
          source: 'Hugging Face',
          status: 'ready',
          size: 14000000000,
          sizeDisplay: '14GB',
          repoUrl: 'https://huggingface.co/test/model',
          version: '1.0',
          alias: 'test-model',
          privateUrl: null,
          filePath: null,
          description: 'Test model description',
          tags: ['chat', 'chinese'],
          createdAt: '2024-01-01T00:00:00Z',
          updatedAt: '2024-01-01T00:00:00Z',
        },
      ],
    };

    const mockStatisticsResponse = {
      success: true,
      data: {
        total: 1,
        by_architecture: { Qwen: 1, Llama: 0, Mistral: 0, Phi: 0, Other: 0 },
        by_status: { ready: 1, importing: 0, error: 0 },
      },
    };

    mockGetModels.mockResolvedValue(mockModelsResponse);
    mockGetModelStatistics.mockResolvedValue(mockStatisticsResponse);

    const { result } = renderHook(() => useModels());

    // Initial state
    expect(result.current.loading).toBe(true);
    expect(result.current.models).toEqual([]);
    expect(result.current.statistics).toBe(null);

    // Wait for data to load
    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    expect(result.current.models).toEqual(mockModelsResponse.data);
    expect(result.current.statistics).toEqual(mockStatisticsResponse.data);
    expect(mockGetModels).toHaveBeenCalledTimes(1);
    expect(mockGetModelStatistics).toHaveBeenCalledTimes(1);
  });

  it('handles API errors gracefully', async () => {
    mockGetModels.mockResolvedValue({
      success: false,
      message: 'Failed to fetch models',
    });
    mockGetModelStatistics.mockResolvedValue({
      success: false,
      message: 'Failed to fetch statistics',
    });

    const { result } = renderHook(() => useModels());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    expect(result.current.error).toBe('Failed to fetch models');
    expect(result.current.models).toEqual([]);
    expect(result.current.statistics).toBe(null);
  });

  it('handles network errors', async () => {
    mockGetModels.mockRejectedValue(new Error('Network error'));

    const { result } = renderHook(() => useModels());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    expect(result.current.error).toBe('Network error');
    expect(result.current.models).toEqual([]);
  });

  it('refetches data when refetch is called', async () => {
    const mockModelsResponse = {
      success: true,
      data: [],
    };

    const mockStatisticsResponse = {
      success: true,
      data: {
        total: 0,
        by_architecture: { Qwen: 0, Llama: 0, Mistral: 0, Phi: 0, Other: 0 },
        by_status: { ready: 0, importing: 0, error: 0 },
      },
    };

    mockGetModels.mockResolvedValue(mockModelsResponse);
    mockGetModelStatistics.mockResolvedValue(mockStatisticsResponse);

    const { result } = renderHook(() => useModels());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    // Call refetch
    result.current.refetch();

    expect(result.current.loading).toBe(true);

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    expect(mockGetModels).toHaveBeenCalledTimes(2);
    expect(mockGetModelStatistics).toHaveBeenCalledTimes(2);
  });

  it('creates a model successfully', async () => {
    const mockCreateResponse = {
      success: true,
      message: 'Model created successfully',
    };

    mockCreateModel.mockResolvedValue(mockCreateResponse);
    mockGetModels.mockResolvedValue({ success: true, data: [] });
    mockGetModelStatistics.mockResolvedValue({
      success: true,
      data: { total: 0, by_architecture: {}, by_status: {} },
    });

    const { result } = renderHook(() => useModels());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    const newModel = {
      name: 'New Model',
      architecture: 'Qwen',
      parameters: '7B',
      source: 'Hugging Face',
    };

    await expect(result.current.createModel(newModel)).resolves.not.toThrow();

    expect(mockCreateModel).toHaveBeenCalledWith(newModel);
    expect(mockGetModels).toHaveBeenCalledTimes(2); // Initial + after create
    expect(mockGetModelStatistics).toHaveBeenCalledTimes(2);
  });

  it('handles model creation failure', async () => {
    const mockCreateResponse = {
      success: false,
      message: 'Failed to create model',
    };

    mockCreateModel.mockResolvedValue(mockCreateResponse);
    mockGetModels.mockResolvedValue({ success: true, data: [] });

    const { result } = renderHook(() => useModels());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    const newModel = {
      name: 'New Model',
      architecture: 'Qwen',
      parameters: '7B',
      source: 'Hugging Face',
    };

    await expect(result.current.createModel(newModel)).rejects.toThrow('Failed to create model');
  });

  it('updates a model successfully', async () => {
    const mockUpdateResponse = {
      success: true,
      message: 'Model updated successfully',
    };

    mockUpdateModel.mockResolvedValue(mockUpdateResponse);
    mockGetModels.mockResolvedValue({ success: true, data: [] });

    const { result } = renderHook(() => useModels());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    const updatedModel = {
      name: 'Updated Model',
      description: 'Updated description',
    };

    await expect(result.current.updateModel(1, updatedModel)).resolves.not.toThrow();

    expect(mockUpdateModel).toHaveBeenCalledWith(1, updatedModel);
    expect(mockGetModels).toHaveBeenCalledTimes(2); // Initial + after update
  });

  it('deletes a model successfully', async () => {
    const mockDeleteResponse = {
      success: true,
      message: 'Model deleted successfully',
    };

    mockDeleteModel.mockResolvedValue(mockDeleteResponse);
    mockGetModels.mockResolvedValue({ success: true, data: [] });
    mockGetModelStatistics.mockResolvedValue({
      success: true,
      data: { total: 0, by_architecture: {}, by_status: {} },
    });

    const { result } = renderHook(() => useModels());

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    await expect(result.current.deleteModel(1)).resolves.not.toThrow();

    expect(mockDeleteModel).toHaveBeenCalledWith(1);
    expect(mockGetModels).toHaveBeenCalledTimes(2); // Initial + after delete
    expect(mockGetModelStatistics).toHaveBeenCalledTimes(2);
  });

  it('accepts parameters for filtering', async () => {
    const mockModelsResponse = {
      success: true,
      data: [],
    };

    mockGetModels.mockResolvedValue(mockModelsResponse);
    mockGetModelStatistics.mockResolvedValue({
      success: true,
      data: { total: 0, by_architecture: {}, by_status: {} },
    });

    const params = {
      architecture: 'Qwen',
      status: 'ready',
      page: 1,
      pageSize: 10,
    };

    renderHook(() => useModels(params));

    await waitFor(() => {
      expect(mockGetModels).toHaveBeenCalledWith(params);
    });
  });
});