"""Starlette ASGI entry point for NailScope AI (runs cleanly with uvicorn)."""

from __future__ import annotations

import contextlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, AsyncIterator, Dict

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from .clinical_engine import SymptomIntake, run_clinical_screening
from .conditions_db import NAIL_CONDITIONS_ATLAS
from .cv_analyzer import analyze_nail_image
from .sample_generator import SAMPLE_PROFILES, get_sample_image
from .storage import delete_scan, init_db, list_scans, save_scan


@contextlib.asynccontextmanager
async def lifespan(app: Starlette) -> AsyncIterator[None]:
    init_db()
    yield


async def health_check(request: Request) -> JSONResponse:
    return JSONResponse({
        "status": "ok",
        "service": "NailScope AI",
        "gemini_server_key_configured": bool(os.environ.get("GEMINI_API_KEY", "").strip()),
    })


async def get_conditions_atlas(request: Request) -> JSONResponse:
    return JSONResponse({"conditions": NAIL_CONDITIONS_ATLAS})


async def list_samples(request: Request) -> JSONResponse:
    return JSONResponse({
        "samples": [
            {"id": key, "title": val["title"], "subtitle": val["subtitle"]}
            for key, val in SAMPLE_PROFILES.items()
        ]
    })


async def fetch_sample_image(request: Request) -> Response:
    variant = request.path_params["variant"]
    if variant not in SAMPLE_PROFILES:
        return JSONResponse({"detail": "Unknown sample variant"}, status_code=404)
    png_bytes = get_sample_image(variant)
    return Response(content=png_bytes, media_type="image/png")


async def quality_check(request: Request) -> JSONResponse:
    """Quick pre-analysis photo quality and nail framing check."""
    form = await request.form()
    upload = form.get("file")
    if upload is None or not hasattr(upload, "read"):
        return JSONResponse({"detail": "Missing image file"}, status_code=400)

    image_bytes = await upload.read()
    if not image_bytes:
        return JSONResponse({"detail": "Empty image file"}, status_code=400)

    try:
        cv_res = analyze_nail_image(image_bytes)
    except Exception as exc:
        return JSONResponse({"detail": f"Could not decode image: {exc}"}, status_code=400)

    return JSONResponse({
        "quality": cv_res["quality"],
        "annotated_image": cv_res["annotated_image"],
        "dominant_hex": cv_res["biomarkers"]["dominant_hex"],
        "nail_coverage_pct": cv_res["biomarkers"]["nail_coverage_pct"],
        "image_dimensions": cv_res["image_dimensions"],
    })


async def analyze_nail(request: Request) -> JSONResponse:
    """Run full Hybrid CV + Symptom + Optional Gemini Vision nail health screening."""
    form = await request.form()
    upload = form.get("file")
    if upload is None or not hasattr(upload, "read"):
        return JSONResponse({"detail": "Missing image file"}, status_code=400)

    image_bytes = await upload.read()
    if not image_bytes:
        return JSONResponse({"detail": "Empty image file"}, status_code=400)

    intake_json = str(form.get("intake_json") or "{}")
    save_raw = str(form.get("save_to_history") or "true").lower()
    save_to_history = save_raw not in ("false", "0", "no")
    scan_label = str(form.get("scan_label") or "Nail Check")
    x_gemini_api_key = request.headers.get("x-gemini-api-key")

    try:
        intake_data = json.loads(intake_json) if intake_json else {}
        intake = SymptomIntake(**intake_data)
    except Exception as exc:
        return JSONResponse({"detail": f"Invalid symptom intake JSON: {exc}"}, status_code=422)

    try:
        cv_res = analyze_nail_image(image_bytes)
    except Exception as exc:
        return JSONResponse({"detail": f"Could not process image: {exc}"}, status_code=400)

    mime_type = getattr(upload, "content_type", None) or "image/jpeg"
    screening = await run_clinical_screening(
        image_bytes=image_bytes,
        mime_type=mime_type,
        cv_result=cv_res,
        intake=intake,
        gemini_api_key=x_gemini_api_key,
    )

    saved_id = None
    if save_to_history:
        init_db()
        top = screening["patterns"][0]
        saved_id = save_scan({
            "created_at": datetime.now(timezone.utc).isoformat(),
            "label": (scan_label or "Nail Check").strip()[:80],
            "triage_level": screening["triage"]["level"],
            "top_pattern": top["name"],
            "top_score": top["score"],
            "quality_score": cv_res["quality"]["overall_score"],
            "engine_mode": screening["engine_mode"],
            "dominant_hex": cv_res["biomarkers"]["dominant_hex"],
            "thumbnail_image": cv_res["thumbnail_image"],
            "biomarkers": cv_res["biomarkers"],
            "summary_text": screening["ai_insights"]["clinical_synthesis"],
        })

    payload: Dict[str, Any] = {
        "scan_id": saved_id,
        "quality": cv_res["quality"],
        "biomarkers": cv_res["biomarkers"],
        "annotated_image": cv_res["annotated_image"],
        "image_dimensions": cv_res["image_dimensions"],
        **screening,
    }
    return JSONResponse(payload)


async def get_history(request: Request) -> JSONResponse:
    init_db()
    return JSONResponse({"scans": list_scans()})


async def remove_history_item(request: Request) -> JSONResponse:
    init_db()
    try:
        scan_id = int(request.path_params["scan_id"])
    except ValueError:
        return JSONResponse({"detail": "Invalid scan ID"}, status_code=400)
    deleted = delete_scan(scan_id)
    if not deleted:
        return JSONResponse({"detail": "Scan record not found"}, status_code=404)
    return JSONResponse({"deleted": True, "scan_id": scan_id})


routes = [
    Route("/api/health", health_check, methods=["GET"]),
    Route("/api/conditions", get_conditions_atlas, methods=["GET"]),
    Route("/api/samples", list_samples, methods=["GET"]),
    Route("/api/samples/{variant:str}", fetch_sample_image, methods=["GET"]),
    Route("/api/quality-check", quality_check, methods=["POST"]),
    Route("/api/analyze", analyze_nail, methods=["POST"]),
    Route("/api/history", get_history, methods=["GET"]),
    Route("/api/history/{scan_id:int}", remove_history_item, methods=["DELETE"]),
]

_backend_dir = Path(__file__).resolve().parent.parent
for _candidate in (_backend_dir / "static", _backend_dir.parent / "frontend" / "dist"):
    if _candidate.is_dir():
        routes.append(Mount("/", app=StaticFiles(directory=str(_candidate), html=True), name="spa"))
        break

middleware = [
    Middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
]

app = Starlette(routes=routes, middleware=middleware, lifespan=lifespan)
