"""
models.py — Pydantic models for request and response validation.
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class HospitalOut(BaseModel):
    name: str
    address: str = "Address not available"
    phone: str = "Not listed"
    website: str = ""
    maps_link: str
    distance_km: float


LanguageCode = Literal[
    "en-IN", "hi-IN", "bn-IN", "ta-IN", "te-IN",
    "kn-IN", "ml-IN", "mr-IN", "gu-IN", "pa-IN", "od-IN",
]


class SymptomInput(BaseModel):
    text: str = Field(..., min_length=1, max_length=500)
    location: str | None = Field(default=None, max_length=200)
    patient_name: str | None = Field(default=None, min_length=2, max_length=80)
    preferred_date: date | None = None
    language: LanguageCode | None = None

    @field_validator("text")
    @classmethod
    def no_empty_text(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("text must not be blank.")
        return stripped


DISCLAIMER = (
    "Educational information only. This is not a diagnosis. "
    "Seek care from a licensed clinician."
)


class ConditionScore(BaseModel):
    condition: str
    score: float
    key_indicators: str = ""


class SymptomOutput(BaseModel):
    symptoms: list[str] = Field(default_factory=list)
    explanation: str = ""
    urgency: Literal["HIGH", "MEDIUM", "LOW"] = "LOW"
    predictions: list[str] = Field(default_factory=list)
    condition_scores: list[ConditionScore] = Field(default_factory=list)
    action: str = ""
    empathy_message: str = ""
    specialist: str = "Primary care physician"
    appointment_timing: str = "Within 3-7 days"
    preparation_tips: list[str] = Field(default_factory=list)
    hospitals: list[HospitalOut] = Field(default_factory=list)
    clinical_differential_report: str | None = None
    disclaimer: str = DISCLAIMER
