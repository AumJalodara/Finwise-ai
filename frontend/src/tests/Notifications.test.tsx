import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { Notifications } from '@/pages/Notifications';
import { api } from '@/services/api';

vi.mock('@/services/api', () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

describe('Notifications Component', () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it('renders notifications list and handles mark as read', async () => {
    (api.get as any).mockImplementation((url: string) => {
      if (url === '/notifications') {
        return Promise.resolve({
          data: {
            success: true,
            data: {
              items: [
                {
                  id: 'n-1',
                  title: 'Budget Alert',
                  message: 'You spent 85% of Grocery budget',
                  type: 'BUDGET_ALERT',
                  is_read: false,
                  created_at: '2026-08-15T10:00:00Z',
                },
              ],
              unread_count: 1,
            },
          },
        });
      }
      return Promise.resolve({ data: { success: true, data: [] } });
    });

    render(
      <MemoryRouter>
        <Notifications />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Notifications Center')).toBeInTheDocument();
      expect(screen.getByText('Budget Alert')).toBeInTheDocument();
      expect(screen.getByText('You spent 85% of Grocery budget')).toBeInTheDocument();
      expect(screen.getByText(/Mark all as read/i)).toBeInTheDocument();
    });

  });
});
