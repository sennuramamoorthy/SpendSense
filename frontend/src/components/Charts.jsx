import React from 'react';
import {
  PieChart, Pie, Cell, Tooltip, ResponsiveContainer,
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Legend,
  AreaChart, Area,
} from 'recharts';
import { Card } from './atoms';
import { CAT_COLORS, ASSET_COLORS, fmtMoney, fmtPct } from '../lib/api';

export function SpendingDonut({ data }) {
  const total = data.reduce((s, d) => s + d.value, 0);
  return (
    <Card title="Spending by Category" action={<span className="text-[11px] text-slate-500">Last 6 months</span>}>
      <div className="flex items-center gap-4">
        <div className="w-40 h-40 relative">
          <ResponsiveContainer>
            <PieChart>
              <Pie data={data} dataKey="value" innerRadius={45} outerRadius={70} paddingAngle={1}>
                {data.map((d) => (
                  <Cell key={d.category} fill={CAT_COLORS[d.category] || '#94A3B8'} />
                ))}
              </Pie>
              <Tooltip
                formatter={(v) => fmtMoney(v)}
                contentStyle={{ borderRadius: 6, fontSize: 12 }}
              />
            </PieChart>
          </ResponsiveContainer>
          <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
            <div className="text-[10px] uppercase tracking-wider text-slate-400">Total</div>
            <div className="text-sm font-bold tnum text-slate-800">{fmtMoney(total, { compact: true })}</div>
          </div>
        </div>
        <ul className="flex-1 text-xs space-y-1">
          {data.slice(0, 6).map((d) => (
            <li key={d.category} className="flex items-center justify-between gap-2">
              <span className="flex items-center gap-2 min-w-0">
                <span
                  className="w-2.5 h-2.5 rounded-sm shrink-0"
                  style={{ background: CAT_COLORS[d.category] || '#94A3B8' }}
                />
                <span className="truncate text-slate-700">{d.category}</span>
              </span>
              <span className="tnum text-slate-500">
                {fmtPct(d.share)} · {fmtMoney(d.value, { compact: true })}
              </span>
            </li>
          ))}
        </ul>
      </div>
    </Card>
  );
}

export function SpendingTrend({ data }) {
  // Stacked area of top 4 categories + other
  const cats = new Set();
  data.forEach((d) => Object.keys(d).forEach((k) => k !== 'month' && k !== 'total' && cats.add(k)));
  const top = [...cats].slice(0, 5);
  return (
    <Card title="Monthly Spending Trend">
      <div className="h-44">
        <ResponsiveContainer>
          <AreaChart data={data} margin={{ top: 5, right: 8, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
            <XAxis dataKey="month" tick={{ fontSize: 11, fill: '#64748B' }} tickLine={false} axisLine={false} />
            <YAxis
              tick={{ fontSize: 11, fill: '#64748B' }}
              tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`}
              tickLine={false} axisLine={false} width={40}
            />
            <Tooltip
              formatter={(v) => fmtMoney(v)}
              contentStyle={{ borderRadius: 6, fontSize: 12 }}
            />
            {top.map((c) => (
              <Area
                key={c}
                type="monotone"
                dataKey={c}
                stackId="1"
                stroke={CAT_COLORS[c] || '#94A3B8'}
                fill={CAT_COLORS[c] || '#94A3B8'}
                fillOpacity={0.6}
                strokeWidth={1.5}
              />
            ))}
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}

export function HoldingsBar({ holdings }) {
  const data = holdings.map((h) => ({ ...h, label: h.label }));
  return (
    <Card title="Current Holdings">
      <div className="h-44">
        <ResponsiveContainer>
          <BarChart data={data} layout="vertical" margin={{ top: 5, right: 8, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" horizontal={false} />
            <XAxis type="number" tick={{ fontSize: 11, fill: '#64748B' }}
              tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} axisLine={false} tickLine={false} />
            <YAxis type="category" dataKey="label" tick={{ fontSize: 11, fill: '#334155' }}
              width={130} axisLine={false} tickLine={false} />
            <Tooltip formatter={(v) => fmtMoney(v)} contentStyle={{ borderRadius: 6, fontSize: 12 }} />
            <Bar dataKey="value" radius={[0, 4, 4, 0]}>
              {data.map((d, i) => (
                <Cell key={i} fill={ASSET_COLORS[d.asset_class] || '#94A3B8'} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}
