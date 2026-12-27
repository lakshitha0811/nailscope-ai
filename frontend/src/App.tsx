import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  Activity,
  BookOpen,
  Camera,
  CheckCircle2,
  FlaskConical,
  History,
  KeyRound,
  Loader2,
  ScanLine,
  ShieldAlert,
  Sparkles,
  Upload,
  X,
} from 'lucide-react';
import { AtlasView } from './components/AtlasView';
import { CameraCaptureModal } from './components/CameraCaptureModal';
import { HistoryView } from './components/HistoryView';
import { ResultsDashboard } from './components/ResultsDashboard';
import {
  AnalysisResponse,
  AtlasCondition,
  HistoryScan,
  QualityCheckResponse,
  SampleProfile,
  SymptomIntake,
} from './types';

type Tab = 'analyze' | 'atlas' | 'history';

const DEFAULT_INTAKE: SymptomIntake = {
  affected_nails: 'multiple',
  duration: 'weeks',
  recent_trauma: false,
  wearing_polish_or_gel_recently: false,
  fatigue_or_dizziness: false,
  shortness_of_breath: false,
  cold_hands_or_feet: false,
  pain_or_swelling: false,
  skin_condition_history: false,
  notes: '',
};

export function App() {
  const [tab, setTab] = useState<Tab>('analyze');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [qualityCheck, setQualityCheck] = useState<QualityCheckResponse | null>(null);
  const [checkingQuality, setCheckingQuality] = useState(false);

  const [intake, setIntake] = useState<SymptomIntake>(DEFAULT_INTAKE);
  const [scanLabel, setScanLabel] = useState('Right Index Nail');
  const [saveToHistory, setSaveToHistory] = useState(true);

  const [analyzing, setAnalyzing] = useState(false);
  const [result, setResult] = useState<AnalysisResponse | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [samples, setSamples] = useState<SampleProfile[]>([]);
  const [conditions, setConditions] = useState<AtlasCondition[]>([]);
  const [history, setHistory] = useState<HistoryScan[]>([]);

  const [showCamera, setShowCamera] = useState(false);
  const [showSettings, setShowSettings] = useState(false);
  const [geminiKey, setGeminiKey] = useState('');
  const [serverHasGemini, setServerHasGemini] = useState(false);

  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const fetchInitialData = useCallback(async () => {
    try {
      const [hRes, sRes, cRes, histRes] = await Promise.all([
        fetch('/api/health'),
        fetch('/api/samples'),
        fetch('/api/conditions'),
        fetch('/api/history'),
      ]);
      if (hRes.ok) {
        const h = await hRes.json();
        setServerHasGemini(Boolean(h.gemini_server_key_configured));
      }
      if (sRes.ok) {
        const s = await sRes.json();
        setSamples(s.samples || []);
      }
      if (cRes.ok) {
        const c = await cRes.json();
        setConditions(c.conditions || []);
      }
      if (histRes.ok) {
        const hist = await histRes.json();
        setHistory(hist.scans || []);
      }
    } catch {
      // Backend might still be starting up
    }
  }, []);

  useEffect(() => {
    fetchInitialData();
  }, [fetchInitialData]);

  const refreshHistory = async () => {
    try {
      const res = await fetch('/api/history');
      if (res.ok) {
        const data = await res.json();
        setHistory(data.scans || []);
      }
    } catch {
      // ignore
    }
  };

  const handleImageSelected = async (file: File, suggestedLabel?: string) => {
    setErrorMsg(null);
    setResult(null);
    setSelectedFile(file);
    if (suggestedLabel) {
      setScanLabel(suggestedLabel);
    }

    const objectUrl = URL.createObjectURL(file);
    setPreviewUrl(objectUrl);

    setCheckingQuality(true);
    setQualityCheck(null);
    try {
      const form = new FormData();
      form.append('file', file);
      const res = await fetch('/api/quality-check', { method: 'POST', body: form });
      if (res.ok) {
        const qc: QualityCheckResponse = await res.json();
        setQualityCheck(qc);
      }
    } catch {
      // non-fatal
    } finally {
      setCheckingQuality(false);
    }
  };

  const handleSelectSample = async (sample: SampleProfile) => {
    setErrorMsg(null);
    try {
      const res = await fetch(`/api/samples/${sample.id}`);
      if (!res.ok) throw new Error('Could not load sample image');
      const blob = await res.blob();
      const file = new File([blob], `${sample.id}.png`, { type: 'image/png' });
      await handleImageSelected(file, `Sample: ${sample.title}`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to load sample');
    }
  };

  const handleAnalyze = async () => {
    if (!selectedFile) {
      setErrorMsg('Please upload, capture, or pick a sample nail photo first.');
      return;
    }
    setAnalyzing(true);
    setErrorMsg(null);

    try {
      const form = new FormData();
      form.append('file', selectedFile);
      form.append('intake_json', JSON.stringify(intake));
      form.append('save_to_history', String(saveToHistory));
      form.append('scan_label', scanLabel);

      const headers: Record<string, string> = {};
      if (geminiKey.trim()) {
        headers['X-Gemini-Api-Key'] = geminiKey.trim();
      }

      const res = await fetch('/api/analyze', {
        method: 'POST',
        headers,
        body: form,
      });
      if (!res.ok) {
        const errBody = await res.json().catch(() => ({}));
        throw new Error(errBody.detail || `Analysis failed (${res.status})`);
      }
      const data: AnalysisResponse = await res.json();
      setResult(data);
      if (saveToHistory) {
        await refreshHistory();
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Unexpected analysis error');
    } finally {
      setAnalyzing(false);
    }
  };

  const handleDeleteHistory = async (id: number) => {
    try {
      const res = await fetch(`/api/history/${id}`, { method: 'DELETE' });
      if (res.ok) {
        setHistory((prev) => prev.filter((item) => item.id !== id));
      }
    } catch {
      // ignore
    }
  };

  const toggleIntake = (key: keyof SymptomIntake) => {
    setIntake((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-600 text-white shadow-sm">
              <ScanLine className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-base font-extrabold tracking-tight text-slate-900 sm:text-lg">
                NailScope AI
              </h1>
              <p className="hidden text-xs text-slate-500 sm:block">
                Hybrid Computer Vision & Clinical Nail Health Screening
              </p>
            </div>
          </div>

          <nav className="flex items-center gap-1 rounded-xl bg-slate-100 p-1">
            <button
              type="button"
              onClick={() => setTab('analyze')}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                tab === 'analyze'
                  ? 'bg-white text-teal-700 shadow-sm'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <Activity className="h-3.5 w-3.5" />
              Analyzer
            </button>
            <button
              type="button"
              onClick={() => setTab('atlas')}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                tab === 'atlas'
                  ? 'bg-white text-teal-700 shadow-sm'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <BookOpen className="h-3.5 w-3.5" />
              Health Atlas
            </button>
            <button
              type="button"
              onClick={() => setTab('history')}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                tab === 'history'
                  ? 'bg-white text-teal-700 shadow-sm'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              <History className="h-3.5 w-3.5" />
              Journal ({history.length})
            </button>
          </nav>

          <button
            type="button"
            onClick={() => setShowSettings(true)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            title="Optional Gemini Vision API settings"
          >
            <KeyRound className="h-3.5 w-3.5 text-teal-600" />
            <span className="hidden sm:inline">
              {geminiKey.trim() || serverHasGemini ? 'AI Vision Ready' : 'AI Key (Optional)'}
            </span>
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6">
        {/* Educational Notice Strip */}
        <div className="mb-6 flex items-center gap-2.5 rounded-xl border border-teal-200/80 bg-teal-50/70 px-4 py-2.5 text-xs text-teal-900">
          <ShieldAlert className="h-4 w-4 shrink-0 text-teal-700" />
          <span>
            <strong>Screening & Educational Tool Only:</strong> Evaluates nail color, ridges, and texture alongside your symptoms. Not a substitute for a doctor or dermatologist.
          </span>
        </div>

        {tab === 'analyze' && (
          <div className="space-y-8">
            <div className="grid gap-6 lg:grid-cols-12">
              {/* Left: Photo Capture / Upload & Quality Check */}
              <div className="space-y-5 lg:col-span-6">
                <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <div className="flex items-center justify-between">
                    <h2 className="text-sm font-bold text-slate-900">1. Capture or Upload Nail Photo</h2>
                    <span className="text-[11px] font-medium text-slate-400">Natural light, no polish</span>
                  </div>

                  {/* Upload / Preview Dropzone */}
                  <div
                    onDragOver={(e) => e.preventDefault()}
                    onDrop={(e) => {
                      e.preventDefault();
                      const f = e.dataTransfer.files?.[0];
                      if (f) handleImageSelected(f);
                    }}
                    className="mt-3 flex flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-200 bg-slate-50/70 p-4 text-center transition hover:border-teal-400"
                  >
                    {previewUrl ? (
                      <div className="w-full space-y-3">
                        <div className="relative overflow-hidden rounded-xl bg-slate-900">
                          <img
                            src={qualityCheck?.annotated_image || previewUrl}
                            alt="Selected nail preview"
                            className="mx-auto max-h-64 w-full object-contain"
                          />
                          {checkingQuality && (
                            <div className="absolute inset-0 flex items-center justify-center bg-slate-950/50 text-xs font-medium text-white">
                              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                              Running nail framing & lighting check...
                            </div>
                          )}
                        </div>

                        {qualityCheck && (
                          <div className="rounded-xl border border-slate-200 bg-white p-3 text-left text-xs">
                            <div className="flex items-center justify-between">
                              <span className="inline-flex items-center gap-1.5 font-semibold text-slate-800">
                                <CheckCircle2
                                  className={`h-4 w-4 ${
                                    qualityCheck.quality.is_acceptable ? 'text-emerald-600' : 'text-amber-500'
                                  }`}
                                />
                                Pre-Scan Quality: {qualityCheck.quality.overall_score}/100
                              </span>
                              <span className="text-slate-500">
                                Sharp {qualityCheck.quality.sharpness_score}% · Light {qualityCheck.quality.lighting_score}%
                              </span>
                            </div>
                            {qualityCheck.quality.warnings.length > 0 && (
                              <p className="mt-1.5 text-[11px] text-amber-700">
                                {qualityCheck.quality.warnings[0]}
                              </p>
                            )}
                          </div>
                        )}
                      </div>
                    ) : (
                      <div className="py-6">
                        <Upload className="mx-auto h-9 w-9 text-slate-400" />
                        <p className="mt-2 text-sm font-semibold text-slate-700">
                          Drag & drop a close-up nail photo here
                        </p>
                        <p className="mt-1 text-xs text-slate-400">
                          PNG, JPG, or WEBP · Hold ~15 cm away in indirect daylight
                        </p>
                      </div>
                    )}

                    <input
                      ref={fileInputRef}
                      type="file"
                      accept="image/*"
                      className="hidden"
                      onChange={(e) => {
                        const f = e.target.files?.[0];
                        if (f) handleImageSelected(f);
                      }}
                    />

                    <div className="mt-4 flex flex-wrap justify-center gap-2.5">
                      <button
                        type="button"
                        onClick={() => fileInputRef.current?.click()}
                        className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 shadow-sm hover:bg-slate-50"
                      >
                        <Upload className="h-4 w-4 text-teal-600" />
                        Choose File
                      </button>
                      <button
                        type="button"
                        onClick={() => setShowCamera(true)}
                        className="inline-flex items-center gap-2 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white shadow-sm hover:bg-slate-800"
                      >
                        <Camera className="h-4 w-4 text-teal-300" />
                        Use Camera
                      </button>
                    </div>
                  </div>

                  {/* Quick Sample Cases */}
                  {samples.length > 0 && (
                    <div className="mt-4 border-t border-slate-100 pt-4">
                      <p className="flex items-center gap-1.5 text-xs font-semibold text-slate-600">
                        <FlaskConical className="h-3.5 w-3.5 text-teal-600" />
                        Or test immediately with clinical demo samples:
                      </p>
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {samples.map((s) => (
                          <button
                            key={s.id}
                            type="button"
                            onClick={() => handleSelectSample(s)}
                            title={s.subtitle}
                            className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:border-teal-400 hover:bg-teal-50 hover:text-teal-800"
                          >
                            {s.title}
                          </button>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>

              {/* Right: Guided Symptom Context & Run Button */}
              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-6">
                <h2 className="text-sm font-bold text-slate-900">2. Health & Nail Context (Improves Accuracy)</h2>
                <p className="mt-0.5 text-xs text-slate-500">
                  Visual cues alone can mimic multiple conditions. Quick context helps separate systemic vs. local causes.
                </p>

                <div className="mt-4 grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700">Affected Nails</label>
                    <select
                      value={intake.affected_nails}
                      onChange={(e) =>
                        setIntake((p) => ({
                          ...p,
                          affected_nails: e.target.value as SymptomIntake['affected_nails'],
                        }))
                      }
                      className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-800 focus:border-teal-500 focus:bg-white focus:outline-none"
                    >
                      <option value="single">Single nail only</option>
                      <option value="multiple">Several fingers/toes</option>
                      <option value="all">Most or all nails</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700">How Long Present?</label>
                    <select
                      value={intake.duration}
                      onChange={(e) =>
                        setIntake((p) => ({
                          ...p,
                          duration: e.target.value as SymptomIntake['duration'],
                        }))
                      }
                      className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-800 focus:border-teal-500 focus:bg-white focus:outline-none"
                    >
                      <option value="days">Recent (Days)</option>
                      <option value="weeks">Several Weeks</option>
                      <option value="months">Months or Longer</option>
                    </select>
                  </div>
                </div>

                <div className="mt-4">
                  <label className="block text-xs font-semibold text-slate-700">Select Any That Apply</label>
                  <div className="mt-2 flex flex-wrap gap-2">
                    {[
                      { key: 'recent_trauma', label: 'Recent nail bump / trauma' },
                      { key: 'wearing_polish_or_gel_recently', label: 'Recent polish / gel removal' },
                      { key: 'fatigue_or_dizziness', label: 'Fatigue or dizziness' },
                      { key: 'shortness_of_breath', label: 'Shortness of breath' },
                      { key: 'cold_hands_or_feet', label: 'Cold hands or feet' },
                      { key: 'pain_or_swelling', label: 'Pain / redness around nail' },
                      { key: 'skin_condition_history', label: 'Psoriasis / eczema history' },
                    ].map((chip) => {
                      const active = Boolean(intake[chip.key as keyof SymptomIntake]);
                      return (
                        <button
                          key={chip.key}
                          type="button"
                          onClick={() => toggleIntake(chip.key as keyof SymptomIntake)}
                          className={`rounded-full px-3 py-1.5 text-xs font-medium transition ${
                            active
                              ? 'bg-teal-600 text-white shadow-sm'
                              : 'border border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100'
                          }`}
                        >
                          {chip.label}
                        </button>
                      );
                    })}
                  </div>
                </div>

                <div className="mt-4 grid gap-3 sm:grid-cols-2">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700">Scan Label (for Journal)</label>
                    <input
                      type="text"
                      value={scanLabel}
                      onChange={(e) => setScanLabel(e.target.value)}
                      className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-800 focus:border-teal-500 focus:bg-white focus:outline-none"
                    />
                  </div>
                  <div className="flex items-end pb-2">
                    <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-700">
                      <input
                        type="checkbox"
                        checked={saveToHistory}
                        onChange={(e) => setSaveToHistory(e.target.checked)}
                        className="h-4 w-4 rounded border-slate-300 text-teal-600 focus:ring-teal-500"
                      />
                      Save to Nail Health Journal
                    </label>
                  </div>
                </div>

                {errorMsg && (
                  <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-800">
                    {errorMsg}
                  </div>
                )}

                <button
                  type="button"
                  disabled={analyzing || !selectedFile}
                  onClick={handleAnalyze}
                  className="mt-5 flex w-full items-center justify-center gap-2 rounded-xl bg-teal-600 px-5 py-3 text-sm font-bold text-white shadow-sm transition hover:bg-teal-700 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {analyzing ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Analyzing Nail Biomarkers...
                    </>
                  ) : (
                    <>
                      <Sparkles className="h-4 w-4" />
                      Analyze Nail Health
                    </>
                  )}
                </button>
              </div>
            </div>

            {result && <ResultsDashboard result={result} />}

            {/* Educational SEO FAQ Section */}
            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-base font-bold text-slate-900">
                Frequently Asked Questions About Nail Health Screening
              </h2>
              <div className="mt-4 grid gap-4 text-xs leading-relaxed text-slate-600 md:grid-cols-3">
                <div>
                  <h3 className="font-semibold text-slate-900">
                    What do pale, yellow, or bluish nails indicate?
                  </h3>
                  <p className="mt-1">
                    Pale nail beds can accompany iron or B12 deficiency, yellow thickened plates often suggest fungal involvement (onychomycosis), and bluish tones can reflect cold vasoconstriction or low peripheral oxygen.
                  </p>
                </div>
                <div>
                  <h3 className="font-semibold text-slate-900">
                    How does NailScope AI analyze your nail photo?
                  </h3>
                  <p className="mt-1">
                    Computer vision checks sharpness and lighting, isolates the nail plate, extracts CIELAB/HSV color and ridge biomarkers, and fuses them with your symptom profile for transparent educational triage.
                  </p>
                </div>
                <div>
                  <h3 className="font-semibold text-slate-900">
                    When should you see a doctor urgently?
                  </h3>
                  <p className="mt-1">
                    Seek prompt medical care for sudden bluish nails with shortness of breath, acute nail-fold pain/pus, or any new, widening, or unexplained dark vertical band on a single nail.
                  </p>
                </div>
              </div>
            </section>
          </div>
        )}

        {tab === 'atlas' && <AtlasView conditions={conditions} />}
        {tab === 'history' && <HistoryView scans={history} onDelete={handleDeleteHistory} />}
      </main>

      {showCamera && (
        <CameraCaptureModal
          onCapture={(file) => handleImageSelected(file, 'Camera Nail Capture')}
          onClose={() => setShowCamera(false)}
        />
      )}

      {showSettings && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-sm">
          <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-2xl">
            <div className="flex items-center justify-between">
              <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
                <KeyRound className="h-4 w-4 text-teal-600" />
                Optional Gemini Vision AI Key
              </h3>
              <button
                type="button"
                onClick={() => setShowSettings(false)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-100"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <p className="mt-2 text-xs leading-relaxed text-slate-600">
              NailScope AI works 100% locally out of the box using OpenCV visual biomarkers + clinical screening rules.
              If you add a Google Gemini API key, analyses will also run multimodal Gemini Vision reasoning on the nail photo.
            </p>
            <input
              type="password"
              value={geminiKey}
              onChange={(e) => setGeminiKey(e.target.value)}
              placeholder={serverHasGemini ? 'Server GEMINI_API_KEY already configured' : 'Paste AIza... key (kept in memory only)'}
              className="mt-4 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-900 focus:border-teal-500 focus:bg-white focus:outline-none"
            />
            <div className="mt-4 flex justify-end gap-2">
              {geminiKey && (
                <button
                  type="button"
                  onClick={() => setGeminiKey('')}
                  className="rounded-xl px-3 py-2 text-xs font-medium text-slate-500 hover:bg-slate-100"
                >
                  Clear
                </button>
              )}
              <button
                type="button"
                onClick={() => setShowSettings(false)}
                className="rounded-xl bg-teal-600 px-4 py-2 text-xs font-semibold text-white hover:bg-teal-700"
              >
                Done
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
