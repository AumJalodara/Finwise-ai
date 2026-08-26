import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Wallet, Mail, ArrowRight, CheckCircle2, AlertTriangle } from 'lucide-react';
import { api } from '@/services/api';

export const ForgotPassword: React.FC = () => {
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setMessage(null);
    setError(null);

    try {
      const res = await api.post('/auth/forgot-password', { email });
      if (res.data.success) {
        setMessage(res.data.message || 'If an account exists for this email, password reset instructions have been sent.');
      }
    } catch (err: any) {
      console.error('Forgot password request error:', err);
      setError(err.response?.data?.message || 'Failed to submit request. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0F1117] flex items-center justify-center p-6">
      <div className="w-full max-w-md bg-[#161922] border border-white/10 rounded-2xl p-8 shadow-2xl relative overflow-hidden space-y-6">
        <div className="absolute top-0 right-0 w-32 h-32 bg-[#7C5CFF]/10 blur-3xl rounded-full"></div>

        {/* Brand Header */}
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 bg-[#7C5CFF] rounded-xl flex items-center justify-center shadow-lg shadow-[#7C5CFF]/30">
            <Wallet className="w-7 h-7 text-white" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white tracking-tight">FinWise AI</h1>
            <p className="text-xs text-slate-400">Account Recovery</p>
          </div>
        </div>

        <div className="space-y-1">
          <h2 className="text-xl font-semibold text-white">Forgot your password?</h2>
          <p className="text-sm text-slate-400">
            Enter your registered email address and we'll send you instructions to reset your password.
          </p>
        </div>

        {/* Status Alerts */}
        {message && (
          <div className="p-4 rounded-xl bg-[#10B981]/10 border border-[#10B981]/30 text-[#10B981] text-xs flex items-start gap-2.5">
            <CheckCircle2 className="w-5 h-5 shrink-0 mt-0.5" />
            <span>{message}</span>
          </div>
        )}

        {error && (
          <div className="p-4 rounded-xl bg-[#EF4444]/10 border border-[#EF4444]/30 text-[#EF4444] text-xs flex items-start gap-2.5">
            <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5" />
            <span>{error}</span>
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

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 bg-[#7C5CFF] hover:bg-[#6b47ff] disabled:opacity-50 text-white font-semibold rounded-xl transition-all shadow-lg shadow-[#7C5CFF]/25 flex items-center justify-center gap-2"
          >
            {loading ? 'Sending Instructions...' : 'Send Reset Instructions'}
            <ArrowRight className="w-4 h-4" />
          </button>
        </form>

        <div className="text-center pt-2">
          <Link to="/login" className="text-xs text-slate-400 hover:text-white font-medium transition-colors">
            ← Back to Sign In
          </Link>
        </div>
      </div>
    </div>
  );
};
