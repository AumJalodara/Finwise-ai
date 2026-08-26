import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { Transactions } from '@/pages/Transactions';
import { api } from '@/services/api';

vi.mock('@/services/api', () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

describe('Transactions Page Component', () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it('renders transactions list and action buttons cleanly', async () => {
    (api.get as any).mockImplementation((url: string) => {
      if (url === '/transactions') {
        return Promise.resolve({
          data: {
            success: true,
            data: {
              items: [
                {
                  id: 'tx-1',
                  type: 'EXPENSE',
                  amount: 450,
                  merchant: 'Swiggy',
                  payment_method: 'UPI',
                  date: '2026-08-15',
                  category: { name: 'Dining', color: '#EF4444', icon: 'utensils' },
                },
              ],
              total: 1,
              pages: 1,
            },
          },
        });
      }
      if (url === '/categories') {
        return Promise.resolve({
          data: {
            success: true,
            data: [{ id: 'cat-1', name: 'Dining', type: 'EXPENSE', icon: 'utensils', color: '#EF4444', is_system: true }],
          },
        });
      }
      return Promise.resolve({ data: { success: true, data: [] } });
    });

    render(
      <MemoryRouter>
        <Transactions />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Transactions')).toBeInTheDocument();
      expect(screen.getByText('Swiggy')).toBeInTheDocument();
      expect(screen.getByText('Import CSV / Excel')).toBeInTheDocument();
      expect(screen.getByText('Add Transaction')).toBeInTheDocument();
    });
  });
});
