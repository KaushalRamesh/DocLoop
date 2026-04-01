"""
api.py — FastAPI application entry point.

Endpoints:
  POST /analyze  — Run the five-agent symptom checker pipeline.

Security:
  - Input sanitisation via safety.sanitise_input()
  - Rate-limiting: configurable per ANALYZE_RATE_LIMIT env var
  - CORS: http://localhost:5173 (Vite dev server)
  - JWT auth scaffold available but not enforced by default
"""

import asyncio
import os
from typing import Any

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.calling.router import require_jwt, router as calling_router
from app.calling.sarvam_voice import router as sarvam_voice_router
from hospital_service import fetch_nearby_hospitals
from models import SymptomInput, SymptomOutput
from safety import contains_red_flag, sanitise_input

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"), override=True)

# ---------------------------------------------------------------------------
# Rate limiter
# ---------------------------------------------------------------------------

limiter = Limiter(key_func=get_remote_address)
ANALYZE_RATE_LIMIT = os.getenv("ANALYZE_RATE_LIMIT", "100000000/minute").strip() or "100000000/minute"

# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------

app = FastAPI(
    title="DocLoop API",
    description=(
        "Multi-agent medical symptom checker powered by CrewAI. "
        "Five specialised AI agents analyse symptoms, screen for emergencies, "
        "explain physiology, triage urgency, and recommend next steps."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.include_router(calling_router)
app.include_router(sarvam_voice_router)

# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Local fallback
# ---------------------------------------------------------------------------

KEYWORD_SYMPTOMS: tuple[str, ...] = (
    "fever", "cough", "headache", "nausea", "vomiting", "diarrhea",
    "sore throat", "fatigue", "tired", "dizziness", "chills", "body ache",
    "shortness of breath", "chest pain", "loss of smell", "loss of taste",
)


def _fallback_symptom_pipeline(text: str) -> SymptomOutput:
    lower = text.lower()
    symptoms = [s for s in KEYWORD_SYMPTOMS if s in lower]
    if not symptoms:
        symptoms = ["general discomfort"]

    high = contains_red_flag(text)
    medium = any(k in lower for k in ("fever", "persistent", "worse", "severe", "shortness of breath"))

    if high:
        urgency = "HIGH"
        action = "Seek emergency care immediately or call local emergency services."
    elif medium:
        urgency = "MEDIUM"
        action = "Arrange a same-day or next-day doctor consultation. Hydrate, rest, and monitor symptoms closely."
    else:
        urgency = "LOW"
        action = "Use self-care measures, rest, stay hydrated, and monitor symptoms for changes."

    return SymptomOutput(
        symptoms=symptoms,
        explanation=(
            "Your symptoms may reflect a short-term illness or inflammation. "
            "Monitor progression and seek medical advice if symptoms persist or worsen."
        ),
        urgency=urgency,  # type: ignore[arg-type]
        predictions=["Viral illness", "Localised infection", "Inflammatory condition"],
        action=action,
        empathy_message="You're doing the right thing by checking your symptoms early.",
        specialist="Primary care physician",
        appointment_timing="Within 24-48 hours" if urgency != "LOW" else "Within 3-7 days",
        preparation_tips=[
            "Note when each symptom started and whether it is worsening.",
            "Carry a list of current medications and allergies.",
            "Record recent temperature readings if fever is present.",
        ],
    )


# ---------------------------------------------------------------------------
# Root
# ---------------------------------------------------------------------------

@app.get("/", include_in_schema=False)
async def root() -> RedirectResponse:
    return RedirectResponse(url="/docs")


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@app.get("/health", tags=["Health"])
async def health_check(_user: dict[str, Any] = Depends(require_jwt)) -> dict[str, str]:
    return {"status": "ok", "service": "clawbot-symptom-checker"}


# ---------------------------------------------------------------------------
# Main endpoint
# ---------------------------------------------------------------------------

@app.post(
    "/analyze",
    response_model=SymptomOutput,
    tags=["Symptom Analysis"],
    summary="Analyse symptom description with five AI agents",
    status_code=status.HTTP_200_OK,
)
@limiter.limit(ANALYZE_RATE_LIMIT)
async def analyze_symptoms(
    request: Request,
    payload: SymptomInput,
) -> SymptomOutput:
    """
    Accept a free-text symptom description, run it through the five-agent
    CrewAI pipeline, and return a structured SymptomOutput.
    """
    clean_text = sanitise_input(payload.text)

    if not clean_text.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Symptom text is empty after sanitisation.",
        )

    # Run multi-agent pipeline
    try:
        from crewflow import run_symptom_pipeline
        result: SymptomOutput = await run_symptom_pipeline(clean_text, language=payload.language)
    except ModuleNotFoundError:
        result = _fallback_symptom_pipeline(clean_text)
    except RuntimeError:
        result = _fallback_symptom_pipeline(clean_text)
    except Exception:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        result = _fallback_symptom_pipeline(clean_text)

    # Fetch nearby hospitals if location provided
    if payload.location and payload.location.strip():
        location = payload.location.strip()

        async def _hospital_task():
            try:
                return await fetch_nearby_hospitals(location, "Primary care physician")
            except Exception:
                return []

        hospitals = await _hospital_task()
        result = result.model_copy(update={"hospitals": hospitals})

    return result


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "8000")),
        reload=True,
    )
