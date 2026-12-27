import React, { useMemo, useState } from 'react';
import { BookOpen, Search, AlertTriangle, ShieldCheck, Stethoscope } from 'lucide-react';
import { AtlasCondition } from '../types';

interface Props {
  conditions: AtlasCondition[];
}

export const AtlasView: React.FC<Props> = ({ conditions }) => {
  const [query, setQuery] = useState('');

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return conditions;
    return conditions.filter(
      (c) =>
        c.name.toLowerCase().includes(q) ||
        c.medical_term.toLowerCase().includes(q) ||
        c.category.toLowerCase().includes(q) ||
        c.visual_cues.some((v) => v.toLowerCase().includes(q)) ||
        c.possible_associations.some((a) => a.toLowerCase().includes(q))
    );
  }, [conditions, query]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="flex items-center gap-2 text-lg font-bold text-slate-900">
            <BookOpen className="h-5 w-5 text-teal-600" />
            Clinical Nail Health Atlas
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Educational reference of nail surface, color, and contour patterns linked with systemic or local health.
          </p>
        </div>
        <div className="relative w-full sm:w-72">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search signs (e.g. anemia, lines, yellow)..."
            className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-3 text-sm text-slate-900 focus:border-teal-500 focus:bg-white focus:outline-none"
          />
        </div>
      </div>

      <div className="grid gap-5 md:grid-cols-2">
        {filtered.map((cond) => {
          const badge =
            cond.severity_default === 'urgent'
              ? { cls: 'bg-rose-100 text-rose-800', icon: <AlertTriangle className="h-3.5 w-3.5" />, label: 'Urgent Review' }
              : cond.severity_default === 'moderate'
              ? { cls: 'bg-amber-100 text-amber-800', icon: <Stethoscope className="h-3.5 w-3.5" />, label: 'Clinician Check' }
              : { cls: 'bg-emerald-100 text-emerald-800', icon: <ShieldCheck className="h-3.5 w-3.5" />, label: 'Baseline' };

          return (
            <div key={cond.id} className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="text-[11px] font-semibold uppercase tracking-wider text-teal-700">
                      {cond.category}
                    </span>
                    <h3 className="mt-0.5 text-base font-bold text-slate-900">{cond.name}</h3>
                    <p className="text-xs text-slate-500">{cond.medical_term}</p>
                  </div>
                  <span className={`inline-flex shrink-0 items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-semibold ${badge.cls}`}>
                    {badge.icon}
                    {badge.label}
                  </span>
                </div>

                <div className="mt-4 space-y-3 text-xs">
                  <div>
                    <p className="font-bold uppercase tracking-wider text-slate-500">Visual Cues</p>
                    <ul className="mt-1 space-y-1 text-slate-700">
                      {cond.visual_cues.map((v, i) => (
                        <li key={i}>• {v}</li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <p className="font-bold uppercase tracking-wider text-slate-500">Possible Associations</p>
                    <ul className="mt-1 space-y-1 text-slate-700">
                      {cond.possible_associations.map((a, i) => (
                        <li key={i}>• {a}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>

              <div className="mt-4 rounded-xl bg-slate-50 p-3 text-xs text-slate-600">
                <strong className="text-slate-800">Guidance:</strong> {cond.when_to_seek_care}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
