"""Hybrid clinical screening engine combining CV biomarkers, symptom intake, and optional Gemini Vision AI."""

from __future__ import annotations

import base64
import json
import os
from typing import Any, Dict, List, Optional

import httpx
from pydantic import BaseModel, Field

from .conditions_db import ATLAS_BY_ID


class SymptomIntake(BaseModel):
    affected_nails: str = Field(default="multiple", description="single | multiple | all")
    duration: str = Field(default="weeks", description="days | weeks | months")
    recent_trauma: bool = False
    wearing_polish_or_gel_recently: bool = False
    fatigue_or_dizziness: bool = False
    shortness_of_breath: bool = False
    cold_hands_or_feet: bool = False
    pain_or_swelling: bool = False
    skin_condition_history: bool = False  # psoriasis / eczema
    notes: str = ""


def _score_patterns(biomarkers: Dict[str, Any], intake: SymptomIntake) -> List[Dict[str, Any]]:
    """Compute evidence-based pattern matches from visual biomarkers and clinical context."""
    pallor = float(biomarkers["pallor_index"])
    yellow = float(biomarkers["yellowing_index"])
    cyan = float(biomarkers["cyanosis_index"])
    dark_streak = float(biomarkers["dark_streak_score"])
    white_patch = float(biomarkers["white_patch_score"])
    distal_band = float(biomarkers["distal_band_contrast"])
    roughness = float(biomarkers["texture_roughness"])
    horiz_ridge = float(biomarkers["horizontal_ridge_score"])

    candidates: List[Dict[str, Any]] = []

    # 1. Cyanosis (Cardiopulmonary / Vascular)
    cyan_score = cyan * 0.85
    cyan_reasons = []
    if cyan >= 30:
        cyan_reasons.append(f"Bluish/purplish nail bed hue detected (cyanosis index {cyan:.0f}/100)")
    if intake.shortness_of_breath:
        cyan_score += 24
        cyan_reasons.append("Reported shortness of breath increases urgency of oxygenation check")
    if intake.cold_hands_or_feet:
        cyan_score += 14
        cyan_reasons.append("Cold extremities reported (consider Raynaud's vs. peripheral vasoconstriction)")
    if intake.affected_nails in ("multiple", "all") and cyan >= 25:
        cyan_score += 8
    candidates.append({
        "id": "cyanosis",
        "raw_score": min(96.0, cyan_score),
        "reasons": cyan_reasons or ["No strong bluish tint observed in nail bed color space."],
    })

    # 2. Melanonychia / Subungual Pigment (Rule out melanoma)
    mel_score = dark_streak * 0.90
    mel_reasons = []
    if dark_streak >= 32:
        mel_reasons.append(f"Localized dark longitudinal band contrast detected ({dark_streak:.0f}/100)")
    if intake.affected_nails == "single" and dark_streak >= 28:
        mel_score += 18
        mel_reasons.append("Single-nail involvement warrants prompt dermoscopic evaluation")
    if intake.recent_trauma and dark_streak >= 28:
        mel_score -= 12
        mel_reasons.append("Recent nail trauma reported (subungual hematoma is a common benign mimic)")
    candidates.append({
        "id": "melanonychia",
        "raw_score": max(0.0, min(95.0, mel_score)),
        "reasons": mel_reasons or ["No prominent dark longitudinal streak detected."],
    })

    # 3. Onychomycosis (Fungal)
    fungal_score = yellow * 0.65 + roughness * 0.35
    fungal_reasons = []
    if yellow >= 28:
        fungal_reasons.append(f"Yellow-amber nail discoloration detected ({yellow:.0f}/100)")
    if roughness >= 35:
        fungal_reasons.append(f"Elevated surface roughness / irregular texture ({roughness:.0f}/100)")
    if intake.duration == "months" and (yellow >= 22 or roughness >= 30):
        fungal_score += 12
        fungal_reasons.append("Chronic multi-month progression aligns with typical fungal nail changes")
    if intake.wearing_polish_or_gel_recently:
        fungal_score -= 8
        fungal_reasons.append("Recent polish/gel use can also cause superficial yellowing or keratin granulation")
    candidates.append({
        "id": "onychomycosis",
        "raw_score": max(0.0, min(94.0, fungal_score)),
        "reasons": fungal_reasons or ["Minimal yellowing or crumbly surface texture detected."],
    })

    # 4. Pallor / Koilonychia (Anemia / Iron / B12)
    pallor_score = pallor * 0.78
    pallor_reasons = []
    if pallor >= 35:
        pallor_reasons.append(f"Reduced pink nail-bed perfusion / pale luminance profile ({pallor:.0f}/100)")
    if intake.fatigue_or_dizziness:
        pallor_score += 20
        pallor_reasons.append("Fatigue or dizziness reported alongside pale nail appearance")
    if intake.affected_nails in ("multiple", "all") and pallor >= 30:
        pallor_score += 10
        pallor_reasons.append("Symmetric multi-nail involvement favors systemic over local factors")
    candidates.append({
        "id": "pallor_koilonychia",
        "raw_score": min(93.0, pallor_score),
        "reasons": pallor_reasons or ["Nail bed shows moderate pink saturation."],
    })

    # 5. Beau's Lines (Horizontal Grooves)
    beau_score = horiz_ridge * 0.75 + roughness * 0.18
    beau_reasons = []
    if horiz_ridge >= 32:
        beau_reasons.append(f"Transverse horizontal gradient pattern detected ({horiz_ridge:.0f}/100)")
    if intake.affected_nails in ("multiple", "all") and horiz_ridge >= 28:
        beau_score += 12
        beau_reasons.append("Multiple nails affected suggests a systemic growth interruption")
    candidates.append({
        "id": "beaus_lines",
        "raw_score": min(90.0, beau_score),
        "reasons": beau_reasons or ["No strong horizontal groove gradient across the nail plate."],
    })

    # 6. Psoriasis / Inflammatory Pitting
    psor_score = roughness * 0.55 + yellow * 0.20
    psor_reasons = []
    if roughness >= 35:
        psor_reasons.append(f"Surface irregularity / pitting texture cue ({roughness:.0f}/100)")
    if intake.skin_condition_history:
        psor_score += 26
        psor_reasons.append("History of psoriasis or eczema significantly elevates likelihood")
    if intake.pain_or_swelling:
        psor_score += 8
        psor_reasons.append("Periungual discomfort or joint/finger swelling noted")
    candidates.append({
        "id": "psoriasis_pitting",
        "raw_score": min(92.0, psor_score),
        "reasons": psor_reasons or ["Surface appears relatively smooth without strong inflammatory cues."],
    })

    # 7. Terry's Nails / Leukonychia Pattern
    terry_score = white_patch * 0.52 + distal_band * 0.45
    terry_reasons = []
    if white_patch >= 35:
        terry_reasons.append(f"Substantial opaque white nail plate area ({white_patch:.0f}/100)")
    if distal_band >= 30:
        terry_reasons.append(f"Distinct proximal-to-distal tip contrast band ({distal_band:.0f}/100)")
    if intake.recent_trauma and white_patch >= 25 and distal_band < 25:
        terry_score -= 10
        terry_reasons.append("Scattered white spots after minor trauma are often benign punctate leukonychia")
    candidates.append({
        "id": "terrys_nails",
        "raw_score": max(0.0, min(91.0, terry_score)),
        "reasons": terry_reasons or ["No pronounced ground-glass whitening with distal tip band."],
    })

    # 8. Healthy Baseline
    max_abnormal = max(c["raw_score"] for c in candidates)
    healthy_score = max(12.0, 92.0 - max_abnormal * 0.88)
    if intake.fatigue_or_dizziness or intake.shortness_of_breath or intake.pain_or_swelling:
        healthy_score = max(10.0, healthy_score - 15.0)
    healthy_reasons = []
    if max_abnormal < 35:
        healthy_reasons.append("Color, uniformity, and surface smoothness fall near healthy reference ranges")
    else:
        healthy_reasons.append("Some visual or symptom cues scored higher than baseline normal variation")
    candidates.append({
        "id": "healthy_baseline",
        "raw_score": round(healthy_score, 1),
        "reasons": healthy_reasons,
    })

    # Sort descending and attach atlas metadata
    candidates.sort(key=lambda item: item["raw_score"], reverse=True)
    enriched: List[Dict[str, Any]] = []
    for item in candidates[:4]:
        atlas = ATLAS_BY_ID[item["id"]]
        score = int(round(item["raw_score"]))
        if score >= 62:
            likelihood = "High Visual Match"
        elif score >= 38:
            likelihood = "Moderate Match"
        else:
            likelihood = "Low / Background"
        enriched.append({
            "id": atlas["id"],
            "name": atlas["name"],
            "medical_term": atlas["medical_term"],
            "category": atlas["category"],
            "score": score,
            "likelihood": likelihood,
            "reasons": item["reasons"],
            "visual_cues": atlas["visual_cues"],
            "possible_associations": atlas["possible_associations"],
            "when_to_seek_care": atlas["when_to_seek_care"],
            "clinician_questions": atlas["clinician_questions"],
        })
    return enriched


def _determine_triage(
    patterns: List[Dict[str, Any]],
    biomarkers: Dict[str, Any],
    intake: SymptomIntake,
) -> Dict[str, Any]:
    """Compute red-flag alerts and recommended next-step triage tier."""
    red_flags: List[str] = []

    cyan = float(biomarkers["cyanosis_index"])
    dark_streak = float(biomarkers["dark_streak_score"])

    if cyan >= 45 and intake.shortness_of_breath:
        red_flags.append(
            "Bluish nail bed hue combined with shortness of breath requires prompt medical evaluation (check oxygen saturation)."
        )
    elif cyan >= 62:
        red_flags.append(
            "Pronounced bluish/purplish nail tint detected — if persistent at warm room temperature, seek prompt evaluation."
        )

    if dark_streak >= 48 and not intake.recent_trauma:
        red_flags.append(
            "Unexplained dark vertical pigment band without clear trauma should be examined by a dermatologist via dermoscopy."
        )

    if intake.pain_or_swelling and intake.duration == "days":
        red_flags.append(
            "Acute nail fold pain or swelling can indicate paronychia or local infection needing timely clinical care."
        )

    top = patterns[0]
    if red_flags:
        return {
            "level": "urgent",
            "label": "Prompt Clinical Evaluation Recommended",
            "summary": "One or more visual biomarkers or symptoms warrant timely review by a physician or dermatologist.",
            "red_flags": red_flags,
        }

    if top["id"] == "healthy_baseline" and top["score"] >= 58:
        return {
            "level": "routine",
            "label": "Low Concern / Routine Monitoring",
            "summary": "Visual nail metrics appear largely within normal limits. Continue routine care and re-check if changes develop.",
            "red_flags": [],
        }

    return {
        "level": "moderate",
        "label": "Schedule Routine Primary Care or Dermatology Visit",
        "summary": f"Visual and symptom cues align most closely with '{top['name']}'. A routine clinician visit can confirm the underlying cause.",
        "red_flags": [],
    }


async def _call_gemini_vision(
    image_bytes: bytes,
    mime_type: str,
    biomarkers: Dict[str, Any],
    intake: SymptomIntake,
    local_patterns: List[Dict[str, Any]],
    api_key: str,
) -> Optional[Dict[str, Any]]:
    """Call Gemini Vision REST API for multimodal nail image + clinical context synthesis."""
    b64_img = base64.b64encode(image_bytes).decode("ascii")
    top_summary = [{"name": p["name"], "score": p["score"]} for p in local_patterns[:3]]

    prompt = (
        "You are a cautious clinical dermatology & systemic health screening assistant.\n"
        "Analyze this human nail image together with the extracted CV biomarkers and user symptoms.\n"
        "IMPORTANT: Do NOT diagnose definitively. Provide educational screening insights, note image limitations "
        "(e.g., lighting, nail polish, angle), highlight any red flags (like unexplained dark longitudinal bands or cyanosis), "
        "and suggest practical questions for a doctor.\n\n"
        f"CV Biomarkers: {json.dumps(biomarkers)}\n"
        f"User Symptoms: {intake.model_dump_json()}\n"
        f"Local Screening Candidates: {json.dumps(top_summary)}\n\n"
        "Return ONLY valid JSON with keys:\n"
        "- visual_observations: array of 3-5 concise visual observations seen in the nail photo\n"
        "- clinical_synthesis: 2-3 sentence plain-English interpretation connecting photo + symptoms\n"
        "- nutrition_and_care_tips: array of 3 practical, safe wellness/care steps\n"
        "- red_flag_check: string noting whether any urgent dermatological/cardiopulmonary red flags appear visible\n"
        "- confidence_note: string explaining confidence level based on photo clarity and lighting"
    )

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.5-flash:generateContent?key={api_key}"
    )
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": mime_type or "image/jpeg", "data": b64_img}},
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
        },
    }

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code != 200:
                return None
            data = resp.json()
            text = (
                data.get("candidates", [{}])[0]
                .get("content", {})
                .get("parts", [{}])[0]
                .get("text", "")
            )
            if not text:
                return None
            parsed = json.loads(text)
            if isinstance(parsed, dict) and "clinical_synthesis" in parsed:
                return parsed
    except Exception:
        return None
    return None


async def run_clinical_screening(
    image_bytes: bytes,
    mime_type: str,
    cv_result: Dict[str, Any],
    intake: SymptomIntake,
    gemini_api_key: Optional[str] = None,
) -> Dict[str, Any]:
    """Combine local CV analysis, rule-based clinical scoring, and optional Gemini Vision AI."""
    biomarkers = cv_result["biomarkers"]
    patterns = _score_patterns(biomarkers, intake)
    triage = _determine_triage(patterns, biomarkers, intake)

    effective_key = (gemini_api_key or os.environ.get("GEMINI_API_KEY") or "").strip()
    ai_insights = None
    engine_mode = "hybrid_local_cv"

    if effective_key:
        ai_insights = await _call_gemini_vision(
            image_bytes=image_bytes,
            mime_type=mime_type,
            biomarkers=biomarkers,
            intake=intake,
            local_patterns=patterns,
            api_key=effective_key,
        )
        if ai_insights:
            engine_mode = "hybrid_cv_plus_gemini_vision"

    if ai_insights is None:
        # Synthesize clean structured narrative from local hybrid engine
        top = patterns[0]
        obs = []
        if biomarkers["pallor_index"] >= 35:
            obs.append(f"Nail bed tone is relatively pale (dominant hex {biomarkers['dominant_hex']}).")
        if biomarkers["yellowing_index"] >= 28:
            obs.append("Noticeable yellow-amber shift detected across the nail plate.")
        if biomarkers["cyanosis_index"] >= 30:
            obs.append("Cool bluish-violet undertone measured in the nail bed region.")
        if biomarkers["dark_streak_score"] >= 32:
            obs.append("Localized longitudinal dark band contrast detected along the nail axis.")
        if biomarkers["horizontal_ridge_score"] >= 32:
            obs.append("Horizontal ridge/groove gradient detected across the nail surface.")
        if biomarkers["texture_roughness"] >= 35:
            obs.append("Surface texture shows elevated roughness or irregular micro-contours.")
        if not obs:
            obs.append(
                f"Uniform nail plate tone ({biomarkers['dominant_hex']}) with low surface roughness ({biomarkers['texture_roughness']}/100)."
            )

        ai_insights = {
            "visual_observations": obs,
            "clinical_synthesis": (
                f"Local computer vision biomarkers paired with your symptom profile most closely match "
                f"{top['name']} ({top['score']}% match). {triage['summary']}"
            ),
            "nutrition_and_care_tips": [
                "Keep nails trimmed straight across, clean, and dry; avoid harsh acetone or picking cuticles.",
                "Support nail keratin and blood oxygenation with balanced protein, iron-rich foods, zinc, and B vitamins.",
                "Photograph the same nail under consistent indirect daylight every 2–4 weeks to track changes objectively.",
            ],
            "red_flag_check": (
                triage["red_flags"][0]
                if triage["red_flags"]
                else "No immediate emergency visual red flags triggered by local screening, though persistent changes warrant clinician review."
            ),
            "confidence_note": (
                f"Image quality score is {cv_result['quality']['overall_score']}/100. "
                "Add a Gemini API key in Settings if you also want multimodal LLM visual reasoning."
            ),
        }

    return {
        "engine_mode": engine_mode,
        "triage": triage,
        "patterns": patterns,
        "ai_insights": ai_insights,
        "disclaimer": (
            "Educational Screening Only: NailScope AI is not a medical device and cannot diagnose disease. "
            "Nail appearance varies with lighting, skin tone, and polish. Always consult a qualified healthcare professional for diagnosis."
        ),
    }
