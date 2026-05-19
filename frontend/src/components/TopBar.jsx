import React, { useState, useRef, useEffect } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  Search, Bell, HelpCircle, Settings, Command, LogOut, ChevronDown, User,
} from 'lucide-react';
import { Avatar } from './atoms';
import { useAuth } from '../contexts/AuthContext';

const NAV = [
  { to: '/dashboard', label: 'Dashboard' },
  { to: '/clients',   label: 'Clients' },
  { to: '/pipeline',  label: 'Pipeline', disabled: true },
  { to: '/models',    label: 'Models',   disabled: true },
];

export default function TopBar() {
  const { banker, logout } = useAuth();
  const nav = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef(null);

  useEffect(() => {
    const onClick = (e) => {
      if (menuRef.current && !menuRef.current.contains(e.target)) setMenuOpen(false);
    };
    document.addEventListener('mousedown', onClick);
    return () => document.removeEventListener('mousedown', onClick);
  }, []);

  const handleLogout = () => {
    logout();
    nav('/login', { replace: true });
  };

  return (
    <header className="h-14 bg-ink-900 text-slate-100 flex items-center px-4 gap-4 shrink-0 border-b border-ink-700">
      <div className="flex items-center gap-2 mr-2">
        <div className="w-7 h-7 rounded bg-accent-600 flex items-center justify-center font-bold text-white text-sm">
          S
        </div>
        <div className="leading-tight">
          <div className="text-sm font-semibold">SpendSense</div>
          <div className="text-[10px] text-slate-400 -mt-0.5">Advisor Console · v0.2</div>
        </div>
      </div>

      <nav className="flex items-center gap-1 ml-4">
        {NAV.map((n) => (
          n.disabled ? (
            <span key={n.label} className="px-3 py-1.5 text-sm rounded-md text-slate-500 cursor-not-allowed">
              {n.label}
            </span>
          ) : (
            <NavLink
              key={n.to}
              to={n.to}
              className={({ isActive }) =>
                `px-3 py-1.5 text-sm rounded-md ${
                  isActive
                    ? 'bg-ink-700 text-white'
                    : 'text-slate-400 hover:text-white hover:bg-ink-800'
                }`
              }
            >
              {n.label}
            </NavLink>
          )
        ))}
      </nav>

      <div className="flex-1 max-w-xl mx-auto">
        <div className="relative">
          <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-500" />
          <input
            placeholder="Search clients, products, or accounts…"
            className="w-full bg-ink-800 border border-ink-700 rounded-md pl-9 pr-16 py-2 text-sm
                       text-slate-100 placeholder-slate-500 focus:outline-none focus:border-accent-500"
          />
          <span className="absolute right-2 top-2 flex items-center gap-1">
            <span className="kbd !bg-ink-700 !border-ink-600 !text-slate-300">
              <Command className="w-2.5 h-2.5" />K
            </span>
          </span>
        </div>
      </div>

      <div className="flex items-center gap-1 ml-auto">
        <IconBtn icon={Bell} badge={3} />
        <IconBtn icon={HelpCircle} />
        <IconBtn icon={Settings} />
        <div className="w-px h-6 bg-ink-700 mx-2" />

        {/* Banker menu */}
        <div className="relative" ref={menuRef}>
          <button
            onClick={() => setMenuOpen((v) => !v)}
            className="flex items-center gap-2 px-2 py-1 rounded-md hover:bg-ink-800"
          >
            <Avatar name={banker?.name || '?'} size="sm" tone="accent" />
            <div className="leading-tight text-left">
              <div className="text-xs font-medium">{banker?.name || '—'}</div>
              <div className="text-[10px] text-slate-400 -mt-0.5">{banker?.title || ''}</div>
            </div>
            <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
          </button>

          {menuOpen && (
            <div className="absolute right-0 mt-2 w-56 bg-white text-slate-800 rounded-md shadow-lg border border-slate-200 overflow-hidden z-50">
              <div className="px-3 py-2 border-b border-slate-100">
                <div className="text-sm font-semibold">{banker?.name}</div>
                <div className="text-[11px] text-slate-500">{banker?.email}</div>
                <div className="text-[11px] text-slate-500 mt-0.5">{banker?.location}</div>
              </div>
              <button
                onClick={() => { setMenuOpen(false); nav('/dashboard'); }}
                className="w-full px-3 py-2 text-sm text-left hover:bg-slate-50 flex items-center gap-2"
              >
                <User className="w-3.5 h-3.5" /> My profile
              </button>
              <button
                onClick={handleLogout}
                className="w-full px-3 py-2 text-sm text-left text-rose-600 hover:bg-rose-50 flex items-center gap-2 border-t border-slate-100"
              >
                <LogOut className="w-3.5 h-3.5" /> Sign out
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}

function IconBtn({ icon: Icon, badge }) {
  return (
    <button className="relative w-9 h-9 rounded-md text-slate-400 hover:text-white hover:bg-ink-800 flex items-center justify-center">
      <Icon className="w-4 h-4" />
      {badge ? (
        <span className="absolute top-1.5 right-1.5 min-w-[14px] h-[14px] px-1 rounded-full bg-rose-500 text-[9px] font-bold text-white flex items-center justify-center">
          {badge}
        </span>
      ) : null}
    </button>
  );
}
