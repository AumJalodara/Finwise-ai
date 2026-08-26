import React, { useEffect, useState } from 'react';
import { Sparkles, AlertTriangle, AlertOctagon, CheckCircle2, Info, TrendingUp, RefreshCw } from 'lucide-react';
import { api } from '@/services/api';
import { InsightItem, InsightListResponse, InsightSeverity } from '@/types';

export const AIInsightsPanel: React.FC = () => {
  const [data, setData] = useState<InsightListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  const fetchInsights = async () => {
    setLoading(true);
    setError(false);
    try {
      const res = await api.get('/insights');
      if (res.data.success) {
        setData(res.data.data);
      }
    } catch (err) {
      console.error('Failed to load AI Insights:', err);
      setError(true);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchInsights();
  }, []);

  const getSeverityBadge = (severity: InsightSeverity) => {
    switch (severity) {
      case 'CRITICAL':
        return {
          bg: 'bg-[#EF4444]/15 border-[#EF4444]/30 text-[#EF4444]',
          icon: <AlertOctagon className="w-4 h-4 text-[#EF4444]" />,
          label: 'Critical Alert',
        };
      case 'WARNING':
        return {
          bg: 'bg-amber-500/15 border-amber-500/30 text-amber-400',
          icon: <AlertTriangle className="w-4 h-4 text-amber-400" />,
          label: 'Warning',
        };
      case 'SUCCESS':
        return {
          bg: 'bg-[#10B981]/15 border-[#10B981]/30 text-[#10B981]',
          icon: <CheckCircle2 className="w-4 h-4 text-[#10B981]" />,
          label: 'On Track',
        };
      case 'INFO':
      default:
        return {
          bg: 'bg-[#7C5CFF]/15 border-[#7C5CFF]/30 text-[#7C5CFF]',
          icon: <Info className="w-4 h-4 text-[#7C5CFF]" />,
          label: 'Insight',
        };
    }
  };

  if (loading) {
    return (
      <div className="glass-card p-6 rounded-2xl space-y-4 animate-pulse">
        <div className="flex items-center justify-between">
          <div className="h-6 w-48 bg-white/5 rounded-lg"></div>
          <div className="h-5 w-24 bg-white/5 rounded-full"></div>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="h-24 bg-white/5 rounded-xl"></div>
          <div className="h-24 bg-white/5 rounded-xl"></div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="glass-card p-6 rounded-2xl flex items-center justify-between gap-4 border border-white/5">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-white/5 text-slate-400">
            <Sparkles className="w-5 h-5" />
          </div>
          <div>
            <h4 className="text-sm font-semibold text-white">AI Spend Intelligence</h4>
            <p className="text-xs text-slate-400">Insights are updating. Check back shortly.</p>
          </div>
        </div>
        <button
          onClick={fetchInsights}
          className="p-2 rounded-xl bg-white/5 hover:bg-white/10 text-slate-300 transition-colors"
          title="Retry"
        >
          <RefreshCw className="w-4 h-4" />
        </button>
      </div>
    );
  }

  // Cold Start / Insufficient Data State
  if (data && !data.has_sufficient_data) {
    return (
      <div className="glass-card p-6 rounded-2xl relative overflow-hidden border-l-4 border-l-[#7C5CFF]">
        <div className="flex items-start gap-4">
          <div className="p-3 rounded-2xl bg-[#7C5CFF]/20 text-[#7C5CFF]">
            <Sparkles className="w-6 h-6" />
          </div>
          <div className="space-y-1">
            <h3 className="text-base font-bold text-white tracking-tight">AI Insights & Spend Intelligence</h3>
            <p className="text-sm text-slate-300">
              {data.guidance_message || 'Keep tracking your expenses to unlock personalized spending insights.'}
            </p>
            <p className="text-xs text-slate-400 pt-1">
              Add at least 3 transactions to automatically trigger anomaly detection, category trend analysis, and monthly forecasts.
            </p>
          </div>
        </div>
      </div>
    );
  }

  // No Insights Found (User is on track)
  if (!data || !data.insights || data.insights.length === 0) {
    return (
      <div className="glass-card p-6 rounded-2xl border border-white/5 flex items-center gap-4">
        <div className="p-3 rounded-2xl bg-[#10B981]/20 text-[#10B981]">
          <CheckCircle2 className="w-6 h-6" />
        </div>
        <div>
          <h3 className="text-base font-bold text-white tracking-tight">AI Spend Intelligence</h3>
          <p className="text-sm text-slate-300">You're on track — no major spending risks or anomalies detected this month.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="glass-card p-6 rounded-2xl space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-xl bg-[#7C5CFF]/20 text-[#7C5CFF]">
            <Sparkles className="w-5 h-5" />
          </div>
          <div>
            <h3 className="font-bold text-white text-base tracking-tight">AI Insights & Spend Intelligence</h3>
            <p className="text-xs text-slate-400">Deterministic real-time cashflow analysis & trend detection</p>
          </div>
        </div>
        <span className="px-3 py-1 rounded-full text-xs font-semibold bg-[#7C5CFF]/15 border border-[#7C5CFF]/30 text-[#7C5CFF]">
          {data.total_insights} Active Insight{data.total_insights > 1 ? 's' : ''}
        </span>
      </div>

      {/* Insights Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {data.insights.map((item: InsightItem) => {
          const badge = getSeverityBadge(item.severity);
          return (
            <div
              key={item.id}
              className="p-4 rounded-xl bg-[#0F1117]/80 border border-white/5 flex flex-col justify-between gap-3 hover:border-white/10 transition-colors"
            >
              <div className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    {badge.icon}
                    <h4 className="font-semibold text-white text-sm">{item.title}</h4>
                  </div>
                  <span className={`px-2 py-0.5 rounded-md text-[10px] font-bold uppercase border ${badge.bg}`}>
                    {badge.label}
                  </span>
                </div>
                <p className="text-xs text-slate-300 leading-relaxed">{item.message}</p>
              </div>

              {item.metric && (
                <div className="pt-2 border-t border-white/5 flex items-center justify-between text-xs">
                  <span className="text-slate-400 font-medium">{item.metric_label || 'Metric'}</span>
                  <span className="font-bold text-white bg-white/5 px-2.5 py-1 rounded-lg">
                    {item.metric}
                  </span>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
