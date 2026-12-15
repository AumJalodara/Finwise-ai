import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import {
  Plus,
  Search,
  Filter,
  Download,
  Trash2,
  Upload,
  ChevronLeft,
  ChevronRight,
  ArrowUpRight,
  ArrowDownRight,
  Repeat,
  ListFilter,
  FileSpreadsheet
} from 'lucide-react';
import { api } from '@/services/api';
import { Transaction, Category, CategoryType, PaymentMethod } from '@/types';
import { formatINR } from '@/utils/indianLocalization';
import { RecurringTransactions } from './RecurringTransactions';
import { TransactionImportModal } from '@/components/transactions/TransactionImportModal';

export const Transactions: React.FC = () => {
  const location = useLocation();
  const navigate = useNavigate();

  const isRecurringRoute = location.pathname.includes('/recurring') || location.search.includes('tab=recurring');
  const [activeTab, setActiveTab] = useState<'all' | 'recurring'>(isRecurringRoute ? 'recurring' : 'all');

  useEffect(() => {
    if (location.pathname.includes('/recurring') || location.search.includes('tab=recurring')) {
      setActiveTab('recurring');
    } else {
      setActiveTab('all');
    }
  }, [location]);

  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [totalCount, setTotalCount] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [page, setPage] = useState(1);

  // Import Modal state
  const [showImportModal, setShowImportModal] = useState(false);

  // Filters
  const [search, setSearch] = useState<string>(location.state?.query ?? '');
  const [appliedSearch, setAppliedSearch] = useState(search);
  useEffect(() => {
    if (typeof location.state?.query === 'string') {
      setSearch(location.state.query);
      setAppliedSearch(location.state.query);
      setPage(1);
    }
  }, [location.key]);
  const [typeFilter, setTypeFilter] = useState<string>('');
  const [categoryFilter, setCategoryFilter] = useState<string>('');
  const [paymentFilter, setPaymentFilter] = useState<string>('');
  const [selectedIds, setSelectedIds] = useState<string[]>([]);


  // Modal State
  const [showModal, setShowModal] = useState(false);
  const [amount, setAmount] = useState('');
  const [type, setType] = useState<CategoryType>('EXPENSE');
  const [categoryId, setCategoryId] = useState('');
  const [merchant, setMerchant] = useState('');
  const [paymentMethod, setPaymentMethod] = useState<PaymentMethod>('UPI');
  const [transDate, setTransDate] = useState(new Date().toISOString().split('T')[0]);
  const [notes, setNotes] = useState('');

  const [editing, setEditing] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState('');
  const openForm = (item?: Transaction) => {
    setEditing(item?.id ?? null);
    setAmount(item ? String(item.amount) : '');
    setType(item?.type ?? 'EXPENSE');
    setCategoryId(item?.category_id ?? '');
    setMerchant(item?.merchant ?? '');
    setNotes(item?.notes ?? '');
    setPaymentMethod(item?.payment_method ?? 'UPI');
    setTransDate(item?.date ?? new Date().toLocaleDateString('sv-SE'));
    setSaveError('');
    setShowModal(true);
  };

  const fetchTransactions = async () => {
    setLoading(true);
    try {
      const params: any = { page, limit: 10 };
      if (appliedSearch) params.search = appliedSearch;
      if (typeFilter) params.type = typeFilter;
      if (categoryFilter) params.category_id = categoryFilter;
      if (paymentFilter) params.payment_method = paymentFilter;

      const res = await api.get('/transactions', { params });
      if (res.data.success) {
        setTransactions(res.data.data.items);
        setTotalCount(res.data.data.total);
        setTotalPages(res.data.data.pages);
      }
    } catch (err) {
      console.error('Failed to fetch transactions', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchCategories = async () => {
    try {
      const res = await api.get('/categories');
      if (res.data.success) {
        setCategories(res.data.data);
      }
    } catch (err) {
      console.error('Failed to fetch categories', err);
    }
  };

  useEffect(() => {
    fetchCategories();
  }, []);

  useEffect(() => {
    fetchTransactions();
  }, [page, typeFilter, categoryFilter, paymentFilter, appliedSearch]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    setAppliedSearch(search.trim());
  };

  const handleCreateTransaction = async (e: React.FormEvent) => {
    e.preventDefault();
    if (saving) return;
    setSaving(true);
    setSaveError('');
    try {
      const payload = {
        amount: parseFloat(amount),
        type,
        category_id: categoryId || null,
        merchant: merchant || null,
        payment_method: paymentMethod,
        date: transDate,
        notes: notes || null,
      };
      const res = editing ? await api.put(`/transactions/${editing}`, payload) : await api.post('/transactions', payload);

      if (res.data.success) {
        setShowModal(false);
        setAmount('');
        setMerchant('');
        setNotes('');
        fetchTransactions();
      }
    } catch (err) {
      setSaveError('Could not save. Check the amount, date and category and try again.');
    } finally {
      setSaving(false);
    }
  };

  const handleBulkDelete = async () => {
    if (selectedIds.length === 0) return;
    if (!window.confirm(`Are you sure you want to delete ${selectedIds.length} selected transactions?`)) return;

    try {
      const res = await api.post('/transactions/bulk-delete', { transaction_ids: selectedIds });
      if (res.data.success) {
        setSelectedIds([]);
        fetchTransactions();
      }
    } catch (err) {
      console.error('Bulk delete failed', err);
    }
  };

  const toggleSelectAll = () => {
    if (selectedIds.length === transactions.length) {
      setSelectedIds([]);
    } else {
      setSelectedIds(transactions.map((t) => t.id));
    }
  };

  const toggleSelect = (id: string) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((i) => i !== id) : [...prev, id]
    );
  };

  return (
    <div className="space-y-6">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white tracking-tight">Transactions</h2>
          <p className="text-sm text-slate-400">Search, filter, and record all income & expenses.</p>
        </div>

        {/* Tab Toggle */}
        <div className="flex items-center gap-1 bg-[#0F1117] p-1 rounded-xl border border-white/10">
          <button
            onClick={() => {
              setActiveTab('all');
              navigate('/transactions');
            }}
            className={`px-4 py-2 rounded-lg text-xs font-semibold flex items-center gap-2 transition-all ${
              activeTab === 'all'
                ? 'bg-[#7C5CFF] text-white shadow-md'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            <ListFilter className="w-3.5 h-3.5" />
            All Transactions
          </button>
          <button
            onClick={() => {
              setActiveTab('recurring');
              navigate('/transactions/recurring');
            }}
            className={`px-4 py-2 rounded-lg text-xs font-semibold flex items-center gap-2 transition-all ${
              activeTab === 'recurring'
                ? 'bg-[#7C5CFF] text-white shadow-md'
                : 'text-slate-400 hover:text-white'
            }`}
          >
            <Repeat className="w-3.5 h-3.5" />
            Recurring
          </button>
        </div>

        {activeTab === 'all' && (
          <div className="flex items-center gap-3">
            {selectedIds.length > 0 && (
              <button
                onClick={handleBulkDelete}
                className="px-4 py-2.5 bg-[#EF4444] hover:bg-[#dc2626] text-white font-medium rounded-xl text-sm transition-all shadow-lg shadow-[#EF4444]/20 flex items-center gap-2"
              >
                <Trash2 className="w-4 h-4" />
                Delete Selected ({selectedIds.length})
              </button>
            )}
            <button
              onClick={() => setShowImportModal(true)}
              className="px-4 py-2.5 bg-white/10 hover:bg-white/15 text-white font-medium rounded-xl text-sm transition-all flex items-center gap-2"
            >
              <FileSpreadsheet className="w-4 h-4 text-[#7C5CFF]" />
              Import CSV / Excel
            </button>
            <button
              onClick={() => openForm()}
              className="px-4 py-2.5 bg-[#7C5CFF] hover:bg-[#6b47ff] text-white font-medium rounded-xl text-sm transition-all shadow-lg shadow-[#7C5CFF]/20 flex items-center gap-2"
            >
              <Plus className="w-4 h-4" />
              Add Transaction
            </button>

          </div>
        )}
      </div>

      {activeTab === 'recurring' ? (
        <RecurringTransactions />
      ) : (
        <>


      {/* Search & Filter Toolbar */}
      <div className="glass-card p-4 rounded-2xl flex flex-wrap items-center justify-between gap-4">
        <form onSubmit={handleSearchSubmit} className="flex items-center gap-3 flex-1 min-w-[280px]">
          <div className="relative w-full">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search merchant, notes, location..."
              className="w-full bg-[#0F1117] border border-white/10 rounded-xl pl-9 pr-4 py-2 text-sm text-slate-200 focus:outline-none focus:border-[#7C5CFF]"
            />
          </div>
          <button type="submit" className="px-4 py-2 bg-white/10 hover:bg-white/15 text-white text-xs font-semibold rounded-xl">
            Search
          </button>
        </form>

        <div className="flex flex-wrap items-center gap-3">
          {/* Type Filter */}
          <select
            value={typeFilter}
            onChange={(e) => { setTypeFilter(e.target.value); setPage(1); }}
            className="bg-[#0F1117] border border-white/10 rounded-xl px-3 py-2 text-xs text-slate-300 focus:outline-none focus:border-[#7C5CFF]"
          >
            <option value="">All Types</option>
            <option value="INCOME">Income (+)</option>
            <option value="EXPENSE">Expense (-)</option>
          </select>

          {/* Payment Method Filter */}
          <select
            value={paymentFilter}
            onChange={(e) => { setPaymentFilter(e.target.value); setPage(1); }}
            className="bg-[#0F1117] border border-white/10 rounded-xl px-3 py-2 text-xs text-slate-300 focus:outline-none focus:border-[#7C5CFF]"
          >
            <option value="">All Payment Methods</option>
            <option value="UPI">UPI</option>
            <option value="PhonePe">PhonePe</option>
            <option value="Google Pay">Google Pay</option>
            <option value="Paytm">Paytm</option>
            <option value="Net Banking">Net Banking</option>
            <option value="Credit Card">Credit Card</option>
            <option value="Debit Card">Debit Card</option>
            <option value="Cash">Cash</option><option value="Other">Other</option>
          </select>
        </div>
      </div>

      {/* Transactions Table */}
      <div className="glass-card rounded-2xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm text-slate-300">
            <thead className="bg-[#0A0C12] text-xs uppercase font-semibold text-slate-400 border-b border-white/5">
              <tr>
                <th className="p-4 w-10">
                  <input
                    type="checkbox"
                    checked={transactions.length > 0 && selectedIds.length === transactions.length}
                    onChange={toggleSelectAll}
                    className="rounded bg-[#0F1117] border-white/20 text-[#7C5CFF] focus:ring-0"
                  />
                </th>
                <th className="p-4">Date</th>
                <th className="p-4">Merchant / Details</th>
                <th className="p-4">Category</th>
                <th className="p-4">Payment Method</th>
                <th className="p-4 text-right">Amount</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {loading ? (
                <tr>
                  <td colSpan={6} className="p-8 text-center text-slate-500">Loading transactions...</td>
                </tr>
              ) : transactions.length === 0 ? (
                <tr>
                  <td colSpan={6} className="p-8 text-center text-slate-500">No transactions found matching criteria.</td>
                </tr>
              ) : (
                transactions.map((t) => (
                  <tr key={t.id} className="hover:bg-white/[0.02] transition-colors">
                    <td className="p-4">
                      <input
                        type="checkbox"
                        checked={selectedIds.includes(t.id)}
                        onChange={() => toggleSelect(t.id)}
                        className="rounded bg-[#0F1117] border-white/20 text-[#7C5CFF] focus:ring-0"
                      />
                    </td>
                    <td className="p-4 text-slate-400 font-mono text-xs">{t.date}</td>
                    <td className="p-4 font-medium text-white">
                      <div>
                        <button className="float-right text-violet-300 hover:underline" onClick={() => openForm(t)}>Edit</button>
                        <p>{t.merchant || t.notes || 'Transaction'}</p>
                        {t.notes && t.merchant && <p className="text-xs text-slate-500">{t.notes}</p>}
                      </div>
                    </td>
                    <td className="p-4">
                      <span
                        className="px-2.5 py-1 rounded-full text-xs font-semibold"
                        style={{
                          backgroundColor: `${t.category?.color || '#7C5CFF'}20`,
                          color: t.category?.color || '#7C5CFF',
                        }}
                      >
                        {t.category?.name || 'Uncategorized'}
                      </span>
                    </td>
                    <td className="p-4 text-xs text-slate-400">{t.payment_method}</td>
                    <td className={`p-4 text-right font-bold ${t.type === 'INCOME' ? 'text-[#10B981]' : 'text-white'}`}>
                      {t.type === 'INCOME' ? '+' : '-'}{formatINR(t.amount)}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination Controls */}
        <div className="p-4 border-t border-white/5 flex items-center justify-between text-xs text-slate-400">
          <span>Showing page {page} of {totalPages} ({totalCount} total)</span>
          <div className="flex items-center gap-2">
            <button
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="p-2 rounded-lg bg-white/5 disabled:opacity-30 hover:bg-white/10"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <button
              disabled={page >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="p-2 rounded-lg bg-white/5 disabled:opacity-30 hover:bg-white/10"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>

      {/* Add Transaction Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-lg max-h-[95dvh] overflow-y-auto bg-[#161922] border border-white/10 rounded-2xl p-6 space-y-4">
            <h3 className="text-xl font-bold text-white">{editing ? 'Edit Transaction' : 'Record Transaction'}</h3>
            {saveError && <p role="alert" className="text-red-300">{saveError}</p>}

            <form onSubmit={handleCreateTransaction} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Type</label>
                  <select
                    value={type}
                    onChange={(e) => { setType(e.target.value as CategoryType); setCategoryId(''); }}
                    className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-slate-200"
                  >
                    <option value="EXPENSE">Expense (-)</option>
                    <option value="INCOME">Income (+)</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Amount (₹)</label>
                  <input
                    type="number"
                    step="0.01" min="0.01"
                    required
                    value={amount}
                    onChange={(e) => setAmount(e.target.value)}
                    placeholder="e.g. 1500"
                    className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-slate-200"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Merchant / Payee</label>
                <input
                  type="text"
                  value={merchant}
                  onChange={(e) => setMerchant(e.target.value)}
                  placeholder="e.g. Swiggy, DMart, Infosys"
                  className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-slate-200"
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Category</label>
                  <select
                    value={categoryId}
                    onChange={(e) => setCategoryId(e.target.value)}
                    className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-slate-200"
                  >
                    <option value="">Select Category</option>
                    {categories.map((c) => (
                      <option key={c.id} value={c.id}>{c.name}</option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Payment Method</label>
                  <select
                    value={paymentMethod}
                    onChange={(e) => setPaymentMethod(e.target.value as PaymentMethod)}
                    className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-slate-200"
                  >
                    <option value="UPI">UPI</option>
                    <option value="PhonePe">PhonePe</option>
                    <option value="Google Pay">Google Pay</option>
                    <option value="Paytm">Paytm</option>
                    <option value="Net Banking">Net Banking</option>
                    <option value="Credit Card">Credit Card</option>
                    <option value="Debit Card">Debit Card</option>
                    <option value="Cash">Cash</option><option value="Other">Other</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Date</label>
                  <input
                    type="date"
                    required
                    value={transDate}
                    onChange={(e) => setTransDate(e.target.value)}
                    className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-slate-200"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Notes</label>
                  <input
                    type="text"
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder="Optional memo"
                    className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-3 py-2 text-sm text-slate-200"
                  />
                </div>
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
                  type="submit" disabled={saving}
                  className="px-4 py-2 bg-[#7C5CFF] hover:bg-[#6b47ff] text-white text-xs font-bold rounded-xl shadow-lg shadow-[#7C5CFF]/20"
                >
                  {saving ? 'Saving...' : editing ? 'Save Changes' : 'Save Transaction'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
      {/* Transaction Import Modal */}
      <TransactionImportModal
        isOpen={showImportModal}
        onClose={() => setShowImportModal(false)}
        onSuccess={() => fetchTransactions()}
      />
        </>
      )}
    </div>
  );
};


