export interface QualityReport {
  overall_score: number;
  sharpness_score: number;
  lighting_score: number;
  framing_score: number;
  is_acceptable: boolean;
  warnings: string[];
}

export interface VisualBiomarkers {
  dominant_hex: string;
  mean_rgb: number[];
  mean_lab: number[];
  nail_coverage_pct: number;
  pallor_index: number;
  yellowing_index: number;
  cyanosis_index: number;
  dark_streak_score: number;
  white_patch_score: number;
  distal_band_contrast: number;
  texture_roughness: number;
  horizontal_ridge_score: number;
}

export interface PatternMatch {
  id: string;
  name: string;
  medical_term: string;
  category: string;
  score: number;
  likelihood: string;
  reasons: string[];
  visual_cues: string[];
  possible_associations: string[];
  when_to_seek_care: string;
  clinician_questions: string[];
}

export interface TriageResult {
  level: 'routine' | 'moderate' | 'urgent';
  label: string;
  summary: string;
  red_flags: string[];
}

export interface AiInsights {
  visual_observations: string[];
  clinical_synthesis: string;
  nutrition_and_care_tips: string[];
  red_flag_check: string;
  confidence_note: string;
}

export interface AnalysisResponse {
  scan_id: number | null;
  quality: QualityReport;
  biomarkers: VisualBiomarkers;
  annotated_image: string;
  image_dimensions: { width: number; height: number };
  engine_mode: string;
  triage: TriageResult;
  patterns: PatternMatch[];
  ai_insights: AiInsights;
  disclaimer: string;
}

export interface QualityCheckResponse {
  quality: QualityReport;
  annotated_image: string;
  dominant_hex: string;
  nail_coverage_pct: number;
  image_dimensions: { width: number; height: number };
}

export interface SymptomIntake {
  affected_nails: 'single' | 'multiple' | 'all';
  duration: 'days' | 'weeks' | 'months';
  recent_trauma: boolean;
  wearing_polish_or_gel_recently: boolean;
  fatigue_or_dizziness: boolean;
  shortness_of_breath: boolean;
  cold_hands_or_feet: boolean;
  pain_or_swelling: boolean;
  skin_condition_history: boolean;
  notes: string;
}

export interface SampleProfile {
  id: string;
  title: string;
  subtitle: string;
}

export interface AtlasCondition {
  id: string;
  name: string;
  medical_term: string;
  category: string;
  severity_default: string;
  visual_cues: string[];
  possible_associations: string[];
  when_to_seek_care: string;
  clinician_questions: string[];
}

export interface HistoryScan {
  id: number;
  created_at: string;
  label: string;
  triage_level: 'routine' | 'moderate' | 'urgent';
  top_pattern: string;
  top_score: number;
  quality_score: number;
  engine_mode: string;
  dominant_hex: string;
  thumbnail_image: string;
  biomarkers: VisualBiomarkers;
  summary_text: string;
}
