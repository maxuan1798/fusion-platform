import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ModelSearchModal } from '../ModelSearchModal';

// Mock the API
jest.mock('@/lib/api', () => ({
  api: {
    models: {
      importFromHuggingFace: jest.fn(),
    },
  },
}));

// Mock Ant Design App
jest.mock('antd', () => {
  const actual = jest.requireActual('antd');
  return {
    ...actual,
    App: {
      useApp: () => ({
        message: {
          success: jest.fn(),
          error: jest.fn(),
          warning: jest.fn(),
        },
      }),
    },
  };
});

describe('ModelSearchModal', () => {
  const mockOnClose = jest.fn();
  const mockOnImportSuccess = jest.fn();
  const mockImportFromHuggingFace = jest.requireMock('@/lib/api').api.models.importFromHuggingFace;

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders modal when open is true', () => {
    render(
      <ModelSearchModal
        open={true}
        onClose={mockOnClose}
        onImportSuccess={mockOnImportSuccess}
      />
    );

    expect(screen.getByText('搜索和导入模型')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('搜索 HuggingFace 或 ModelScope 上的模型...')).toBeInTheDocument();
    expect(screen.getByText('搜索')).toBeInTheDocument();
    expect(screen.getByText('热门模型')).toBeInTheDocument();
  });

  it('does not render modal when open is false', () => {
    render(
      <ModelSearchModal
        open={false}
        onClose={mockOnClose}
        onImportSuccess={mockOnImportSuccess}
      />
    );

    expect(screen.queryByText('搜索和导入模型')).not.toBeInTheDocument();
  });

  it('handles search input and triggers search', async () => {
    const user = userEvent.setup();
    render(
      <ModelSearchModal
        open={true}
        onClose={mockOnClose}
        onImportSuccess={mockOnImportSuccess}
      />
    );

    const searchInput = screen.getByPlaceholderText('搜索 HuggingFace 或 ModelScope 上的模型...');
    await user.type(searchInput, 'test model');

    const searchButton = screen.getByText('搜索');
    await user.click(searchButton);

    await waitFor(() => {
      expect(screen.getByText('Qwen2.5-7B-Instruct')).toBeInTheDocument();
    });
  });

  it('shows warning when search query is empty', async () => {
    const user = userEvent.setup();
    const { message } = require('antd').App.useApp();

    render(
      <ModelSearchModal
        open={true}
        onClose={mockOnClose}
        onImportSuccess={mockOnImportSuccess}
      />
    );

    const searchButton = screen.getByText('搜索');
    await user.click(searchButton);

    expect(message.warning).toHaveBeenCalledWith('请输入搜索关键词');
  });

  it('switches to popular tab and loads models', async () => {
    const user = userEvent.setup();
    render(
      <ModelSearchModal
        open={true}
        onClose={mockOnClose}
        onImportSuccess={mockOnImportSuccess}
      />
    );

    const popularTab = screen.getByText('热门');
    await user.click(popularTab);

    await waitFor(() => {
      expect(screen.getByText('Llama-3-8B-Instruct')).toBeInTheDocument();
      expect(screen.getByText('Mistral-7B-Instruct-v0.3')).toBeInTheDocument();
    });
  });

  it('handles model import successfully', async () => {
    const user = userEvent.setup();
    mockImportFromHuggingFace.mockResolvedValue({ success: true });
    const { message } = require('antd').App.useApp();

    render(
      <ModelSearchModal
        open={true}
        onClose={mockOnClose}
        onImportSuccess={mockOnImportSuccess}
      />
    );

    // First search for models
    const searchInput = screen.getByPlaceholderText('搜索 HuggingFace 或 ModelScope 上的模型...');
    await user.type(searchInput, 'test model');
    const searchButton = screen.getByText('搜索');
    await user.click(searchButton);

    await waitFor(() => {
      expect(screen.getByText('Qwen2.5-7B-Instruct')).toBeInTheDocument();
    });

    // Click import button
    const importButton = screen.getByText('导入');
    await user.click(importButton);

    await waitFor(() => {
      expect(mockImportFromHuggingFace).toHaveBeenCalledWith(
        'https://huggingface.co/Qwen/Qwen2.5-7B-Instruct',
        'main',
        'Qwen2.5-7B-Instruct'
      );
      expect(message.success).toHaveBeenCalledWith('模型 Qwen2.5-7B-Instruct 导入成功');
      expect(mockOnImportSuccess).toHaveBeenCalled();
      expect(mockOnClose).toHaveBeenCalled();
    });
  });

  it('handles model import failure', async () => {
    const user = userEvent.setup();
    mockImportFromHuggingFace.mockResolvedValue({ success: false, message: 'Import failed' });
    const { message } = require('antd').App.useApp();

    render(
      <ModelSearchModal
        open={true}
        onClose={mockOnClose}
        onImportSuccess={mockOnImportSuccess}
      />
    );

    // First search for models
    const searchInput = screen.getByPlaceholderText('搜索 HuggingFace 或 ModelScope 上的模型...');
    await user.type(searchInput, 'test model');
    const searchButton = screen.getByText('搜索');
    await user.click(searchButton);

    await waitFor(() => {
      expect(screen.getByText('Qwen2.5-7B-Instruct')).toBeInTheDocument();
    });

    // Click import button
    const importButton = screen.getByText('导入');
    await user.click(importButton);

    await waitFor(() => {
      expect(message.error).toHaveBeenCalledWith('导入失败');
    });
  });

  it('opens external link when view button is clicked', async () => {
    const user = userEvent.setup();
    const mockWindowOpen = jest.spyOn(window, 'open').mockImplementation();

    render(
      <ModelSearchModal
        open={true}
        onClose={mockOnClose}
        onImportSuccess={mockOnImportSuccess}
      />
    );

    // First search for models
    const searchInput = screen.getByPlaceholderText('搜索 HuggingFace 或 ModelScope 上的模型...');
    await user.type(searchInput, 'test model');
    const searchButton = screen.getByText('搜索');
    await user.click(searchButton);

    await waitFor(() => {
      expect(screen.getByText('Qwen2.5-7B-Instruct')).toBeInTheDocument();
    });

    // Click view button
    const viewButton = screen.getByText('查看');
    await user.click(viewButton);

    expect(mockWindowOpen).toHaveBeenCalledWith('https://huggingface.co/Qwen/Qwen2.5-7B-Instruct', '_blank');
    mockWindowOpen.mockRestore();
  });

  it('displays model tags and statistics correctly', async () => {
    const user = userEvent.setup();
    render(
      <ModelSearchModal
        open={true}
        onClose={mockOnClose}
        onImportSuccess={mockOnImportSuccess}
      />
    );

    // First search for models
    const searchInput = screen.getByPlaceholderText('搜索 HuggingFace 或 ModelScope 上的模型...');
    await user.type(searchInput, 'test model');
    const searchButton = screen.getByText('搜索');
    await user.click(searchButton);

    await waitFor(() => {
      expect(screen.getByText('chat')).toBeInTheDocument();
      expect(screen.getByText('chinese')).toBeInTheDocument();
      expect(screen.getByText('7b')).toBeInTheDocument();
      expect(screen.getByText('下载: 15,000')).toBeInTheDocument();
      expect(screen.getByText('点赞: 450')).toBeInTheDocument();
    });
  });

  it('handles modal close', async () => {
    const user = userEvent.setup();
    render(
      <ModelSearchModal
        open={true}
        onClose={mockOnClose}
        onImportSuccess={mockOnImportSuccess}
      />
    );

    // Find and click the close button (usually the X in the modal header)
    const closeButton = screen.getByRole('button', { name: /close/i });
    await user.click(closeButton);

    expect(mockOnClose).toHaveBeenCalled();
  });
});