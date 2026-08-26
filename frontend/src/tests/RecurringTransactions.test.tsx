import { describe, it, expect, vi } from 'vitest';
import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';

import { RecurringTransactionList } from '@/components/RecurringTransactionList';
import { RecurringTransactionForm } from '@/components/RecurringTransactionForm';
import { RecurringTransaction } from '@/types';

const mockItems: RecurringTransaction[] = [
  {
    id: 'rec-1',
    user_id: 'user-1',
    title: 'Spotify Premium',
    type: 'EXPENSE',
    amount: 119,
    payment_method: 'UPI',
    frequency: 'MONTHLY',
    start_date: '2026-01-01',
    next_due_date: '2026-02-01',
    is_active: true,
    created_at: '2026-01-01T00:00:00Z',
  },
  {
    id: 'rec-2',
    user_id: 'user-1',
    title: 'Salary Income',
    type: 'INCOME',
    amount: 120000,
    payment_method: 'Net Banking',
    frequency: 'MONTHLY',
    start_date: '2026-01-01',
    next_due_date: '2026-02-01',
    is_active: false,
    created_at: '2026-01-01T00:00:00Z',
  },
];

describe('RecurringTransactionList Component', () => {
  it('renders recurring transactions list correctly', () => {
    const onPause = vi.fn();
    const onResume = vi.fn();
    const onEdit = vi.fn();
    const onDelete = vi.fn();

    render(
      <RecurringTransactionList
        items={mockItems}
        onPause={onPause}
        onResume={onResume}
        onEdit={onEdit}
        onDelete={onDelete}
      />
    );

    expect(screen.getByText('Spotify Premium')).toBeInTheDocument();
    expect(screen.getByText('Salary Income')).toBeInTheDocument();
    expect(screen.getByText('Active')).toBeInTheDocument();
    expect(screen.getByText('Paused')).toBeInTheDocument();
  });

  it('renders empty state when items list is empty', () => {
    render(
      <RecurringTransactionList
        items={[]}
        onPause={vi.fn()}
        onResume={vi.fn()}
        onEdit={vi.fn()}
        onDelete={vi.fn()}
      />
    );

    expect(screen.getByText('No recurring transactions found.')).toBeInTheDocument();
  });
});

describe('RecurringTransactionForm Component', () => {
  it('submits form data when valid input is provided', async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined);
    const onCancel = vi.fn();

    render(
      <RecurringTransactionForm
        categories={[]}
        onSubmit={onSubmit}
        onCancel={onCancel}
      />
    );

    fireEvent.change(screen.getByPlaceholderText(/Netflix Subscription/i), {
      target: { value: 'Gym Pass' },
    });
    fireEvent.change(screen.getByPlaceholderText(/1500/i), {
      target: { value: '2500' },
    });

    const submitBtn = screen.getByText('Create Template');
    fireEvent.click(submitBtn);

    expect(onSubmit).toHaveBeenCalledWith(
      expect.objectContaining({
        title: 'Gym Pass',
        amount: 2500,
        type: 'EXPENSE',
      })
    );
  });
});
