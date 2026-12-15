import React, { useEffect, useState } from 'react';
import {
  TrendingUp,
  TrendingDown,
  DollarSign,
  Wallet,
  PieChart,
  Plus,
  ArrowUpRight,
  ArrowDownRight,
  ShieldCheck,
  Bot
} from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';
import { api } from '@/services/api';
import { DashboardSummary } from '@/types';
import { formatINR } from '@/utils/indianLocalization';
import { useNavigate } from 'react-router-dom';

import { AIInsightsPanel } from '@/components/AIInsightsPanel';

export const Dashboard: React.FC = () => {

  const navigate = useNavigate();
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchDashboard = async () => {
    try {
      const res = await api.get('/dashboard/summary');
      if (res.data.success) {
        setData(res.data.data);
      }
    } catch (err) {
      console.error('Failed to load dashboard:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboard();
  }, []);

  if (loading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-28 bg-white/5 rounded-2xl"></div>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-32 bg-white/5 rounded-2xl"></div>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Top Welcome Banner */}
      <div className="glass-card p-6 rounded-2xl relative overflow-hidden flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
        <div className="z-10">
          <h2 className="text-2xl font-bold text-white tracking-tight">Financial Overview</h2>
          <p className="text-sm text-slate-400 mt-1">Here is your live personal cashflow and budget analytics.</p>
        </div>
        <div className="flex items-center gap-3 z-10 flex-wrap">
          <button
            onClick={() => navigate('/analytics')}
            className="px-4 py-2.5 bg-[#0F1117] border border-white/10 hover:border-white/20 text-white font-medium rounded-xl text-sm transition-all flex items-center gap-2"
          >
            <TrendingUp className="w-4 h-4 text-[#7C5CFF]" />
            View Analytics
          </button>
          <button
            onClick={() => navigate('/chat')}
            className="px-4 py-2.5 bg-[#0F1117] border border-white/10 hover:border-white/20 text-white font-medium rounded-xl text-sm transition-all flex items-center gap-2"
          >
            <Bot className="w-4 h-4 text-[#10B981]" />
            Ask FinWise AI
          </button>
          <button
            onClick={() => navigate('/transactions')}
            className="px-4 py-2.5 bg-[#7C5CFF] hover:bg-[#6b47ff] text-white font-medium rounded-xl text-sm transition-all shadow-lg shadow-[#7C5CFF]/20 flex items-center gap-2"
          >
            <Plus className="w-4 h-4" />
            Add Transaction
          </button>
        </div>
      </div>

      {/* 4 Summary Stat Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
        {/* Total Income */}
        <div className="glass-card p-6 rounded-2xl border-l-4 border-l-[#10B981]">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase text-slate-400">Total Income (This Month)</span>
            <div className="p-2 bg-[#10B981]/10 text-[#10B981] rounded-xl">
              <TrendingUp className="w-5 h-5" />
            </div>
          </div>
          <h3 className="text-2xl font-bold text-white mt-3">{formatINR(data?.total_income || 0)}</h3>
          <p className="text-xs text-[#10B981] mt-2 flex items-center gap-1 font-medium">
            <ArrowUpRight className="w-3.5 h-3.5" /> Direct credited income
          </p>
        </div>

        {/* Total Expense */}
        <div className="glass-card p-6 rounded-2xl border-l-4 border-l-[#EF4444]">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase text-slate-400">Total Expense (This Month)</span>
            <div className="p-2 bg-[#EF4444]/10 text-[#EF4444] rounded-xl">
              <TrendingDown className="w-5 h-5" />
            </div>
          </div>
          <h3 className="text-2xl font-bold text-white mt-3">{formatINR(data?.total_expense || 0)}</h3>
          <p className="text-xs text-[#EF4444] mt-2 flex items-center gap-1 font-medium">
            <ArrowDownRight className="w-3.5 h-3.5" /> Total spent cashflow
          </p>
        </div>

        {/* Savings */}
        <div className="glass-card p-6 rounded-2xl border-l-4 border-l-[#3B82F6]">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase text-slate-400">Monthly Savings</span>
            <div className="p-2 bg-[#3B82F6]/10 text-[#3B82F6] rounded-xl">
              <Wallet className="w-5 h-5" />
            </div>
          </div>
          <h3 className="text-2xl font-bold text-white mt-3">{formatINR(data?.monthly_savings || 0)}</h3>
          <p className="text-xs text-slate-400 mt-2 font-medium">
            Savings Rate: <span className="text-[#3B82F6] font-bold">{data?.savings_rate || 0}%</span>
          </p>
        </div>

        {/* Net Worth */}
        <div className="glass-card p-6 rounded-2xl border-l-4 border-l-[#7C5CFF]">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase text-slate-400">Estimated Net Worth</span>
            <div className="p-2 bg-[#7C5CFF]/10 text-[#7C5CFF] rounded-xl">
              <ShieldCheck className="w-5 h-5" />
            </div>
          </div>
          <h3 className="text-2xl font-bold text-white mt-3">{formatINR(data?.net_worth || 0)}</h3>
          <p className="text-xs text-[#7C5CFF] mt-2 font-medium">Savings + Financial Goals</p>
        </div>
      </div>

      {/* AI Insights & Spend Intelligence Panel */}
      <AIInsightsPanel />


      {/* Chart & Top Categories Row */}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recharts Bar Chart */}
        <div className="lg:col-span-2 glass-card p-6 rounded-2xl space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-white text-lg">Income vs Expense Trend</h3>
            <span className="text-xs text-slate-400">Last 6 Months</span>
          </div>
          <div className="h-72 w-full pt-4">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.monthly_summary || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#ffffff10" vertical={false} />
                <XAxis dataKey="month" stroke="#94a3b8" fontSize={12} />
                <YAxis stroke="#94a3b8" fontSize={12} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#161922', borderColor: '#ffffff20', borderRadius: '12px', color: '#fff' }}
                  formatter={(value: any) => [formatINR(value), '']}
                />
                <Bar dataKey="income" fill="#10B981" radius={[6, 6, 0, 0]} name="Income" />
                <Bar dataKey="expense" fill="#EF4444" radius={[6, 6, 0, 0]} name="Expense" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Top Spending Categories */}
        <div className="glass-card p-6 rounded-2xl space-y-6">
          <h3 className="font-bold text-white text-lg">Top Spending Categories</h3>
          <div className="space-y-4">
            {data?.top_categories?.map((cat, idx) => (
              <div key={idx} className="space-y-1.5">
                <div className="flex justify-between text-xs font-semibold">
                  <span className="text-slate-200">{cat.name}</span>
                  <span className="text-slate-300">{formatINR(cat.amount)}</span>
                </div>
                <div className="h-2 w-full bg-white/5 rounded-full overflow-hidden">
                  <div
                    className="h-full rounded-full transition-all duration-500"
                    style={{ width: `${Math.min(100, cat.percentage)}%`, backgroundColor: cat.color || '#7C5CFF' }}
                  ></div>
                </div>
              </div>
            ))}
            {(!data?.top_categories || data.top_categories.length === 0) && (
              <p className="text-xs text-slate-500 py-4 text-center">No expenses recorded this month.</p>
            )}
          </div>
        </div>
      </div>

      {/* Recent Transactions List */}
      <div className="glass-card p-6 rounded-2xl space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="font-bold text-white text-lg">Recent Transactions</h3>
          <button
            onClick={() => navigate('/transactions')}
            className="text-xs text-[#7C5CFF] font-semibold hover:underline"
          >
            View All
          </button>
        </div>

        <div className="divide-y divide-white/5">
          {data?.recent_transactions?.map((t) => (
            <div key={t.id} className="py-3 flex items-center justify-between text-sm">
              <div className="flex items-center gap-3">
                <div
                  className="w-10 h-10 rounded-xl flex items-center justify-center font-bold text-white text-xs"
                  style={{ backgroundColor: t.category?.color || (t.type === 'INCOME' ? '#10B981' : '#EF4444') }}
                >
                  {t.type === 'INCOME' ? '+' : '-'}
                </div>
                <div>
                  <p className="font-medium text-white">{t.merchant || t.category?.name || 'Transaction'}</p>
                  <p className="text-xs text-slate-400">{t.payment_method} • {t.date}</p>
                </div>
              </div>
              <span className={`font-bold ${t.type === 'INCOME' ? 'text-[#10B981]' : 'text-white'}`}>
                {t.type === 'INCOME' ? '+' : '-'}{formatINR(t.amount)}
              </span>
            </div>
          ))}
          {(!data?.recent_transactions || data.recent_transactions.length === 0) && (
            <p className="text-xs text-slate-500 py-4 text-center">No recent transactions found.</p>
          )}
        </div>
      </div>
    </div>
  );
};
