import { render, screen } from '@testing-library/react';
import { LoadingSpinner } from '../LoadingSpinner';

describe('LoadingSpinner', () => {
  it('renders with default props', () => {
    render(<LoadingSpinner />);

    const spinner = screen.getByRole('status');
    expect(spinner).toBeInTheDocument();
    expect(spinner).toHaveTextContent('加载中...');
  });

  it('renders with custom tip', () => {
    render(<LoadingSpinner tip="正在处理..." />);

    expect(screen.getByText('正在处理...')).toBeInTheDocument();
  });

  it('renders full screen spinner', () => {
    render(<LoadingSpinner fullScreen />);

    const spinner = screen.getByRole('status');
    expect(spinner).toBeInTheDocument();
    expect(spinner.parentElement).toHaveClass('min-h-screen');
  });

  it('renders with different sizes', () => {
    const { rerender } = render(<LoadingSpinner size="small" />);
    expect(screen.getByRole('status')).toBeInTheDocument();

    rerender(<LoadingSpinner size="large" />);
    expect(screen.getByRole('status')).toBeInTheDocument();
  });
});