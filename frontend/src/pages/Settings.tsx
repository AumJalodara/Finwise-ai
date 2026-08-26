import React, { useEffect, useState } from 'react';
import { Settings as SettingsIcon, Moon, Sun, Monitor, Bell, Shield, KeyRound, CheckCircle2, AlertTriangle, DollarSign } from 'lucide-react';
import { useDispatch, useSelector } from 'react-redux';
import { RootState } from '@/store';
import { setUser, logout } from '@/store/slices/authSlice';
import { api, logoutRequest } from '@/services/api';
import { UserPreferences, UserProfile } from '@/types';

export const Settings: React.FC = () => {
  const dispatch = useDispatch();
  const { user: currentUser } = useSelector((state: RootState) => state.auth);

  const [loading, setLoading] = useState(true);
  const [savingPref, setSavingPref] = useState(false);
  const [changingPassword, setChangingPassword] = useState(false);

  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  // Preference Form States
  const [theme, setTheme] = useState('dark');
  const [currency, setCurrency] = useState('INR');
  const [notificationEmail, setNotificationEmail] = useState(true);
  const [notificationBudgetAlerts, setNotificationBudgetAlerts] = useState(true);
  const [notificationMonthlySummary, setNotificationMonthlySummary] = useState(true);

  // Change Password Form States
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [pwMessage, setPwMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const fetchSettings = async () => {
    try {
      setLoading(true);
      const res = await api.get('/users/profile');
      if (res.data.success) {
        const data: UserProfile = res.data.data;
        dispatch(setUser(data));
        if (data.preferences) {
          setTheme(data.preferences.theme || 'dark');
          setCurrency(data.preferences.currency || 'INR');
          setNotificationEmail(data.preferences.notification_email ?? true);
          setNotificationBudgetAlerts(data.preferences.notification_budget_alerts ?? true);
          setNotificationMonthlySummary(data.preferences.notification_monthly_summary ?? true);
        }
      }
    } catch (err) {
      console.error('Failed to load settings:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSettings();
  }, []);

  const handleSavePreferences = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingPref(true);
    setMessage(null);

    try {
      const symbolMap: Record<string, string> = { INR: '₹', USD: '$', EUR: '€' };
      const res = await api.put('/users/preferences', {
        theme,
        currency,
        currency_symbol: symbolMap[currency] || '₹',
        notification_email: notificationEmail,
        notification_budget_alerts: notificationBudgetAlerts,
        notification_monthly_summary: notificationMonthlySummary,
      });

      if (res.data.success) {
        const updatedPref: UserPreferences = res.data.data;
        if (currentUser) {
          dispatch(setUser({ ...currentUser, preferences: updatedPref }));
        }
        setMessage({ type: 'success', text: 'Preferences updated successfully!' });
      }
    } catch (err: any) {
      console.error('Failed to update preferences:', err);
      setMessage({
        type: 'error',
        text: err.response?.data?.message || 'Failed to save preferences.',
      });
    } finally {
      setSavingPref(false);
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setPwMessage(null);

    if (newPassword !== confirmPassword) {
      setPwMessage({ type: 'error', text: 'New password and confirmation password do not match.' });
      return;
    }

    if (newPassword.length < 6) {
      setPwMessage({ type: 'error', text: 'Password must be at least 6 characters long.' });
      return;
    }

    setChangingPassword(true);

    try {
      const res = await api.post('/auth/change-password', {
        current_password: currentPassword,
        new_password: newPassword,
      });

      if (res.data.success) {
        setPwMessage({ type: 'success', text: 'Password changed successfully! All session tokens revoked.' });
        setCurrentPassword('');
        setNewPassword('');
        setConfirmPassword('');
      }
    } catch (err: any) {
      console.error('Failed to change password:', err);
      setPwMessage({
        type: 'error',
        text: err.response?.data?.message || 'Failed to change password. Please check your current password.',
      });
    } finally {
      setChangingPassword(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-48 bg-white/5 rounded-2xl"></div>
        <div className="h-48 bg-white/5 rounded-2xl"></div>
      </div>
    );
  }

  return (
    <div className="space-y-8 max-w-4xl mx-auto">
      {/* Title */}
      <div>
        <h2 className="text-2xl font-bold text-white tracking-tight">App Settings</h2>
        <p className="text-sm text-slate-400 mt-1">Customize preferences, notifications, theme, and security settings.</p>
      </div>

      {/* Global Alert */}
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

      {/* Preferences Form */}
      <form onSubmit={handleSavePreferences} className="space-y-8">
        {/* Section 1: Regional & Currency */}
        <div className="glass-card p-6 rounded-2xl space-y-4">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-[#7C5CFF]/20 text-[#7C5CFF]">
              <DollarSign className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-bold text-white">Regional & Currency Settings</h3>
              <p className="text-xs text-slate-400">FinWise AI defaults to Indian Rupee (₹ INR) & en-IN localization.</p>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-300">Base Currency</label>
              <select
                value={currency}
                onChange={(e) => setCurrency(e.target.value)}
                className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-4 py-2.5 text-sm text-white focus:outline-none focus:border-[#7C5CFF]"
              >
                <option value="INR">INR (₹) - Indian Rupee [Default]</option>
                <option value="USD">USD ($) - US Dollar</option>
                <option value="EUR">EUR (€) - Euro</option>
              </select>
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-300">Number System & Formatting</label>
              <input
                type="text"
                disabled
                value="en-IN (Lakhs & Crores formatting)"
                className="w-full bg-white/5 border border-white/5 rounded-xl px-4 py-2.5 text-sm text-slate-400 cursor-not-allowed"
              />
            </div>
          </div>
        </div>

        {/* Section 2: Appearance */}
        <div className="glass-card p-6 rounded-2xl space-y-4">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-[#7C5CFF]/20 text-[#7C5CFF]">
              <Moon className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-bold text-white">Appearance & Theme</h3>
              <p className="text-xs text-slate-400">Choose your preferred visual theme for FinWise AI.</p>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-4 pt-2">
            <button
              type="button"
              onClick={() => setTheme('dark')}
              className={`p-4 rounded-xl border flex flex-col items-center gap-2 transition-all ${
                theme === 'dark'
                  ? 'bg-[#7C5CFF]/20 border-[#7C5CFF] text-white shadow-lg shadow-[#7C5CFF]/20'
                  : 'bg-white/5 border-white/5 text-slate-400 hover:text-white'
              }`}
            >
              <Moon className="w-6 h-6" />
              <span className="text-xs font-bold">Dark (Default)</span>
            </button>

            <button
              type="button"
              onClick={() => setTheme('light')}
              className={`p-4 rounded-xl border flex flex-col items-center gap-2 transition-all ${
                theme === 'light'
                  ? 'bg-[#7C5CFF]/20 border-[#7C5CFF] text-white shadow-lg shadow-[#7C5CFF]/20'
                  : 'bg-white/5 border-white/5 text-slate-400 hover:text-white'
              }`}
            >
              <Sun className="w-6 h-6" />
              <span className="text-xs font-bold">Light</span>
            </button>

            <button
              type="button"
              onClick={() => setTheme('system')}
              className={`p-4 rounded-xl border flex flex-col items-center gap-2 transition-all ${
                theme === 'system'
                  ? 'bg-[#7C5CFF]/20 border-[#7C5CFF] text-white shadow-lg shadow-[#7C5CFF]/20'
                  : 'bg-white/5 border-white/5 text-slate-400 hover:text-white'
              }`}
            >
              <Monitor className="w-6 h-6" />
              <span className="text-xs font-bold">System</span>
            </button>
          </div>
        </div>

        {/* Section 3: Notification Preferences */}
        <div className="glass-card p-6 rounded-2xl space-y-4">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-[#7C5CFF]/20 text-[#7C5CFF]">
              <Bell className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-bold text-white">Notifications & Alerts</h3>
              <p className="text-xs text-slate-400">Configure automated notification channels and thresholds.</p>
            </div>
          </div>

          <div className="divide-y divide-white/5 pt-2">
            <div className="py-3 flex items-center justify-between">
              <div>
                <p className="text-sm font-semibold text-white">Email Notifications</p>
                <p className="text-xs text-slate-400">Receive important security and account email updates</p>
              </div>
              <input
                type="checkbox"
                checked={notificationEmail}
                onChange={(e) => setNotificationEmail(e.target.checked)}
                className="w-5 h-5 accent-[#7C5CFF] rounded cursor-pointer"
              />
            </div>

            <div className="py-3 flex items-center justify-between">
              <div>
                <p className="text-sm font-semibold text-white">Budget Over-Spend Alerts</p>
                <p className="text-xs text-slate-400">Receive automated warnings when budget usage reaches 85%</p>
              </div>
              <input
                type="checkbox"
                checked={notificationBudgetAlerts}
                onChange={(e) => setNotificationBudgetAlerts(e.target.checked)}
                className="w-5 h-5 accent-[#7C5CFF] rounded cursor-pointer"
              />
            </div>

            <div className="py-3 flex items-center justify-between">
              <div>
                <p className="text-sm font-semibold text-white">Monthly Statement Summary</p>
                <p className="text-xs text-slate-400">Receive monthly financial breakdown digests</p>
              </div>
              <input
                type="checkbox"
                checked={notificationMonthlySummary}
                onChange={(e) => setNotificationMonthlySummary(e.target.checked)}
                className="w-5 h-5 accent-[#7C5CFF] rounded cursor-pointer"
              />
            </div>
          </div>

          <div className="flex justify-end pt-3">
            <button
              type="submit"
              disabled={savingPref}
              className="px-6 py-2.5 bg-[#7C5CFF] hover:bg-[#6b47ff] text-white font-medium rounded-xl text-sm transition-all shadow-lg shadow-[#7C5CFF]/20"
            >
              {savingPref ? 'Saving Preferences...' : 'Save Preferences'}
            </button>
          </div>
        </div>
      </form>

      {/* Section 4: Security & Password Change */}
      <div className="glass-card p-6 rounded-2xl space-y-6">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-[#7C5CFF]/20 text-[#7C5CFF]">
            <KeyRound className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-base font-bold text-white">Security & Password Change</h3>
            <p className="text-xs text-slate-400">Update your account password. Changing password revokes active sessions.</p>
          </div>
        </div>

        {pwMessage && (
          <div
            className={`p-4 rounded-xl border flex items-center justify-between text-sm ${
              pwMessage.type === 'success'
                ? 'bg-[#10B981]/10 border-[#10B981]/30 text-[#10B981]'
                : 'bg-[#EF4444]/10 border-[#EF4444]/30 text-[#EF4444]'
            }`}
          >
            <div className="flex items-center gap-2">
              {pwMessage.type === 'success' ? <CheckCircle2 className="w-5 h-5" /> : <AlertTriangle className="w-5 h-5" />}
              <span>{pwMessage.text}</span>
            </div>
            <button onClick={() => setPwMessage(null)} className="text-xs underline hover:opacity-80">
              Dismiss
            </button>
          </div>
        )}

        <form onSubmit={handleChangePassword} className="space-y-4">
          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-slate-300">Current Password</label>
            <input
              type="password"
              required
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-4 py-2.5 text-sm text-white focus:outline-none focus:border-[#7C5CFF]"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-300">New Password</label>
              <input
                type="password"
                required
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="Minimum 6 characters"
                className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-4 py-2.5 text-sm text-white focus:outline-none focus:border-[#7C5CFF]"
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-300">Confirm New Password</label>
              <input
                type="password"
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Re-enter new password"
                className="w-full bg-[#0F1117] border border-white/10 rounded-xl px-4 py-2.5 text-sm text-white focus:outline-none focus:border-[#7C5CFF]"
              />
            </div>
          </div>

          <div className="flex justify-end pt-2">
            <button
              type="submit"
              disabled={changingPassword}
              className="px-6 py-2.5 bg-white/10 hover:bg-white/20 text-white font-medium rounded-xl text-sm transition-all border border-white/10"
            >
              {changingPassword ? 'Updating Password...' : 'Update Password'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
