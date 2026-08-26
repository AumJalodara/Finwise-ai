import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { Dashboard } from '@/pages/Dashboard';
import { Reports } from '@/pages/Reports';
import { api } from '@/services/api';

vi.mock('recharts', async () => {
  const original = await vi.importActual('recharts');
  return {
    ...(original as object),
    ResponsiveContainer: ({ children }: any) => <div style={{ width: 500, height: 300 }}>{children}</div>,
  };
});

vi.mock('@/services/api', () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

describe('Dashboard & Reports Components', () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it('renders dashboard overview metrics cards', async () => {
    (api.get as any).mockImplementation((url: string) => {
      if (url === '/dashboard/summary') {
        return Promise.resolve({
          data: {
            success: true,
            data: {
              total_income: 50000,
              total_expenses: 20000,
              net_savings: 30000,
              savings_rate: 60,
              recent_transactions: [
                {
                  id: 'tx-1',
                  type: 'EXPENSE',
                  amount: 450,
                  merchant: 'Swiggy',
                  date: '2026-08-15',
                  category: { name: 'Dining' },
                },
              ],
              top_categories: [{ name: 'Dining', amount: 450, percentage: 100 }],
              monthly_trend: [],
            },
          },
        });
      }
      if (url === '/insights') {
        return Promise.resolve({
          data: {
            success: true,
            data: { cold_start: false, insights: [] },
          },
        });
      }
      return Promise.resolve({ data: { success: true, data: [] } });
    });

    render(
      <MemoryRouter>
        <Dashboard />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Financial Overview')).toBeInTheDocument();
      expect(screen.getByText(/Total Income/i)).toBeInTheDocument();
      expect(screen.getByText(/Total Expense/i)).toBeInTheDocument();
    });
  });

  it('renders reports summary and export actions', async () => {
    (api.get as any).mockImplementation((url: string) => {
      if (url === '/reports/monthly') {
        return Promise.resolve({
          data: {
            success: true,
            data: {
              total_income: 50000,
              total_expense: 20000,
              net_savings: 30000,
              savings_rate: 60,
              category_breakdown: [{ name: 'Dining', amount: 450, percentage: 100 }],
            },
          },
        });
      }
      return Promise.resolve({ data: { success: true, data: [] } });
    });

    render(
      <MemoryRouter>
        <Reports />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /Financial Reports & Exports/i })).toBeInTheDocument();
    });
  });
});
