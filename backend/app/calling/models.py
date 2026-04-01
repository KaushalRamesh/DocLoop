"""
Pydantic models for CARELOOP browser voice-session workflows.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

UrgencyLevel = Literal["HIGH", "MEDIUM", "LOW"]
LanguageCode = Literal[
    "en-IN",
    "hi-IN",
    "bn-IN",
    "ta-IN",
    "te-IN",
    "kn-IN",
    "ml-IN",
    "mr-IN",
    "gu-IN",
    "pa-IN",
    "od-IN",
]


class VoiceSessionRequest(BaseModel):
    patient_name: str = Field(..., min_length=2, max_length=80)
    urgency: UrgencyLevel
    symptoms_summary: str = Field(..., min_length=5, max_length=400)
    preferred_date: date
    session_type: Literal["triage", "booking"] = "triage"
    language: LanguageCode = "en-IN"
    email: EmailStr | None = None

    @field_validator("patient_name")
    @classmethod
    def validate_patient_name(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if not cleaned:
            raise ValueError("patient_name cannot be blank.")
        return cleaned

    @field_validator("symptoms_summary")
    @classmethod
    def validate_summary(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if not cleaned:
            raise ValueError("symptoms_summary cannot be blank.")
        return cleaned


class VoiceSessionResponse(BaseModel):
    system_prompt: str
    first_message: str
    session_id: str


class SessionResultRequest(BaseModel):
    session_id: str = Field(..., min_length=8, max_length=80)
    transcript: list[dict[str, str]] = Field(
        default_factory=list,
        description=(
            "Conversation transcript as role/text entries. "
            "Full transcript is accepted in request body but not persisted in audit logs."
        ),
    )
    duration_seconds: int = Field(..., ge=0, le=10_000)
    urgency: UrgencyLevel
    patient_name: str = Field(..., min_length=2, max_length=80)
    session_type: Literal["triage", "booking"] = "triage"
    language: LanguageCode | None = None
    completed: bool = True
    email: EmailStr | None = None

    @field_validator("patient_name")
    @classmethod
    def validate_result_name(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if not cleaned:
            raise ValueError("patient_name cannot be blank.")
        return cleaned


class SessionResultResponse(BaseModel):
    status: Literal["ok"]
    message: str
    session_id: str
    email_confirmation: str | None = None


class SarvamReplyRequest(BaseModel):
    session_id: str = Field(..., min_length=8, max_length=80)
    user_message: str = Field(..., min_length=1, max_length=600)
    language: LanguageCode | None = None

    @field_validator("user_message")
    @classmethod
    def validate_user_message(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if not cleaned:
            raise ValueError("user_message cannot be blank.")
        return cleaned


class SarvamReplyResponse(BaseModel):
    session_id: str
    assistant_message: str


class AuditLogEntry(BaseModel):
    session_id: str
    timestamp: datetime
    patient_name: str
    urgency: UrgencyLevel
    duration_seconds: int
    transcript_length: int
    completed: bool
    source: Literal["CARELOOP_WEB_SDK"] = "CARELOOP_WEB_SDK"
