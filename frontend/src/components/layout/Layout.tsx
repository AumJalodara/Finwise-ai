import React from 'react';
import { Outlet } from 'react-router-dom';
import { Navbar } from './Navbar';
import { Sidebar } from './Sidebar';

export const Layout: React.FC<{ children?: React.ReactNode }> = ({ children }) => {
  const menu = React.useRef<HTMLDialogElement>(null);
  return (
    <div className="min-h-screen bg-[#0F1117]">
      <Navbar onMenu={() => menu.current?.showModal()} />
      <dialog ref={menu} aria-label="Navigation" className="m-0 bg-transparent backdrop:bg-black/60">
        <Sidebar mobile onClose={() => menu.current?.close()} />
      </dialog>
      <Sidebar />
      <main className="lg:pl-72 pt-20 p-6 min-h-[calc(100vh-4rem)]">
        {children || <Outlet />}
      </main>
    </div>
  );
};

