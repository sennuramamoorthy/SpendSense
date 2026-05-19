import React from 'react';
import { MessageSquare, Calendar } from 'lucide-react';
import { Card, Chip, EmptyState } from './atoms';

export default function QAPanel({ qa }) {
  if (!qa) {
    return (
      <Card title="Financial Planning Q&A">
        <EmptyState
          icon={MessageSquare}
          title="No Q&A on file"
          body="Send the financial-planning questionnaire to capture goals, risk tolerance, and constraints."
        />
      </Card>
    );
  }
  return (
    <Card
      title="Financial Planning Q&A"
      action={
        <span className="flex items-center gap-1 text-[11px] text-slate-500">
          <Calendar className="w-3 h-3" />
          {new Date(qa.captured_at).toLocaleDateString()}
        </span>
      }
    >
      <ol className="space-y-3">
        {qa.responses.map((r, i) => (
          <li key={r.question_id} className="flex gap-3">
            <div className="w-6 h-6 rounded-full bg-slate-100 text-slate-600 text-[11px] font-bold flex items-center justify-center shrink-0">
              {i + 1}
            </div>
            <div className="flex-1">
              <div className="text-xs text-slate-500 leading-snug">{r.question}</div>
              <div className="text-sm text-slate-900 font-medium mt-0.5">{r.answer}</div>
              {r.tag && (
                <div className="mt-1">
                  <Chip tone="slate">
                    <span className="font-mono text-[10px]">{r.tag}</span>
                  </Chip>
                </div>
              )}
            </div>
          </li>
        ))}
      </ol>
    </Card>
  );
}
