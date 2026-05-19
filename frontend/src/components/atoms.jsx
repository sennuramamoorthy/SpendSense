import React from 'react';
import { initials } from '../lib/api';

export function Avatar({ name, size = 'md', tone = 'accent' }) {
  const sizes = {
    sm: 'w-7 h-7 text-[11px]',
    md: 'w-9 h-9 text-xs',
    lg: 'w-12 h-12 text-sm',
  };
  const tones = {
    accent: 'bg-accent-600 text-white',
    slate: 'bg-slate-200 text-slate-700',
    dark: 'bg-ink-800 text-white',
  };
  return (
    <div className={`${sizes[size]} ${tones[tone]} rounded-full flex items-center justify-center font-semibold shrink-0`}>
      {initials(name)}
    </div>
  );
}

export function Chip({ children, tone = 'slate', icon: Icon }) {
  const tones = {
    slate: 'bg-slate-100 text-slate-700',
    blue: 'bg-blue-50 text-blue-700',
    emerald: 'bg-emerald-50 text-emerald-700',
    amber: 'bg-amber-50 text-amber-700',
    rose: 'bg-rose-50 text-rose-700',
    indigo: 'bg-indigo-50 text-indigo-700',
    violet: 'bg-violet-50 text-violet-700',
  };
  return (
    <span className={`chip ${tones[tone]}`}>
      {Icon && <Icon className="w-3 h-3" />}
      {children}
    </span>
  );
}

export function RiskBadge({ rating }) {
  const colors = ['', 'emerald', 'emerald', 'amber', 'amber', 'rose'];
  const labels = ['—', 'Low', 'Low-Med', 'Medium', 'Med-High', 'High'];
  const tone = colors[rating] || 'slate';
  return (
    <Chip tone={tone}>
      <span className="font-mono">R{rating}</span>
      <span className="opacity-80">{labels[rating]}</span>
    </Chip>
  );
}

export function Card({ title, action, children, className = '', noPad = false }) {
  return (
    <div className={`card ${className}`}>
      {(title || action) && (
        <div className="flex items-center justify-between px-4 pt-3 pb-2 border-b border-slate-100">
          {title && <h3 className="text-sm font-semibold text-slate-800">{title}</h3>}
          {action}
        </div>
      )}
      <div className={noPad ? '' : 'card-pad'}>{children}</div>
    </div>
  );
}

export function Kpi({ label, value, sub, tone = 'default', icon: Icon }) {
  const tones = {
    default: 'text-slate-900',
    positive: 'text-emerald-600',
    warning: 'text-amber-600',
    accent: 'text-accent-600',
  };
  return (
    <div className="card card-pad">
      <div className="flex items-start justify-between">
        <div className="label">{label}</div>
        {Icon && <Icon className="w-4 h-4 text-slate-400" />}
      </div>
      <div className={`mt-1 text-2xl font-semibold tnum ${tones[tone]}`}>{value}</div>
      {sub && <div className="text-xs text-slate-500 mt-0.5 tnum">{sub}</div>}
    </div>
  );
}

export function Skeleton({ className = '' }) {
  return <div className={`animate-pulse bg-slate-200/70 rounded ${className}`} />;
}

export function EmptyState({ icon: Icon, title, body, action }) {
  return (
    <div className="text-center py-16 px-6">
      {Icon && (
        <div className="mx-auto w-12 h-12 rounded-full bg-slate-100 flex items-center justify-center mb-3">
          <Icon className="w-5 h-5 text-slate-500" />
        </div>
      )}
      <h3 className="text-base font-semibold text-slate-800">{title}</h3>
      {body && <p className="mt-1 text-sm text-slate-500 max-w-sm mx-auto">{body}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function FitGauge({ score }) {
  // score 0..1 → arc
  const pct = Math.max(0, Math.min(1, score));
  const r = 26;
  const c = 2 * Math.PI * r;
  const stroke =
    pct >= 0.8 ? '#16A34A' : pct >= 0.6 ? '#3D7DFF' : pct >= 0.4 ? '#F59E0B' : '#EF4444';
  return (
    <div className="relative w-16 h-16">
      <svg viewBox="0 0 64 64" className="w-16 h-16 -rotate-90">
        <circle cx="32" cy="32" r={r} fill="none" stroke="#E2E8F0" strokeWidth="6" />
        <circle
          cx="32"
          cy="32"
          r={r}
          fill="none"
          stroke={stroke}
          strokeWidth="6"
          strokeDasharray={`${c * pct} ${c}`}
          strokeLinecap="round"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <div className="text-base font-bold tnum">{Math.round(pct * 100)}</div>
        <div className="text-[9px] uppercase tracking-wider text-slate-400 -mt-0.5">fit</div>
      </div>
    </div>
  );
}
