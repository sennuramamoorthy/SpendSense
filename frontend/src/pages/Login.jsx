import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { LogIn, ShieldCheck, Loader2 } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';

export default function Login() {
  const { login } = useAuth();
  const nav = useNavigate();
  const loc = useLocation();
  const [email, setEmail] = useState('kate.walsh@spendsense.bank');
  const [password, setPassword] = useState('demo1234');
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await login(email, password);
      const to = loc.state?.from?.pathname || '/dashboard';
      nav(to, { replace: true });
    } catch (err) {
      setError('Invalid email or password.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen flex bg-ink-900">
      {/* Left: brand panel */}
      <div className="hidden md:flex md:w-1/2 flex-col justify-between p-10 text-slate-100
                      bg-gradient-to-br from-ink-900 via-ink-800 to-accent-600/40">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-accent-600 flex items-center justify-center font-bold">S</div>
          <div>
            <div className="font-semibold text-lg">SpendSense</div>
            <div className="text-xs text-slate-400">Investment Advisor Console</div>
          </div>
        </div>
        <div>
          <h1 className="text-3xl font-bold leading-tight">
            Right product, every conversation.
          </h1>
          <p className="mt-3 text-sm text-slate-300 max-w-md">
            AI-driven recommendations grounded in your client's spending patterns and stated goals,
            with full suitability and audit trails.
          </p>
          <ul className="mt-6 space-y-2 text-sm text-slate-300">
            <li className="flex items-center gap-2"><ShieldCheck className="w-4 h-4 text-emerald-400" /> Suitability & KYC enforced before AI ranking</li>
            <li className="flex items-center gap-2"><ShieldCheck className="w-4 h-4 text-emerald-400" /> Every rationale cites the signals it used</li>
            <li className="flex items-center gap-2"><ShieldCheck className="w-4 h-4 text-emerald-400" /> Local LLM — data never leaves your infrastructure</li>
          </ul>
        </div>
        <div className="text-[11px] text-slate-500">© 2026 SpendSense · Internal Use Only</div>
      </div>

      {/* Right: form */}
      <div className="flex-1 flex items-center justify-center p-6">
        <form
          onSubmit={submit}
          className="w-full max-w-sm bg-white rounded-xl shadow-xl p-8 border border-slate-200"
        >
          <div className="md:hidden flex items-center gap-2 mb-6">
            <div className="w-8 h-8 rounded bg-accent-600 flex items-center justify-center font-bold text-white">S</div>
            <div className="font-semibold text-slate-800">SpendSense</div>
          </div>

          <h2 className="text-xl font-bold text-slate-900">Sign in</h2>
          <p className="text-sm text-slate-500 mt-1">Use your investment-bank credentials.</p>

          <div className="mt-6 space-y-4">
            <Field label="Email">
              <input
                type="email"
                autoComplete="username"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@spendsense.bank"
                className="w-full px-3 py-2 border border-slate-300 rounded-md text-sm focus:outline-none focus:border-accent-500 focus:ring-2 focus:ring-accent-500/30"
                required
              />
            </Field>
            <Field label="Password">
              <input
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-md text-sm focus:outline-none focus:border-accent-500 focus:ring-2 focus:ring-accent-500/30"
                required
              />
            </Field>

            {error && (
              <div className="bg-rose-50 border border-rose-200 text-rose-700 px-3 py-2 text-sm rounded-md">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={busy}
              className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5
                         bg-accent-600 text-white rounded-md font-medium hover:bg-accent-500
                         disabled:opacity-60 transition"
            >
              {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <LogIn className="w-4 h-4" />}
              {busy ? 'Signing in…' : 'Sign in'}
            </button>
          </div>

          <div className="mt-6 pt-4 border-t border-slate-100 text-[11px] text-slate-500 leading-relaxed">
            <span className="font-semibold text-slate-700">Demo credentials</span> pre-filled.
            In production, replace with your bank's SSO (SAML/OIDC).
          </div>
        </form>
      </div>
    </div>
  );
}

function Field({ label, children }) {
  return (
    <label className="block">
      <span className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1">
        {label}
      </span>
      {children}
    </label>
  );
}
