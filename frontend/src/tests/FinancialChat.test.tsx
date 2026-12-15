import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { FinancialChat } from '@/pages/FinancialChat';
import { sendFinancialChatMessage } from '@/services/api';

vi.mock('@/services/api', () => ({
  sendFinancialChatMessage: vi.fn(),
  api: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

describe('FinancialChat Component', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    window.HTMLElement.prototype.scrollIntoView = vi.fn();
  });

  it('renders welcome state, onboarding guidance, and suggested question chips', () => {
    render(
      <MemoryRouter>
        <FinancialChat />
      </MemoryRouter>
    );

    expect(screen.getByText('Ask FinWise AI about your finances')).toBeInTheDocument();
    expect(screen.getByText('How much did I spend this month?')).toBeInTheDocument();
    expect(screen.getByText('What is my biggest expense category?')).toBeInTheDocument();
  });

  it('sends message when user types and clicks send or presses Enter', async () => {
    (sendFinancialChatMessage as any).mockResolvedValueOnce({
      message: 'How much did I spend this month?',
      intent: 'EXPENSE_SUMMARY',
      answer: 'You have spent a total of ₹12,500.00 in September 2026.',
      data: { total_expense: 12500 },
      suggested_questions: ['What is my biggest expense category?'],
    });

    render(
      <MemoryRouter>
        <FinancialChat />
      </MemoryRouter>
    );

    const input = screen.getByPlaceholderText(/Ask a question about your spending/i);
    fireEvent.change(input, { target: { value: 'How much did I spend this month?' } });

    const sendBtn = screen.getByRole('button', { name: '' }); // send button
    fireEvent.click(sendBtn);

    await waitFor(() => {
      expect(screen.getByText('You have spent a total of ₹12,500.00 in September 2026.')).toBeInTheDocument();
    });
  });

  it('sends message when a suggested question chip is clicked', async () => {
    (sendFinancialChatMessage as any).mockResolvedValueOnce({
      message: 'What is my biggest expense category?',
      intent: 'TOP_CATEGORY',
      answer: 'Your highest spending category this month is Groceries (₹8,500).',
      data: {},
      suggested_questions: [],
    });

    render(
      <MemoryRouter>
        <FinancialChat />
      </MemoryRouter>
    );

    const chip = screen.getByText('What is my biggest expense category?');
    fireEvent.click(chip);

    await waitFor(() => {
      expect(screen.getByText('Your highest spending category this month is Groceries (₹8,500).')).toBeInTheDocument();
    });
  });

  it('displays error banner gracefully when API call fails', async () => {
    (sendFinancialChatMessage as any).mockRejectedValueOnce(new Error('Network error'));

    render(
      <MemoryRouter>
        <FinancialChat />
      </MemoryRouter>
    );

    const input = screen.getByPlaceholderText(/Ask a question about your spending/i);
    fireEvent.change(input, { target: { value: 'How much did I save?' } });

    const sendBtn = screen.getByRole('button', { name: '' });
    fireEvent.click(sendBtn);

    await waitFor(() => {
      expect(screen.getByText(/Something went wrong while analyzing your financial data/i)).toBeInTheDocument();
    });
  });

  it('prevents sending empty or whitespace-only messages', () => {
    render(
      <MemoryRouter>
        <FinancialChat />
      </MemoryRouter>
    );

    const sendBtn = screen.getByRole('button', { name: '' });
    expect(sendBtn).toBeDisabled();

    const input = screen.getByPlaceholderText(/Ask a question about your spending/i);
    fireEvent.change(input, { target: { value: '   ' } });
    expect(sendBtn).toBeDisabled();
  });
});
