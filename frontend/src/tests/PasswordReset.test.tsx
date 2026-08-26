import { describe, it, expect, vi, beforeEach } from 'vitest';
import React from 'react';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { ForgotPassword } from '@/pages/ForgotPassword';
import { ResetPassword } from '@/pages/ResetPassword';
import { api } from '@/services/api';

vi.mock('@/services/api', () => ({
  api: {
    post: vi.fn(),
  },
}));

describe('ForgotPassword Page Component', () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it('renders forgot password form cleanly', () => {
    render(
      <MemoryRouter>
        <ForgotPassword />
      </MemoryRouter>
    );

    expect(screen.getByText('Forgot your password?')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('name@finwise.ai')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Send Reset Instructions/i })).toBeInTheDocument();
  });

  it('submits email and displays generic success message', async () => {
    (api.post as any).mockResolvedValueOnce({
      data: {
        success: true,
        message: 'If an account exists for this email, password reset instructions have been sent.',
      },
    });

    render(
      <MemoryRouter>
        <ForgotPassword />
      </MemoryRouter>
    );

    fireEvent.change(screen.getByPlaceholderText('name@finwise.ai'), {
      target: { value: 'user@finwise.ai' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Send Reset Instructions/i }));

    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith('/auth/forgot-password', { email: 'user@finwise.ai' });
      expect(
        screen.getByText('If an account exists for this email, password reset instructions have been sent.')
      ).toBeInTheDocument();
    });
  });
});

describe('ResetPassword Page Component', () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it('displays warning when token is missing', () => {
    render(
      <MemoryRouter initialEntries={['/reset-password']}>
        <Routes>
          <Route path="/reset-password" element={<ResetPassword />} />
        </Routes>
      </MemoryRouter>
    );

    expect(screen.getByText(/Missing reset token in URL/i)).toBeInTheDocument();
  });

  it('submits valid token and new password', async () => {
    (api.post as any).mockResolvedValueOnce({
      data: {
        success: true,
        message: 'Password reset successfully! Redirecting to login...',
      },
    });

    render(
      <MemoryRouter initialEntries={['/reset-password?token=valid_test_token_123']}>
        <Routes>
          <Route path="/reset-password" element={<ResetPassword />} />
        </Routes>
      </MemoryRouter>
    );

    fireEvent.change(screen.getByPlaceholderText('Minimum 6 characters'), {
      target: { value: 'NewPassword123!' },
    });
    fireEvent.change(screen.getByPlaceholderText('Re-enter new password'), {
      target: { value: 'NewPassword123!' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Reset Password/i }));

    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith('/auth/reset-password', {
        token: 'valid_test_token_123',
        new_password: 'NewPassword123!',
      });
      expect(screen.getByText('Password reset successfully! Redirecting to login...')).toBeInTheDocument();
    });
  });
});
