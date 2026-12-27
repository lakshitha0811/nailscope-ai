# NailScope AI — Human Nail Health Screening App

A full-stack **React + TypeScript + Tailwind CSS** and **Python FastAPI + OpenCV** web application that analyzes human nail photographs alongside a guided symptom intake to surface visual biomarkers, clinical pattern matches, red-flag triage, and longitudinal nail health tracking.

> **Disclaimer:** NailScope AI is an educational screening project, not a medical device. Always consult a qualified physician or dermatologist for medical diagnosis.

## Architecture
- **Frontend (`frontend/`)**: React 18, Vite, TypeScript, Tailwind CSS
  - Live guided webcam capture (`CameraCaptureModal.tsx`) + drag-and-drop photo upload
  - Automatic pre-scan quality & nail-region framing check (`/api/quality-check`)
  - Instant synthetic clinical demo samples (Healthy, Pale, Yellow Fungal, Cyanosis, Melanonychia, Beau's Lines)
  - Symptom context intake + Results Dashboard + Searchable Nail Health Atlas + SQLite Scan Journal
- **Backend (`backend/`)**: Python 3.11, FastAPI, OpenCV, NumPy, Pillow, SQLite
  - `app/cv_analyzer.py`: Nail ROI segmentation, sharpness/lighting/framing checks, CIELAB & HSV biomarker extraction (pallor, yellowing, cyanosis, dark longitudinal streaks, white patches, distal tip contrast, surface roughness, horizontal ridges), and annotated overlay rendering.
  - `app/clinical_engine.py`: Hybrid scoring engine fusing CV biomarkers + user symptom intake + red-flag triage + optional multimodal **Gemini Vision AI** (`gemini-2.5-flash`) when `GEMINI_API_KEY` is provided.
  - `app/conditions_db.py`: Educational clinical Nail Health Atlas.
  - `app/storage.py`: Local SQLite scan history (`nailscope_history.db`).

## Running Locally

### Option 1: One-Command Launcher (Windows PowerShell)
```powershell
.\start.ps1
```

### Option 2: Separate Terminals
**Backend:**
```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

**Frontend:**
```powershell
cd frontend
npm run dev
```

Open http://localhost:5173 in your browser.
