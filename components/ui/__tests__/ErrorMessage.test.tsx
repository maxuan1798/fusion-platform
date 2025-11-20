import { render, screen, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ErrorMessage } from '../ErrorMessage';

describe('ErrorMessage', () => {
  it('renders error message', () => {
    render(<ErrorMessage message="测试错误消息" />);

    expect(screen.getByText('错误')).toBeInTheDocument();
    expect(screen.getByText('测试错误消息')).toBeInTheDocument();
  });

  it('shows retry button when onRetry is provided', () => {
    const mockOnRetry = jest.fn();
    render(<ErrorMessage message="测试错误" onRetry={mockOnRetry} />);

    const retryButton = screen.getByText('重试');
    expect(retryButton).toBeInTheDocument();

    fireEvent.click(retryButton);
    expect(mockOnRetry).toHaveBeenCalledTimes(1);
  });

  it('hides retry button when showRetry is false', () => {
    const mockOnRetry = jest.fn();
    render(
      <ErrorMessage
        message="测试错误"
        onRetry={mockOnRetry}
        showRetry={false}
      />
    );

    expect(screen.queryByText('重试')).not.toBeInTheDocument();
  });

  it('does not show retry button when onRetry is not provided', () => {
    render(<ErrorMessage message="测试错误" />);

    expect(screen.queryByText('重试')).not.toBeInTheDocument();
  });

  it('has correct alert type', () => {
    render(<ErrorMessage message="测试错误" />);

    const alert = screen.getByRole('alert');
    expect(alert).toHaveClass('ant-alert-error');
  });
});