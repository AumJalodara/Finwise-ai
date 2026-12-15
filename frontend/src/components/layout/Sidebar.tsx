import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Receipt,
  PieChart,
  Target,
  FileBarChart,
  Bell,
  User,
  Settings,
  Tag,
  Wallet,
  Sparkles,
  Bot,
  TrendingUp,
} from 'lucide-react';

const navItems = [
  { path: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { path: '/chat', label: 'Financial Assistant', icon: Bot },
  { path: '/analytics', label: 'Financial Analytics', icon: TrendingUp },
  { path: '/transactions', label: 'Transactions', icon: Receipt },
  { path: '/insights', label: 'AI Insights', icon: Sparkles },
  { path: '/budgets', label: 'Budgets', icon: PieChart },
  { path: '/goals', label: 'Financial Goals', icon: Target },
  { path: '/reports', label: 'Reports & Export', icon: FileBarChart },
  { path: '/categories', label: 'Categories', icon: Tag },
  { path: '/notifications', label: 'Notifications', icon: Bell },
  { path: '/profile', label: 'My Profile', icon: User },
  { path: '/settings', label: 'Settings', icon: Settings },
];


export const Sidebar: React.FC<{ mobile?: boolean; onClose?: () => void }> = ({ mobile, onClose }) => {
  return (
    <aside className={(mobile ? "flex " : "hidden lg:flex ") + "flex-col py-6 bg-[#0a0c12]/90 backdrop-blur-3xl h-screen w-72 fixed left-0 top-0 border-r border-white/5 z-50"}>
      {mobile && <button onClick={onClose} className="self-end mr-5 mb-2 text-white">Close</button>}
      {/* Brand Header */}
      <div className="px-6 mb-8 flex items-center gap-3">
        <div className="w-10 h-10 bg-[#7C5CFF] rounded-xl flex items-center justify-center shadow-lg shadow-[#7C5CFF]/30">
          <Wallet className="w-6 h-6 text-white" />
        </div>
        <div>
          <h1 className="font-bold text-lg text-white tracking-tight leading-none">FinWise AI</h1>
          <p className="text-[10px] text-[#10B981] font-semibold uppercase tracking-wider mt-1">Expense Manager</p>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-4 space-y-1.5 overflow-y-auto">
        {navItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.path}
              onClick={onClose} to={item.path}
              className={({ isActive }) =>
                `flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium transition-all ${
                  isActive
                    ? 'sidebar-active'
                    : 'text-slate-400 hover:text-white hover:bg-white/5'
                }`
              }
            >
              <Icon className="w-5 h-5" />
              <span>{item.label}</span>
            </NavLink>
          );
        })}
      </nav>

      {/* Indian Localization Footer */}
      <div className="px-6 pt-4 border-t border-white/5 text-xs text-slate-500">
        <p>© 2026 FinWise AI India</p>
        <p className="mt-0.5 text-[11px] text-slate-600">Built for INR (₹) & Indian Banking</p>
      </div>
    </aside>
  );
};
