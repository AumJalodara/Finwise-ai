import React, { useEffect, useState } from 'react';
import {
  Sparkles,
  AlertTriangle,
  AlertOctagon,
  CheckCircle2,
  Info,
  RefreshCw,
  TrendingUp,
  TrendingDown,
  PiggyBank,
  Wallet,
  ArrowRight,
  Lightbulb,
} from 'lucide-react';
import { api, getFinancialInsights } from '@/services/api';
import { InsightItem, InsightListResponse, InsightSeverity, DashboardSummary } from '@/types';
import { Link } from 'react-router-dom';

export const FinancialInsights: React.FC = () => {
  const [data, setData] = useState<InsightListResponse | null>(null);
  const [dashboardSummary, setDashboardSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  const fetchData = async () => {
    setLoading(true);
    setError(false);
    try {
      const [insightsData, dashboardRes] = await Promise.all([
        getFinancialInsights(),
        api.get('/dashboard/summary').catch(() => null),
      ]);
      setData(insightsData);
      if (dashboardRes?.data?.success) {
        setDashboardSummary(dashboardRes.data.data);
      }
    } catch (err) {
      console.error('Failed to load Financial Insights:', err);
      setError(true);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const getSeverityBadge = (severity: InsightSeverity) => {
    switch (severity) {
      case 'CRITICAL':
        return {
          bg: 'bg-[#EF4444]/15 border-[#EF4444]/30 text-[#EF4444]',
          icon: <AlertOctagon className="w-5 h-5 text-[#EF4444]" />,
          label: 'Critical Alert',
        };
      case 'WARNING':
        return {
          bg: 'bg-amber-500/15 border-amber-500/30 text-amber-400',
          icon: <AlertTriangle className="w-5 h-5 text-amber-400" />,
          label: 'Warning',
        };
      case 'SUCCESS':
        return {
          bg: 'bg-[#10B981]/15 border-[#10B981]/30 text-[#10B981]',
          icon: <CheckCircle2 className="w-5 h-5 text-[#10B981]" />,
          label: 'Great Progress',
        };
      case 'INFO':
      default:
        return {
          bg: 'bg-[#7C5CFF]/15 border-[#7C5CFF]/30 text-[#7C5CFF]',
          icon: <Info className="w-5 h-5 text-[#7C5CFF]" />,
          label: 'Financial Insight',
        };
    }
  };

  if (loading) {
    return (
      <div className="space-y-6 max-w-7xl mx-auto p-4 sm:p-6 animate-pulse">
        <div className="h-8 w-64 bg-white/5 rounded-lg"></div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-28 bg-white/5 rounded-2xl"></div>
          ))}
        </div>
        <div className="h-64 bg-white/5 rounded-2xl"></div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="max-w-7xl mx-auto p-4 sm:p-6">
        <div className="glass-card p-8 rounded-2xl flex flex-col items-center justify-center text-center space-y-4">
          <div className="p-4 rounded-full bg-white/5 text-slate-400">
            <Sparkles className="w-8 h-8" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-white">Unable to Load Insights</h3>
            <p className="text-sm text-slate-400 mt-1">
              There was an issue processing your financial analysis. Please try refreshing.
            </p>
          </div>
          <button
            onClick={fetchData}
            className="flex items-center gap-2 px-4 py-2 rounded-xl bg-[#7C5CFF] text-white font-medium hover:bg-[#6b47ff] transition-colors"
          >
            <RefreshCw className="w-4 h-4" />
            Retry Analysis
          </button>
        </div>
      </div>
    );
  }

  const priorityInsights = data?.insights.filter(
    (i) => i.severity === 'CRITICAL' || i.severity === 'WARNING'
  ) || [];
  const standardInsights = data?.insights.filter(
    (i) => i.severity === 'INFO' || i.severity === 'SUCCESS'
  ) || [];

  return (
    <div className="space-y-8 max-w-7xl mx-auto p-4 sm:p-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5">
            <div className="p-2.5 rounded-2xl bg-[#7C5CFF]/20 text-[#7C5CFF]">
              <Sparkles className="w-6 h-6" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-white tracking-tight">AI Financial Insights</h1>
              <p className="text-xs text-slate-400">Smart deterministic financial intelligence & recommendations</p>
            </div>
          </div>
        </div>
        <button
          onClick={fetchData}
          className="flex items-center gap-2 px-4 py-2 rounded-xl bg-white/5 hover:bg-white/10 text-slate-300 text-sm font-medium transition-colors self-start sm:self-auto"
        >
          <RefreshCw className="w-4 h-4" />
          Refresh Analysis
        </button>
      </div>

      {/* A. Financial Health Overview */}
      {dashboardSummary && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="glass-card p-5 rounded-2xl border border-white/5 space-y-2">
            <div className="flex items-center justify-between text-xs text-slate-400 font-medium">
              <span>Monthly Income</span>
              <div className="p-2 rounded-xl bg-[#10B981]/15 text-[#10B981]">
                <TrendingUp className="w-4 h-4" />
              </div>
            </div>
            <p className="text-xl font-bold text-white">₹{dashboardSummary.total_income.toLocaleString('en-IN')}</p>
          </div>

          <div className="glass-card p-5 rounded-2xl border border-white/5 space-y-2">
            <div className="flex items-center justify-between text-xs text-slate-400 font-medium">
              <span>Monthly Expenses</span>
              <div className="p-2 rounded-xl bg-[#EF4444]/15 text-[#EF4444]">
                <TrendingDown className="w-4 h-4" />
              </div>
            </div>
            <p className="text-xl font-bold text-white">₹{dashboardSummary.total_expense.toLocaleString('en-IN')}</p>
          </div>

          <div className="glass-card p-5 rounded-2xl border border-white/5 space-y-2">
            <div className="flex items-center justify-between text-xs text-slate-400 font-medium">
              <span>Net Savings</span>
              <div className="p-2 rounded-xl bg-[#7C5CFF]/15 text-[#7C5CFF]">
                <Wallet className="w-4 h-4" />
              </div>
            </div>
            <p
              className={`text-xl font-bold ${
                dashboardSummary.monthly_savings >= 0 ? 'text-[#10B981]' : 'text-[#EF4444]'
              }`}
            >
              ₹{dashboardSummary.monthly_savings.toLocaleString('en-IN')}
            </p>
          </div>

          <div className="glass-card p-5 rounded-2xl border border-white/5 space-y-2">
            <div className="flex items-center justify-between text-xs text-slate-400 font-medium">
              <span>Savings Rate</span>
              <div className="p-2 rounded-xl bg-amber-500/15 text-amber-400">
                <PiggyBank className="w-4 h-4" />
              </div>
            </div>
            <p className="text-xl font-bold text-white">{dashboardSummary.savings_rate.toFixed(1)}%</p>
          </div>
        </div>
      )}

      {/* D. Empty State / Cold Start */}
      {data && !data.has_sufficient_data && (
        <div className="glass-card p-8 rounded-2xl border-l-4 border-l-[#7C5CFF] space-y-4">
          <div className="flex items-start gap-4">
            <div className="p-3.5 rounded-2xl bg-[#7C5CFF]/20 text-[#7C5CFF]">
              <Sparkles className="w-7 h-7" />
            </div>
            <div className="space-y-2">
              <h3 className="text-lg font-bold text-white">Unlock Personal Financial Insights</h3>
              <p className="text-sm text-slate-300">
                {data.guidance_message || 'Add more transactions to receive personalized financial insights.'}
              </p>
              <p className="text-xs text-slate-400 leading-relaxed">
                Once you log at least 3 transactions, FinWise AI automatically analyzes your spending trends, top expense categories, budget usage, savings velocity, and financial goals.
              </p>
              <div className="pt-2">
                <Link
                  to="/transactions"
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-[#7C5CFF] text-white text-sm font-semibold hover:bg-[#6b47ff] transition-colors"
                >
                  Add Transactions Now
                  <ArrowRight className="w-4 h-4" />
                </Link>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Priority Insights Section */}
      {priorityInsights.length > 0 && (
        <div className="space-y-4">
          <div className="flex items-center gap-2 text-amber-400">
            <AlertTriangle className="w-5 h-5" />
            <h2 className="text-lg font-bold tracking-tight">Priority Financial Actions</h2>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {priorityInsights.map((item: InsightItem) => {
              const badge = getSeverityBadge(item.severity);
              return (
                <div
                  key={item.id}
                  className="glass-card p-6 rounded-2xl border border-white/10 flex flex-col justify-between gap-4 hover:border-white/20 transition-all shadow-lg"
                >
                  <div className="space-y-3">
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2.5">
                        {badge.icon}
                        <h3 className="font-bold text-white text-base">{item.title}</h3>
                      </div>
                      <span className={`px-2.5 py-1 rounded-lg text-xs font-bold uppercase border ${badge.bg}`}>
                        {badge.label}
                      </span>
                    </div>
                    <p className="text-sm text-slate-300 leading-relaxed">{item.message}</p>
                  </div>

                  {item.actionable && (
                    <div className="p-3 rounded-xl bg-white/5 border border-white/5 flex items-start gap-2.5 text-xs text-slate-200">
                      <Lightbulb className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
                      <span>{item.actionable}</span>
                    </div>
                  )}

                  {item.metric && (
                    <div className="pt-3 border-t border-white/5 flex items-center justify-between text-xs">
                      <span className="text-slate-400 font-medium">{item.metric_label || 'Key Metric'}</span>
                      <span className="font-bold text-white bg-white/5 px-3 py-1 rounded-lg text-sm">
                        {item.metric}
                      </span>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Standard Insights Section */}
      {standardInsights.length > 0 && (
        <div className="space-y-4">
          <div className="flex items-center gap-2 text-slate-200">
            <Sparkles className="w-5 h-5 text-[#7C5CFF]" />
            <h2 className="text-lg font-bold tracking-tight">Smart Recommendations & Observations</h2>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {standardInsights.map((item: InsightItem) => {
              const badge = getSeverityBadge(item.severity);
              return (
                <div
                  key={item.id}
                  className="glass-card p-6 rounded-2xl border border-white/5 flex flex-col justify-between gap-4 hover:border-white/10 transition-colors"
                >
                  <div className="space-y-3">
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2.5">
                        {badge.icon}
                        <h3 className="font-bold text-white text-base">{item.title}</h3>
                      </div>
                      <span className={`px-2.5 py-1 rounded-lg text-xs font-bold uppercase border ${badge.bg}`}>
                        {badge.label}
                      </span>
                    </div>
                    <p className="text-sm text-slate-300 leading-relaxed">{item.message}</p>
                  </div>

                  {item.actionable && (
                    <div className="p-3 rounded-xl bg-white/5 border border-white/5 flex items-start gap-2.5 text-xs text-slate-200">
                      <Lightbulb className="w-4 h-4 text-[#7C5CFF] shrink-0 mt-0.5" />
                      <span>{item.actionable}</span>
                    </div>
                  )}

                  {item.metric && (
                    <div className="pt-3 border-t border-white/5 flex items-center justify-between text-xs">
                      <span className="text-slate-400 font-medium">{item.metric_label || 'Key Metric'}</span>
                      <span className="font-bold text-white bg-white/5 px-3 py-1 rounded-lg text-sm">
                        {item.metric}
                      </span>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};
