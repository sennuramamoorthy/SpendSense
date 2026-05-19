import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Calendar, Clock, Video, Phone, MapPin, Users, DollarSign,
  Sparkles, ChevronRight, AlertCircle, CheckCircle2, Loader2,
} from 'lucide-react';
import { api, fmtMoney, fmtTime, fmtDuration, APPT_TYPE_TONE, APPT_TYPE_LABEL } from '../lib/api';
import { Avatar, Card, Chip, Kpi, EmptyState, Skeleton } from '../components/atoms';

const MEDIUM_ICON = { video: Video, phone: Phone, in_person: MapPin };

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const nav = useNavigate();

  useEffect(() => {
    api('/me/dashboard')
      .then(setData)
      .catch((e) => setError(String(e)));
  }, []);

  const today = new Date();
  const todayLabel = today.toLocaleDateString('en-US', {
    weekday: 'long', month: 'long', day: 'numeric', year: 'numeric',
  });

  if (error) {
    return (
      <div className="p-8">
        <Card>
          <EmptyState icon={AlertCircle} title="Couldn't load dashboard" body={error} />
        </Card>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="p-6 space-y-4">
        <Skeleton className="h-20" />
        <div className="grid grid-cols-4 gap-4">
          <Skeleton className="h-24" /><Skeleton className="h-24" /><Skeleton className="h-24" /><Skeleton className="h-24" />
        </div>
        <Skeleton className="h-96" />
      </div>
    );
  }

  const { banker, today: todays, tomorrow, kpis } = data;

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      {/* Greeting */}
      <header>
        <div className="flex items-end justify-between">
          <div>
            <p className="text-sm text-slate-500">{todayLabel}</p>
            <h1 className="text-2xl font-bold text-slate-900 mt-0.5">
              Good {timeOfDay()}, {banker.name.split(' ')[0]}.
            </h1>
            <p className="text-sm text-slate-500 mt-1">
              You have <span className="font-semibold text-slate-800">{kpis.appointments_today}</span> appointments today
              {kpis.client_meetings_today > 0 && (
                <>
                  {' '}— <span className="font-semibold text-slate-800">{kpis.client_meetings_today}</span> with clients
                  representing <span className="font-semibold text-slate-800">{fmtMoney(kpis.aum_today, { compact: true })}</span> in AUM.
                </>
              )}
            </p>
          </div>
          {kpis.next_appointment && <NextUpCard appt={kpis.next_appointment} onOpen={(c) => nav(`/clients/${c}`)} />}
        </div>
      </header>

      {/* KPI strip */}
      <section className="grid grid-cols-4 gap-4">
        <Kpi label="Today's Appointments" value={kpis.appointments_today}
             sub={`${kpis.client_meetings_today} client · ${kpis.appointments_today - kpis.client_meetings_today} internal`}
             icon={Calendar} tone="accent" />
        <Kpi label="AUM in Today's Meetings" value={fmtMoney(kpis.aum_today, { compact: true })}
             sub="Sum across booked clients" icon={DollarSign} />
        <Kpi label="Book of Business" value={kpis.clients_total}
             sub={fmtMoney(kpis.aum_total, { compact: true }) + ' total AUM'} icon={Users} />
        <Kpi label="AI Activity (30d)" value={kpis.recommendations_30d}
             sub={`${kpis.feedback_30d} accept/reject logged`} icon={Sparkles} tone="accent" />
      </section>

      {/* Today's timeline */}
      <section>
        <SectionHeader title="Today's Schedule" trailing={`${todays.length} appointments`} />
        {todays.length === 0 ? (
          <Card>
            <EmptyState icon={Calendar} title="Nothing on the books today" body="Enjoy the breathing room." />
          </Card>
        ) : (
          <Card noPad>
            <ul className="divide-y divide-slate-100">
              {todays.map((a) => (
                <AppointmentRow
                  key={a.appointment_id}
                  appt={a}
                  onOpenClient={(c) => nav(`/clients/${c}`)}
                />
              ))}
            </ul>
          </Card>
        )}
      </section>

      {/* Tomorrow preview */}
      {tomorrow.length > 0 && (
        <section>
          <SectionHeader title="Tomorrow" trailing={`${tomorrow.length} scheduled`} />
          <Card noPad>
            <ul className="divide-y divide-slate-100">
              {tomorrow.map((a) => (
                <AppointmentRow
                  key={a.appointment_id}
                  appt={a}
                  compact
                  onOpenClient={(c) => nav(`/clients/${c}`)}
                />
              ))}
            </ul>
          </Card>
        </section>
      )}
    </div>
  );
}

function timeOfDay() {
  const h = new Date().getHours();
  if (h < 12) return 'morning';
  if (h < 18) return 'afternoon';
  return 'evening';
}

function SectionHeader({ title, trailing }) {
  return (
    <div className="flex items-end justify-between mb-2">
      <h2 className="text-base font-semibold text-slate-800">{title}</h2>
      <span className="text-xs text-slate-500">{trailing}</span>
    </div>
  );
}

function NextUpCard({ appt, onOpen }) {
  const start = new Date(appt.scheduled_at);
  const mins = Math.round((start - new Date()) / 60000);
  return (
    <div className="bg-gradient-to-br from-accent-600 to-ink-800 text-white rounded-lg p-4 min-w-[260px] shadow-md">
      <div className="text-[10px] uppercase tracking-wider text-blue-200">Up Next</div>
      <div className="font-semibold mt-1">{appt.title}</div>
      <div className="text-xs text-blue-200 mt-0.5">
        {fmtTime(appt.scheduled_at)}
        {mins > 0 && mins < 240 && ` — in ${mins} min`}
      </div>
      {appt.customer && (
        <button
          onClick={() => onOpen(appt.customer.customer_id)}
          className="mt-3 text-xs bg-white/15 hover:bg-white/25 rounded px-2 py-1 inline-flex items-center gap-1"
        >
          Open {appt.customer.name} <ChevronRight className="w-3 h-3" />
        </button>
      )}
    </div>
  );
}

function AppointmentRow({ appt, onOpenClient, compact }) {
  const Medium = MEDIUM_ICON[appt.medium] || Clock;
  const isPast = new Date(appt.scheduled_at).getTime() + appt.duration_min * 60000 < Date.now();
  const isLive = !isPast
    && new Date(appt.scheduled_at) <= new Date()
    && (new Date(appt.scheduled_at).getTime() + appt.duration_min * 60000) > Date.now();
  const tone = APPT_TYPE_TONE[appt.type] || 'slate';

  return (
    <li className={`flex items-stretch ${isPast ? 'opacity-60' : ''}`}>
      {/* Left rail with time */}
      <div className="w-20 shrink-0 px-3 py-3 border-r border-slate-100 flex flex-col items-end justify-center text-right">
        <div className="text-sm font-semibold tnum text-slate-800">{fmtTime(appt.scheduled_at)}</div>
        <div className="text-[11px] text-slate-500 tnum">{fmtDuration(appt.duration_min)}</div>
      </div>

      {/* Body */}
      <div className="flex-1 px-4 py-3 flex items-center gap-4">
        {appt.customer ? (
          <Avatar name={appt.customer.name} size="md" tone="slate" />
        ) : (
          <div className="w-9 h-9 rounded-full bg-slate-200 flex items-center justify-center text-slate-500">
            <Calendar className="w-4 h-4" />
          </div>
        )}

        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="font-semibold text-slate-900 truncate">{appt.title}</span>
            <Chip tone={tone}>{APPT_TYPE_LABEL[appt.type] || appt.type}</Chip>
            {isLive && <Chip tone="rose"><span className="w-1.5 h-1.5 rounded-full bg-rose-500 animate-pulse mr-1" />Live</Chip>}
            {appt.status === 'completed' && <Chip tone="emerald" icon={CheckCircle2}>Completed</Chip>}
          </div>
          <div className="flex items-center gap-3 mt-0.5 text-xs text-slate-500">
            <span className="flex items-center gap-1">
              <Medium className="w-3 h-3" />
              {appt.medium === 'in_person' ? (appt.location || 'In person') : (appt.medium || 'meeting')}
            </span>
            {appt.customer && (
              <>
                <span>·</span>
                <span className="truncate">
                  <span className="font-medium text-slate-700">{appt.customer.name}</span>
                  {' '}· {appt.customer.segment} · {fmtMoney(appt.customer.aum, { compact: true })} AUM
                </span>
              </>
            )}
          </div>
          {!compact && appt.agenda && (
            <p className="mt-1 text-xs text-slate-600 line-clamp-2">{appt.agenda}</p>
          )}
        </div>

        {appt.customer && (
          <button
            onClick={() => onOpenClient(appt.customer.customer_id)}
            className="btn-outline shrink-0"
          >
            Open client <ChevronRight className="w-3 h-3" />
          </button>
        )}
      </div>
    </li>
  );
}
