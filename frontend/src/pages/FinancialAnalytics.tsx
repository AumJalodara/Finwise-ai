import React, { useEffect, useState } from 'react';
import {
  TrendingUp,
  TrendingDown,
  AlertTriangle,
  ShieldAlert,
  Zap,
  Target,
  RefreshCw,
  Info,
  DollarSign,
  ArrowUpRight,
  ArrowDownRight,
  PieChart as PieChartIcon,
  Calendar,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  CartesianGrid,
  LineChart,
  Line,
} from 'recharts';
import { getFinancialAnalytics } from '@/services/api';
import { FinancialAnalyticsResponse } from '@/types';

export const FinancialAnalytics: React.FC = () => {
  const [months, setMonths] = useState<number>(6);
  const [data, setData] = useState<FinancialAnalyticsResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchAnalytics = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await getFinancialAnalytics(months);
      setData(res);
    } catch (err: any) {
      setError(err?.response?.data?.detail || err?.message || 'Failed to load financial analytics.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAnalytics();
  }, [months]);

  if (loading && !data) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px] space-y-4">
        <RefreshCw className="w-8 h-8 text-indigo-600 animate-spin" />
        <p className="text-sm font-medium text-slate-600">Analyzing your financial history...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-6 max-w-4xl mx-auto">
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-xl flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <AlertTriangle className="w-5 h-5 text-red-500" />
            <span>{error}</span>
          </div>
          <button
            onClick={fetchAnalytics}
            className="px-3 py-1 bg-red-600 text-white text-xs font-semibold rounded-lg hover:bg-red-700 transition"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  const latestTrend = data?.trends && data.trends.length > 0 ? data.trends[data.trends.length - 1] : null;

  return (
    <div className="p-4 md:p-8 max-w-7xl mx-auto space-y-8">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold text-slate-900 flex items-center gap-2">
            <TrendingUp className="w-7 h-7 text-indigo-600" />
            Advanced Financial Analytics
          </h1>
          <p className="text-slate-500 text-sm mt-1">
            Predictive intelligence, cash flow trends, and financial risk detection derived strictly from your financial data.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <div className="flex items-center bg-white border border-slate-200 rounded-lg p-1 shadow-sm text-xs font-medium">
            <Calendar className="w-4 h-4 text-slate-400 ml-2 mr-1" />
            {[3, 6, 12, 24].map((m) => (
              <button
                key={m}
                onClick={() => setMonths(m)}
                className={`px-3 py-1.5 rounded-md transition ${
                  months === m ? 'bg-indigo-600 text-white font-semibold' : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                {m}M
              </button>
            ))}
          </div>

          <button
            onClick={fetchAnalytics}
            className="p-2 bg-white border border-slate-200 text-slate-700 rounded-lg hover:bg-slate-50 transition shadow-sm"
            title="Refresh Analytics"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* Section A: Financial Overview Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        {/* Income Card */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm relative overflow-hidden">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Current Income</span>
            <div className="w-8 h-8 rounded-full bg-emerald-50 text-emerald-600 flex items-center justify-center">
              <ArrowUpRight className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3">
            <span className="text-2xl font-bold text-slate-900">
              ₹{latestTrend ? latestTrend.income.toLocaleString() : '0'}
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-2">Selected month income</p>
        </div>

        {/* Expense Card */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm relative overflow-hidden">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Current Expenses</span>
            <div className="w-8 h-8 rounded-full bg-rose-50 text-rose-600 flex items-center justify-center">
              <ArrowDownRight className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3">
            <span className="text-2xl font-bold text-slate-900">
              ₹{latestTrend ? latestTrend.expenses.toLocaleString() : '0'}
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-2">Selected month outflow</p>
        </div>

        {/* Net Cash Flow Card */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm relative overflow-hidden">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Net Cash Flow</span>
            <div
              className={`w-8 h-8 rounded-full flex items-center justify-center ${
                data?.cash_flow.financial_stability_indicator === 'positive'
                  ? 'bg-emerald-50 text-emerald-600'
                  : data?.cash_flow.financial_stability_indicator === 'negative'
                  ? 'bg-rose-50 text-rose-600'
                  : 'bg-slate-100 text-slate-600'
              }`}
            >
              <Zap className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span
              className={`text-2xl font-bold ${
                (data?.cash_flow.current_month_cash_flow || 0) >= 0 ? 'text-emerald-600' : 'text-rose-600'
              }`}
            >
              ₹{data?.cash_flow.current_month_cash_flow.toLocaleString() || '0'}
            </span>
            <span
              className={`text-xs font-semibold px-2 py-0.5 rounded-full uppercase ${
                data?.cash_flow.cash_flow_trend === 'improving'
                  ? 'bg-emerald-100 text-emerald-800'
                  : data?.cash_flow.cash_flow_trend === 'declining'
                  ? 'bg-rose-100 text-rose-800'
                  : 'bg-slate-100 text-slate-700'
              }`}
            >
              {data?.cash_flow.cash_flow_trend || 'stable'}
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-2">Income − Expenses</p>
        </div>

        {/* Savings Rate Card */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm relative overflow-hidden">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Savings Rate</span>
            <div className="w-8 h-8 rounded-full bg-indigo-50 text-indigo-600 flex items-center justify-center">
              <DollarSign className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3">
            <span
              className={`text-2xl font-bold ${
                (latestTrend?.savings_rate || 0) >= 10 ? 'text-indigo-600' : 'text-amber-600'
              }`}
            >
              {latestTrend ? `${latestTrend.savings_rate}%` : '0%'}
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-2">Benchmark: ≥ 10%</p>
        </div>
      </div>

      {/* Section B: Predictive Expense Forecast Card */}
      {data?.forecast && (
        <div className="bg-gradient-to-br from-indigo-900 to-slate-900 text-white p-6 md:p-8 rounded-3xl shadow-xl relative overflow-hidden">
          <div className="absolute top-0 right-0 p-8 opacity-10 pointer-events-none">
            <Zap className="w-64 h-64 text-indigo-300" />
          </div>

          <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-6 relative z-10">
            <div className="space-y-3 max-w-2xl">
              <div className="inline-flex items-center space-x-2 bg-indigo-800/80 px-3 py-1 rounded-full text-xs font-medium text-indigo-200">
                <Zap className="w-3.5 h-3.5 text-amber-400" />
                <span>Deterministic Predictive Intelligence</span>
              </div>
              <h2 className="text-xl md:text-2xl font-bold">Next Month Expense Forecast</h2>
              <p className="text-indigo-200 text-sm leading-relaxed">
                Estimated using a weighted moving average (50% latest month, 30% prior month, 20% third prior month).
              </p>
              <div className="flex items-center space-x-2 text-xs text-indigo-300 pt-1">
                <Info className="w-4 h-4 text-indigo-400 shrink-0" />
                <span>{data.forecast.disclaimer}</span>
              </div>
            </div>

            <div className="bg-white/10 backdrop-blur-md border border-white/10 p-6 rounded-2xl flex flex-col items-center justify-center space-y-2 min-w-[240px]">
              <span className="text-xs uppercase tracking-wider text-indigo-200 font-semibold">Predicted Outflow</span>
              <span className="text-3xl md:text-4xl font-extrabold text-white">
                ₹{data.forecast.predicted_expenses.toLocaleString()}
              </span>
              <div className="flex items-center space-x-2 pt-2">
                <span className="text-xs text-indigo-200">Confidence:</span>
                <span
                  className={`text-xs font-bold px-2 py-0.5 rounded-full capitalize ${
                    data.forecast.confidence_level === 'high'
                      ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
                      : data.forecast.confidence_level === 'medium'
                      ? 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                      : 'bg-rose-500/20 text-rose-300 border border-rose-500/30'
                  }`}
                >
                  {data.forecast.confidence_level} ({data.forecast.historical_months_used}M history)
                </span>
              </div>
              <div className="text-[11px] text-indigo-300 pt-1">
                Hist Avg: ₹{data.forecast.historical_average.toLocaleString()}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Section C: Monthly Trends Chart */}
      <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-bold text-slate-900">Historical Financial Trends</h3>
            <p className="text-xs text-slate-500">Monthly breakdown of income, expenses, and net savings.</p>
          </div>
        </div>

        {data?.trends && data.trends.length > 0 ? (
          <div className="h-72 w-full pt-4">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.trends} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" />
                <XAxis dataKey="month" tickLine={false} stroke="#64748B" fontSize={12} />
                <YAxis tickLine={false} stroke="#64748B" fontSize={12} />
                <Tooltip
                  formatter={(value: any) => [`₹${Number(value).toLocaleString()}`, '']}
                  contentStyle={{ borderRadius: '12px', border: '1px solid #E2E8F0', boxShadow: '0 4px 12px rgba(0,0,0,0.05)' }}
                />
                <Legend iconType="circle" wrapperStyle={{ fontSize: '12px', paddingTop: '10px' }} />
                <Bar dataKey="income" name="Income" fill="#10B981" radius={[4, 4, 0, 0]} />
                <Bar dataKey="expenses" name="Expenses" fill="#EF4444" radius={[4, 4, 0, 0]} />
                <Bar dataKey="savings" name="Net Savings" fill="#6366F1" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <div className="p-8 text-center text-slate-500 text-sm">Not enough data to render trend charts.</div>
        )}
      </div>

      {/* Section D & E: Category Analytics & Goal Projections */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Category Analytics */}
        <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-bold text-slate-900 flex items-center gap-2">
              <PieChartIcon className="w-5 h-5 text-indigo-600" />
              Category Spending Dynamics
            </h3>
            <span className="text-xs font-medium text-slate-500">Current vs Previous</span>
          </div>

          <div className="divide-y divide-slate-100 max-h-96 overflow-y-auto">
            {data?.category_analytics && data.category_analytics.length > 0 ? (
              data.category_analytics.map((cat, idx) => (
                <div key={idx} className="py-3 flex items-center justify-between">
                  <div>
                    <span className="text-sm font-semibold text-slate-800">{cat.category_name}</span>
                    <div className="text-xs text-slate-400 mt-0.5">
                      Prev: ₹{cat.previous_spending.toLocaleString()} | Avg: ₹{cat.average_monthly_spending.toLocaleString()}
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="text-sm font-bold text-slate-900">₹{cat.current_spending.toLocaleString()}</div>
                    <span
                      className={`text-xs font-semibold px-2 py-0.5 rounded-full inline-block mt-0.5 ${
                        cat.trend === 'increasing'
                          ? 'bg-rose-100 text-rose-700'
                          : cat.trend === 'decreasing'
                          ? 'bg-emerald-100 text-emerald-700'
                          : 'bg-slate-100 text-slate-600'
                      }`}
                    >
                      {cat.percentage_change > 0 ? `+${cat.percentage_change}%` : `${cat.percentage_change}%`}
                    </span>
                  </div>
                </div>
              ))
            ) : (
              <div className="py-8 text-center text-slate-400 text-sm">No category spending records available.</div>
            )}
          </div>
        </div>

        {/* Goal Completion Projections */}
        <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-bold text-slate-900 flex items-center gap-2">
              <Target className="w-5 h-5 text-indigo-600" />
              Goal Completion Projections
            </h3>
          </div>

          <div className="space-y-4 max-h-96 overflow-y-auto">
            {data?.goal_projections && data.goal_projections.length > 0 ? (
              data.goal_projections.map((goal) => {
                const pct = Math.min(100, Math.round((goal.current_amount / goal.target_amount) * 100));
                return (
                  <div key={goal.goal_id} className="p-4 bg-slate-50 rounded-xl border border-slate-100 space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-bold text-slate-900">{goal.goal_name}</span>
                      <span
                        className={`text-xs font-semibold px-2.5 py-0.5 rounded-full capitalize ${
                          goal.projection_status === 'completed'
                            ? 'bg-emerald-100 text-emerald-800'
                            : goal.projection_status === 'on_track'
                            ? 'bg-indigo-100 text-indigo-800'
                            : 'bg-amber-100 text-amber-800'
                        }`}
                      >
                        {goal.projection_status === 'insufficient_history'
                          ? 'Not enough contribution history'
                          : goal.projection_status.replace('_', ' ')}
                      </span>
                    </div>

                    <div className="flex justify-between text-xs text-slate-500">
                      <span>₹{goal.current_amount.toLocaleString()} raised</span>
                      <span>Target: ₹{goal.target_amount.toLocaleString()}</span>
                    </div>

                    <div className="w-full bg-slate-200 rounded-full h-2">
                      <div
                        className={`h-2 rounded-full transition-all ${
                          pct >= 100 ? 'bg-emerald-500' : 'bg-indigo-600'
                        }`}
                        style={{ width: `${pct}%` }}
                      />
                    </div>

                    <div className="flex items-center justify-between text-xs text-slate-600 pt-1">
                      <span>Avg Monthly: ₹{goal.average_monthly_contribution.toLocaleString()}/mo</span>
                      <span className="font-semibold text-indigo-700">
                        {goal.estimated_months_remaining !== null && goal.estimated_months_remaining !== undefined
                          ? `Est. ~${goal.estimated_months_remaining} months left`
                          : 'No projection available'}
                      </span>
                    </div>
                  </div>
                );
              })
            ) : (
              <div className="py-8 text-center text-slate-400 text-sm">No active financial goals set.</div>
            )}
          </div>
        </div>
      </div>

      {/* Section F: Financial Risk Indicators */}
      <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-lg font-bold text-slate-900 flex items-center gap-2">
            <ShieldAlert className="w-5 h-5 text-rose-600" />
            Financial Risk Indicators & Early Warnings
          </h3>
          <span className="text-xs font-semibold px-2.5 py-1 bg-slate-100 text-slate-700 rounded-full">
            {data?.risks.length || 0} Risk Flags Detected
          </span>
        </div>

        {data?.risks && data.risks.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {data.risks.map((risk, idx) => (
              <div
                key={idx}
                className={`p-4 rounded-xl border flex flex-col justify-between space-y-3 ${
                  risk.severity === 'critical'
                    ? 'bg-rose-50/50 border-rose-200'
                    : 'bg-amber-50/50 border-amber-200'
                }`}
              >
                <div className="flex items-start space-x-3">
                  <div className="mt-0.5 shrink-0">
                    {risk.severity === 'critical' ? (
                      <AlertTriangle className="w-5 h-5 text-rose-600" />
                    ) : (
                      <AlertTriangle className="w-5 h-5 text-amber-600" />
                    )}
                  </div>
                  <div>
                    <h4
                      className={`text-sm font-bold ${
                        risk.severity === 'critical' ? 'text-rose-900' : 'text-amber-900'
                      }`}
                    >
                      {risk.title}
                    </h4>
                    <p
                      className={`text-xs mt-1 ${
                        risk.severity === 'critical' ? 'text-rose-700' : 'text-amber-700'
                      }`}
                    >
                      {risk.description}
                    </p>
                  </div>
                </div>

                <div className="pt-2 border-t border-slate-200/50 flex items-center space-x-1 text-xs font-medium text-slate-700">
                  <Zap className="w-3.5 h-3.5 text-indigo-600 shrink-0" />
                  <span>Action: {risk.suggested_action}</span>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="p-6 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-xl text-sm font-medium flex items-center space-x-3">
            <Zap className="w-5 h-5 text-emerald-600 shrink-0" />
            <span>No critical or warning financial risks detected for your account. Outstanding job!</span>
          </div>
        )}
      </div>
    </div>
  );
};
