import React, { useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Cpu,
  Eye,
  HeartPulse,
  Info,
  Sparkles,
  Stethoscope,
} from 'lucide-react';
import { AnalysisResponse } from '../types';

interface Props {
  result: AnalysisResponse;
}

const MetricBar: React.FC<{ label: string; value: number; hint?: string; tone?: 'teal' | 'amber' | 'rose' | 'indigo' }> = ({
  label,
  value,
  hint,
  tone = 'teal',
}) => {
  const barColors = {
    teal: 'bg-teal-500',
    amber: 'bg-amber-500',
    rose: 'bg-rose-500',
    indigo: 'bg-indigo-500',
  };
  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between text-xs">
        <span className="font-medium text-slate-700">
          {label}
          {hint && <span className="ml-1 font-normal text-slate-400">({hint})</span>}
        </span>
        <span className="font-semibold text-slate-900">{Math.round(value)}/100</span>
      </div>
      <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
        <div
          className={`h-full rounded-full transition-all duration-500 ${barColors[tone]}`}
          style={{ width: `${Math.min(100, Math.max(4, value))}%` }}
        />
      </div>
    </div>
  );
};

export const ResultsDashboard: React.FC<Props> = ({ result }) => {
  const [expandedId, setExpandedId] = useState<string>(result.patterns[0]?.id ?? '');

  const triageStyles = {
    urgent: {
      wrap: 'border-rose-300 bg-rose-50/90 text-rose-950',
      badge: 'bg-rose-600 text-white',
      icon: <AlertTriangle className="h-6 w-6 shrink-0 text-rose-600" />,
    },
    moderate: {
      wrap: 'border-amber-200 bg-amber-50/80 text-amber-950',
      badge: 'bg-amber-500 text-white',
      icon: <Stethoscope className="h-6 w-6 shrink-0 text-amber-600" />,
    },
    routine: {
      wrap: 'border-emerald-200 bg-emerald-50/80 text-emerald-950',
      badge: 'bg-emerald-600 text-white',
      icon: <CheckCircle2 className="h-6 w-6 shrink-0 text-emerald-600" />,
    },
  }[result.triage.level];

  const { biomarkers, quality, ai_insights } = result;

  return (
    <div className="space-y-6">
      {/* Triage Banner */}
      <div className={`rounded-2xl border p-5 shadow-sm ${triageStyles.wrap}`}>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div className="flex items-start gap-3.5">
            {triageStyles.icon}
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wide ${triageStyles.badge}`}>
                  {result.triage.level} triage
                </span>
                <span className="inline-flex items-center gap-1 rounded-full bg-white/80 px-2.5 py-0.5 text-[11px] font-medium text-slate-700 ring-1 ring-slate-200/80">
                  {result.engine_mode === 'hybrid_cv_plus_gemini_vision' ? (
                    <>
                      <Sparkles className="h-3 w-3 text-teal-600" />
                      Hybrid CV + Gemini Vision AI
                    </>
                  ) : (
                    <>
                      <Cpu className="h-3 w-3 text-slate-600" />
                      Hybrid Local CV + Clinical Engine
                    </>
                  )}
                </span>
              </div>
              <h2 className="mt-1.5 text-lg font-bold">{result.triage.label}</h2>
              <p className="mt-1 text-sm opacity-90">{result.triage.summary}</p>
            </div>
          </div>
        </div>

        {result.triage.red_flags.length > 0 && (
          <div className="mt-4 rounded-xl bg-white/85 p-3.5 ring-1 ring-rose-200">
            <p className="text-xs font-bold uppercase tracking-wider text-rose-700">Red-Flag Alerts</p>
            <ul className="mt-1.5 list-disc space-y-1 pl-4 text-sm text-rose-900">
              {result.triage.red_flags.map((rf, i) => (
                <li key={i}>{rf}</li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {/* Annotated ROI + Biomarkers Grid */}
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left: Annotated Nail Segmentation + Quality */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-5">
          <div className="flex items-center justify-between">
            <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900">
              <Eye className="h-4 w-4 text-teal-600" />
              CV Nail Region & Quality
            </h3>
            <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
              Quality {quality.overall_score}/100
            </span>
          </div>

          <div className="mt-3 overflow-hidden rounded-xl border border-slate-200 bg-slate-950">
            <img
              src={result.annotated_image}
              alt="Segmented nail region overlay"
              className="mx-auto max-h-64 w-full object-contain"
            />
          </div>

          <div className="mt-3 flex items-center justify-between rounded-xl bg-slate-50 px-3.5 py-2.5 text-xs">
            <div className="flex items-center gap-2">
              <span
                className="h-5 w-5 rounded-md border border-slate-300 shadow-inner"
                style={{ backgroundColor: biomarkers.dominant_hex }}
              />
              <div>
                <span className="font-semibold text-slate-800">Nail Tone {biomarkers.dominant_hex}</span>
                <span className="ml-1.5 text-slate-400">
                  L*{biomarkers.mean_lab[0]} a*{biomarkers.mean_lab[1]} b*{biomarkers.mean_lab[2]}
                </span>
              </div>
            </div>
            <span className="font-medium text-slate-600">{biomarkers.nail_coverage_pct}% ROI</span>
          </div>

          <div className="mt-4 grid grid-cols-3 gap-2 text-center">
            <div className="rounded-xl bg-slate-50 p-2.5">
              <p className="text-[11px] text-slate-500">Sharpness</p>
              <p className="text-sm font-bold text-slate-900">{quality.sharpness_score}%</p>
            </div>
            <div className="rounded-xl bg-slate-50 p-2.5">
              <p className="text-[11px] text-slate-500">Lighting</p>
              <p className="text-sm font-bold text-slate-900">{quality.lighting_score}%</p>
            </div>
            <div className="rounded-xl bg-slate-50 p-2.5">
              <p className="text-[11px] text-slate-500">Framing</p>
              <p className="text-sm font-bold text-slate-900">{quality.framing_score}%</p>
            </div>
          </div>

          {quality.warnings.length > 0 && (
            <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
              {quality.warnings.map((w, idx) => (
                <p key={idx} className="leading-relaxed">
                  • {w}
                </p>
              ))}
            </div>
          )}
        </div>

        {/* Right: Visual Biomarker Profile & AI Clinical Synthesis */}
        <div className="space-y-5 lg:col-span-7">
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900">
              <HeartPulse className="h-4 w-4 text-teal-600" />
              Extracted Visual Biomarkers
            </h3>
            <div className="mt-4 grid gap-3.5 sm:grid-cols-2">
              <MetricBar label="Pallor Index" value={biomarkers.pallor_index} hint="low pink tone" tone="indigo" />
              <MetricBar label="Yellowing Index" value={biomarkers.yellowing_index} hint="amber/keratin" tone="amber" />
              <MetricBar label="Cyanosis Index" value={biomarkers.cyanosis_index} hint="bluish hue" tone="rose" />
              <MetricBar label="Dark Streak Score" value={biomarkers.dark_streak_score} hint="vertical band" tone="rose" />
              <MetricBar label="White Patch / Opacity" value={biomarkers.white_patch_score} hint="leukonychia" tone="teal" />
              <MetricBar label="Surface Roughness" value={biomarkers.texture_roughness} hint="pits/texture" tone="amber" />
              <MetricBar label="Horizontal Ridges" value={biomarkers.horizontal_ridge_score} hint="Beau's lines" tone="indigo" />
              <MetricBar label="Distal Tip Contrast" value={biomarkers.distal_band_contrast} hint="Terry's cue" tone="teal" />
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900">
              <Sparkles className="h-4 w-4 text-teal-600" />
              Clinical Synthesis & Observations
            </h3>
            <p className="mt-2.5 text-sm leading-relaxed text-slate-700">{ai_insights.clinical_synthesis}</p>

            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              <div className="rounded-xl bg-slate-50 p-3.5">
                <p className="text-xs font-bold uppercase tracking-wider text-slate-500">Visual Findings</p>
                <ul className="mt-2 space-y-1.5 text-xs text-slate-700">
                  {ai_insights.visual_observations.map((obs, i) => (
                    <li key={i} className="flex gap-1.5">
                      <span className="text-teal-600">•</span>
                      <span>{obs}</span>
                    </li>
                  ))}
                </ul>
              </div>
              <div className="rounded-xl bg-teal-50/70 p-3.5">
                <p className="text-xs font-bold uppercase tracking-wider text-teal-800">Wellness & Care Steps</p>
                <ul className="mt-2 space-y-1.5 text-xs text-teal-950">
                  {ai_insights.nutrition_and_care_tips.map((tip, i) => (
                    <li key={i} className="flex gap-1.5">
                      <span className="text-teal-600">✓</span>
                      <span>{tip}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
            <p className="mt-3 text-xs text-slate-500">{ai_insights.confidence_note}</p>
          </div>
        </div>
      </div>

      {/* Top Differential Screening Patterns */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="text-base font-bold text-slate-900">Pattern Screening Breakdown</h3>
        <p className="mt-0.5 text-xs text-slate-500">
          Ranked visual + symptom alignments. Expand any row to view clinical associations and questions for your doctor.
        </p>

        <div className="mt-4 space-y-3">
          {result.patterns.map((p) => {
            const isOpen = expandedId === p.id;
            const barColor =
              p.score >= 62 ? 'bg-teal-600' : p.score >= 38 ? 'bg-amber-500' : 'bg-slate-300';
            return (
              <div key={p.id} className="overflow-hidden rounded-xl border border-slate-200">
                <button
                  type="button"
                  onClick={() => setExpandedId(isOpen ? '' : p.id)}
                  className="flex w-full items-center justify-between gap-4 bg-slate-50/60 px-4 py-3.5 text-left hover:bg-slate-50"
                >
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold text-slate-900">{p.name}</span>
                      <span className="rounded-full bg-white px-2 py-0.5 text-[11px] font-medium text-slate-600 ring-1 ring-slate-200">
                        {p.category}
                      </span>
                      <span className="text-xs font-medium text-teal-700">{p.likelihood}</span>
                    </div>
                    <p className="mt-0.5 text-xs text-slate-500">{p.medical_term}</p>
                  </div>
                  <div className="flex items-center gap-3">
                    <div className="hidden w-28 sm:block">
                      <div className="h-2 overflow-hidden rounded-full bg-slate-200">
                        <div className={`h-full rounded-full ${barColor}`} style={{ width: `${p.score}%` }} />
                      </div>
                    </div>
                    <span className="w-10 text-right text-sm font-bold text-slate-900">{p.score}%</span>
                    {isOpen ? (
                      <ChevronUp className="h-4 w-4 text-slate-400" />
                    ) : (
                      <ChevronDown className="h-4 w-4 text-slate-400" />
                    )}
                  </div>
                </button>

                {isOpen && (
                  <div className="grid gap-4 border-t border-slate-200 bg-white p-4 text-xs sm:grid-cols-3">
                    <div>
                      <p className="font-bold uppercase tracking-wider text-slate-500">Why Flagged</p>
                      <ul className="mt-1.5 space-y-1 text-slate-700">
                        {p.reasons.map((r, i) => (
                          <li key={i}>• {r}</li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <p className="font-bold uppercase tracking-wider text-slate-500">Possible Associations</p>
                      <ul className="mt-1.5 space-y-1 text-slate-700">
                        {p.possible_associations.map((a, i) => (
                          <li key={i}>• {a}</li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <p className="font-bold uppercase tracking-wider text-slate-500">Questions for Clinician</p>
                      <ul className="mt-1.5 space-y-1 text-slate-700">
                        {p.clinician_questions.map((q, i) => (
                          <li key={i}>“{q}”</li>
                        ))}
                      </ul>
                      <p className="mt-2 rounded-lg bg-slate-50 p-2 text-[11px] text-slate-600">
                        <strong>When to seek care:</strong> {p.when_to_seek_care}
                      </p>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Medical Disclaimer */}
      <div className="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-slate-100/70 p-4 text-xs text-slate-600">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-slate-500" />
        <p>{result.disclaimer}</p>
      </div>
    </div>
  );
};
