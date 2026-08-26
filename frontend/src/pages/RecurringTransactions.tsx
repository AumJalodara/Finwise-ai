import React, { useEffect, useState } from 'react';
import { Plus, Repeat } from 'lucide-react';
import { api } from '@/services/api';
import { Category, RecurringTransaction } from '@/types';
import { RecurringTransactionList } from '@/components/RecurringTransactionList';
import { RecurringTransactionForm } from '@/components/RecurringTransactionForm';

export const RecurringTransactions: React.FC = () => {
  const [items, setItems] = useState<RecurringTransaction[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [editingItem, setEditingItem] = useState<RecurringTransaction | null>(null);
  const [formLoading, setFormLoading] = useState(false);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  const showToast = (msg: string) => {
    setToastMessage(msg);
    setTimeout(() => setToastMessage(null), 4000);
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

  const fetchRecurring = async () => {
    setLoading(true);
    try {
      const res = await api.get('/recurring-transactions');
      if (res.data.success) {
        setItems(res.data.data);
      }
    } catch (err) {
      console.error('Failed to fetch recurring transactions', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchCategories();
    fetchRecurring();
  }, []);

  const handleCreateOrUpdate = async (formData: any) => {
    setFormLoading(true);
    try {
      if (editingItem) {
        const res = await api.put(`/recurring-transactions/${editingItem.id}`, formData);
        if (res.data.success) {
          showToast('Recurring transaction updated successfully');
          setShowModal(false);
          setEditingItem(null);
          fetchRecurring();
        }
      } else {
        const res = await api.post('/recurring-transactions', formData);
        if (res.data.success) {
          showToast('Recurring transaction created successfully');
          setShowModal(false);
          fetchRecurring();
        }
      }
    } catch (err: any) {
      console.error('Error saving recurring transaction', err);
      throw err;
    } finally {
      setFormLoading(false);
    }
  };

  const handlePause = async (id: string) => {
    try {
      const res = await api.patch(`/recurring-transactions/${id}/pause`);
      if (res.data.success) {
        showToast('Recurring transaction paused');
        fetchRecurring();
      }
    } catch (err) {
      console.error('Failed to pause recurring transaction', err);
    }
  };

  const handleResume = async (id: string) => {
    try {
      const res = await api.patch(`/recurring-transactions/${id}/resume`);
      if (res.data.success) {
        showToast('Recurring transaction resumed');
        fetchRecurring();
      }
    } catch (err) {
      console.error('Failed to resume recurring transaction', err);
    }
  };

  const handleDelete = async (id: string) => {
    if (!window.confirm('Are you sure you want to delete this recurring transaction?')) return;
    try {
      const res = await api.delete(`/recurring-transactions/${id}`);
      if (res.data.success) {
        showToast('Recurring transaction deleted');
        fetchRecurring();
      }
    } catch (err) {
      console.error('Failed to delete recurring transaction', err);
    }
  };

  return (
    <div className="space-y-6">
      {/* Toast Notification Banner */}
      {toastMessage && (
        <div className="fixed top-20 right-6 z-50 bg-[#7C5CFF] text-white px-4 py-3 rounded-xl shadow-xl flex items-center gap-2 text-sm font-semibold animate-in fade-in slide-in-from-top-2">
          <span>{toastMessage}</span>
        </div>
      )}

      {/* Header Toolbar */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h3 className="text-xl font-bold text-white tracking-tight">Recurring Templates</h3>
          <p className="text-sm text-slate-400">Manage automated income and expense schedules.</p>
        </div>
        <button
          onClick={() => {
            setEditingItem(null);
            setShowModal(true);
          }}
          className="px-4 py-2.5 bg-[#7C5CFF] hover:bg-[#6b47ff] text-white font-medium rounded-xl text-sm transition-all shadow-lg shadow-[#7C5CFF]/20 flex items-center gap-2"
        >
          <Plus className="w-4 h-4" />
          Add Recurring
        </button>
      </div>

      {/* List view */}
      <RecurringTransactionList
        items={items}
        loading={loading}
        onPause={handlePause}
        onResume={handleResume}
        onEdit={(item) => {
          setEditingItem(item);
          setShowModal(true);
        }}
        onDelete={handleDelete}
      />

      {/* Create / Edit Modal */}
      {showModal && (
        <RecurringTransactionForm
          initialData={editingItem}
          categories={categories}
          onSubmit={handleCreateOrUpdate}
          onCancel={() => {
            setShowModal(false);
            setEditingItem(null);
          }}
          loading={formLoading}
        />
      )}
    </div>
  );
};
