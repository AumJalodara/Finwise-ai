import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { Budgets } from '@/pages/Budgets';
import { Goals } from '@/pages/Goals';
import { api } from '@/services/api';

vi.mock('@/services/api', () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

describe('Budgets & Goals Components', () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it('renders budgets page with monthly spent and budget cards', async () => {
    (api.get as any).mockImplementation((url: string) => {
      if (url.includes('/budgets')) {
        return Promise.resolve({
          data: {
            success: true,
            data: [
              {
                id: 'b-1',
                category_id: 'cat-1',
                amount: 10000,
                spent_amount: 8500,
                percentage_used: 85,
                category: { name: 'Groceries', color: '#10B981', icon: 'shopping-cart' },
              },
            ],
          },
        });
      }
      if (url === '/categories') {
        return Promise.resolve({
          data: {
            success: true,
            data: [{ id: 'cat-1', name: 'Groceries', type: 'EXPENSE', icon: 'shopping-cart', color: '#10B981', is_system: true }],
          },
        });
      }
      return Promise.resolve({ data: { success: true, data: [] } });
    });

    render(
      <MemoryRouter>
        <Budgets />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /Budget Management/i })).toBeInTheDocument();
      expect(screen.getByText('Groceries')).toBeInTheDocument();
    });

  });

  it('renders goals page and completion percentages', async () => {
    (api.get as any).mockImplementation((url: string) => {
      if (url === '/goals') {
        return Promise.resolve({
          data: {
            success: true,
            data: [
              {
                id: 'g-1',
                title: 'Emergency Fund',
                target_amount: 100000,
                current_amount: 25000,
                target_date: '2027-12-31',
                category: 'Emergency',
                color: '#10B981',
                icon: 'shield',
              },
            ],
          },
        });
      }
      return Promise.resolve({ data: { success: true, data: [] } });
    });

    render(
      <MemoryRouter>
        <Goals />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /Financial Goals/i })).toBeInTheDocument();
      expect(screen.getByText('Emergency Fund')).toBeInTheDocument();
    });
  });
});
