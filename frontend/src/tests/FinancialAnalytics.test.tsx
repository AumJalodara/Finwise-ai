import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { FinancialAnalytics } from '@/pages/FinancialAnalytics';
import { getFinancialAnalytics } from '@/services/api';
import { FinancialAnalyticsResponse } from '@/types';

vi.mock('@/services/api', () => ({
  getFinancialAnalytics: vi.fn(),
}));

const mockAnalyticsData: FinancialAnalyticsResponse = {
  trends: [
    {
      month: '2026-08',
      income: 50000,
      expenses: 30000,
      savings: 20000,
      savings_rate: 40.0,
    },
    {
      month: '2026-09',
      income: 60000,
      expenses: 35000,
      savings: 25000,
      savings_rate: 41.67,
    },
  ],
  forecast: {
    predicted_expenses: 33000,
    historical_average: 32500,
    forecast_method: 'Weighted Moving Average (50%, 30%, 20%)',
    confidence_level: 'high',
    historical_months_used: 6,
    disclaimer: 'Estimated using a weighted moving average of your recent monthly expenses. This is an estimate, not a guarantee.',
  },
  category_analytics: [
    {
      category_id: 'cat-1',
      category_name: 'Groceries',
      category_type: 'EXPENSE',
      current_spending: 12000,
      previous_spending: 10000,
      percentage_change: 20.0,
      average_monthly_spending: 11000,
      trend: 'increasing',
    },
  ],
  cash_flow: {
    current_month_cash_flow: 25000,
    previous_month_cash_flow: 20000,
    cash_flow_trend: 'improving',
    financial_stability_indicator: 'positive',
  },
  savings: {
    average_savings: 22500,
    best_savings_month: '2026-09',
    worst_savings_month: '2026-08',
    savings_trend: 'improving',
  },
  goal_projections: [
    {
      goal_id: 'goal-1',
      goal_name: 'Emergency Fund',
      current_amount: 50000,
      target_amount: 100000,
      remaining_amount: 50000,
      average_monthly_contribution: 10000,
      estimated_months_remaining: 5,
      projection_status: 'on_track',
    },
  ],
  risks: [
    {
      risk_type: 'high_expense_growth',
      title: 'High Expense Growth',
      description: 'Your monthly expenses increased by 20% compared to last month.',
      severity: 'warning',
      suggested_action: 'Review recent transactions.',
    },
  ],
  has_sufficient_data: true,
};

describe('FinancialAnalytics Component', () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it('renders overview cards, forecast, category analytics, goals, and risk indicators', async () => {
    (getFinancialAnalytics as any).mockResolvedValue(mockAnalyticsData);

    render(
      <MemoryRouter>
        <FinancialAnalytics />
      </MemoryRouter>
    );

    expect(screen.getByText('Analyzing your financial history...')).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText('Advanced Financial Analytics')).toBeInTheDocument();
    });

    // Check Overview values
    expect(screen.getByText('₹60,000')).toBeInTheDocument(); // Income
    expect(screen.getByText('₹35,000')).toBeInTheDocument(); // Expenses
    expect(screen.getByText('₹25,000')).toBeInTheDocument(); // Cash Flow
    expect(screen.getByText('41.67%')).toBeInTheDocument(); // Savings Rate

    // Check Forecast
    expect(screen.getByText('Next Month Expense Forecast')).toBeInTheDocument();
    expect(screen.getByText('₹33,000')).toBeInTheDocument();
    expect(screen.getAllByText(/Estimated using a weighted moving average/i)[0]).toBeInTheDocument();

    // Check Category Dynamics
    expect(screen.getByText('Groceries')).toBeInTheDocument();
    expect(screen.getByText('+20%')).toBeInTheDocument();

    // Check Goals
    expect(screen.getByText('Emergency Fund')).toBeInTheDocument();
    expect(screen.getByText(/Est. ~5 months left/i)).toBeInTheDocument();

    // Check Risks
    expect(screen.getByText('High Expense Growth')).toBeInTheDocument();
    expect(screen.getByText(/Review recent transactions/i)).toBeInTheDocument();
  });

  it('fetches analytics with selected month filters when button is clicked', async () => {
    (getFinancialAnalytics as any).mockResolvedValue(mockAnalyticsData);

    render(
      <MemoryRouter>
        <FinancialAnalytics />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Advanced Financial Analytics')).toBeInTheDocument();
    });

    const btn12M = screen.getByRole('button', { name: '12M' });
    fireEvent.click(btn12M);

    await waitFor(() => {
      expect(getFinancialAnalytics).toHaveBeenCalledWith(12);
    });
  });

  it('displays error message when API request fails', async () => {
    (getFinancialAnalytics as any).mockRejectedValue(new Error('Network error loading analytics'));

    render(
      <MemoryRouter>
        <FinancialAnalytics />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Network error loading analytics')).toBeInTheDocument();
    });

    expect(screen.getByRole('button', { name: 'Retry' })).toBeInTheDocument();
  });
});
