import React, { useEffect, useState } from 'react';
import { Bell, CheckCheck, Trash2, AlertTriangle, Info, Target } from 'lucide-react';
import { api } from '@/services/api';
import { Notification } from '@/types';

export const Notifications: React.FC = () => {
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(true);

  const fetchNotifications = async () => {
    try {
      const res = await api.get('/notifications');
      if (res.data.success) {
        setNotifications(res.data.data.items);
        setUnreadCount(res.data.data.unread_count);
      }
    } catch (err) {
      console.error('Failed to load notifications', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchNotifications();
  }, []);

  const handleMarkAllRead = async () => {
    try {
      const res = await api.put('/notifications/read-all');
      if (res.data.success) {
        fetchNotifications();
      }
    } catch (err) {
      console.error('Error marking all as read', err);
    }
  };

  const handleMarkRead = async (id: string) => {
    try {
      await api.put(`/notifications/${id}/read`);
      fetchNotifications();
    } catch (err) {
      console.error('Error marking as read', err);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await api.delete(`/notifications/${id}`);
      fetchNotifications();
    } catch (err) {
      console.error('Error deleting notification', err);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white tracking-tight">Notifications Center</h2>
          <p className="text-sm text-slate-400">Budget warnings, goal reminders, and system alerts.</p>
        </div>
        {unreadCount > 0 && (
          <button
            onClick={handleMarkAllRead}
            className="px-4 py-2 bg-white/10 hover:bg-white/15 text-white text-xs font-semibold rounded-xl flex items-center gap-2"
          >
            <CheckCheck className="w-4 h-4" /> Mark all as read
          </button>
        )}
      </div>

      {/* List */}
      <div className="glass-card rounded-2xl divide-y divide-white/5 overflow-hidden">
        {notifications.map((n) => (
          <div
            key={n.id}
            className={`p-4 flex items-start justify-between gap-4 transition-colors ${
              n.is_read ? 'opacity-70' : 'bg-white/[0.02]'
            }`}
          >
            <div className="flex items-start gap-3">
              <div
                className={`p-2.5 rounded-xl text-white ${
                  n.type === 'BUDGET_ALERT'
                    ? 'bg-[#EF4444]/20 text-[#EF4444]'
                    : n.type === 'GOAL_REMINDER'
                    ? 'bg-[#10B981]/20 text-[#10B981]'
                    : 'bg-[#7C5CFF]/20 text-[#7C5CFF]'
                }`}
              >
                {n.type === 'BUDGET_ALERT' ? (
                  <AlertTriangle className="w-5 h-5" />
                ) : n.type === 'GOAL_REMINDER' ? (
                  <Target className="w-5 h-5" />
                ) : (
                  <Info className="w-5 h-5" />
                )}
              </div>
              <div className="space-y-0.5">
                <h4 className="font-semibold text-white text-sm">{n.title}</h4>
                <p className="text-xs text-slate-300">{n.message}</p>
                <p className="text-[11px] text-slate-500 pt-1">{new Date(n.created_at).toLocaleString()}</p>
              </div>
            </div>

            <div className="flex items-center gap-2">
              {!n.is_read && (
                <button
                  onClick={() => handleMarkRead(n.id)}
                  title="Mark as read"
                  className="p-1.5 text-slate-400 hover:text-[#10B981]"
                >
                  <CheckCheck className="w-4 h-4" />
                </button>
              )}
              <button
                onClick={() => handleDelete(n.id)}
                title="Delete"
                className="p-1.5 text-slate-400 hover:text-[#EF4444]"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          </div>
        ))}

        {notifications.length === 0 && !loading && (
          <div className="p-8 text-center text-slate-500 text-sm">No notifications found.</div>
        )}
      </div>
    </div>
  );
};
