// Auth-aware API client. Reads bearer token from localStorage.
// On 401, dispatches a window event so AuthContext can clear state and redirect.

const TOKEN_KEY = 'spendsense.token';

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

export const api = (path, opts = {}) => {
  const headers = { 'Content-Type': 'application/json', ...(opts.headers || {}) };
  const tok = tokenStore.get();
  if (tok) headers['Authorization'] = `Bearer ${tok}`;
  return fetch(`/api${path}`, { ...opts, headers }).then(async (r) => {
    if (r.status === 401) {
      tokenStore.clear();
      window.dispatchEvent(new CustomEvent('spendsense:unauthorized'));
      throw new Error('Unauthorized');
    }
    if (!r.ok) {
      const txt = await r.text().catch(() => r.statusText);
      throw new Error(txt || r.statusText);
    }
    return r.json();
  });
};

export const fmtMoney = (n, opts = {}) => {
  if (n == null || isNaN(n)) return '—';
  const { compact = false, decimals = 0 } = opts;
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    notation: compact ? 'compact' : 'standard',
    maximumFractionDigits: decimals,
    minimumFractionDigits: decimals,
  }).format(n);
};

export const fmtPct = (n, decimals = 1) => {
  if (n == null || isNaN(n)) return '—';
  return `${(n * 100).toFixed(decimals)}%`;
};

export const fmtDate = (s) => {
  if (!s) return '—';
  return new Date(s).toLocaleDateString('en-US', {
    month: 'short', day: 'numeric', year: 'numeric',
  });
};

export const fmtTime = (s) => {
  if (!s) return '—';
  return new Date(s).toLocaleTimeString('en-US', {
    hour: 'numeric', minute: '2-digit',
  });
};

export const fmtDuration = (mins) => {
  if (mins < 60) return `${mins}m`;
  const h = Math.floor(mins / 60);
  const m = mins % 60;
  return m === 0 ? `${h}h` : `${h}h ${m}m`;
};

export const initials = (name) =>
  name?.split(/\s+/).slice(0, 2).map((w) => w[0]).join('').toUpperCase() || '?';

export const ASSET_COLORS = {
  equity: '#3D7DFF',
  fixed_income: '#22C55E',
  cash: '#94A3B8',
  alternative: '#A855F7',
  real_estate: '#F59E0B',
  multi_asset: '#06B6D4',
  structured: '#EC4899',
};

export const CAT_COLORS = {
  Travel: '#3D7DFF',
  Dining: '#F97316',
  Groceries: '#22C55E',
  Education: '#A855F7',
  Healthcare: '#EC4899',
  Luxury: '#EAB308',
  Utilities: '#64748B',
  Entertainment: '#06B6D4',
};

export const APPT_TYPE_TONE = {
  annual_review: 'indigo',
  proposal: 'emerald',
  prospect_call: 'blue',
  follow_up: 'amber',
  internal: 'slate',
};

export const APPT_TYPE_LABEL = {
  annual_review: 'Annual Review',
  proposal: 'Proposal',
  prospect_call: 'Prospect Call',
  follow_up: 'Follow-up',
  internal: 'Internal',
};

export const RISK_LABELS = ['—', 'Conservative', 'Moderate', 'Balanced', 'Growth', 'Aggressive'];
