import React from 'react';
import { Bell, Search, User as UserIcon, LogOut } from 'lucide-react';
import { useDispatch, useSelector } from 'react-redux';
import { RootState } from '@/store';
import { logout } from '@/store/slices/authSlice';
import { logoutRequest } from '@/services/api';
import { useNavigate } from 'react-router-dom';

export const Navbar: React.FC = () => {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const { user } = useSelector((state: RootState) => state.auth);

  const handleLogout = async () => {
    // Revoke the refresh token server-side first so it can't be reused,
    // then clear local session state regardless of the network outcome.
    await logoutRequest();
    dispatch(logout());
    navigate('/login');
  };

  return (
    <header className="h-16 bg-[#161922]/80 backdrop-blur-xl border-b border-white/5 fixed top-0 right-0 left-0 lg:left-72 z-40 px-6 flex items-center justify-between">
      <div className="flex items-center gap-4 flex-1 max-w-md">
        <div className="relative w-full">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <input
            type="text"
            placeholder="Search transactions, merchants, notes..."
            className="w-full bg-[#0F1117] border border-white/10 rounded-xl pl-9 pr-4 py-2 text-sm text-slate-200 focus:outline-none focus:border-[#7C5CFF]"
          />
        </div>
      </div>

      <div className="flex items-center gap-4">
        {/* Currency badge */}
        <div className="hidden sm:flex items-center gap-2 bg-[#7C5CFF]/10 border border-[#7C5CFF]/20 px-3 py-1.5 rounded-lg text-xs font-semibold text-[#7C5CFF]">
          <span>Currency: ₹ (INR)</span>
        </div>

        {/* Notifications Bell */}
        <button
          onClick={() => navigate('/notifications')}
          className="relative p-2 rounded-xl bg-white/5 hover:bg-white/10 text-slate-300 transition-colors"
        >
          <Bell className="w-5 h-5" />
          <span className="absolute top-1 right-1 w-2 h-2 bg-[#EF4444] rounded-full animate-pulse"></span>
        </button>

        {/* User profile dropdown button */}
        <div className="flex items-center gap-3 pl-2 border-l border-white/10">
          <button
            onClick={() => navigate('/profile')}
            className="flex items-center gap-2 text-sm font-medium hover:text-[#7C5CFF] transition-colors"
          >
            {user?.avatar_url ? (
              <img src={user.avatar_url} alt="Avatar" className="w-8 h-8 rounded-full object-cover border border-[#7C5CFF]/40" />
            ) : (
              <div className="w-8 h-8 rounded-full bg-[#7C5CFF] flex items-center justify-center text-white font-bold text-xs">
                {user?.full_name ? user.full_name[0] : 'A'}
              </div>
            )}
            <span className="hidden sm:inline">{user?.full_name || 'Aarav Sharma'}</span>
          </button>

          <button
            onClick={handleLogout}
            title="Logout"
            className="p-2 text-slate-400 hover:text-[#EF4444] transition-colors"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </div>
    </header>
  );
};
