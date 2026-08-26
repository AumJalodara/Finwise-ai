import React, { useEffect, useState } from 'react';
import { User, Mail, Phone, ShieldCheck, Upload, Trash2, Camera, AlertTriangle, CheckCircle2 } from 'lucide-react';
import { useDispatch, useSelector } from 'react-redux';
import { RootState } from '@/store';
import { setUser, logout } from '@/store/slices/authSlice';
import { api, logoutRequest } from '@/services/api';
import { UserProfile } from '@/types';
import { useNavigate } from 'react-router-dom';

export const Profile: React.FC = () => {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const { user: currentUser } = useSelector((state: RootState) => state.auth);

  const [profile, setProfile] = useState<UserProfile | null>(currentUser);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [uploadingAvatar, setUploadingAvatar] = useState(false);
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  // Form states
  const [fullName, setFullName] = useState('');
  const [phoneNumber, setPhoneNumber] = useState('');

  // Delete modal state
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [deleteConfirmText, setDeleteConfirmText] = useState('');
  const [deleting, setDeleting] = useState(false);

  const fetchProfile = async () => {
    try {
      setLoading(true);
      const res = await api.get('/users/profile');
      if (res.data.success) {
        const data: UserProfile = res.data.data;
        setProfile(data);
        setFullName(data.full_name || '');
        setPhoneNumber(data.phone_number || '');
        dispatch(setUser(data));
      }
    } catch (err) {
      console.error('Failed to load profile:', err);
      setMessage({ type: 'error', text: 'Failed to load user profile.' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProfile();
  }, []);

  const handleUpdateProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setMessage(null);

    try {
      const res = await api.put('/users/profile', {
        full_name: fullName,
        phone_number: phoneNumber,
      });

      if (res.data.success) {
        const updated: UserProfile = res.data.data;
        setProfile(updated);
        dispatch(setUser(updated));
        setMessage({ type: 'success', text: 'Profile updated successfully!' });
      }
    } catch (err: any) {
      console.error('Failed to update profile:', err);
      setMessage({
        type: 'error',
        text: err.response?.data?.message || 'Failed to update profile.',
      });
    } finally {
      setSaving(false);
    }
  };

  const handleAvatarUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploadingAvatar(true);
    setMessage(null);

    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await api.post('/users/avatar', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });

      if (res.data.success) {
        const avatarUrl = res.data.data.avatar_url;
        if (profile) {
          const updated = { ...profile, avatar_url: avatarUrl };
          setProfile(updated);
          dispatch(setUser(updated));
        }
        setMessage({ type: 'success', text: 'Avatar uploaded successfully!' });
      }
    } catch (err: any) {
      console.error('Failed to upload avatar:', err);
      setMessage({
        type: 'error',
        text: err.response?.data?.message || 'Failed to upload avatar image.',
      });
    } finally {
      setUploadingAvatar(false);
    }
  };

  const handleDeleteAccount = async () => {
    if (deleteConfirmText !== 'DELETE') return;

    setDeleting(true);
    try {
      const res = await api.delete('/users/account');
      if (res.data.success) {
        await logoutRequest();
        dispatch(logout());
        navigate('/login');
      }
    } catch (err: any) {
      console.error('Failed to delete account:', err);
      setMessage({
        type: 'error',
        text: err.response?.data?.message || 'Failed to delete account.',
      });
      setDeleting(false);
      setShowDeleteModal(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-32 bg-white/5 rounded-2xl"></div>
        <div className="h-64 bg-white/5 rounded-2xl"></div>
      </div>
    );
  }

  return (
    <div className="space-y-8 max-w-4xl mx-auto">
      {/* Page Title */}
      <div>
        <h2 className="text-2xl font-bold text-white tracking-tight">My Profile</h2>
        <p className="text-sm text-slate-400 mt-1">Manage your account credentials, avatar, and personal info.</p>
      </div>

      {/* Global Alert Notification */}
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

      {/* Profile Summary Card */}
      <div className="glass-card p-6 rounded-2xl flex flex-col sm:flex-row items-center justify-between gap-6">
        <div className="flex flex-col sm:flex-row items-center gap-5 text-center sm:text-left">
          {/* Avatar with Overlay Upload Button */}
          <div className="relative group">
            {profile?.avatar_url ? (
              <img
                src={profile.avatar_url}
                alt={profile.full_name}
                className="w-24 h-24 rounded-full object-cover border-2 border-[#7C5CFF]/60 shadow-xl shadow-[#7C5CFF]/20"
              />
            ) : (
              <div className="w-24 h-24 rounded-full bg-[#7C5CFF] flex items-center justify-center text-white font-bold text-3xl shadow-xl shadow-[#7C5CFF]/20">
                {profile?.full_name ? profile.full_name[0] : 'A'}
              </div>
            )}
            <label
              htmlFor="avatar-upload-input"
              className="absolute inset-0 bg-black/60 rounded-full flex flex-col items-center justify-center opacity-0 group-hover:opacity-100 cursor-pointer transition-opacity text-white text-xs gap-1"
            >
              <Camera className="w-5 h-5" />
              <span>Change</span>
            </label>
            <input
              id="avatar-upload-input"
              type="file"
              accept="image/*"
              className="hidden"
              onChange={handleAvatarUpload}
              disabled={uploadingAvatar}
            />
          </div>

          <div className="space-y-1">
            <div className="flex items-center justify-center sm:justify-start gap-2">
              <h3 className="text-xl font-bold text-white">{profile?.full_name}</h3>
              <span className="px-2.5 py-0.5 rounded-md text-[10px] font-bold uppercase bg-[#7C5CFF]/20 text-[#7C5CFF] border border-[#7C5CFF]/30">
                {profile?.role || 'USER'}
              </span>
            </div>
            <p className="text-sm text-slate-400 flex items-center justify-center sm:justify-start gap-1.5">
              <Mail className="w-4 h-4 text-slate-500" /> {profile?.email}
            </p>
            <p className="text-xs text-slate-500 pt-1">
              Member since {profile?.created_at ? new Date(profile.created_at).toLocaleDateString('en-IN', { month: 'short', year: 'numeric' }) : '2026'}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <label
            htmlFor="avatar-upload-input-btn"
            className="px-4 py-2 bg-white/5 hover:bg-white/10 text-slate-200 border border-white/10 rounded-xl text-xs font-semibold cursor-pointer transition-colors flex items-center gap-2"
          >
            <Upload className="w-4 h-4" />
            {uploadingAvatar ? 'Uploading...' : 'Upload Avatar'}
          </label>
          <input
            id="avatar-upload-input-btn"
            type="file"
            accept="image/*"
            className="hidden"
            onChange={handleAvatarUpload}
            disabled={uploadingAvatar}
          />
        </div>
      </div>

      {/* Edit Profile Information Form */}
      <div className="glass-card p-6 rounded-2xl space-y-6">
        <h3 className="text-lg font-bold text-white">Personal Information</h3>
        <form onSubmit={handleUpdateProfile} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {/* Full Name */}
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-300">Full Name</label>
              <div className="relative">
                <User className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                <input
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="w-full bg-[#0F1117] border border-white/10 rounded-xl pl-10 pr-4 py-2.5 text-sm text-white focus:outline-none focus:border-[#7C5CFF]"
                  placeholder="Enter full name"
                />
              </div>
            </div>

            {/* Phone Number */}
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-300">Phone Number</label>
              <div className="relative">
                <Phone className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                <input
                  type="tel"
                  value={phoneNumber}
                  onChange={(e) => setPhoneNumber(e.target.value)}
                  className="w-full bg-[#0F1117] border border-white/10 rounded-xl pl-10 pr-4 py-2.5 text-sm text-white focus:outline-none focus:border-[#7C5CFF]"
                  placeholder="+91 98765 43210"
                />
              </div>
            </div>
          </div>

          {/* Email (Read Only) */}
          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-slate-300">Email Address (Read-only)</label>
            <div className="relative">
              <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
              <input
                type="email"
                disabled
                value={profile?.email || ''}
                className="w-full bg-white/5 border border-white/5 rounded-xl pl-10 pr-4 py-2.5 text-sm text-slate-400 cursor-not-allowed"
              />
            </div>
          </div>

          <div className="flex justify-end pt-2">
            <button
              type="submit"
              disabled={saving}
              className="px-6 py-2.5 bg-[#7C5CFF] hover:bg-[#6b47ff] text-white font-medium rounded-xl text-sm transition-all shadow-lg shadow-[#7C5CFF]/20"
            >
              {saving ? 'Saving Changes...' : 'Save Changes'}
            </button>
          </div>
        </form>
      </div>

      {/* Danger Zone Card */}
      <div className="glass-card p-6 rounded-2xl border-l-4 border-l-[#EF4444] space-y-4">
        <div>
          <h3 className="text-lg font-bold text-[#EF4444] flex items-center gap-2">
            <Trash2 className="w-5 h-5" /> Danger Zone
          </h3>
          <p className="text-xs text-slate-400 mt-1">
            Permanently delete your account and remove all personal transactions, budgets, goals, and recurring data.
          </p>
        </div>

        <button
          onClick={() => setShowDeleteModal(true)}
          className="px-4 py-2.5 bg-[#EF4444]/15 hover:bg-[#EF4444]/25 text-[#EF4444] border border-[#EF4444]/30 rounded-xl text-xs font-bold transition-colors"
        >
          Delete FinWise AI Account
        </button>
      </div>

      {/* Delete Confirmation Modal */}
      {showDeleteModal && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="glass-card max-w-md w-full p-6 rounded-2xl border border-[#EF4444]/30 space-y-4 animate-in fade-in zoom-in duration-200">
            <div className="flex items-center gap-3 text-[#EF4444]">
              <div className="p-3 bg-[#EF4444]/20 rounded-xl">
                <AlertTriangle className="w-6 h-6" />
              </div>
              <div>
                <h3 className="font-bold text-white text-lg">Confirm Account Deletion</h3>
                <p className="text-xs text-slate-400">This action cannot be undone.</p>
              </div>
            </div>

            <p className="text-xs text-slate-300 leading-relaxed bg-[#EF4444]/10 border border-[#EF4444]/20 p-3 rounded-xl">
              This action permanently deletes your account and financial data. All transactions, budgets, goals, and recurring schedules will be lost.
            </p>

            <div className="space-y-1.5 pt-2">
              <label className="text-xs text-slate-300">
                Type <strong className="text-[#EF4444]">DELETE</strong> to confirm:
              </label>
              <input
                type="text"
                value={deleteConfirmText}
                onChange={(e) => setDeleteConfirmText(e.target.value)}
                placeholder="DELETE"
                className="w-full bg-[#0F1117] border border-[#EF4444]/40 rounded-xl px-4 py-2.5 text-sm text-white focus:outline-none"
              />
            </div>

            <div className="flex justify-end gap-3 pt-3">
              <button
                type="button"
                onClick={() => {
                  setShowDeleteModal(false);
                  setDeleteConfirmText('');
                }}
                className="px-4 py-2 rounded-xl text-sm font-medium text-slate-400 hover:text-white bg-white/5 transition-colors"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={deleteConfirmText !== 'DELETE' || deleting}
                onClick={handleDeleteAccount}
                className="px-4 py-2 rounded-xl text-sm font-medium bg-[#EF4444] hover:bg-red-600 text-white disabled:opacity-50 transition-colors shadow-lg shadow-[#EF4444]/20"
              >
                {deleting ? 'Deleting...' : 'Permanently Delete Account'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
