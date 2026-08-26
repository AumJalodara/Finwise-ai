import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { TransactionImportModal } from '@/components/transactions/TransactionImportModal';
import { api } from '@/services/api';

vi.mock('@/services/api', () => ({
  api: {
    post: vi.fn(),
  },
}));

describe('TransactionImportModal Component', () => {
  const defaultProps = {
    isOpen: true,
    onClose: vi.fn(),
    onSuccess: vi.fn(),
  };

  beforeEach(() => {
    vi.resetAllMocks();
  });

  it('renders Step 1 upload modal cleanly when open', () => {
    render(<TransactionImportModal {...defaultProps} />);
    expect(screen.getByText('Import Transactions')).toBeInTheDocument();
    expect(screen.getByText('Step 1: Upload CSV or Excel file')).toBeInTheDocument();
    expect(screen.getByText('Download Sample CSV Template')).toBeInTheDocument();
  });

  it('rejects unsupported file extensions with error message', async () => {
    render(<TransactionImportModal {...defaultProps} />);
    const file = new File(['fake data'], 'statement.pdf', { type: 'application/pdf' });
    const input = screen.getByLabelText(/Browse Files/i);

    fireEvent.change(input, { target: { files: [file] } });

    await waitFor(() => {
      expect(screen.getByText(/Unsupported file type/i)).toBeInTheDocument();
    });
  });

  it('uploads file and renders Step 2 preview data', async () => {
    (api.post as any).mockResolvedValueOnce({
      data: {
        success: true,
        data: {
          total_rows: 2,
          valid_rows_count: 2,
          invalid_rows_count: 0,
          total_income: 50000,
          total_expense: 450,
          rows: [
            {
              row_number: 2,
              is_valid: true,
              date: '2026-08-01',
              type: 'EXPENSE',
              amount: 450,
              merchant: 'Swiggy',
              category_name: 'Food & Dining',
              payment_method: 'UPI',
            },
            {
              row_number: 3,
              is_valid: true,
              date: '2026-08-02',
              type: 'INCOME',
              amount: 50000,
              merchant: 'Company',
              category_name: 'Salary',
              payment_method: 'Net Banking',
            },
          ],
        },
      },
    });

    render(<TransactionImportModal {...defaultProps} />);
    const file = new File(['date,type,amount\n2026-08-01,EXPENSE,450'], 'transactions.csv', {
      type: 'text/csv',
    });
    const input = screen.getByLabelText(/Browse Files/i);

    fireEvent.change(input, { target: { files: [file] } });
    fireEvent.click(screen.getByText(/Preview & Validate/i));

    await waitFor(() => {
      expect(screen.getByText('Step 2: Preview & Validate Data')).toBeInTheDocument();
      expect(screen.getByText('Swiggy')).toBeInTheDocument();
      expect(screen.getByText('Company')).toBeInTheDocument();
    });
  });

  it('submits confirm import and triggers onSuccess', async () => {
    (api.post as any)
      .mockResolvedValueOnce({
        data: {
          success: true,
          data: {
            total_rows: 1,
            valid_rows_count: 1,
            invalid_rows_count: 0,
            total_income: 0,
            total_expense: 450,
            rows: [
              {
                row_number: 2,
                is_valid: true,
                date: '2026-08-01',
                type: 'EXPENSE',
                amount: 450,
                merchant: 'Swiggy',
                category_name: 'Food & Dining',
                payment_method: 'UPI',
              },
            ],
          },
        },
      })
      .mockResolvedValueOnce({
        data: {
          success: true,
          data: { imported_count: 1 },
        },
      });

    render(<TransactionImportModal {...defaultProps} />);
    const file = new File(['date,type,amount\n2026-08-01,EXPENSE,450'], 'transactions.csv', {
      type: 'text/csv',
    });
    const input = screen.getByLabelText(/Browse Files/i);

    fireEvent.change(input, { target: { files: [file] } });
    fireEvent.click(screen.getByText(/Preview & Validate/i));

    await waitFor(() => {
      expect(screen.getByText(/Confirm & Import 1 Valid Row/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText(/Confirm & Import 1 Valid Row/i));

    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith('/transactions/import/confirm', {
        transactions: [
          {
            category_id: null,
            type: 'EXPENSE',
            amount: 450,
            merchant: 'Swiggy',
            payment_method: 'UPI',
            date: '2026-08-01',
            notes: 'Imported from file',
          },
        ],
      });
      expect(defaultProps.onSuccess).toHaveBeenCalled();
    });
  });
});
