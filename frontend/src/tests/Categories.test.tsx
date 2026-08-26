import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { Categories } from '@/pages/Categories';
import { api } from '@/services/api';

vi.mock('@/services/api', () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

describe('Categories Page Component', () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it('renders system and custom categories list with badges', async () => {
    (api.get as any).mockImplementation(() =>
      Promise.resolve({
        data: {
          success: true,
          data: [
            {
              id: 'cat-sys-1',
              name: 'Food & Dining',
              type: 'EXPENSE',
              icon: 'utensils',
              color: '#EF4444',
              is_system: true,
              created_at: new Date().toISOString(),
            },
            {
              id: 'cat-cust-1',
              name: 'Streaming Services',
              type: 'EXPENSE',
              icon: 'film',
              color: '#7C5CFF',
              is_system: false,
              created_at: new Date().toISOString(),
            },
          ],
        },
      })
    );

    render(
      <MemoryRouter>
        <Categories />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Category Management')).toBeInTheDocument();
      expect(screen.getByText('Food & Dining')).toBeInTheDocument();
      expect(screen.getByText('Streaming Services')).toBeInTheDocument();
      expect(screen.getAllByText(/System/i).length).toBeGreaterThan(0);
      expect(screen.getAllByText(/Custom/i).length).toBeGreaterThan(0);
    });

  });

  it('opens custom category creation modal and submits new category', async () => {
    (api.get as any).mockImplementation(() =>
      Promise.resolve({
        data: {
          success: true,
          data: [],
        },
      })
    );

    (api.post as any).mockResolvedValueOnce({
      data: {
        success: true,
        data: {
          id: 'cat-new-1',
          name: 'Gym & Fitness',
          type: 'EXPENSE',
          icon: 'tag',
          color: '#7C5CFF',
          is_system: false,
          created_at: new Date().toISOString(),
        },
      },
    });

    render(
      <MemoryRouter>
        <Categories />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Add Custom Category')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText('Add Custom Category'));

    expect(screen.getByText('Create Custom Category')).toBeInTheDocument();

    fireEvent.change(screen.getByPlaceholderText('e.g. Subscriptions'), {
      target: { value: 'Gym & Fitness' },
    });

    fireEvent.click(screen.getByText('Create Category'));

    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith('/categories', {
        name: 'Gym & Fitness',
        type: 'EXPENSE',
        icon: 'tag',
        color: '#7C5CFF',
      });
      expect(screen.getByText(/Category "Gym & Fitness" created successfully!/i)).toBeInTheDocument();
    });
  });
});
