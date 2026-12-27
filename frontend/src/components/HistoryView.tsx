import React from 'react';
import { Calendar, History, Trash2 } from 'lucide-react';
import { HistoryScan } from '../types';

interface Props {
  scans: HistoryScan[];
  onDelete: (id: number) => void;
}

export const HistoryView: React.FC<Props> = ({ scans, onDelete }) => {
  if (scans.length === 0) {
    return (
      <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">
        <History className="mx-auto h-10 w-10 text-slate-300" />
        <h3 className="mt-3 text-base font-semibold text-slate-900">No Nail Scans Saved Yet</h3>
        <p className="mt-1 text-sm text-slate-500">
          Run a nail scan from the Analyzer tab to build your longitudinal Nail Health Journal.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="flex items-center gap-2 text-lg font-bold text-slate-900">
          <History className="h-5 w-5 text-teal-600" />
          Personal Nail Health Journal
        </h2>
        <p className="mt-1 text-sm text-slate-500">
          Track changes in nail bed color, pallor, yellowing, and ridges over time (stored locally in SQLite).
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {scans.map((scan) => {
          const badgeCls =
            scan.triage_level === 'urgent'
              ? 'bg-rose-100 text-rose-800'
              : scan.triage_level === 'moderate'
              ? 'bg-amber-100 text-amber-800'
              : 'bg-emerald-100 text-emerald-800';
          return (
            <div
              key={scan.id}
              className="flex gap-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm"
            >
              <img
                src={scan.thumbnail_image}
                alt={scan.label}
                className="h-24 w-24 shrink-0 rounded-xl border border-slate-200 object-cover"
              />
              <div className="min-w-0 flex-1">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="truncate font-bold text-slate-900">{scan.label}</h3>
                    <p className="mt-0.5 flex items-center gap-1 text-[11px] text-slate-400">
                      <Calendar className="h-3 w-3" />
                      {new Date(scan.created_at).toLocaleString()}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => onDelete(scan.id)}
                    className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                    title="Delete scan"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>

                <div className="mt-2 flex flex-wrap items-center gap-2">
                  <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold uppercase ${badgeCls}`}>
                    {scan.triage_level}
                  </span>
                  <span className="text-xs font-semibold text-slate-800">
                    {scan.top_pattern} ({scan.top_score}%)
                  </span>
                  <span className="inline-flex items-center gap-1 text-[11px] text-slate-500">
                    <span
                      className="h-3 w-3 rounded-sm border border-slate-300"
                      style={{ backgroundColor: scan.dominant_hex }}
                    />
                    {scan.dominant_hex}
                  </span>
                </div>

                <p className="mt-2 line-clamp-2 text-xs text-slate-600">{scan.summary_text}</p>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
