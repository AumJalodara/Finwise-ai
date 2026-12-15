import React, { useEffect, useState } from 'react';
import { Plus, PieChart, AlertTriangle, Lightbulb, CheckCircle } from 'lucide-react';
import { api } from '@/services/api';
import { Budget, Category, BudgetSuggestion } from '@/types';
import { formatINR } from '@/utils/indianLocalization';

export const Budgets: React.FC = () => {
  const [budgets, setBudgets] = useState<Budget[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [suggestions, setSuggestions] = useState<BudgetSuggestion[]>([]);
  const [loading, setLoading] = useState(true);

  // Modal State
  const [showModal, setShowModal] = useState(false);
  const [categoryId, setCategoryId] = useState('');
  const [limit, setLimit] = useState('');
  const [alertThreshold, setAlertThreshold] = useState('80');

  const [saveError, setSaveError] = useState('');
  const fetchBudgets = async () => {
    try {
      const res = await api.get('/budgets');
      if (res.data.success) {
        setBudgets(res.data.data);
      }
    } catch (err) {
      console.error('Failed to load budgets', err);
    }
  };

  const fetchSuggestions = async () => {
    try {
      const res = await api.get('/budgets/suggestions');
      if (res.data.success) {
        setSuggestions(res.data.data);
      }
    } catch (err) {
      console.error('Failed to load suggestions', err);
    }
  };

  const fetchCategories = async () => {
    try {
      const res = await api.get('/categories?type=EXPENSE');
      if (res.data.success) {
        setCategories(res.data.data);
      }
    } catch (err) {
      console.error('Failed to load categories', err);
    }
  };

  useEffect(() => {
    Promise.all([fetchBudgets(), fetchSuggestions(), fetchCategories()]).finally(() => setLoading(false));
  }, []);

  const handleSaveBudget = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaveError('');
    try {
      const today = new Date();
      const res = await api.post('/budgets', {
        category_id: categoryId || undefined,
        amount_limit: parseFloat(limit),
        month: today.getMonth() + 1,
        year: today.getFullYear(),
        alert_threshold: parseFloat(alertThreshold),
      });

      if (res.data.success) {
        setShowModal(false);
        setLimit('');
        fetchBudgets();
      }
    } catch (err) {
      setSaveError('Budget could not be saved. Check the limit and category and try again.');
    }
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white tracking-tight">Budget Management</h2>
          <p className="text-sm text-slate-400">Set spending limits and prevent monthly overspending.</p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="px-4 py-2.5 bg-[#7C5CFF] hover:bg-[#6b47ff] text-white font-medium rounded-xl text-sm transition-all shadow-lg shadow-[#7C5CFF]/20 flex items-center gap-2"
        >
          <Plus className="w-4 h-4" />
          Set New Budget
        </button>
      </div>

      {/* AI Budget Suggestions Banner */}
      {suggestions.length > 0 && (
        <div className="glass-card p-6 rounded-2xl ai-gradient-border space-y-3">
          <div className="flex items-center gap-2 text-[#7C5CFF] font-bold text-sm">
            <Lightbulb className="w-5 h-5" />
            <span>FinWise AI Budget Recommendations</span>
          </div>
          <p className="text-xs text-slate-300">
            Based on your past 3 months spending patterns, we recommend the following category thresholds:
          </p>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-2">
            {suggestions.slice(0, 3).map((s, idx) => (
              <div key={idx} className="bg-[#0F1117]/80 p-3 rounded-xl border border-white/5 space-y-1">
                <p className="font-semibold text-xs text-white">{s.category_name}</p>
                <p className="text-xs text-[#10B981] font-bold">Suggested Limit: {formatINR(s.suggested_limit)}</p>
                <p className="text-[11px] text-slate-400">{s.reason}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Budget Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {budgets.map((b) => {
          const isOver = b.is_over_budget;
          const isWarning = b.percentage_used >= b.alert_threshold;

          return (
            <div key={b.id} className="glass-card p-6 rounded-2xl space-y-4 relative overflow-hidden">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="font-bold text-white text-base">
                    {b.category?.name || 'Overall Monthly Limit'}
                  </h3>
                  <p className="text-xs text-slate-400">Target Limit: {formatINR(b.amount_limit)}</p>
                </div>
                <div
                  className={`p-2 rounded-xl text-xs font-bold ${
                    isOver
                      ? 'bg-[#EF4444]/10 text-[#EF4444]'
                      : isWarning
                      ? 'bg-[#F59E0B]/10 text-[#F59E0B]'
                      : 'bg-[#10B981]/10 text-[#10B981]'
                  }`}
                >
                  {b.percentage_used}%
                </div>
              </div>

              {/* Progress Bar */}
              <div className="space-y-1.5">
                <div className="h-3 w-full bg-white/5 rounded-full overflow-hidden">
                  <div
                    className="h-full rounded-full transition-all duration-500"
                    style={{
                      width: `${Math.min(100, b.percentage_used)}%`,
                      backgroundColor: isOver ? '#EF4444' : isWarning ? '#F59E0B' : '#10B981',
                    }}
                  ></div>
                </div>
                <div className="flex justify-between text-xs font-medium">
                  <span className="text-slate-400">Spent: {formatINR(b.spent_amount)}</span>
                  <span className={b.remaining_amount < 0 ? 'text-[#EF4444] font-bold' : 'text-slate-400'}>
                    {b.remaining_amount < 0 ? 'Over limit by ' : 'Remaining: '}
                    {formatINR(Math.abs(b.remaining_amount))}
                  </span>
                </div>
              </div>

              {isOver && (
                <div className="p-2.5 bg-[#EF4444]/10 border border-[#EF4444]/20 rounded-xl text-xs text-[#EF4444] flex items-center gap-2">
                  <AlertTriangle className="w-4 h-4 shrink-0" />
                  <span>Budget exceeded for this month!</span>
                </div>
              )}
            </div>
          );
        })}

        {budgets.length === 0 && !loading && (
          <div className="col-span-full text-center py-12 glass-card rounded-2xl text-slate-500 space-y-3">
            <PieChart className="w-10 h-10 mx-auto text-slate-600" />
            <p className="text-sm">No monthly budgets configured yet.</p>
          </div>
        )}
      </div>

      {/* Add/Edit Budget Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-md bg-[#161922] border border-white/10 rounded-2xl p-6 space-y-4">
            <h3 className="text-xl font-bold text-white">Set Monthly Budget</h3>

            {saveError && <p role="alert" className="text-red-300">{saveError}</p>}
            <form onSubmit={handleSaveBudget} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Category</label>
                <select
                  value={categoryId}
                  onChange={(e) => setCategoryId(e.target.value)}
                  className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-slate-200"
                >
                  <option value="">Overall Monthly Budget (All Expenses)</option>
                  {categories.map((c) => (
                    <option key={c.id} value={c.id}>{c.name}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Monthly Limit (₹)</label>
                <input
                  type="number"
                  step="100"
                  required
                  value={limit}
                  onChange={(e) => setLimit(e.target.value)}
                  placeholder="e.g. 15000"
                  className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-slate-200"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Alert Threshold (%)</label>
                <input
                  type="number"
                  required
                  value={alertThreshold}
                  onChange={(e) => setAlertThreshold(e.target.value)}
                  placeholder="80"
                  className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-slate-200"
                />
              </div>

              <div className="flex items-center justify-end gap-3 pt-4 border-t border-white/10">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 text-xs font-semibold text-slate-400 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-[#7C5CFF] hover:bg-[#6b47ff] text-white text-xs font-bold rounded-xl"
                >
                  Save Budget
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
