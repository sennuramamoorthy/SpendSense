import React from 'react';
import { X, FileText, Send } from 'lucide-react';
import { fmtMoney, fmtPct } from '../lib/api';

export default function ProposalDrawer({ open, onClose, items, onRemove }) {
  const total = items.reduce((s, x) => s + (x.allocation || 0), 0);
  return (
    <>
      <div
        className={`fixed inset-0 bg-black/30 transition-opacity z-30 ${
          open ? 'opacity-100 pointer-events-auto' : 'opacity-0 pointer-events-none'
        }`}
        onClick={onClose}
      />
      <aside
        className={`fixed top-0 right-0 h-full w-[420px] bg-white border-l border-slate-200 shadow-xl z-40
                   transform transition-transform ${open ? 'translate-x-0' : 'translate-x-full'}`}
      >
        <header className="px-4 h-14 flex items-center justify-between border-b border-slate-200">
          <div className="flex items-center gap-2">
            <FileText className="w-4 h-4 text-accent-600" />
            <h3 className="text-sm font-semibold">Proposal Builder</h3>
            <span className="text-[10px] text-slate-500">{items.length} products</span>
          </div>
          <button onClick={onClose} className="p-1.5 rounded hover:bg-slate-100">
            <X className="w-4 h-4" />
          </button>
        </header>

        <div className="p-4 overflow-y-auto h-[calc(100%-7.5rem)] space-y-3">
          {items.length === 0 && (
            <div className="text-center text-sm text-slate-500 py-12">
              Add accepted products from recommendations to assemble a proposal.
            </div>
          )}
          {items.map((it) => (
            <div key={it.product_id} className="border border-slate-200 rounded-md p-3">
              <div className="flex justify-between items-start">
                <div>
                  <div className="text-sm font-medium text-slate-900">{it.name}</div>
                  <div className="text-[11px] text-slate-500 capitalize">
                    {it.type} · {it.asset_class.replace('_', ' ')} · R{it.risk_rating}
                  </div>
                </div>
                <button onClick={() => onRemove(it.product_id)} className="text-xs text-slate-400 hover:text-rose-500">
                  remove
                </button>
              </div>
              <div className="mt-2 flex items-center gap-2 text-xs">
                <span className="text-slate-500">Allocation</span>
                <span className="tnum font-medium">{fmtPct((it.allocation || 0) / 100, 0)}</span>
              </div>
            </div>
          ))}
        </div>

        <footer className="absolute bottom-0 inset-x-0 px-4 py-3 border-t border-slate-200 bg-slate-50 flex items-center justify-between">
          <div className="text-xs">
            <div className="text-slate-500">Allocated</div>
            <div className="font-semibold tnum">{fmtPct(total / 100, 0)}</div>
          </div>
          <button className="btn-primary" disabled={items.length === 0}>
            <Send className="w-4 h-4" /> Send to Client
          </button>
        </footer>
      </aside>
    </>
  );
}
