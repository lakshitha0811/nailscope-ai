"""Educational Nail Health Atlas and clinical reference data."""

from typing import Dict, List, Any

NAIL_CONDITIONS_ATLAS: List[Dict[str, Any]] = [
    {
        "id": "healthy_baseline",
        "name": "Healthy Nail Baseline",
        "medical_term": "Normal Ungual Morphology",
        "category": "Normal",
        "severity_default": "routine",
        "visual_cues": [
            "Smooth, uniform nail plate without deep grooves or pits",
            "Translucent pinkish-peach nail bed reflecting healthy microcirculation",
            "Intact cuticle and subtle pale half-moon (lunula) at the base",
        ],
        "possible_associations": [
            "Adequate hydration, protein intake, and peripheral circulation",
            "No overt visual signs of acute fungal or systemic nail dystrophy",
        ],
        "when_to_seek_care": "Maintain routine nail hygiene and monitor if sudden color, shape, or thickness changes appear.",
        "clinician_questions": [
            "Are there any subtle nutritional or preventive screenings recommended at my annual physical?"
        ],
    },
    {
        "id": "pallor_koilonychia",
        "name": "Pale Nail Beds / Spoon-Shaped Tendency",
        "medical_term": "Nail Bed Pallor & Koilonychia",
        "category": "Nutritional / Hematologic",
        "severity_default": "moderate",
        "visual_cues": [
            "Washed-out, pale, or whitish nail bed with reduced pink perfusion tone",
            "Thin, brittle, or flattened/concave nail plate contour",
        ],
        "possible_associations": [
            "Iron deficiency anemia (low hemoglobin or ferritin)",
            "Vitamin B12 or folate insufficiency",
            "Reduced peripheral blood flow or cold exposure",
        ],
        "when_to_seek_care": "Schedule a primary care visit if accompanied by fatigue, dizziness, pale inner eyelids, or shortness of breath.",
        "clinician_questions": [
            "Would a Complete Blood Count (CBC) and serum ferritin / iron panel be appropriate?",
            "Should we check Vitamin B12 and thyroid function as well?",
        ],
    },
    {
        "id": "onychomycosis",
        "name": "Yellowing, Thickening & Debris",
        "medical_term": "Suspected Onychomycosis (Fungal Nail)",
        "category": "Infectious / Local",
        "severity_default": "moderate",
        "visual_cues": [
            "Yellowish, amber, or chalky opaque discoloration starting near the tip or side",
            "Thickened, brittle, or crumbly nail edges with subungual debris",
        ],
        "possible_associations": [
            "Dermatophyte, yeast, or non-dermatophyte mold nail infection",
            "Chronic moisture exposure, tight footwear, or athlete's foot",
            "Differential: nail psoriasis or repetitive microtrauma",
        ],
        "when_to_seek_care": "See a primary care doctor or dermatologist for a nail clipping test (KOH/PAS/culture) before starting prolonged antifungal treatment.",
        "clinician_questions": [
            "Can we confirm fungal infection with a nail clipping test before starting medication?",
            "Is topical therapy or oral antifungal treatment safer given my medical history?",
        ],
    },
    {
        "id": "cyanosis",
        "name": "Bluish or Purplish Nail Bed Tint",
        "medical_term": "Peripheral Cyanosis",
        "category": "Cardiopulmonary / Vascular",
        "severity_default": "urgent",
        "visual_cues": [
            "Distinct bluish, slate, or purplish hue beneath the nail plate",
            "May affect multiple fingers symmetrically",
        ],
        "possible_associations": [
            "Reduced oxygen saturation in peripheral blood",
            "Raynaud's phenomenon or cold-induced vasospasm",
            "Cardiopulmonary conditions affecting oxygen delivery",
        ],
        "when_to_seek_care": "Seek urgent medical evaluation immediately if new/persistent and accompanied by shortness of breath, chest pain, or lip blueness. If strictly triggered by cold and resolves quickly on warming, discuss Raynaud's with your physician.",
        "clinician_questions": [
            "Should we check pulse oximetry and evaluate peripheral circulation?",
            "Could this be Raynaud's phenomenon vs. a cardiopulmonary cause?",
        ],
    },
    {
        "id": "melanonychia",
        "name": "Dark Vertical Band / Subungual Pigment",
        "medical_term": "Longitudinal Melanonychia (Rule Out Melanoma)",
        "category": "Dermatologic Screening",
        "severity_default": "urgent",
        "visual_cues": [
            "Linear brown, dark-tan, or black vertical band running from base to tip",
            "Watch closely for pigment spreading onto the cuticle/skin fold (Hutchinson's sign)",
        ],
        "possible_associations": [
            "Benign melanocytic activation or nail matrix nevus (common in darker skin tones)",
            "Subungual hematoma (if preceded by clear crush/stubbing trauma)",
            "Subungual melanoma (must be ruled out if new, widening, irregular, or single-digit in adults)",
        ],
        "when_to_seek_care": "Prompt dermatology evaluation with dermoscopy is strongly recommended for any new, changing, widening, or unexplained dark vertical band on a single nail.",
        "clinician_questions": [
            "Can you examine this pigmented band with a dermatoscope?",
            "Does its width, border, or cuticle involvement warrant a nail matrix biopsy?",
        ],
    },
    {
        "id": "beaus_lines",
        "name": "Horizontal Grooves Across the Nail",
        "medical_term": "Beau's Lines / Systemic Stress",
        "category": "Systemic / Metabolic",
        "severity_default": "moderate",
        "visual_cues": [
            "Transverse (side-to-side) indentations or ridges across the nail plate",
            "Often visible at a uniform distance from the cuticle on multiple nails",
        ],
        "possible_associations": [
            "Temporary pause in nail matrix growth from high fever, severe infection, or major surgery",
            "Significant physiological stress, nutritional deficiency (e.g., zinc), or chemotherapy",
            "Uncontrolled systemic illness or peripheral vascular episodes",
        ],
        "when_to_seek_care": "Discuss with a primary care clinician if deep grooves appear across multiple nails without an obvious prior fever or local cuticle injury.",
        "clinician_questions": [
            "Given nail growth rate (~3 mm/month), could these lines match a recent illness or deficiency?",
            "Are any metabolic or nutritional labs worth checking?",
        ],
    },
    {
        "id": "psoriasis_pitting",
        "name": "Nail Pitting & Oil-Drop Discoloration",
        "medical_term": "Ungual Psoriasis / Inflammatory",
        "category": "Autoimmune / Dermatologic",
        "severity_default": "moderate",
        "visual_cues": [
            "Tiny pinpoint depressions ('thimble-like' pits) across the nail surface",
            "Salmon-colored 'oil drop' patches or separation of nail from bed (onycholysis)",
        ],
        "possible_associations": [
            "Nail psoriasis (with or without visible skin plaques)",
            "Alopecia areata or eczematous periungual inflammation",
            "Psoriatic arthritis (especially if accompanied by finger/toe joint stiffness)",
        ],
        "when_to_seek_care": "Consult a dermatologist or rheumatologist, especially if you also notice scaly skin patches or morning joint stiffness.",
        "clinician_questions": [
            "Could these nail changes be linked to psoriasis or inflammatory arthritis?",
            "What targeted topical or systemic options protect the nail matrix?",
        ],
    },
    {
        "id": "terrys_nails",
        "name": "Ground-Glass White Nail with Dark Tip Band",
        "medical_term": "Terry's Nails / Leukonychia Pattern",
        "category": "Systemic / Hepatic-Metabolic",
        "severity_default": "moderate",
        "visual_cues": [
            "Most of the nail plate appears opaque white ('ground glass') obscuring the lunula",
            "Narrow pink-to-brown band (0.5–3 mm) remains at the distal tip",
        ],
        "possible_associations": [
            "Can be a benign age-related finding in older adults",
            "Associated in clinical literature with liver dysfunction, chronic kidney/heart conditions, or type 2 diabetes",
            "True or apparent leukonychia (often benign trauma if scattered small white flecks)",
        ],
        "when_to_seek_care": "If most nails show uniform ground-glass whiteness with a narrow dark tip band, schedule a medical checkup for routine metabolic and liver screening.",
        "clinician_questions": [
            "Could this nail bed pattern warrant a Comprehensive Metabolic Panel (CMP) or liver/renal check?",
        ],
    },
]

ATLAS_BY_ID: Dict[str, Dict[str, Any]] = {item["id"]: item for item in NAIL_CONDITIONS_ATLAS}
