import React, { useMemo, useState } from 'react';
import { Search, Filter, ChevronDown } from 'lucide-react';
import { Avatar, Chip } from './atoms';
import { fmtMoney, fmtDate } from '../lib/api';

const SEGMENT_TONE = {
  'UHNW': 'violet',
  'High Net Worth': 'indigo',
  'Affluent': 'blue',
  'Mass Affluent': 'slate',
};

export default function ClientList({ customers, selectedId, onSelect }) {
  const [q, setQ] = useState('');
  const [segment, setSegment] = useState('All');

  const segments = useMemo(() => {
    const set = new Set(customers.map((c) => c.segment).filter(Boolean));
    return ['All', ...set];
  }, [customers]);

  const filtered = useMemo(() => {
    return customers
      .filter((c) => segment === 'All' || c.segment === segment)
      .filter((c) =>
        q ? (c.name + c.customer_id + (c.city || '')).toLowerCase().includes(q.toLowerCase()) : true,
      )
      .sort((a, b) => (b.aum || 0) - (a.aum || 0));
  }, [customers, q, segment]);

  const totalAum = filtered.reduce((s, c) => s + (c.aum || 0), 0);

  return (
    <aside className="w-[320px] shrink-0 border-r border-slate-200 bg-white flex flex-col">
      <div className="p-3 border-b border-slate-200">
        <div className="flex items-center justify-between mb-2">
          <h2 className="text-sm font-semibold text-slate-800">Book of Business</h2>
          <span className="text-[10px] font-medium uppercase tracking-wider text-slate-500">
            {filtered.length} clients
          </span>
        </div>
        <div className="text-xs text-slate-500 tnum">
          AUM <span className="font-semibold text-slate-800">{fmtMoney(totalAum, { compact: true })}</span>
        </div>
      </div>

      <div className="p-3 border-b border-slate-200 space-y-2">
        <div className="relative">
          <Search className="w-3.5 h-3.5 absolute left-2.5 top-2.5 text-slate-400" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search clients"
            className="w-full pl-8 pr-3 py-1.5 text-sm bg-slate-50 border border-slate-200 rounded-md
                       focus:outline-none focus:border-accent-500 focus:bg-white"
          />
        </div>
        <div className="flex items-center gap-1 overflow-x-auto">
          {segments.map((s) => (
            <button
              key={s}
              onClick={() => setSegment(s)}
              className={`px-2 py-1 text-[11px] font-medium rounded-full whitespace-nowrap ${
                segment === s
                  ? 'bg-ink-900 text-white'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
            >
              {s}
            </button>
          ))}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto">
        {filtered.map((c) => {
          const active = c.customer_id === selectedId;
          return (
            <button
              key={c.customer_id}
              onClick={() => onSelect(c.customer_id)}
              className={`w-full text-left px-3 py-3 border-b border-slate-100 hover:bg-slate-50 ${
                active ? 'bg-blue-50/60 hover:bg-blue-50/60' : ''
              }`}
            >
              <div className="flex items-start gap-3">
                <Avatar name={c.name} size="md" tone={active ? 'accent' : 'slate'} />
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between">
                    <div className="font-medium text-sm text-slate-900 truncate">{c.name}</div>
                    <div className="text-xs font-semibold tnum text-slate-700">
                      {fmtMoney(c.aum, { compact: true })}
                    </div>
                  </div>
                  <div className="flex items-center justify-between mt-0.5">
                    <div className="text-[11px] text-slate-500 truncate">
                      {c.occupation} · {c.city}
                    </div>
                  </div>
                  <div className="flex items-center gap-1 mt-1.5">
                    <Chip tone={SEGMENT_TONE[c.segment] || 'slate'}>{c.segment}</Chip>
                    <span className="text-[10px] text-slate-400">
                      Last review {fmtDate(c.last_review)}
                    </span>
                  </div>
                </div>
              </div>
            </button>
          );
        })}
      </div>
    </aside>
  );
}
