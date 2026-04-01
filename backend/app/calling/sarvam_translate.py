"""
sarvam_translate.py — Thin async wrapper around Sarvam's translate API.
Used to translate patient-facing text fields into the user's selected language.
"""

from __future__ import annotations

import os
from pathlib import Path

import httpx
from dotenv import dotenv_values

SARVAM_TRANSLATE_URL = "https://api.sarvam.ai/translate"


def _resolve_sarvam_api_key() -> str:
    key = os.getenv("SARVAM_API_KEY", "").strip()
    if not key:
        env_path = Path(__file__).resolve().parents[2] / ".env"
        key = str(dotenv_values(env_path).get("SARVAM_API_KEY", "")).strip()
    return key


async def translate_text(text: str, target_language_code: str, source_language_code: str = "en-IN") -> str:
    """
    Translate text to the target language using Sarvam's translate API.
    Returns the original text unchanged if translation fails or is not needed.
    """
    if not text or not text.strip():
        return text

    if target_language_code == source_language_code or target_language_code == "en-IN":
        return text

    api_key = _resolve_sarvam_api_key()
    if not api_key:
        return text  # Graceful fallback — don't crash if key is missing

    payload = {
        "input": text,
        "source_language_code": source_language_code,
        "target_language_code": target_language_code,
        "speaker_gender": "Male",
        "mode": "formal",
        "model": "mayura:v1",
        "enable_preprocessing": True,
    }

    headers = {
        "api-subscription-key": api_key,
        "Content-Type": "application/json",
    }

    try:
        print(f"[translate] Calling Sarvam translate: {len(text)} chars → {target_language_code}")
        async with httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=10.0)) as client:
            response = await client.post(SARVAM_TRANSLATE_URL, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
            translated = data.get("translated_text", "").strip()
            if translated:
                print(f"[translate] Sarvam returned {len(translated)} chars for {target_language_code}")
                return translated
            print(f"[translate] Sarvam returned empty, falling back to original")
            return text
    except Exception as exc:  # noqa: BLE001
        print(f"[translate] Sarvam translate failed: {exc}, falling back to original")
        return text  # Always fall back to original on any error
