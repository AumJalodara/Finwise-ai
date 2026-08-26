import React from 'react';
import { Outlet } from 'react-router-dom';
import { Navbar } from './Navbar';
import { Sidebar } from './Sidebar';

export const Layout: React.FC<{ children?: React.ReactNode }> = ({ children }) => {
  return (
    <div className="min-h-screen bg-[#0F1117]">
      <Navbar />
      <Sidebar />
      <main className="lg:pl-72 pt-20 p-6 min-h-[calc(100vh-4rem)]">
        {children || <Outlet />}
      </main>
    </div>
  );
};

