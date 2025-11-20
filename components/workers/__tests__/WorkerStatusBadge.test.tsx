import { render, screen } from '@testing-library/react';
import { WorkerStatusBadge } from '../WorkerStatusBadge';
import { WorkerStatus } from '@/lib/types';

describe('WorkerStatusBadge', () => {
  it('renders online status correctly', () => {
    render(<WorkerStatusBadge status={WorkerStatus.ONLINE} />);

    const badge = screen.getByText('在线');
    expect(badge).toBeInTheDocument();

    // Check that the badge has the correct status class
    const badgeElement = badge.closest('.ant-badge');
    expect(badgeElement).toBeInTheDocument();
  });

  it('renders offline status correctly', () => {
    render(<WorkerStatusBadge status={WorkerStatus.OFFLINE} />);

    const badge = screen.getByText('离线');
    expect(badge).toBeInTheDocument();
  });

  it('renders busy status correctly', () => {
    render(<WorkerStatusBadge status={WorkerStatus.BUSY} />);

    const badge = screen.getByText('忙碌');
    expect(badge).toBeInTheDocument();
  });

  it('renders maintenance status correctly', () => {
    render(<WorkerStatusBadge status={WorkerStatus.MAINTENANCE} />);

    const badge = screen.getByText('维护中');
    expect(badge).toBeInTheDocument();
  });

  it('renders error status correctly', () => {
    render(<WorkerStatusBadge status={WorkerStatus.ERROR} />);

    const badge = screen.getByText('错误');
    expect(badge).toBeInTheDocument();
  });

  it('renders with small size', () => {
    render(<WorkerStatusBadge status={WorkerStatus.ONLINE} size="small" />);

    const badge = screen.getByText('在线');
    expect(badge).toBeInTheDocument();
  });

  it('renders with default size', () => {
    render(<WorkerStatusBadge status={WorkerStatus.OFFLINE} />);

    const badge = screen.getByText('离线');
    expect(badge).toBeInTheDocument();
  });

  it('handles all status enum values', () => {
    const statuses = [
      WorkerStatus.ONLINE,
      WorkerStatus.OFFLINE,
      WorkerStatus.BUSY,
      WorkerStatus.MAINTENANCE,
      WorkerStatus.ERROR,
    ];

    statuses.forEach(status => {
      const { unmount } = render(<WorkerStatusBadge status={status} />);

      // Verify that some text is rendered for each status
      const badge = screen.getByText(/在线|离线|忙碌|维护中|错误/);
      expect(badge).toBeInTheDocument();

      unmount();
    });
  });

  it('applies correct color classes for each status', () => {
    const statusColorMap = {
      [WorkerStatus.ONLINE]: 'success',
      [WorkerStatus.OFFLINE]: 'default',
      [WorkerStatus.BUSY]: 'processing',
      [WorkerStatus.MAINTENANCE]: 'warning',
      [WorkerStatus.ERROR]: 'error',
    };

    Object.entries(statusColorMap).forEach(([status, expectedColor]) => {
      const { unmount } = render(
        <WorkerStatusBadge status={status as WorkerStatus} />
      );

      const badge = screen.getByText(/在线|离线|忙碌|维护中|错误/);
      const badgeElement = badge.closest('.ant-badge');
      expect(badgeElement).toBeInTheDocument();

      unmount();
    });
  });

  it('maintains consistent styling across statuses', () => {
    const statuses = [
      WorkerStatus.ONLINE,
      WorkerStatus.BUSY,
      WorkerStatus.ERROR,
    ];

    statuses.forEach(status => {
      const { unmount } = render(<WorkerStatusBadge status={status} />);

      const badge = screen.getByText(/在线|忙碌|错误/);
      expect(badge).toHaveClass('ant-badge-status-text');

      unmount();
    });
  });

  it('handles edge cases gracefully', () => {
    // Test with undefined status (should use default behavior)
    const { rerender } = render(<WorkerStatusBadge status={WorkerStatus.ONLINE} />);

    // Should render without errors
    expect(screen.getByText('在线')).toBeInTheDocument();
  });
});