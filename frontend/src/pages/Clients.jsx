import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  LayoutDashboard, Wallet, MessageSquare, Sparkles, FileText, History, AlertTriangle,
} from 'lucide-react';

import ClientList from '../components/ClientList';
import CustomerHeader from '../components/CustomerHeader';
import { SpendingDonut, SpendingTrend, HoldingsBar } from '../components/Charts';
import QAPanel from '../components/QAPanel';
import Recommendations from '../components/Recommendations';
import ProposalDrawer from '../components/ProposalDrawer';
import { Card, Chip, EmptyState, Skeleton } from '../components/atoms';
import { api, fmtMoney, fmtDate, fmtPct } from '../lib/api';

const TABS = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'spending', label: 'Spending', icon: Wallet },
  { id: 'qa', label: 'Goals & Q&A', icon: MessageSquare },
  { id: 'recommendations', label: 'Recommendations', icon: Sparkles, accent: true },
  { id: 'proposal', label: 'Proposal', icon: FileText },
  { id: 'activity', label: 'Activity', icon: History },
];

export default function Clients() {
  const { customerId: urlCustomerId } = useParams();
  const nav = useNavigate();

  const [customers, setCustomers] = useState([]);
  const [detail, setDetail] = useState(null);
  const [products, setProducts] = useState([]);
  const [recs, setRecs] = useState(null);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState(null);
  const [tab, setTab] = useState('overview');
  const [proposal, setProposal] = useState([]);
  const [proposalOpen, setProposalOpen] = useState(false);
  const [activity, setActivity] = useState([]);

  const selectedId = urlCustomerId;

  // Load clients + products once
  useEffect(() => {
    api('/customers').then((cs) => {
      setCustomers(cs);
      if (!urlCustomerId && cs[0]) {
        nav(`/clients/${cs[0].customer_id}`, { replace: true });
      }
    }).catch((e) => setError(String(e)));
    api('/products').then(setProducts).catch(() => {});
  }, []);

  // Load detail on customer change
  useEffect(() => {
    if (!selectedId) return;
    setDetail(null);
    setRecs(null);
    setError(null);
    setTab('overview');
    api(`/customers/${selectedId}`).then(setDetail).catch((e) => setError(String(e)));
  }, [selectedId]);

  const productById = useMemo(
    () => Object.fromEntries(products.map((p) => [p.product_id, p])),
    [products],
  );

  const generate = async () => {
    setGenerating(true);
    setError(null);
    try {
      const r = await api(`/customers/${selectedId}/recommend`, { method: 'POST' });
      setRecs(r);
      setTab('recommendations');
      pushActivity('AI recommendations generated', `${r.recommendations.length} products ranked`);
    } catch (e) {
      setError(String(e));
    } finally {
      setGenerating(false);
    }
  };

  const pushActivity = (title, sub) => {
    setActivity((a) => [
      { ts: new Date().toISOString(), title, sub, customer_id: selectedId },
      ...a,
    ]);
  };

  const handleFeedback = async (product_id, action, reason = '') => {
    await api('/feedback', {
      method: 'POST',
      body: JSON.stringify({ customer_id: selectedId, product_id, action, reason }),
    }).catch(() => {});
    pushActivity(
      `${action === 'accept' ? 'Accepted' : 'Rejected'} ${productById[product_id]?.name || product_id}`,
      reason ? `Reason: ${reason}` : '',
    );
  };

  const addToProposal = (rec, product) => {
    if (proposal.find((p) => p.product_id === product.product_id)) return;
    const existing = proposal.length;
    const newItem = {
      ...product,
      allocation: existing === 0 ? 60 : Math.max(10, Math.floor(40 / Math.max(existing, 1))),
    };
    setProposal((p) => [...p, newItem]);
    setProposalOpen(true);
    pushActivity('Added to proposal', product.name);
  };

  const removeFromProposal = (id) => setProposal((p) => p.filter((x) => x.product_id !== id));

  return (
    <div className="flex flex-1 overflow-hidden h-full">
      <ClientList customers={customers} selectedId={selectedId} onSelect={(id) => nav(`/clients/${id}`)} />

        <main className="flex-1 overflow-y-auto bg-slate-50">
          {error && (
            <div className="mx-6 mt-4 px-4 py-2 bg-rose-50 border border-rose-200 text-rose-700 text-sm rounded-md flex items-center gap-2">
              <AlertTriangle className="w-4 h-4" /> {error}
            </div>
          )}

          {!detail && !error && (
            <div className="p-6 space-y-3">
              <Skeleton className="h-20" />
              <Skeleton className="h-32" />
              <Skeleton className="h-64" />
            </div>
          )}

          {detail && (
            <div>
              <div className="px-6 pt-5 pb-3 bg-white border-b border-slate-200 sticky top-0 z-10">
                <CustomerHeader detail={detail} onGenerate={generate} generating={generating} />

                <div className="mt-3 -mb-px flex items-center gap-1 border-b border-transparent">
                  {TABS.map((t) => (
                    <button
                      key={t.id}
                      onClick={() => setTab(t.id)}
                      className={`tab flex items-center gap-2 ${tab === t.id ? 'tab-active' : ''}`}
                    >
                      <t.icon className="w-4 h-4" />
                      {t.label}
                      {t.id === 'recommendations' && recs && (
                        <Chip tone="blue">{recs.recommendations.length}</Chip>
                      )}
                      {t.id === 'proposal' && proposal.length > 0 && (
                        <Chip tone="emerald">{proposal.length}</Chip>
                      )}
                    </button>
                  ))}
                  <div className="ml-auto">
                    <button
                      onClick={() => setProposalOpen(true)}
                      className="btn-ghost"
                    >
                      <FileText className="w-4 h-4" />
                      Proposal ({proposal.length})
                    </button>
                  </div>
                </div>
              </div>

              <div className="p-6">
                {tab === 'overview' && <OverviewTab detail={detail} recs={recs} onGoTo={setTab} />}
                {tab === 'spending' && <SpendingTab detail={detail} />}
                {tab === 'qa' && <QAPanel qa={detail.qa} />}
                {tab === 'recommendations' && (
                  <Recommendations
                    recs={recs}
                    productById={productById}
                    onFeedback={handleFeedback}
                    onAddToProposal={addToProposal}
                  />
                )}
                {tab === 'proposal' && (
                  <Card title="Proposal Draft">
                    {proposal.length === 0 ? (
                      <EmptyState
                        icon={FileText}
                        title="Empty proposal"
                        body="Add accepted products from the Recommendations tab."
                      />
                    ) : (
                      <ProposalTable items={proposal} onRemove={removeFromProposal} />
                    )}
                  </Card>
                )}
                {tab === 'activity' && <ActivityTab events={activity.filter((e) => e.customer_id === selectedId)} />}
              </div>
            </div>
          )}
        </main>

      <ProposalDrawer
        open={proposalOpen}
        onClose={() => setProposalOpen(false)}
        items={proposal}
        onRemove={removeFromProposal}
      />
    </div>
  );
}

function OverviewTab({ detail, recs, onGoTo }) {
  const sg = detail.spending_signals;
  return (
    <div className="grid grid-cols-3 gap-4">
      <div className="col-span-2 space-y-4">
        <SpendingTrend data={detail.spending_trend} />
        <div className="grid grid-cols-2 gap-4">
          <SpendingDonut data={detail.spending_breakdown} />
          <HoldingsBar holdings={detail.customer.holdings || []} />
        </div>
      </div>
      <div className="space-y-4">
        <Card title="Spending Signals">
          <ul className="text-sm divide-y divide-slate-100">
            <Row k="Monthly avg spend" v={fmtMoney(sg.monthly_avg_spend)} />
            <Row k="Discretionary ratio" v={fmtPct(sg.discretionary_ratio)} />
            <Row k="Education / yr" v={fmtMoney(sg.education_outflows_annual)} />
            <Row k="Luxury index" v={fmtPct(sg.luxury_index)} />
            <Row k="Buffer (months)" v={sg.savings_buffer_months} />
            <Row k="Top categories" v={sg.top_categories.join(', ')} />
          </ul>
        </Card>
        <Card title="Latest Recommendations" action={
          <button className="text-[11px] text-accent-600 hover:underline" onClick={() => onGoTo('recommendations')}>
            view all
          </button>
        }>
          {!recs && <div className="text-sm text-slate-500">No run yet — click Generate Recommendations above.</div>}
          {recs && (
            <ul className="space-y-2">
              {recs.recommendations.slice(0, 3).map((r) => (
                <li key={r.product_id} className="flex items-center justify-between gap-2 text-sm">
                  <span className="truncate">#{r.rank} {r.product_id}</span>
                  <span className="tnum font-semibold text-accent-600">{Math.round(r.score * 100)}</span>
                </li>
              ))}
            </ul>
          )}
        </Card>
        <Card title="Compliance">
          <ul className="text-sm space-y-1.5">
            <li className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
              KYC current
            </li>
            <li className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
              Risk profile signed {fmtDate(detail.customer.last_review)}
            </li>
            <li className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-500" />
              Annual review due in 92 days
            </li>
          </ul>
        </Card>
      </div>
    </div>
  );
}

function Row({ k, v }) {
  return (
    <li className="py-1.5 flex justify-between items-center">
      <span className="text-slate-500">{k}</span>
      <span className="tnum font-medium text-slate-800">{String(v)}</span>
    </li>
  );
}

function SpendingTab({ detail }) {
  const txns = (detail.transactions || []).slice().sort((a, b) => b.date.localeCompare(a.date));
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-4">
        <SpendingDonut data={detail.spending_breakdown} />
        <SpendingTrend data={detail.spending_trend} />
      </div>
      <Card title={`Recent Transactions (${txns.length})`} noPad>
        <div className="overflow-x-auto max-h-[480px]">
          <table className="w-full text-xs">
            <thead className="bg-slate-50 text-slate-500 sticky top-0">
              <tr>
                <th className="px-3 py-2 text-left font-semibold">Date</th>
                <th className="px-3 py-2 text-left font-semibold">Merchant</th>
                <th className="px-3 py-2 text-left font-semibold">Category</th>
                <th className="px-3 py-2 text-left font-semibold">Channel</th>
                <th className="px-3 py-2 text-right font-semibold">Amount</th>
              </tr>
            </thead>
            <tbody>
              {txns.slice(0, 200).map((t) => (
                <tr key={t.transaction_id} className="border-t border-slate-100 hover:bg-slate-50">
                  <td className="px-3 py-1.5 tnum text-slate-600">{t.date}</td>
                  <td className="px-3 py-1.5 text-slate-800">{t.merchant}</td>
                  <td className="px-3 py-1.5"><Chip tone="slate">{t.category}</Chip></td>
                  <td className="px-3 py-1.5 text-slate-500">{t.channel}</td>
                  <td className="px-3 py-1.5 text-right tnum font-medium">{fmtMoney(t.amount, { decimals: 2 })}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}

function ProposalTable({ items, onRemove }) {
  const total = items.reduce((s, x) => s + (x.allocation || 0), 0);
  return (
    <table className="w-full text-sm">
      <thead className="text-slate-500 border-b border-slate-200">
        <tr>
          <th className="text-left py-2 font-semibold">Product</th>
          <th className="text-left font-semibold">Asset Class</th>
          <th className="text-left font-semibold">Risk</th>
          <th className="text-right font-semibold">Allocation</th>
          <th />
        </tr>
      </thead>
      <tbody>
        {items.map((it) => (
          <tr key={it.product_id} className="border-b border-slate-100">
            <td className="py-2">{it.name}</td>
            <td className="capitalize">{it.asset_class.replace('_', ' ')}</td>
            <td>R{it.risk_rating}</td>
            <td className="text-right tnum">{(it.allocation || 0)}%</td>
            <td className="text-right">
              <button onClick={() => onRemove(it.product_id)} className="text-xs text-slate-400 hover:text-rose-500">remove</button>
            </td>
          </tr>
        ))}
        <tr>
          <td colSpan={3} className="pt-3 text-right text-slate-500">Total</td>
          <td className="pt-3 text-right font-semibold tnum">{total}%</td>
          <td />
        </tr>
      </tbody>
    </table>
  );
}

function ActivityTab({ events }) {
  if (events.length === 0) {
    return (
      <Card>
        <EmptyState icon={History} title="No activity yet" body="Generated recommendations and feedback will appear here." />
      </Card>
    );
  }
  return (
    <Card title="Activity Log" noPad>
      <ul className="divide-y divide-slate-100">
        {events.map((e, i) => (
          <li key={i} className="px-4 py-2 flex items-start gap-3">
            <div className="w-2 h-2 rounded-full bg-accent-500 mt-2 shrink-0" />
            <div className="flex-1">
              <div className="text-sm text-slate-800">{e.title}</div>
              {e.sub && <div className="text-xs text-slate-500">{e.sub}</div>}
            </div>
            <div className="text-[11px] text-slate-400 tnum">{new Date(e.ts).toLocaleString()}</div>
          </li>
        ))}
      </ul>
    </Card>
  );
}
