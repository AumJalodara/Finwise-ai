import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import authReducer from '@/store/slices/authSlice';
import { Profile } from '@/pages/Profile';
import { api } from '@/services/api';

vi.mock('@/services/api', () => ({
  api: {
    get: vi.fn(),
    put: vi.fn(),
    post: vi.fn(),
    delete: vi.fn(),
  },
  logoutRequest: vi.fn().mockResolvedValue(undefined),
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
          phone_number: '+91 98765 43210',
          avatar_url: 'https://api.dicebear.com/7.x/avataaars/svg?seed=aarav',
          role: 'USER' as const,

          is_active: true,
          is_verified: true,
          created_at: new Date().toISOString(),
        },
        access_token: 'token123',
        refresh_token: 'refresh123',
        isAuthenticated: true,
      },
    },
  });

describe('Profile Page Component', () => {
  let store: ReturnType<typeof createMockStore>;

  beforeEach(() => {
    vi.resetAllMocks();
    store = createMockStore();
  });

  it('renders user profile details cleanly', async () => {
    (api.get as any).mockResolvedValueOnce({
      data: {
        success: true,
        data: {
          id: 'u-1',
          email: 'aarav@example.com',
          full_name: 'Aarav Sharma',
          phone_number: '+91 98765 43210',
          role: 'USER',
          is_active: true,
          is_verified: true,
          created_at: new Date().toISOString(),
        },
      },
    });

    render(
      <Provider store={store}>
        <MemoryRouter>
          <Profile />
        </MemoryRouter>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByText('My Profile')).toBeInTheDocument();
      expect(screen.getByDisplayValue('Aarav Sharma')).toBeInTheDocument();
      expect(screen.getByDisplayValue('+91 98765 43210')).toBeInTheDocument();
    });
  });

  it('submits profile updates successfully', async () => {
    (api.get as any).mockResolvedValueOnce({
      data: {
        success: true,
        data: {
          id: 'u-1',
          email: 'aarav@example.com',
          full_name: 'Aarav Sharma',
          phone_number: '+91 98765 43210',
          role: 'USER',
          is_active: true,
          is_verified: true,
          created_at: new Date().toISOString(),
        },
      },
    });

    (api.put as any).mockResolvedValueOnce({
      data: {
        success: true,
        data: {
          id: 'u-1',
          email: 'aarav@example.com',
          full_name: 'Aarav Updated',
          phone_number: '+91 99999 88888',
          role: 'USER',
          is_active: true,
          is_verified: true,
          created_at: new Date().toISOString(),
        },
      },
    });

    render(
      <Provider store={store}>
        <MemoryRouter>
          <Profile />
        </MemoryRouter>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByDisplayValue('Aarav Sharma')).toBeInTheDocument();
    });

    fireEvent.change(screen.getByDisplayValue('Aarav Sharma'), { target: { value: 'Aarav Updated' } });
    fireEvent.click(screen.getByText('Save Changes'));

    await waitFor(() => {
      expect(api.put).toHaveBeenCalledWith('/users/profile', {
        full_name: 'Aarav Updated',
        phone_number: '+91 98765 43210',
      });
      expect(screen.getByText('Profile updated successfully!')).toBeInTheDocument();
    });
  });

  it('opens account deletion confirmation modal', async () => {
    (api.get as any).mockResolvedValueOnce({
      data: {
        success: true,
        data: {
          id: 'u-1',
          email: 'aarav@example.com',
          full_name: 'Aarav Sharma',
          role: 'USER',
          is_active: true,
          is_verified: true,
          created_at: new Date().toISOString(),
        },
      },
    });

    render(
      <Provider store={store}>
        <MemoryRouter>
          <Profile />
        </MemoryRouter>
      </Provider>
    );

    await waitFor(() => {
      expect(screen.getByText('Delete FinWise AI Account')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText('Delete FinWise AI Account'));

    expect(screen.getByText('Confirm Account Deletion')).toBeInTheDocument();
    expect(screen.getByText(/permanently deletes your account/i)).toBeInTheDocument();
  });
});
