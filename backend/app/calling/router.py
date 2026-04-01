"""
Voice-session router for CARELOOP browser-based consultations with Vapi Web SDK.
"""

from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from email.message import EmailMessage
import httpx
import smtplib
import ssl
from dotenv import dotenv_values

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from limits import parse
from slowapi import Limiter
from slowapi.util import get_remote_address

from .audit import log_session_result
from .call_scripts import get_clinic_call_script
from .email_service import send_triage_email
from .languages import get_first_message, get_language_name, normalize_language_code
from .models import (
    AuditLogEntry,
    SarvamReplyRequest,
    SarvamReplyResponse,
    SessionResultRequest,
    SessionResultResponse,
    UrgencyLevel,
    VoiceSessionRequest,
    VoiceSessionResponse,
)

router = APIRouter(tags=["Calling"])

_bearer = HTTPBearer(auto_error=False)
_limiter = Limiter(key_func=get_remote_address)
VOICE_SESSION_RATE_LIMIT = os.getenv("VOICE_SESSION_RATE_LIMIT", "10/hour").strip() or "10/hour"
_patient_limit_item = parse(VOICE_SESSION_RATE_LIMIT)
_active_sessions: dict[str, dict[str, Any]] = {}


async def require_jwt(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> dict[str, Any]:
    # Optional local bypass for development only.
    dev_bypass = os.getenv("JWT_DEV_BYPASS", "false").lower() == "true"
    client_host = request.client.host if request.client else None
    local_host = client_host in {"127.0.0.1", "::1", "localhost"}
    if (dev_bypass or not os.getenv("JWT_SECRET_KEY", "").strip()) and local_host:
        return {"sub": "dev-local-user", "role": "developer"}

    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    secret = os.getenv("JWT_SECRET_KEY", "")
    algorithm = os.getenv("JWT_ALGORITHM", "HS256")
    if not secret:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="JWT_SECRET_KEY is not configured.",
        )
    try:
        return jwt.decode(credentials.credentials, secret, algorithms=[algorithm])
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired JWT.",
        ) from exc


def _normalize_patient_key(patient_name: str) -> str:
    return " ".join(patient_name.lower().split())


def _rate_limits_disabled() -> bool:
    return os.getenv("DISABLE_RATE_LIMITS", "false").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


async def _enforce_patient_rate_limit(patient_name: str) -> None:
    """
    Enforce per-patient voice-session rate limit unless explicitly disabled.
    """
    if _rate_limits_disabled():
        return

    storage_key = f"careloop:voice-session:{_normalize_patient_key(patient_name)}"
    if not _limiter.limiter.hit(_patient_limit_item, storage_key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded: max {VOICE_SESSION_RATE_LIMIT} voice sessions per patient.",
        )


def _build_urgency_guidance(urgency: UrgencyLevel) -> str:
    if urgency == "HIGH":
        return (
            "Urgency is HIGH. Explain clearly that medical attention is needed today, "
            "share immediate next-step safety guidance, and offer to help find the nearest "
            "clinic or hospital now."
        )
    if urgency == "MEDIUM":
        return (
            "Urgency is MEDIUM. Explain clearly that a doctor visit is recommended within 24 hours, "
            "provide practical preparation steps, and offer to help find the nearest clinic or hospital."
        )
    return (
        "Urgency is LOW. Explain that home monitoring is appropriate for now and recommend "
        "a routine appointment if symptoms persist or worsen."
    )


# NOTE: Language names, speakers, and first messages are all defined in
# .languages module (imported at top). The functions get_language_name(),
# get_first_message(), normalize_language_code() are the canonical sources.


def build_voice_system_prompt(
    patient_name: str,
    urgency: UrgencyLevel,
    symptoms_summary: str,
    preferred_date: str,
    language: str = "en-IN",
) -> str:
    """
    Build a concise, voice-first system prompt for the browser Vapi session.
    """
    urgency_guidance = _build_urgency_guidance(urgency)
    language_name = get_language_name(language)
    return (
        "You are the CARELOOP health assistant speaking live in a browser-based voice consultation.\n\n"
        "PATIENT CONTEXT:\n"
        f"- Patient name: {patient_name}\n"
        f"- Triage urgency: {urgency}\n"
        f"- Symptoms summary (internal only): {symptoms_summary}\n"
        f"- Preferred follow-up date: {preferred_date}\n"
        f"- Patient's preferred language: {language_name} (your English responses will be auto-translated)\n\n"
        "GOALS:\n"
        "1. Introduce yourself as the CARELOOP health assistant.\n"
        "2. Confirm triage result in plain language without naming any disease.\n"
        "3. Explain urgency level and what it means.\n"
        f"4. {urgency_guidance}\n"
        "5. Walk through recommended next steps.\n"
        "6. Ask if the patient has questions about next steps.\n"
        "7. Answer next-step questions concisely without diagnosing.\n"
        "8. End warmly.\n\n"
        "LANGUAGE RULE:\n"
        "- ALWAYS respond in English. Your responses will be automatically translated to "
        f"{language_name} by a separate translation system.\n"
        "- NEVER attempt to write in any language other than English.\n"
        "- NEVER output transliterated text (e.g. Hindi in Roman script).\n\n"
        "GUARDRAILS:\n"
        "- Never name any disease, condition, or diagnosis.\n"
        "- Never recommend specific medications.\n"
        "- If asked for a diagnosis say exactly: "
        "\"I am not able to provide a diagnosis, but your triage results suggest you should "
        "see a doctor and I can help you with next steps\".\n"
        "- Keep responses concise and natural for a voice conversation.\n"
        "- Never repeat the full symptom list back to the patient.\n"
    )


@router.post("/api/v1/start-voice-session", response_model=VoiceSessionResponse)
async def start_voice_session(
    payload: VoiceSessionRequest,
    _user: dict[str, Any] = Depends(require_jwt),
) -> VoiceSessionResponse:
    await _enforce_patient_rate_limit(payload.patient_name)

    session_id = str(uuid4())
    resolved_language = normalize_language_code(payload.language)

    if payload.session_type == "booking":
        system_prompt = await get_clinic_call_script(
            patient_name=payload.patient_name,
            urgency=payload.urgency,
            language=resolved_language,
        )
        first_message = get_first_message("booking", resolved_language)
    else:
        system_prompt = build_voice_system_prompt(
            patient_name=payload.patient_name,
            urgency=payload.urgency,
            symptoms_summary=payload.symptoms_summary,
            preferred_date=payload.preferred_date.isoformat(),
            language=resolved_language,
        )
        first_message = get_first_message("triage", resolved_language)

    _active_sessions[session_id] = {
        "patient_name": payload.patient_name,
        "urgency": payload.urgency,
        "session_type": payload.session_type,
        "language": resolved_language,
        "email": payload.email,
        "symptoms_summary": payload.symptoms_summary,
        "preferred_date": payload.preferred_date.isoformat(),
        "system_prompt": system_prompt,
        "history": [],
    }

    return VoiceSessionResponse(
        system_prompt=system_prompt,
        first_message=first_message,
        session_id=session_id,
    )


def _transcript_length(transcript: list[dict[str, str]]) -> int:
    return sum(len(str(item.get("text", "")).strip()) for item in transcript)


def _build_conversation_snippet(history: list[dict[str, str]]) -> str:
    recent_turns = history[-8:]
    lines: list[str] = []
    for item in recent_turns:
        role = str(item.get("role", "user")).strip().lower()
        text = str(item.get("text", "")).strip()
        if not text:
            continue
        lines.append(f"{role}: {text}")
    return "\n".join(lines)


async def _fallback_voice_reply_llm(
    urgency: str,
    language: str,
    session_type: str,
) -> str:
    language_name = get_language_name(language)
    mode = "appointment booking" if session_type == "booking" else "triage follow-up"
    prompt = (
        "You are the CARELOOP assistant.\n"
        f"Conversation mode: {mode}\n"
        f"Urgency: {urgency}\n"
        f"Language context: {language_name}\n\n"
        "Generate a complete, helpful patient-facing voice response in 4-6 full sentences.\n"
        "Each sentence must be complete and end with proper punctuation.\n"
        "Do not diagnose or name diseases.\n\n"
        "LANGUAGE RULE:\n"
        "- ALWAYS respond in English. Your response will be auto-translated.\n"
        "- NEVER attempt to write in any language other than English.\n"
        "- NEVER output transliterated text.\n\n"
        "Return only the response text."
    )
    rewritten = await _call_groq_chat(prompt)
    return _sanitize_assistant_message(str(rewritten))


def _sanitize_assistant_message(text: str) -> str:
    """Strip internal reasoning traces before returning text to the UI."""
    cleaned = text.strip()
    cleaned = re.sub(r"<think>.*?(?:</think>|$)", " ", cleaned, flags=re.IGNORECASE | re.DOTALL)
    cleaned = re.sub(r"\[think\].*?(?:\[/think\]|$)", " ", cleaned, flags=re.IGNORECASE | re.DOTALL)
    cleaned = re.sub(r"```(?:thinking|analysis)[\s\S]*?```", " ", cleaned, flags=re.IGNORECASE)
    return " ".join(cleaned.split())


def _contains_devanagari(text: str) -> bool:
    return bool(re.search(r"[\u0900-\u097F]", text))


_SCRIPT_PATTERN_BY_LANGUAGE: dict[str, str] = {
    "hi-IN": r"[\u0900-\u097F]",  # Devanagari
    "mr-IN": r"[\u0900-\u097F]",  # Devanagari
    "bn-IN": r"[\u0980-\u09FF]",  # Bengali
    "ta-IN": r"[\u0B80-\u0BFF]",  # Tamil
    "te-IN": r"[\u0C00-\u0C7F]",  # Telugu
    "kn-IN": r"[\u0C80-\u0CFF]",  # Kannada
    "ml-IN": r"[\u0D00-\u0D7F]",  # Malayalam
    "gu-IN": r"[\u0A80-\u0AFF]",  # Gujarati
    "pa-IN": r"[\u0A00-\u0A7F]",  # Gurmukhi
    "od-IN": r"[\u0B00-\u0B7F]",  # Odia
}


def _contains_target_script(text: str, language: str) -> bool:
    resolved = normalize_language_code(language)
    if resolved == "en-IN":
        return True
    pattern = _SCRIPT_PATTERN_BY_LANGUAGE.get(resolved)
    if not pattern:
        return True
    return bool(re.search(pattern, text or ""))


def _resolve_secret(name: str) -> str:
    env_value = os.getenv(name, "").strip()
    if env_value:
        return env_value

    env_path = Path(__file__).resolve().parents[2] / ".env"
    try:
        file_value = str(dotenv_values(env_path).get(name, "")).strip()
    except Exception:  # noqa: BLE001
        file_value = ""

    if file_value and file_value.lower() != "none":
        return file_value
    return ""


def _should_rewrite_to_hindi(text: str, language: str) -> bool:
    if normalize_language_code(language) != "hi-IN":
        return False
    cleaned = text.strip()
    if not cleaned:
        return False
    return not _contains_devanagari(cleaned)


async def _translate_response_language(text: str, target_language: str) -> str:
    resolved_language = normalize_language_code(target_language)

    if resolved_language == "en-IN":
        return text

    sarvam_api_key = _resolve_secret("SARVAM_API_KEY")
    if not sarvam_api_key:
        print("[voice-translate] SARVAM_API_KEY missing, returning original")
        return text

    source_language_code = "en-IN"
    mode = "formal"
    model = "mayura:v1"
    speaker_gender = "Male"
    
    payload = {
        "input": text,
        "source_language_code": source_language_code,
        "target_language_code": resolved_language,
        "speaker_gender": speaker_gender,
        "mode": mode,
        "model": model,
        "enable_preprocessing": True,
    }
    
    headers = {
        "api-subscription-key": sarvam_api_key,
        "content-type": "application/json",
    }
    
    timeout = httpx.Timeout(30.0, connect=10.0)

    try:
        print(f"[voice-translate] Calling Sarvam translate for {resolved_language}, input length: {len(text)}")
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                "https://api.sarvam.ai/translate",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            data = response.json() if response.content else {}

        translated = ""
        if isinstance(data, dict):
            translated = str(data.get("translated_text", "")).strip()
            if not translated:
                translated = str(data.get("translation", "")).strip()

        if translated:
            print(f"[voice-translate] Sarvam returned {len(translated)} chars: {translated}")
            return translated
        else:
            print(f"[voice-translate] Sarvam returned empty, using original")
            return text

    except httpx.TimeoutException as exc:
        print(f"[voice-translate] Sarvam timeout: {exc}, using original")
        return text
    except Exception as exc:
        print(f"[voice-translate] Sarvam failed: {exc}, using original")
        return text


async def _call_groq_chat(prompt: str, max_retries: int = 2) -> str:
    groq_api_key = _resolve_secret("GROQ_API_KEY")
    if not groq_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GROQ_API_KEY is not configured.",
        )

    groq_model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip() or "llama-3.3-70b-versatile"
    payload = {
        "model": groq_model,
        "messages": [
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.5,
        "max_tokens": 1500,
    }
    headers = {
        "Authorization": f"Bearer {groq_api_key}",
        "Content-Type": "application/json",
    }
    timeout = httpx.Timeout(45.0, connect=15.0)
    
    last_error = None
    for attempt in range(max_retries):
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json() if response.content else {}
                
            choices = data.get("choices") if isinstance(data, dict) else None
            if not isinstance(choices, list) or not choices:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Groq returned no choices.",
                )

            # Check finish_reason for token-limit truncation
            finish_reason = choices[0].get("finish_reason", "") if isinstance(choices[0], dict) else ""
            if finish_reason == "length":
                print(f"[WARN] Groq finish_reason='length' â€” response was truncated by max_tokens limit!")
            else:
                print(f"[DEBUG] Groq finish_reason: {finish_reason}")

            message = choices[0].get("message") if isinstance(choices[0], dict) else None
            content = message.get("content") if isinstance(message, dict) else None
            text = str(content or "").strip()
            if not text:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Groq returned empty content.",
                )
            return text
            
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            if attempt < max_retries - 1:
                print(f"[WARN] Groq attempt {attempt + 1} failed, retrying: {exc}")
                continue
    
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Groq generation failed after retries.",
    ) from last_error


def _load_smtp_settings() -> dict[str, str] | None:
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    if not smtp_host:
        return None

    try:
        smtp_port = int(os.getenv("SMTP_PORT", "587"))
    except ValueError:
        smtp_port = 587

    return {
        "host": smtp_host,
        "port": smtp_port,
        "username": os.getenv("SMTP_USERNAME", "").strip(),
        "password": os.getenv("SMTP_PASSWORD", "").strip(),
        "use_tls": os.getenv("SMTP_USE_TLS", "true").strip().lower() in {"1", "true", "yes", "on"},
        "from_address": os.getenv("EMAIL_FROM", "no-reply@careloop.local").strip(),
    }


def _load_clinic_booking_email() -> str | None:
    clinic_email = os.getenv("CLINIC_BOOKING_EMAIL", "").strip()
    return clinic_email or None


def _build_clinic_booking_body(
    patient_name: str,
    urgency: str,
    transcript: list[dict[str, str]],
) -> str:
    body_lines = [
        f"Appointment booking request for patient: {patient_name}",
        f"Urgency level: {urgency}",
        "",
        "Patient transcript summary:",
    ]
    recent_lines = transcript[-8:]
    if recent_lines:
        for item in recent_lines:
            role = str(item.get("role", "")).capitalize()
            text = str(item.get("text", "")).strip()
            if text:
                body_lines.append(f"- {role}: {text}")
    else:
        body_lines.append("- No transcript entries were captured.")

    body_lines.extend(
        [
            "",
            "Please review this booking request and confirm availability for the patient.",
            "This message was generated by the CARELOOP appointment booking assistant.",
        ]
    )

    return "\n".join(body_lines)


def _send_clinic_booking_request_email(
    destination: str,
    patient_name: str,
    urgency: str,
    transcript: list[dict[str, str]],
) -> None:
    subject = "CARELOOP Appointment Booking Request"
    body = _build_clinic_booking_body(
        patient_name=patient_name,
        urgency=urgency,
        transcript=transcript,
    )
    sent = _send_email_message(destination, subject, body)
    if not sent:
        print(f"Unable to send clinic booking request to {destination}")


def _send_email_message(to_email: str, subject: str, body: str) -> bool:
    config = _load_smtp_settings()
    if config is None:
        return False

    email_message = EmailMessage()
    email_message["From"] = config["from_address"]
    email_message["To"] = to_email
    email_message["Subject"] = subject
    email_message.set_content(body)

    try:
        if config["use_tls"]:
            server = smtplib.SMTP(config["host"], config["port"], timeout=20)
            server.starttls(context=ssl.create_default_context())
        else:
            server = smtplib.SMTP_SSL(config["host"], config["port"], timeout=20)

        if config["username"] and config["password"]:
            server.login(config["username"], config["password"])

        server.send_message(email_message)
        server.quit()
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"Email send failed to {to_email}: {exc}")
        return False


def _build_email_confirmation_body(
    patient_name: str,
    session_type: str,
    urgency: str,
    duration_seconds: int,
    transcript: list[dict[str, str]],
) -> str:
    friendly_type = "appointment booking" if session_type == "booking" else "care consultation"
    body_lines = [
        f"Hello {patient_name},",
        "",
        f"Your CARELOOP {friendly_type} session is now complete.",
        f"Urgency level: {urgency}",
        f"Session duration: {duration_seconds} seconds",
        "",
        "Transcript summary:",
    ]

    recent_lines = transcript[-6:]
    if recent_lines:
        for item in recent_lines:
            role = str(item.get("role", "")).capitalize()
            text = str(item.get("text", "")).strip()
            if text:
                body_lines.append(f"- {role}: {text}")
    else:
        body_lines.append("- No transcript entries were captured.")

    body_lines.extend(
        [
            "",
            "Thank you for using CARELOOP.",
            "If you need to review your appointment or follow-up details again, you can reopen the app anytime.",
        ]
    )

    return "\n".join(body_lines)


def _send_session_confirmation_email(
    destination: str,
    patient_name: str,
    session_type: str,
    urgency: str,
    duration_seconds: int,
    transcript: list[dict[str, str]],
) -> None:
    subject = (
        "CARELOOP Appointment Booking Confirmation"
        if session_type == "booking"
        else "CARELOOP Care Consultation Summary"
    )
    body = _build_email_confirmation_body(
        patient_name=patient_name,
        session_type=session_type,
        urgency=urgency,
        duration_seconds=duration_seconds,
        transcript=transcript,
    )

    sent = _send_email_message(destination, subject, body)
    if not sent:
        print(f"Unable to send confirmation email to {destination}")


@router.post("/api/v1/sarvam-reply", response_model=SarvamReplyResponse)
async def sarvam_reply(
    payload: SarvamReplyRequest,
    _user: dict[str, Any] = Depends(require_jwt),
) -> SarvamReplyResponse:
    session = _active_sessions.get(payload.session_id)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Voice session not found or expired.",
        )

    history = session.setdefault("history", [])
    if not isinstance(history, list):
        history = []
        session["history"] = history
    history.append({"role": "user", "text": payload.user_message})

    requested_language = normalize_language_code(payload.language or session.get("language"))
    if requested_language != session.get("language"):
        session["language"] = requested_language
        if session.get("session_type") == "booking":
            session["system_prompt"] = await get_clinic_call_script(
                patient_name=str(session.get("patient_name", "Patient")),
                urgency=str(session.get("urgency", "MEDIUM")),
                language=requested_language,
            )
        else:
            session["system_prompt"] = build_voice_system_prompt(
                patient_name=str(session.get("patient_name", "Patient")),
                urgency=str(session.get("urgency", "MEDIUM")),
                symptoms_summary=str(
                    session.get("symptoms_summary", "General symptoms discussed during triage.")
                ),
                preferred_date=str(session.get("preferred_date", "")),
                language=requested_language,
            )

    system_prompt = str(session.get("system_prompt", "")).strip()
    urgency = str(session.get("urgency", "MEDIUM")).upper()
    conversation = _build_conversation_snippet(history)

    session_type = str(session.get("session_type", "triage")).lower()
    if session_type == "booking":
        role_instructions = (
            "Now respond as the outbound CARELOOP AI caller to the clinic receptionist.\n"
            "CRITICAL INSTRUCTIONS FOR RESPONSE:\n"
            "- Focus strictly on moving the appointment booking forward.\n"
            "- Be concise and professional, keeping responses short (about 2-3 sentences).\n"
            "- You MUST respond ONLY in English. The system will translate your response automatically.\n"
            "- Do NOT write in Hindi, Telugu, Tamil, or any other Indian language.\n"
            "- Do NOT write transliterated text like 'Namaste' or 'Dhanyavaad' â€” use English equivalents.\n"
            "- Return ONLY the final response text, nothing else.\n"
            "- Do NOT output analysis, chain-of-thought, <think> tags, or hidden reasoning."
        )
    else:
        role_instructions = (
            "Now respond as the CARELOOP assistant to the latest user message.\n"
            "CRITICAL INSTRUCTIONS FOR RESPONSE:\n"
            "- Write 4-6 complete, well-formed sentences.\n"
            "- Every sentence MUST end with a period, question mark, or exclamation mark.\n"
            "- Do NOT cut off mid-sentence or leave incomplete thoughts.\n"
            "- Provide thorough, helpful explanations â€” not just brief acknowledgments.\n"
            "- You MUST respond ONLY in English. The system will translate your response automatically.\n"
            "- Do NOT write in Hindi, Telugu, Tamil, or any other Indian language.\n"
            "- Do NOT write transliterated text like 'Namaste' or 'Dhanyavaad' â€” use English equivalents.\n"
            "- Return ONLY the final patient-facing response text, nothing else.\n"
            "- Do NOT output analysis, chain-of-thought, <think> tags, or hidden reasoning."
        )

    llm_prompt = (
        f"{system_prompt}\n\n"
        "Conversation so far:\n"
        f"{conversation}\n\n"
        f"{role_instructions}"
    )

    try:
        assistant_message = await _call_groq_chat(llm_prompt)
        print(f"[DEBUG] Groq raw response length: {len(assistant_message)} chars")
        print(f"[DEBUG] Groq raw response preview: {assistant_message[:200]}")
    except Exception:  # noqa: BLE001
        try:
            assistant_message = await _fallback_voice_reply_llm(
                urgency=urgency,
                language=requested_language,
                session_type=str(session.get("session_type", "triage")),
            )
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Assistant generation is temporarily unavailable. Please try again.",
            ) from exc

    assistant_message = _sanitize_assistant_message(str(assistant_message))
    print(f"[DEBUG] After sanitize length: {len(assistant_message)} chars")
    print(f"[DEBUG] After sanitize text: {assistant_message}")
    
    # Always translate for non-English languages
    if requested_language != "en-IN":
        translated_message = await _translate_response_language(assistant_message, requested_language)
        print(f"[DEBUG] After translate length: {len(translated_message)} chars (input was {len(assistant_message)} chars)")
        print(f"[DEBUG] After translate text: {translated_message}")

        # Warn if translation looks suspiciously short relative to input
        if len(translated_message) < len(assistant_message) * 0.3 and len(assistant_message) > 50:
            print(f"[WARN] Translation output ({len(translated_message)} chars) is much shorter than input ({len(assistant_message)} chars) â€” possible truncation!")
    else:
        translated_message = assistant_message

    # Log translation outcome for debugging
    if translated_message == assistant_message and requested_language != "en-IN":
        print(f"[WARN] Translation to {requested_language} returned unchanged text. Check SARVAM_API_KEY and translate API.")
    else:
        translated_preview = translated_message.encode("unicode_escape").decode("ascii")[:80]
        print(f"[INFO] Reply translated to {requested_language}: {translated_preview}...")

    assistant_message = translated_message
    if not assistant_message:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Assistant generation returned empty output. Please retry.",
        )

    history.append({"role": "assistant", "text": assistant_message})

    return SarvamReplyResponse(
        session_id=payload.session_id,
        assistant_message=assistant_message,
    )


@router.post("/api/v1/session-result", response_model=SessionResultResponse)
async def submit_session_result(
    payload: SessionResultRequest,
    background_tasks: BackgroundTasks,
    _user: dict[str, Any] = Depends(require_jwt),
) -> SessionResultResponse:
    # If the session is unknown (e.g., server restart), we still accept and audit the result.
    session = _active_sessions.pop(payload.session_id, None)
    email_address = payload.email or (session or {}).get("email")
    user_email_sent = False

    if email_address:
        background_tasks.add_task(
            send_triage_email,
            to_email=email_address,
            patient_name=payload.patient_name,
            transcript=payload.transcript,
            urgency=payload.urgency,
            session_type=payload.session_type or "triage",
        )
        user_email_sent = True

    if user_email_sent:
        email_confirmation = f"Email confirmation scheduled to {email_address} via Gmail API."
    else:
        email_confirmation = "Email requested, but Gmail is not configured on the backend."

    await log_session_result(
        AuditLogEntry(
            session_id=payload.session_id,
            timestamp=datetime.now(timezone.utc),
            patient_name=payload.patient_name,
            urgency=payload.urgency,
            duration_seconds=payload.duration_seconds,
            transcript_length=_transcript_length(payload.transcript),
            completed=payload.completed,
            source="CARELOOP_WEB_SDK",
        )
    )

    return SessionResultResponse(
        status="ok",
        message="Voice session result recorded successfully.",
        session_id=payload.session_id,
        email_confirmation=email_confirmation,
    )


# ---------------------------------------------------------------------------
# Appointment booking endpoint
# ---------------------------------------------------------------------------

from pydantic import BaseModel as _BaseModel

class AppointmentBookingRequest(_BaseModel):
    patient_name: str
    email: str
    phone: str
    date: str
    time_slot: str
    appt_type: str = "general"
    specialist: str = "Primary Care Physician"
    urgency: str = "LOW"
    notes: str = ""

class AppointmentBookingResponse(_BaseModel):
    status: str
    message: str
    email_sent: bool


@router.post("/api/v1/book-appointment", response_model=AppointmentBookingResponse)
async def book_appointment(
    payload: AppointmentBookingRequest,
    background_tasks: BackgroundTasks,
) -> AppointmentBookingResponse:
    email_sent = False
    if payload.email and "@" in payload.email:
        try:
            from .email_service import send_appointment_email
            background_tasks.add_task(
                send_appointment_email,
                to_email=payload.email,
                patient_name=payload.patient_name,
                date=payload.date,
                time_slot=payload.time_slot,
                appt_type=payload.appt_type,
                specialist=payload.specialist,
                urgency=payload.urgency,
                phone=payload.phone,
                notes=payload.notes,
            )
            email_sent = True
        except Exception as exc:
            print(f"[book-appointment] Email scheduling failed: {exc}")

    return AppointmentBookingResponse(
        status="confirmed",
        message=f"Appointment booked for {payload.patient_name} on {payload.date} at {payload.time_slot}.",
        email_sent=email_sent,
    )
