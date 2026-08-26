import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useDispatch } from 'react-redux';
import { Wallet, ArrowRight, Lock, Mail } from 'lucide-react';
import { api } from '@/services/api';
import { setCredentials } from '@/store/slices/authSlice';

export const Login: React.FC = () => {
  const navigate = useNavigate();
  const dispatch = useDispatch();

  const [email, setEmail] = useState('demo@finwise.ai');
  const [password, setPassword] = useState('Password123!');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      const res = await api.post('/auth/login', { email, password });
      if (res.data.success) {
        const { access_token, refresh_token } = res.data.data;
        dispatch(setCredentials({ access_token, refresh_token }));
        
        // Fetch current user details
        const meRes = await api.get('/auth/me');
        if (meRes.data.success) {
          dispatch(setCredentials({ access_token, refresh_token, user: meRes.data.data }));
        }

        navigate('/dashboard');
      }
    } catch (err: any) {
      setError(err.response?.data?.message || 'Invalid email or password');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0F1117] flex items-center justify-center p-6">
      <div className="w-full max-w-md bg-[#161922] border border-white/10 rounded-2xl p-8 shadow-2xl relative overflow-hidden">
        <div className="absolute top-0 right-0 w-32 h-32 bg-[#7C5CFF]/10 blur-3xl rounded-full"></div>
        
        <div className="flex items-center gap-3 mb-8">
          <div className="w-12 h-12 bg-[#7C5CFF] rounded-xl flex items-center justify-center shadow-lg shadow-[#7C5CFF]/30">
            <Wallet className="w-7 h-7 text-white" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white tracking-tight">FinWise AI</h1>
            <p className="text-xs text-slate-400">Expense Management System</p>
          </div>
        </div>

        <h2 className="text-xl font-semibold text-white mb-2">Sign in to your account</h2>
        <p className="text-sm text-slate-400 mb-6">Welcome back! Access your personal financial dashboard.</p>

        {error && (
          <div className="mb-4 p-3 bg-[#EF4444]/10 border border-[#EF4444]/20 rounded-xl text-xs text-[#EF4444]">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-1.5 uppercase">Email Address</label>
            <div className="relative">
              <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@finwise.ai"
                className="w-full bg-[#0F1117] border border-white/10 rounded-xl pl-10 pr-4 py-2.5 text-sm text-slate-200 focus:outline-none focus:border-[#7C5CFF]"
              />
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="block text-xs font-semibold text-slate-300 uppercase">Password</label>
              <Link to="/forgot-password" className="text-xs text-[#7C5CFF] hover:underline font-medium">
                Forgot password?
              </Link>
            </div>
            <div className="relative">
              <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full bg-[#0F1117] border border-white/10 rounded-xl pl-10 pr-4 py-2.5 text-sm text-slate-200 focus:outline-none focus:border-[#7C5CFF]"
              />
            </div>
          </div>


          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 bg-[#7C5CFF] hover:bg-[#6b47ff] text-white font-semibold rounded-xl transition-all shadow-lg shadow-[#7C5CFF]/25 flex items-center justify-center gap-2 mt-6"
          >
            {loading ? 'Signing in...' : 'Sign In'}
            <ArrowRight className="w-4 h-4" />
          </button>
        </form>

        <p className="text-center text-xs text-slate-400 mt-6">
          Don't have an account?{' '}
          <Link to="/register" className="text-[#7C5CFF] font-semibold hover:underline">
            Register now
          </Link>
        </p>
      </div>
    </div>
  );
};
