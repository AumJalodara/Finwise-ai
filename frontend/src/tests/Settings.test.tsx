import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import authReducer from '@/store/slices/authSlice';
import { Settings } from '@/pages/Settings';
import { api } from '@/services/api';

vi.mock('@/services/api', () => ({
  api: {
    get: vi.fn(),
    put: vi.fn(),
    post: vi.fn(),
  },
}));

const createMockStore = () =>
  configureStore({
    reducer: { auth: authReducer },
    preloadedState: {
      auth: {
        user: {
          id: 'u-1',
          email: 'aarav@example.com',
          full_name: 'Aarav Sharma',
          role: 'USER' as const,

          is_active: true,
          is_verified: true,
          created_at: new Date().toISOString(),
          preferences: {
            theme: 'dark',
            currency: 'INR',
            currency_symbol: '₹',
            notification_email: true,
            notification_budget_alerts: true,
            notification_monthly_summary: true,
          },
        },
        access_token: 'token123',
        refresh_token: 'refresh123',
        isAuthenticated: true,
      },
    },
  });

describe('Settings Page Component', () => {
  let store: ReturnType<typeof createMockStore>;

  beforeEach(() => {
    vi.resetAllMocks();
    store = createMockStore();
  });

  it('renders settings preferences and security sections', async () => {
    (api.get as any).mockResolvedValueOnce({
      data: {
        success: true,
        data: {
          id: 'u-1',
          email: 'aarav@example.com',
          full_name: 'Aarav Sharma',
          preferences: {
            theme: 'dark',
            currency: 'INR',
            currency_symbol: '₹',
            notification_email: true,
            notification_budget_alerts: true,
            notification_monthly_summary: true,
          },
        },
      },
    });

    render(
      <Provider store={store}>
        <MemoryRouter>
          <Settings />
        </MemoryRouter>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByText('App Settings')).toBeInTheDocument();
      expect(screen.getByText('Regional & Currency Settings')).toBeInTheDocument();
      expect(screen.getByText('Security & Password Change')).toBeInTheDocument();
    });
  });

  it('saves preference updates successfully', async () => {
    (api.get as any).mockResolvedValueOnce({
      data: {
        success: true,
        data: {
          id: 'u-1',
          preferences: {
            theme: 'dark',
            currency: 'INR',
            notification_email: true,
            notification_budget_alerts: true,
            notification_monthly_summary: true,
          },
        },
      },
    });

    (api.put as any).mockResolvedValueOnce({
      data: {
        success: true,
        data: {
          theme: 'dark',
          currency: 'INR',
          currency_symbol: '₹',
          notification_email: true,
          notification_budget_alerts: false,
          notification_monthly_summary: true,
        },
      },
    });

    render(
      <Provider store={store}>
        <MemoryRouter>
          <Settings />
        </MemoryRouter>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByText('Save Preferences')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText('Save Preferences'));

    await waitFor(() => {
      expect(api.put).toHaveBeenCalledWith('/users/preferences', expect.objectContaining({
        currency: 'INR',
        currency_symbol: '₹',
      }));
      expect(screen.getByText('Preferences updated successfully!')).toBeInTheDocument();
    });
  });

  it('submits password change request', async () => {
    (api.get as any).mockResolvedValueOnce({
      data: {
        success: true,
        data: { id: 'u-1' },
      },
    });

    (api.post as any).mockResolvedValueOnce({
      data: {
        success: true,
        message: 'Password changed successfully',
      },
    });

    render(
      <Provider store={store}>
        <MemoryRouter>
          <Settings />
        </MemoryRouter>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByPlaceholderText('••••••••')).toBeInTheDocument();
    });

    fireEvent.change(screen.getByPlaceholderText('••••••••'), { target: { value: 'oldPassword123' } });
    fireEvent.change(screen.getByPlaceholderText('Minimum 6 characters'), { target: { value: 'newPassword123' } });
    fireEvent.change(screen.getByPlaceholderText('Re-enter new password'), { target: { value: 'newPassword123' } });

    fireEvent.click(screen.getByText('Update Password'));

    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith('/auth/change-password', {
        current_password: 'oldPassword123',
        new_password: 'newPassword123',
      });
      expect(screen.getByText(/Password changed successfully/i)).toBeInTheDocument();
    });
  });
});
