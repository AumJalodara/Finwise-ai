import React, { useEffect, useState } from 'react';
import { Plus, Target, CheckCircle2, Calendar, ShieldCheck, DollarSign } from 'lucide-react';
import { api } from '@/services/api';
import { Goal } from '@/types';
import { formatINR } from '@/utils/indianLocalization';

export const Goals: React.FC = () => {
  const [goals, setGoals] = useState<Goal[]>([]);
  const [loading, setLoading] = useState(true);

  // Modal State
  const [showGoalModal, setShowGoalModal] = useState(false);
  const [showDepositModal, setShowDepositModal] = useState(false);
  const [activeGoalId, setActiveGoalId] = useState<string | null>(null);

  // Goal Form
  const [title, setTitle] = useState('');
  const [targetAmount, setTargetAmount] = useState('');
  const [currentAmount, setCurrentAmount] = useState('');
  const [targetDate, setTargetDate] = useState('');
  const [category, setCategory] = useState('Emergency Reserve');

  // Deposit Form
  const [depositAmount, setDepositAmount] = useState('');
  const [depositNote, setDepositNote] = useState('');

  const fetchGoals = async () => {
    try {
      const res = await api.get('/goals');
      if (res.data.success) {
        setGoals(res.data.data);
      }
    } catch (err) {
      console.error('Failed to load goals', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchGoals();
  }, []);

  const handleCreateGoal = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await api.post('/goals', {
        title,
        target_amount: parseFloat(targetAmount),
        current_amount: currentAmount ? parseFloat(currentAmount) : 0,
        target_date: targetDate,
        category,
      });

      if (res.data.success) {
        setShowGoalModal(false);
        setTitle('');
        setTargetAmount('');
        setCurrentAmount('');
        fetchGoals();
      }
    } catch (err) {
      console.error('Error creating goal', err);
    }
  };

  const handleAddDeposit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeGoalId) return;

    try {
      const res = await api.post(`/goals/${activeGoalId}/contribute`, {
        amount: parseFloat(depositAmount),
        note: depositNote || undefined,
        date: new Date().toISOString().split('T')[0],
      });

      if (res.data.success) {
        setShowDepositModal(false);
        setDepositAmount('');
        setDepositNote('');
        fetchGoals();
      }
    } catch (err) {
      console.error('Error adding contribution', err);
    }
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white tracking-tight">Financial Goals</h2>
          <p className="text-sm text-slate-400">Track target savings, house deposits, and emergency reserves.</p>
        </div>
        <button
          onClick={() => setShowGoalModal(true)}
          className="px-4 py-2.5 bg-[#7C5CFF] hover:bg-[#6b47ff] text-white font-medium rounded-xl text-sm transition-all shadow-lg shadow-[#7C5CFF]/20 flex items-center gap-2"
        >
          <Plus className="w-4 h-4" />
          Create New Goal
        </button>
      </div>

      {/* Goal Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {goals.map((g) => (
          <div key={g.id} className="glass-card p-6 rounded-2xl space-y-4 relative overflow-hidden flex flex-col justify-between">
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div
                    className="w-10 h-10 rounded-xl flex items-center justify-center font-bold text-white text-xs"
                    style={{ backgroundColor: g.color || '#10B981' }}
                  >
                    <Target className="w-5 h-5" />
                  </div>
                  <div>
                    <h3 className="font-bold text-white text-base">{g.title}</h3>
                    <p className="text-xs text-slate-400">{g.category}</p>
                  </div>
                </div>
                {g.status === 'COMPLETED' ? (
                  <span className="px-2.5 py-1 bg-[#10B981]/10 text-[#10B981] rounded-full text-xs font-bold flex items-center gap-1">
                    <CheckCircle2 className="w-3.5 h-3.5" /> Achieved
                  </span>
                ) : (
                  <span className="text-xs font-bold text-slate-300">{g.completion_percentage}%</span>
                )}
              </div>

              {/* Progress Ring / Bar */}
              <div className="space-y-1.5 pt-2">
                <div className="h-3 w-full bg-white/5 rounded-full overflow-hidden">
                  <div
                    className="h-full rounded-full transition-all duration-500"
                    style={{
                      width: `${Math.min(100, g.completion_percentage)}%`,
                      backgroundColor: g.color || '#10B981',
                    }}
                  ></div>
                </div>
                <div className="flex justify-between text-xs font-medium">
                  <span className="text-slate-400">Saved: {formatINR(g.current_amount)}</span>
                  <span className="text-slate-400">Target: {formatINR(g.target_amount)}</span>
                </div>
              </div>

              <div className="p-3 bg-[#0F1117]/80 rounded-xl border border-white/5 space-y-1 text-xs text-slate-300">
                <div className="flex items-center justify-between">
                  <span className="text-slate-400 flex items-center gap-1"><Calendar className="w-3.5 h-3.5" /> Target Date:</span>
                  <span className="font-semibold text-white">{g.target_date}</span>
                </div>
                {g.status !== 'COMPLETED' && (
                  <div className="flex items-center justify-between pt-1 border-t border-white/5">
                    <span className="text-slate-400">Monthly Savings Needed:</span>
                    <span className="font-bold text-[#10B981]">{formatINR(g.monthly_recommended_savings)}</span>
                  </div>
                )}
              </div>
            </div>

            {g.status !== 'COMPLETED' && (
              <button
                onClick={() => { setActiveGoalId(g.id); setShowDepositModal(true); }}
                className="w-full py-2.5 bg-white/10 hover:bg-white/15 text-white font-semibold text-xs rounded-xl transition-colors mt-2"
              >
                + Add Deposit / Contribution
              </button>
            )}
          </div>
        ))}
      </div>

      {/* Goal Create Modal */}
      {showGoalModal && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-md bg-[#161922] border border-white/10 rounded-2xl p-6 space-y-4">
            <h3 className="text-xl font-bold text-white">Create Savings Goal</h3>

            <form onSubmit={handleCreateGoal} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Goal Title</label>
                <input
                  type="text"
                  required
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g. Emergency Reserve, Goa Trip"
                  className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-slate-200"
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Target Amount (₹)</label>
                  <input
                    type="number"
                    required
                    value={targetAmount}
                    onChange={(e) => setTargetAmount(e.target.value)}
                    placeholder="e.g. 500000"
                    className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-slate-200"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Initial Saved (₹)</label>
                  <input
                    type="number"
                    value={currentAmount}
                    onChange={(e) => setCurrentAmount(e.target.value)}
                    placeholder="0"
                    className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-slate-200"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Target Completion Date</label>
                <input
                  type="date"
                  required
                  value={targetDate}
                  onChange={(e) => setTargetDate(e.target.value)}
                  className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-slate-200"
                />
              </div>

              <div className="flex items-center justify-end gap-3 pt-4 border-t border-white/10">
                <button
                  type="button"
                  onClick={() => setShowGoalModal(false)}
                  className="px-4 py-2 text-xs font-semibold text-slate-400 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-[#7C5CFF] hover:bg-[#6b47ff] text-white text-xs font-bold rounded-xl"
                >
                  Save Goal
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Deposit Modal */}
      {showDepositModal && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-sm bg-[#161922] border border-white/10 rounded-2xl p-6 space-y-4">
            <h3 className="text-xl font-bold text-white">Add Contribution</h3>

            <form onSubmit={handleAddDeposit} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Contribution Amount (₹)</label>
                <input
                  type="number"
                  required
                  value={depositAmount}
                  onChange={(e) => setDepositAmount(e.target.value)}
                  placeholder="e.g. 5000"
                  className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-slate-200"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Note (Optional)</label>
                <input
                  type="text"
                  value={depositNote}
                  onChange={(e) => setDepositNote(e.target.value)}
                  placeholder="e.g. August salary contribution"
                  className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-slate-200"
                />
              </div>

              <div className="flex items-center justify-end gap-3 pt-4 border-t border-white/10">
                <button
                  type="button"
                  onClick={() => setShowDepositModal(false)}
                  className="px-4 py-2 text-xs font-semibold text-slate-400 hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-[#10B981] hover:bg-[#059669] text-white text-xs font-bold rounded-xl"
                >
                  Add Deposit
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
