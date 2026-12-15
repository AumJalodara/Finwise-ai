import axios, { AxiosInstance } from 'axios';
import { store } from '@/store';
import { logout, setCredentials } from '@/store/slices/authSlice';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

export const api: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request Interceptor to inject JWT Access Token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token');
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Dashboard requests can expire together. Rotate each refresh token only once.
const rotations = new Map<string, Promise<string>>();

async function rotate(token: string): Promise<string> {
  const { data } = await axios.post(`${API_BASE_URL}/auth/refresh`, { refresh_token: token });
  if (!data.success || localStorage.getItem('refresh_token') !== token) {
    throw new Error('Session changed during refresh');
  }
  store.dispatch(setCredentials(data.data));
  return data.data.access_token;
}

api.interceptors.response.use(
  response => response,
  async error => {
    const request = error.config;
    if (error.response?.status !== 401 || !request || request._retry ||
        !request.headers.Authorization || request.url === '/auth/login') throw error;
    request._retry = true;
    const token = localStorage.getItem('refresh_token');
    if (!token) {
      store.dispatch(logout());
      throw error;
    }
    if (request.headers.Authorization !== `Bearer ${localStorage.getItem('access_token')}`) throw error;
    let pending = rotations.get(token);
    if (!pending) {
      pending = rotate(token).finally(() => rotations.delete(token));
      rotations.set(token, pending);
    }
    try {
      await pending;
      return api(request);
    } catch (failure) {
      if (localStorage.getItem('refresh_token') === token && axios.isAxiosError(failure) &&
          [401, 403].includes(failure.response?.status ?? 0)) store.dispatch(logout());
      throw failure;
    }
  }
);

/**
 * Revokes the current session's refresh token on the backend so it can no
 * longer be used to mint new access tokens, then clears local session state.
 * Best-effort: if the network call fails (e.g. offline), we still clear the
 * local session so the user is not stuck "logged in" on this device.
 */
export const logoutRequest = async (): Promise<void> => {
  const refreshToken = localStorage.getItem('refresh_token');
  if (refreshToken) {
    try {
      await api.post('/auth/logout', { refresh_token: refreshToken });
    } catch {
      // Ignore — local session is cleared by the caller regardless.
    }
  }
};

export const getFinancialInsights = async () => {
  const res = await api.get('/insights');
  return res.data.data;
};

export const getInsightsSummary = async () => {
  const res = await api.get('/insights/summary');
  return res.data.data;
};

export const sendFinancialChatMessage = async (message: string) => {
  const res = await api.post('/chat', { message });
  return res.data.data;
};

export const getFinancialAnalytics = async (months: number = 6) => {
  const res = await api.get(`/analytics?months=${months}`);
  return res.data.data || res.data;
};

export const getExpenseForecast = async () => {
  const res = await api.get('/analytics/forecast');
  return res.data.data || res.data;
};

export const getFinancialRisks = async () => {
  const res = await api.get('/analytics/risks');
  return res.data.data || res.data;
};

