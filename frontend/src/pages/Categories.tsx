import React, { useEffect, useState } from 'react';
import { Tag, Plus, Edit2, Trash2, Search, Lock, AlertTriangle, CheckCircle2, ShieldCheck, Filter } from 'lucide-react';
import { api } from '@/services/api';
import { Category, CategoryType } from '@/types';

export const Categories: React.FC = () => {
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'ALL' | 'EXPENSE' | 'INCOME' | 'SYSTEM' | 'CUSTOM'>('ALL');
  const [searchQuery, setSearchQuery] = useState('');

  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  // Modal States
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [showDeleteModal, setShowDeleteModal] = useState(false);

  const [selectedCategory, setSelectedCategory] = useState<Category | null>(null);

  // Form Fields
  const [catName, setCatName] = useState('');
  const [catType, setCatType] = useState<CategoryType>('EXPENSE');
  const [catIcon, setCatIcon] = useState('tag');
  const [catColor, setCatColor] = useState('#7C5CFF');
  const [submitting, setSubmitting] = useState(false);

  const colorPresets = ['#7C5CFF', '#10B981', '#EF4444', '#3B82F6', '#F59E0B', '#EC4899', '#8B5CF6', '#14B8A6'];

  const fetchCategories = async () => {
    try {
      setLoading(true);
      const res = await api.get('/categories');
      if (res.data.success) {
        setCategories(res.data.data);
      }
    } catch (err) {
      console.error('Failed to load categories:', err);
      setMessage({ type: 'error', text: 'Failed to load categories.' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchCategories();
  }, []);

  const resetForm = () => {
    setCatName('');
    setCatType('EXPENSE');
    setCatIcon('tag');
    setCatColor('#7C5CFF');
    setSelectedCategory(null);
  };

  const handleOpenEdit = (cat: Category) => {
    if (cat.is_system) return;
    setSelectedCategory(cat);
    setCatName(cat.name);
    setCatType(cat.type);
    setCatIcon(cat.icon || 'tag');
    setCatColor(cat.color || '#7C5CFF');
    setShowEditModal(true);
  };

  const handleOpenDelete = (cat: Category) => {
    if (cat.is_system) return;
    setSelectedCategory(cat);
    setShowDeleteModal(true);
  };

  const handleCreateCategory = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setMessage(null);

    try {
      const res = await api.post('/categories', {
        name: catName,
        type: catType,
        icon: catIcon,
        color: catColor,
      });

      if (res.data.success) {
        setMessage({ type: 'success', text: `Category "${catName}" created successfully!` });
        setShowCreateModal(false);
        resetForm();
        fetchCategories();
      }
    } catch (err: any) {
      console.error('Failed to create category:', err);
      setMessage({
        type: 'error',
        text: err.response?.data?.message || 'Failed to create category.',
      });
    } finally {
      setSubmitting(false);
    }
  };

  const handleUpdateCategory = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedCategory) return;
    setSubmitting(true);
    setMessage(null);

    try {
      const res = await api.put(`/categories/${selectedCategory.id}`, {
        name: catName,
        type: catType,
        icon: catIcon,
        color: catColor,
      });

      if (res.data.success) {
        setMessage({ type: 'success', text: `Category "${catName}" updated successfully!` });
        setShowEditModal(false);
        resetForm();
        fetchCategories();
      }
    } catch (err: any) {
      console.error('Failed to update category:', err);
      setMessage({
        type: 'error',
        text: err.response?.data?.message || 'Failed to update category.',
      });
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteCategory = async () => {
    if (!selectedCategory) return;
    setSubmitting(true);
    setMessage(null);

    try {
      const res = await api.delete(`/categories/${selectedCategory.id}`);
      if (res.data.success) {
        setMessage({ type: 'success', text: `Category "${selectedCategory.name}" deleted successfully.` });
        setShowDeleteModal(false);
        resetForm();
        fetchCategories();
      }
    } catch (err: any) {
      console.error('Failed to delete category:', err);
      setMessage({
        type: 'error',
        text: err.response?.data?.message || 'Failed to delete category. It may be linked to transactions.',
      });
    } finally {
      setSubmitting(false);
    }
  };

  // Filter & Search Categories
  const filteredCategories = categories.filter((c) => {
    const matchesSearch = c.name.toLowerCase().includes(searchQuery.toLowerCase());
    if (!matchesSearch) return false;

    if (activeTab === 'EXPENSE') return c.type === 'EXPENSE';
    if (activeTab === 'INCOME') return c.type === 'INCOME';
    if (activeTab === 'SYSTEM') return c.is_system;
    if (activeTab === 'CUSTOM') return !c.is_system;
    return true;
  });

  if (loading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-16 bg-white/5 rounded-2xl"></div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <div key={i} className="h-28 bg-white/5 rounded-2xl"></div>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Title & Add Category Button */}
      <div className="glass-card p-6 rounded-2xl flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white tracking-tight">Category Management</h2>
          <p className="text-sm text-slate-400 mt-1">Manage system default categories and create custom user categories.</p>
        </div>
        <button
          onClick={() => {
            resetForm();
            setShowCreateModal(true);
          }}
          className="px-4 py-2.5 bg-[#7C5CFF] hover:bg-[#6b47ff] text-white font-medium rounded-xl text-sm transition-all shadow-lg shadow-[#7C5CFF]/20 flex items-center gap-2"
        >
          <Plus className="w-4 h-4" /> Add Custom Category
        </button>
      </div>

      {/* Alert Message */}
      {message && (
        <div
          className={`p-4 rounded-xl border flex items-center justify-between text-sm ${
            message.type === 'success'
              ? 'bg-[#10B981]/10 border-[#10B981]/30 text-[#10B981]'
              : 'bg-[#EF4444]/10 border-[#EF4444]/30 text-[#EF4444]'
          }`}
        >
          <div className="flex items-center gap-2">
            {message.type === 'success' ? <CheckCircle2 className="w-5 h-5" /> : <AlertTriangle className="w-5 h-5" />}
            <span>{message.text}</span>
          </div>
          <button onClick={() => setMessage(null)} className="text-xs underline hover:opacity-80">
            Dismiss
          </button>
        </div>
      )}

      {/* Filter Tabs & Search */}
      <div className="flex flex-col md:flex-row items-stretch md:items-center justify-between gap-4">
        {/* Filter Tabs */}
        <div className="flex items-center gap-1.5 p-1.5 bg-[#0F1117] border border-white/5 rounded-xl overflow-x-auto">
          {(['ALL', 'EXPENSE', 'INCOME', 'SYSTEM', 'CUSTOM'] as const).map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold transition-all whitespace-nowrap ${
                activeTab === tab
                  ? 'bg-[#7C5CFF] text-white shadow-md shadow-[#7C5CFF]/20'
                  : 'text-slate-400 hover:text-white hover:bg-white/5'
              }`}
            >
              {tab === 'ALL'
                ? 'All Categories'
                : tab === 'EXPENSE'
                ? 'Expenses'
                : tab === 'INCOME'
                ? 'Income'
                : tab === 'SYSTEM'
                ? 'System Default'
                : 'Custom'}
            </button>
          ))}
        </div>

        {/* Search */}
        <div className="relative w-full md:w-64">
          <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Filter categories..."
            className="w-full bg-[#0F1117] border border-white/10 rounded-xl pl-9 pr-4 py-2 text-xs text-white focus:outline-none focus:border-[#7C5CFF]"
          />
        </div>
      </div>

      {/* Category Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {filteredCategories.map((cat) => (
          <div
            key={cat.id}
            className="glass-card p-5 rounded-2xl border border-white/5 hover:border-white/10 transition-colors flex items-center justify-between gap-4"
          >
            <div className="flex items-center gap-3.5">
              {/* Category Color Pill */}
              <div
                className="w-11 h-11 rounded-xl flex items-center justify-center font-bold text-white shadow-md"
                style={{ backgroundColor: cat.color || '#7C5CFF' }}
              >
                <Tag className="w-5 h-5 text-white" />
              </div>
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <h4 className="font-bold text-white text-sm">{cat.name}</h4>
                  {cat.is_system ? (
                    <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-white/10 text-slate-300 border border-white/10 flex items-center gap-1">
                      <Lock className="w-3 h-3 text-slate-400" /> System
                    </span>
                  ) : (
                    <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-[#7C5CFF]/15 text-[#7C5CFF] border border-[#7C5CFF]/30">
                      Custom
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-2 text-xs text-slate-400">
                  <span
                    className={`font-semibold ${
                      cat.type === 'INCOME' ? 'text-[#10B981]' : 'text-[#EF4444]'
                    }`}
                  >
                    {cat.type}
                  </span>
                </div>
              </div>
            </div>

            {/* Actions for Custom Categories */}
            {!cat.is_system ? (
              <div className="flex items-center gap-1">
                <button
                  onClick={() => handleOpenEdit(cat)}
                  className="p-2 rounded-lg bg-white/5 hover:bg-white/10 text-slate-300 transition-colors"
                  title="Edit Category"
                >
                  <Edit2 className="w-4 h-4" />
                </button>
                <button
                  onClick={() => handleOpenDelete(cat)}
                  className="p-2 rounded-lg bg-white/5 hover:bg-[#EF4444]/20 text-[#EF4444] transition-colors"
                  title="Delete Category"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ) : (
              <span className="text-xs text-slate-500 italic pr-2">Read-only</span>
            )}
          </div>
        ))}
      </div>

      {filteredCategories.length === 0 && (
        <div className="glass-card p-12 rounded-2xl text-center space-y-3">
          <Tag className="w-8 h-8 text-slate-500 mx-auto" />
          <h3 className="text-base font-bold text-white">No categories found</h3>
          <p className="text-xs text-slate-400">Try adjusting your filters or click "+ Add Custom Category".</p>
        </div>
      )}

      {/* Create Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="glass-card max-w-md w-full p-6 rounded-2xl border border-white/10 space-y-5 animate-in fade-in zoom-in duration-200">
            <div className="flex items-center justify-between">
              <h3 className="font-bold text-white text-lg">Create Custom Category</h3>
              <button
                onClick={() => setShowCreateModal(false)}
                className="text-slate-400 hover:text-white text-sm"
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleCreateCategory} className="space-y-4">
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-300">Category Name</label>
                <input
                  type="text"
                  required
                  value={catName}
                  onChange={(e) => setCatName(e.target.value)}
                  placeholder="e.g. Subscriptions"
                  className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-4 py-2.5 text-sm text-white focus:outline-none focus:border-[#7C5CFF]"
                />
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-300">Category Type</label>
                <select
                  value={catType}
                  onChange={(e) => setCatType(e.target.value as CategoryType)}
                  className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-4 py-2.5 text-sm text-white focus:outline-none focus:border-[#7C5CFF]"
                >
                  <option value="EXPENSE">Expense</option>
                  <option value="INCOME">Income</option>
                </select>
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-300">Color Tag</label>
                <div className="flex items-center gap-2">
                  <input
                    type="color"
                    value={catColor}
                    onChange={(e) => setCatColor(e.target.value)}
                    className="w-10 h-10 rounded-xl bg-transparent border-0 cursor-pointer"
                  />
                  <div className="flex items-center gap-1.5 flex-1">
                    {colorPresets.map((hex) => (
                      <button
                        key={hex}
                        type="button"
                        onClick={() => setCatColor(hex)}
                        className={`w-6 h-6 rounded-full border border-white/20 transition-transform ${
                          catColor === hex ? 'scale-125 border-white' : ''
                        }`}
                        style={{ backgroundColor: hex }}
                      />
                    ))}
                  </div>
                </div>
              </div>

              <div className="flex justify-end gap-3 pt-4">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="px-4 py-2 rounded-xl text-sm font-medium text-slate-400 hover:text-white bg-white/5"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-5 py-2 rounded-xl text-sm font-medium bg-[#7C5CFF] hover:bg-[#6b47ff] text-white shadow-lg shadow-[#7C5CFF]/20"
                >
                  {submitting ? 'Creating...' : 'Create Category'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Edit Modal */}
      {showEditModal && selectedCategory && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="glass-card max-w-md w-full p-6 rounded-2xl border border-white/10 space-y-5 animate-in fade-in zoom-in duration-200">
            <div className="flex items-center justify-between">
              <h3 className="font-bold text-white text-lg">Edit Category</h3>
              <button
                onClick={() => setShowEditModal(false)}
                className="text-slate-400 hover:text-white text-sm"
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleUpdateCategory} className="space-y-4">
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-300">Category Name</label>
                <input
                  type="text"
                  required
                  value={catName}
                  onChange={(e) => setCatName(e.target.value)}
                  className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-4 py-2.5 text-sm text-white focus:outline-none focus:border-[#7C5CFF]"
                />
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-300">Category Type</label>
                <select
                  value={catType}
                  onChange={(e) => setCatType(e.target.value as CategoryType)}
                  className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-4 py-2.5 text-sm text-white focus:outline-none focus:border-[#7C5CFF]"
                >
                  <option value="EXPENSE">Expense</option>
                  <option value="INCOME">Income</option>
                </select>
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-slate-300">Color Tag</label>
                <div className="flex items-center gap-2">
                  <input
                    type="color"
                    value={catColor}
                    onChange={(e) => setCatColor(e.target.value)}
                    className="w-10 h-10 rounded-xl bg-transparent border-0 cursor-pointer"
                  />
                  <div className="flex items-center gap-1.5 flex-1">
                    {colorPresets.map((hex) => (
                      <button
                        key={hex}
                        type="button"
                        onClick={() => setCatColor(hex)}
                        className={`w-6 h-6 rounded-full border border-white/20 transition-transform ${
                          catColor === hex ? 'scale-125 border-white' : ''
                        }`}
                        style={{ backgroundColor: hex }}
                      />
                    ))}
                  </div>
                </div>
              </div>

              <div className="flex justify-end gap-3 pt-4">
                <button
                  type="button"
                  onClick={() => setShowEditModal(false)}
                  className="px-4 py-2 rounded-xl text-sm font-medium text-slate-400 hover:text-white bg-white/5"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-5 py-2 rounded-xl text-sm font-medium bg-[#7C5CFF] hover:bg-[#6b47ff] text-white shadow-lg shadow-[#7C5CFF]/20"
                >
                  {submitting ? 'Saving...' : 'Save Changes'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {showDeleteModal && selectedCategory && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="glass-card max-w-md w-full p-6 rounded-2xl border border-[#EF4444]/30 space-y-4 animate-in fade-in zoom-in duration-200">
            <div className="flex items-center gap-3 text-[#EF4444]">
              <div className="p-3 bg-[#EF4444]/20 rounded-xl">
                <AlertTriangle className="w-6 h-6" />
              </div>
              <div>
                <h3 className="font-bold text-white text-lg">Delete Category</h3>
                <p className="text-xs text-slate-400">"{selectedCategory.name}"</p>
              </div>
            </div>

            <p className="text-xs text-slate-300 leading-relaxed bg-[#EF4444]/10 border border-[#EF4444]/20 p-3 rounded-xl">
              Are you sure you want to delete this custom category? Transactions associated with this category will remain, but the category reference will be removed.
            </p>

            <div className="flex justify-end gap-3 pt-3">
              <button
                type="button"
                onClick={() => setShowDeleteModal(false)}
                className="px-4 py-2 rounded-xl text-sm font-medium text-slate-400 hover:text-white bg-white/5"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={submitting}
                onClick={handleDeleteCategory}
                className="px-4 py-2 rounded-xl text-sm font-medium bg-[#EF4444] hover:bg-red-600 text-white shadow-lg shadow-[#EF4444]/20"
              >
                {submitting ? 'Deleting...' : 'Delete Category'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
