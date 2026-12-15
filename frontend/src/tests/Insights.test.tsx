import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AIInsightsPanel } from '@/components/AIInsightsPanel';
import { api } from '@/services/api';

vi.mock('@/services/api', () => ({
  api: {
    get: vi.fn(),
  },
}));

describe('AIInsightsPanel Component', () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it('renders cold-start guidance state when user has insufficient data', async () => {
    (api.get as any).mockResolvedValueOnce({
      data: {
        success: true,
        data: {
          insights: [],
          has_sufficient_data: false,
          guidance_message: 'Keep tracking your expenses to unlock personalized spending insights.',
          total_insights: 0,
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
      expect(screen.getByText(/Keep tracking your expenses to unlock/i)).toBeInTheDocument();
    });
  });

  it('renders active insights list with correct titles and metrics', async () => {
    (api.get as any).mockResolvedValueOnce({
      data: {
        success: true,
        data: {
          insights: [
            {
              id: 'ins-1',
              type: 'SPENDING_ANOMALY',
              severity: 'WARNING',
              title: 'Unusual Dining Out Spending',
              message: 'Dining Out spending is 45% higher than your recent 3-month average of ₹2,000.',
              metric: '+45%',
              metric_label: 'Above Average',
              category: 'Dining Out',
              created_at: new Date().toISOString(),
            },
            {
              id: 'ins-2',
              type: 'SAVINGS_RATE',
              severity: 'SUCCESS',
              title: 'Strong Monthly Savings Rate',
              message: 'Your savings rate this month is 30.0%, exceeding the 20% target.',
              metric: '30.0%',
              metric_label: 'Savings Rate',
              created_at: new Date().toISOString(),
            },
          ],
          has_sufficient_data: true,
          total_insights: 2,
        },
      },
    });

    render(
      <MemoryRouter>
        <AIInsightsPanel />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Unusual Dining Out Spending')).toBeInTheDocument();
      expect(screen.getByText('Strong Monthly Savings Rate')).toBeInTheDocument();
      expect(screen.getByText('30.0%')).toBeInTheDocument();
    });
  });

  it('renders fallback error state gracefully on API failure', async () => {
    (api.get as any).mockRejectedValueOnce(new Error('Network error'));

    render(
      <MemoryRouter>
        <AIInsightsPanel />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('AI Spend Intelligence')).toBeInTheDocument();
      expect(screen.getByText(/Insights are updating/i)).toBeInTheDocument();
    });
  });
});
