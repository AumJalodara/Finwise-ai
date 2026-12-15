import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { FinancialInsights } from '@/pages/FinancialInsights';
import { AIInsightsPanel } from '@/components/AIInsightsPanel';
import { api } from '@/services/api';

vi.mock('@/services/api', () => ({
  api: {
    get: vi.fn(),
  },
  getFinancialInsights: vi.fn(),
  getInsightsSummary: vi.fn(),
}));

import { getFinancialInsights } from '@/services/api';

describe('FinancialInsights Page & Dashboard Integration', () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it('renders FinancialInsights page with overview and insight cards', async () => {
    (getFinancialInsights as any).mockResolvedValueOnce({
      insights: [
        {
          id: 'ins-1',
          type: 'BUDGET_RISK',
          severity: 'CRITICAL',
          title: 'Dining Budget Exceeded',
          message: 'You have used 115% of your Dining budget.',
          metric: '115%',
          metric_label: 'Exceeded',
          actionable: 'Pause non-essential spending in Dining.',
          created_at: new Date().toISOString(),
        },
        {
          id: 'ins-2',
          type: 'SAVINGS_RATE',
          severity: 'SUCCESS',
          title: 'Excellent Savings Rate',
          message: 'Your savings rate this month is 28.5%.',
          metric: '28.5%',
          metric_label: 'Savings Rate',
          actionable: 'Put surplus savings into goal contributions.',
          created_at: new Date().toISOString(),
        },
      ],
      has_sufficient_data: true,
      total_insights: 2,
    });

    (api.get as any).mockImplementation((url: string) => {
      if (url === '/dashboard/summary') {
        return Promise.resolve({
          data: {
            success: true,
            data: {
              total_income: 100000,
              total_expense: 71500,
              monthly_savings: 28500,
              savings_rate: 28.5,
              net_worth: 150000,
              top_categories: [],
              recent_transactions: [],
              monthly_summary: [],
            },
          },
        });
      }
      return Promise.reject(new Error('Unknown URL'));
    });

    render(
      <MemoryRouter>
        <FinancialInsights />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('AI Financial Insights')).toBeInTheDocument();
      expect(screen.getByText('Dining Budget Exceeded')).toBeInTheDocument();
      expect(screen.getByText('Critical Alert')).toBeInTheDocument();
      expect(screen.getByText('Excellent Savings Rate')).toBeInTheDocument();
      expect(screen.getByText('Great Progress')).toBeInTheDocument();
    });
  });

  it('renders empty state when user has insufficient data', async () => {
    (getFinancialInsights as any).mockResolvedValueOnce({
      insights: [],
      has_sufficient_data: false,
      guidance_message: 'Add more transactions to receive personalized financial insights.',
      total_insights: 0,
    });

    (api.get as any).mockImplementation(() => Promise.reject(new Error('No dashboard')));

    render(
      <MemoryRouter>
        <FinancialInsights />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Unlock Personal Financial Insights')).toBeInTheDocument();
      expect(screen.getByText(/Add more transactions to receive/i)).toBeInTheDocument();
    });
  });

  it('renders dashboard AIInsightsPanel with top 3 insights and navigation button', async () => {
    (api.get as any).mockResolvedValueOnce({
      data: {
        success: true,
        data: {
          insights: [
            {
              id: 'ins-1',
              type: 'BUDGET_RISK',
              severity: 'WARNING',
              title: 'Shopping Budget Warning',
              message: 'Shopping budget is 85% used.',
              metric: '85%',
              created_at: new Date().toISOString(),
            },
          ],
          has_sufficient_data: true,
          total_insights: 1,
        },
      },
    });

    render(
      <MemoryRouter>
        <AIInsightsPanel />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('AI Insights & Spend Intelligence')).toBeInTheDocument();
      expect(screen.getByText('Shopping Budget Warning')).toBeInTheDocument();
      expect(screen.getByText('View All Insights')).toBeInTheDocument();
    });
  });
});
