import React from 'react';
import {
  Sparkles, FileDown, Phone, Mail, Calendar, ShieldCheck, MapPin, Briefcase, Clock,
} from 'lucide-react';
import { Avatar, Chip, Kpi } from './atoms';
import { fmtMoney, fmtDate, fmtPct } from '../lib/api';

export default function CustomerHeader({ detail, onGenerate, generating }) {
  const c = detail.customer;
  const totalHoldings = (c.holdings || []).reduce((s, h) => s + h.value, 0) || c.aum || 0;
  const equityShare = (c.holdings || []).filter((h) => h.asset_class === 'equity').reduce((s, h) => s + h.value, 0) / (totalHoldings || 1);
  const cashShare = (c.holdings || []).filter((h) => h.asset_class === 'cash').reduce((s, h) => s + h.value, 0) / (totalHoldings || 1);

  return (
    <div className="space-y-3">
      <div className="flex items-start justify-between">
        <div className="flex items-start gap-4">
          <Avatar name={c.name} size="lg" tone="dark" />
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-xl font-semibold text-slate-900">{c.name}</h1>
              <Chip tone="violet">{c.segment}</Chip>
              <Chip tone="emerald" icon={ShieldCheck}>KYC Tier {c.kyc_tier}</Chip>
              <span className="font-mono text-[11px] text-slate-400">{c.customer_id}</span>
            </div>
            <div className="flex items-center gap-4 mt-1 text-xs text-slate-500">
              <span className="flex items-center gap-1"><Briefcase className="w-3 h-3" />{c.occupation}</span>
              <span className="flex items-center gap-1"><MapPin className="w-3 h-3" />{c.city}</span>
              <span className="flex items-center gap-1"><Clock className="w-3 h-3" />Client since {fmtDate(c.client_since)}</span>
              <span>·</span>
              <span>{c.age} yrs · {c.income_band}</span>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button className="btn-outline" title="Schedule meeting">
            <Calendar className="w-4 h-4" />
          </button>
          <button className="btn-outline" title="Email">
            <Mail className="w-4 h-4" />
          </button>
          <button className="btn-outline" title="Call">
            <Phone className="w-4 h-4" />
          </button>
          <button className="btn-outline">
            <FileDown className="w-4 h-4" /> Export
          </button>
          <button className="btn-primary" onClick={onGenerate} disabled={generating}>
            <Sparkles className="w-4 h-4" />
            {generating ? 'Generating…' : 'Generate Recommendations'}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-5 gap-3">
        <Kpi label="Assets Under Mgmt" value={fmtMoney(c.aum, { compact: true })} sub="Held at firm" />
        <Kpi label="Holdings Total" value={fmtMoney(totalHoldings, { compact: true })} sub={`${(c.holdings || []).length} positions`} />
        <Kpi label="Equity Allocation" value={fmtPct(equityShare)} sub={`Cash ${fmtPct(cashShare)}`} tone="accent" />
        <Kpi label="Last Review" value={fmtDate(c.last_review)} sub={`Advisor: ${c.advisor || '—'}`} />
        <Kpi label="Recommendation" value="Stale" sub="Refresh recommended" tone="warning" />
      </div>
    </div>
  );
}
