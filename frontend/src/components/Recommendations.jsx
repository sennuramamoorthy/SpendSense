import React, { useState } from 'react';
import {
  Check, X, Plus, ChevronDown, ChevronUp, AlertTriangle, Sparkles, ShieldCheck, Lock, TrendingUp,
} from 'lucide-react';
import { Card, Chip, RiskBadge, FitGauge, EmptyState } from './atoms';
import { fmtMoney, fmtPct } from '../lib/api';

export default function Recommendations({ recs, productById, onFeedback, onAddToProposal }) {
  if (!recs) {
    return (
      <Card title="AI Recommendations">
        <EmptyState
          icon={Sparkles}
          title="No recommendations yet"
          body="Click Generate Recommendations to run the AI pipeline against this client's profile, transactions, and Q&A."
        />
      </Card>
    );
  }

  return (
    <div className="space-y-4">
      <ProfileSummary profile={recs.profile} generatedAt={recs.generated_at} />
      <div className="space-y-3">
        {recs.recommendations.map((r) => (
          <RecCard
            key={r.product_id}
            r={r}
            product={productById[r.product_id]}
            onFeedback={onFeedback}
            onAdd={onAddToProposal}
          />
        ))}
      </div>
      <FilteredOut items={recs.filtered_out} productById={productById} />
    </div>
  );
}

function ProfileSummary({ profile, generatedAt }) {
  const sg = profile.spending_signals;
  return (
    <Card
      title="AI-Derived Investor Profile"
      action={
        <span className="text-[11px] text-slate-500 tnum">
          generated {new Date(generatedAt).toLocaleString()}
        </span>
      }
    >
      <div className="grid grid-cols-4 gap-x-6 gap-y-3 text-sm">
        <Field label="Risk Tolerance" value={profile.risk_profile.tolerance} tone="violet" />
        <Field label="Risk Capacity" value={profile.risk_profile.capacity} tone="indigo" />
        <Field label="Liquidity Need" value={profile.liquidity_need} tone="amber" />
        <Field label="Min Horizon" value={`${profile.constraints.min_horizon_years || '—'} yrs`} />
        <Field label="Discretionary" value={fmtPct(sg.discretionary_ratio)} />
        <Field label="Top Categories" value={sg.top_categories.join(' · ')} />
        <Field label="Education / yr" value={fmtMoney(sg.education_outflows_annual)} />
        <Field label="Savings Buffer" value={`${sg.savings_buffer_months} mo`} />
      </div>
      <div className="mt-3 pt-3 border-t border-slate-100 grid grid-cols-2 gap-4 text-xs">
        <div>
          <div className="label mb-1">Short-term goals</div>
          <div className="flex flex-wrap gap-1">
            {profile.goals.short_term.length === 0 && <span className="text-slate-400">none</span>}
            {profile.goals.short_term.map((g, i) => (
              <Chip key={i} tone="amber">
                {g.type} · {g.horizon_years}y{g.amount ? ` · ${fmtMoney(g.amount, { compact: true })}` : ''}
              </Chip>
            ))}
          </div>
        </div>
        <div>
          <div className="label mb-1">Long-term goals</div>
          <div className="flex flex-wrap gap-1">
            {profile.goals.long_term.length === 0 && <span className="text-slate-400">none</span>}
            {profile.goals.long_term.map((g, i) => (
              <Chip key={i} tone="indigo">
                {g.type} · {g.horizon_years}y{g.amount ? ` · ${fmtMoney(g.amount, { compact: true })}` : ''}
              </Chip>
            ))}
          </div>
        </div>
      </div>
    </Card>
  );
}

function Field({ label, value, tone }) {
  return (
    <div>
      <div className="label">{label}</div>
      <div className="mt-0.5 text-slate-900 capitalize font-medium">{value}</div>
    </div>
  );
}

function RecCard({ r, product, onFeedback, onAdd }) {
  const [expanded, setExpanded] = useState(true);
  const [reasonOpen, setReasonOpen] = useState(false);
  const [reason, setReason] = useState('');

  if (!product) return null;

  const reject = () => {
    setReasonOpen(false);
    onFeedback(r.product_id, 'reject', reason || 'no_reason');
    setReason('');
  };

  return (
    <div className="card overflow-hidden">
      <div className="flex">
        {/* Rank stripe */}
        <div className="w-12 bg-gradient-to-b from-accent-600 to-ink-800 text-white flex flex-col items-center justify-center font-bold tnum">
          <div className="text-[10px] opacity-80">RANK</div>
          <div className="text-2xl">#{r.rank}</div>
        </div>

        <div className="flex-1 p-4">
          <div className="flex items-start justify-between gap-4">
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 flex-wrap">
                <h3 className="text-base font-semibold text-slate-900">{product.name}</h3>
                <Chip tone="slate">{product.type}</Chip>
                <Chip tone="blue">{product.asset_class.replace('_', ' ')}</Chip>
                <RiskBadge rating={product.risk_rating} />
                {product.lock_in_years > 0 && (
                  <Chip tone="amber" icon={Lock}>{product.lock_in_years}y lock-in</Chip>
                )}
                <Chip tone="emerald" icon={ShieldCheck}>Suitability passed</Chip>
              </div>
              <div className="text-xs text-slate-500 mt-1 tnum">
                <span className="font-mono">{product.product_id}</span> ·
                Expected return <span className="font-medium text-slate-700">
                  {fmtPct(product.expected_return_band[0], 1)}–{fmtPct(product.expected_return_band[1], 1)}
                </span> ·
                Min ticket {fmtMoney(product.min_ticket_size, { compact: true })}
              </div>
            </div>
            <FitGauge score={r.score} />
          </div>

          <div className="mt-3 flex items-start gap-2">
            <Sparkles className="w-4 h-4 text-accent-500 shrink-0 mt-0.5" />
            <p className="text-sm text-slate-700 leading-snug">{r.rationale}</p>
          </div>

          <div className="mt-3 flex flex-wrap items-center gap-1.5">
            <span className="label">Signals</span>
            {r.signals_used.map((s) => (
              <Chip key={s} tone="indigo">
                <span className="font-mono text-[10px]">{s}</span>
              </Chip>
            ))}
          </div>

          <div className="mt-4 flex items-center gap-2 pt-3 border-t border-slate-100">
            <button
              onClick={() => onFeedback(r.product_id, 'accept')}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-emerald-600 text-white text-sm font-medium hover:bg-emerald-700"
            >
              <Check className="w-4 h-4" /> Accept
            </button>
            <button
              onClick={() => setReasonOpen((v) => !v)}
              className="btn-outline"
            >
              <X className="w-4 h-4" /> Reject
            </button>
            <button
              onClick={() => onAdd(r, product)}
              className="btn-outline"
            >
              <Plus className="w-4 h-4" /> Add to Proposal
            </button>
            <div className="ml-auto text-[11px] text-slate-500">
              Description ·
              <button onClick={() => setExpanded((v) => !v)} className="ml-1 hover:text-slate-700">
                {expanded ? 'hide' : 'show'} {expanded ? <ChevronUp className="inline w-3 h-3" /> : <ChevronDown className="inline w-3 h-3" />}
              </button>
            </div>
          </div>

          {reasonOpen && (
            <div className="mt-2 flex items-center gap-2">
              <input
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                placeholder="Reject reason (e.g. client prefers ESG)…"
                className="flex-1 px-2 py-1.5 text-sm border border-slate-300 rounded-md focus:outline-none focus:border-rose-500"
              />
              <button onClick={reject} className="btn-outline text-rose-600 border-rose-300 hover:bg-rose-50">
                Confirm reject
              </button>
            </div>
          )}

          {expanded && (
            <div className="mt-3 pt-3 border-t border-slate-100 text-sm text-slate-600 leading-relaxed">
              {product.description}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function FilteredOut({ items, productById }) {
  const [open, setOpen] = useState(false);
  if (!items.length) return null;
  return (
    <Card>
      <button onClick={() => setOpen((v) => !v)} className="flex items-center gap-2 w-full text-left">
        <AlertTriangle className="w-4 h-4 text-amber-500" />
        <span className="text-sm font-medium text-slate-800">
          Excluded by suitability rules ({items.length})
        </span>
        <span className="ml-auto text-xs text-slate-500">{open ? 'hide' : 'show'}</span>
      </button>
      {open && (
        <table className="mt-3 w-full text-xs">
          <thead className="text-slate-500 border-b border-slate-200">
            <tr>
              <th className="text-left py-1.5 font-medium">Product</th>
              <th className="text-left font-medium">Asset Class</th>
              <th className="text-left font-medium">Risk</th>
              <th className="text-left font-medium">Reason</th>
            </tr>
          </thead>
          <tbody>
            {items.map((f) => {
              const p = productById[f.product_id];
              return (
                <tr key={f.product_id} className="border-b border-slate-50">
                  <td className="py-1.5">{p?.name || f.product_id}</td>
                  <td className="capitalize">{p?.asset_class.replace('_', ' ')}</td>
                  <td>R{p?.risk_rating}</td>
                  <td><Chip tone="rose">{f.reason}</Chip></td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </Card>
  );
}
