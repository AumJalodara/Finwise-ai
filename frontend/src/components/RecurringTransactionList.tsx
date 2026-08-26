import React from 'react';
import { Pause, Play, Edit2, Trash2, Calendar, Repeat, ArrowUpRight, ArrowDownRight } from 'lucide-react';
import { RecurringTransaction } from '@/types';
import { formatINR } from '@/utils/indianLocalization';

interface RecurringTransactionListProps {
  items: RecurringTransaction[];
  loading?: boolean;
  onPause: (id: string) => void;
  onResume: (id: string) => void;
  onEdit: (item: RecurringTransaction) => void;
  onDelete: (id: string) => void;
}

export const RecurringTransactionList: React.FC<RecurringTransactionListProps> = ({
  items,
  loading = false,
  onPause,
  onResume,
  onEdit,
  onDelete,
}) => {
  if (loading) {
    return (
      <div className="p-8 text-center text-slate-500 glass-card rounded-2xl">
        Loading recurring transactions...
      </div>
    );
  }

  if (items.length === 0) {
    return (
      <div className="p-8 text-center text-slate-500 glass-card rounded-2xl space-y-2">
        <Repeat className="w-8 h-8 text-slate-600 mx-auto" />
        <p className="font-medium text-slate-400">No recurring transactions found.</p>
        <p className="text-xs text-slate-500">Add your recurring bills, subscriptions, or salaries to automate tracking.</p>
      </div>
    );
  }

  return (
    <div className="glass-card rounded-2xl overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm text-slate-300">
          <thead className="bg-[#0A0C12] text-xs uppercase font-semibold text-slate-400 border-b border-white/5">
            <tr>
              <th className="p-4">Title / Merchant</th>
              <th className="p-4">Frequency</th>
              <th className="p-4">Next Due Date</th>
              <th className="p-4">Payment Method</th>
              <th className="p-4">Status</th>
              <th className="p-4 text-right">Amount</th>
              <th className="p-4 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {items.map((item) => (
              <tr key={item.id} className="hover:bg-white/[0.02] transition-colors">
                <td className="p-4 font-medium text-white">
                  <div className="flex items-center gap-3">
                    <div
                      className={`p-2 rounded-xl text-white ${
                        item.type === 'INCOME' ? 'bg-[#10B981]/20 text-[#10B981]' : 'bg-[#7C5CFF]/20 text-[#7C5CFF]'
                      }`}
                    >
                      {item.type === 'INCOME' ? (
                        <ArrowUpRight className="w-4 h-4" />
                      ) : (
                        <ArrowDownRight className="w-4 h-4" />
                      )}
                    </div>
                    <div>
                      <p className="font-semibold text-white">{item.title}</p>
                      {item.merchant && <p className="text-xs text-slate-400">{item.merchant}</p>}
                    </div>
                  </div>
                </td>

                <td className="p-4 text-xs text-slate-300 font-medium">
                  <span className="px-2.5 py-1 rounded-full bg-white/5 border border-white/10 text-slate-300">
                    {item.frequency}
                  </span>
                </td>

                <td className="p-4 text-xs font-mono text-slate-300">
                  <div className="flex items-center gap-1.5">
                    <Calendar className="w-3.5 h-3.5 text-slate-500" />
                    <span>{item.next_due_date}</span>
                  </div>
                </td>

                <td className="p-4 text-xs text-slate-400">{item.payment_method}</td>

                <td className="p-4">
                  {item.is_active ? (
                    <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-[#10B981]/20 text-[#10B981]">
                      Active
                    </span>
                  ) : (
                    <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-slate-700/50 text-slate-400">
                      Paused
                    </span>
                  )}
                </td>

                <td
                  className={`p-4 text-right font-bold ${
                    item.type === 'INCOME' ? 'text-[#10B981]' : 'text-white'
                  }`}
                >
                  {item.type === 'INCOME' ? '+' : '-'}{formatINR(item.amount)}
                </td>

                <td className="p-4 text-right">
                  <div className="flex items-center justify-end gap-2">
                    {item.is_active ? (
                      <button
                        onClick={() => onPause(item.id)}
                        title="Pause"
                        className="p-1.5 rounded-lg bg-white/5 hover:bg-white/10 text-slate-400 hover:text-amber-400 transition-colors"
                      >
                        <Pause className="w-4 h-4" />
                      </button>
                    ) : (
                      <button
                        onClick={() => onResume(item.id)}
                        title="Resume"
                        className="p-1.5 rounded-lg bg-white/5 hover:bg-white/10 text-slate-400 hover:text-[#10B981] transition-colors"
                      >
                        <Play className="w-4 h-4" />
                      </button>
                    )}

                    <button
                      onClick={() => onEdit(item)}
                      title="Edit"
                      className="p-1.5 rounded-lg bg-white/5 hover:bg-white/10 text-slate-400 hover:text-white transition-colors"
                    >
                      <Edit2 className="w-4 h-4" />
                    </button>

                    <button
                      onClick={() => onDelete(item.id)}
                      title="Delete"
                      className="p-1.5 rounded-lg bg-white/5 hover:bg-white/10 text-slate-400 hover:text-[#EF4444] transition-colors"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
