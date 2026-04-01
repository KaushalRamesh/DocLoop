"""
clawbot.py - LLM integration module.
Supports SARVAM_* variables (preferred) and CLAWBOT_* (legacy).
"""

from __future__ import annotations

import os

import httpx
from dotenv import load_dotenv

load_dotenv()


def _resolve_llm_config() -> tuple[str, str, str]:
    # Preferred provider config: Sarvam (OpenAI-compatible style endpoint).
    sarvam_base = os.environ.get("SARVAM_BASE_URL", "").rstrip("/")
    sarvam_key = os.environ.get("SARVAM_API_KEY", "")
    sarvam_model = os.environ.get("SARVAM_MODEL", "sarvam-m")
    if sarvam_base and sarvam_key:
        return f"{sarvam_base}/chat/completions", sarvam_key, sarvam_model

    # Backward-compatible fallback.
    legacy_url = os.environ.get("CLAWBOT_URL", "")
    legacy_key = os.environ.get("CLAWBOT_KEY", "")
    legacy_model = os.environ.get("CLAWBOT_MODEL", "clawbot-chat")
    return legacy_url, legacy_key, legacy_model


async def call_clawbot(prompt: str) -> str:
    """
    Send a prompt to the configured LLM endpoint and return generated text.
    """
    llm_url, llm_key, llm_model = _resolve_llm_config()
    if not llm_url or not llm_key:
        raise RuntimeError(
            "Set SARVAM_BASE_URL + SARVAM_API_KEY (preferred) or CLAWBOT_URL + CLAWBOT_KEY."
        )

    headers = {
        "Authorization": f"Bearer {llm_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": llm_model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
        "max_tokens": 500,
    }

    timeout = httpx.Timeout(30.0, connect=30.0)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(llm_url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
        if "choices" in data:
            return data["choices"][0]["message"]["content"].strip()
        if "content" in data:
            return data["content"].strip()
        if "text" in data:
            return data["text"].strip()
        raise RuntimeError(f"Unexpected LLM response structure: {data}")
    except httpx.HTTPError as exc:
        raise RuntimeError(f"LLM API request failed: {exc}") from exc
