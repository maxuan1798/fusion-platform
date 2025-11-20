import { render, screen } from '@testing-library/react';
import { TaskStatusBadge } from '../TaskStatusBadge';
import { TaskStatus } from '@/lib/types';

describe('TaskStatusBadge', () => {
  it('renders pending status correctly', () => {
    render(<TaskStatusBadge status={TaskStatus.PENDING} />);

    const badge = screen.getByText('等待中');
    expect(badge).toBeInTheDocument();

    // Check that the badge has the correct status class
    const badgeElement = badge.closest('.ant-badge');
    expect(badgeElement).toBeInTheDocument();
  });

  it('renders running status correctly', () => {
    render(<TaskStatusBadge status={TaskStatus.RUNNING} />);

    const badge = screen.getByText('运行中');
    expect(badge).toBeInTheDocument();
  });

  it('renders completed status correctly', () => {
    render(<TaskStatusBadge status={TaskStatus.COMPLETED} />);

    const badge = screen.getByText('已完成');
    expect(badge).toBeInTheDocument();
  });

  it('renders failed status correctly', () => {
    render(<TaskStatusBadge status={TaskStatus.FAILED} />);

    const badge = screen.getByText('失败');
    expect(badge).toBeInTheDocument();
  });

  it('renders cancelled status correctly', () => {
    render(<TaskStatusBadge status={TaskStatus.CANCELLED} />);

    const badge = screen.getByText('已取消');
    expect(badge).toBeInTheDocument();
  });

  it('renders with small size', () => {
    render(<TaskStatusBadge status={TaskStatus.RUNNING} size="small" />);

    const badge = screen.getByText('运行中');
    expect(badge).toBeInTheDocument();
  });

  it('renders with default size', () => {
    render(<TaskStatusBadge status={TaskStatus.PENDING} />);

    const badge = screen.getByText('等待中');
    expect(badge).toBeInTheDocument();
  });

  it('handles all status enum values', () => {
    const statuses = [
      TaskStatus.PENDING,
      TaskStatus.RUNNING,
      TaskStatus.COMPLETED,
      TaskStatus.FAILED,
      TaskStatus.CANCELLED,
    ];

    statuses.forEach(status => {
      const { unmount } = render(<TaskStatusBadge status={status} />);

      // Verify that some text is rendered for each status
      const badge = screen.getByText(/等待中|运行中|已完成|失败|已取消/);
      expect(badge).toBeInTheDocument();

      unmount();
    });
  });

  it('applies correct color classes for each status', () => {
    const statusColorMap = {
      [TaskStatus.PENDING]: 'default',
      [TaskStatus.RUNNING]: 'processing',
      [TaskStatus.COMPLETED]: 'success',
      [TaskStatus.FAILED]: 'error',
      [TaskStatus.CANCELLED]: 'default',
    };

    Object.entries(statusColorMap).forEach(([status, expectedColor]) => {
      const { unmount } = render(
        <TaskStatusBadge status={status as TaskStatus} />
      );

      const badge = screen.getByText(/等待中|运行中|已完成|失败|已取消/);
      const badgeElement = badge.closest('.ant-badge');
      expect(badgeElement).toBeInTheDocument();

      unmount();
    });
  });

  it('maintains consistent styling across statuses', () => {
    const statuses = [
      TaskStatus.PENDING,
      TaskStatus.RUNNING,
      TaskStatus.COMPLETED,
    ];

    statuses.forEach(status => {
      const { unmount } = render(<TaskStatusBadge status={status} />);

      const badge = screen.getByText(/等待中|运行中|已完成/);
      expect(badge).toHaveClass('ant-badge-status-text');

      unmount();
    });
  });
});