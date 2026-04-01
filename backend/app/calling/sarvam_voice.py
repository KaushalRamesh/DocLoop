"""
Sarvam custom-voice proxy endpoint for Vapi.
"""

from __future__ import annotations

try:
    import audioop
except ModuleNotFoundError:  # Python 3.13 removed audioop
    audioop = None  # type: ignore[assignment]
import base64
import io
import os
from pathlib import Path
from typing import Any
import struct
import wave

import httpx
from dotenv import dotenv_values
from fastapi import APIRouter, HTTPException, Request, Response, status

from .languages import get_language_speaker, normalize_language_code

router = APIRouter(tags=["Voice"])

SARVAM_TTS_URL = "https://api.sarvam.ai/text-to-speech"

SUPPORTED_SARVAM_SPEAKERS: frozenset[str] = frozenset(
    {
        "anushka",
        "abhilash",
        "manisha",
        "vidya",
        "arya",
        "karun",
        "hitesh",
        "aditya",
        "ritu",
        "priya",
        "neha",
        "rahul",
        "pooja",
        "rohan",
        "simran",
        "kavya",
        "amit",
        "dev",
        "ishita",
        "shreya",
        "ratan",
        "varun",
        "manan",
        "sumit",
        "roopa",
        "kabir",
        "aayan",
        "shubh",
        "ashutosh",
        "advait",
        "amelia",
        "sophia",
        "anand",
        "tanya",
        "tarun",
        "sunny",
        "mani",
        "gokul",
        "vijay",
        "shruti",
        "mohit",
        "kavitha",
        "rehan",
        "soham",
        "rupali",
        "niharika",
        "suhani",
    }
)
DEFAULT_SARVAM_SPEAKER = "sophia"


def _extract_text(payload: dict[str, Any]) -> str:
    if isinstance(payload.get("text"), str) and payload["text"].strip():
        return payload["text"].strip()
    if isinstance(payload.get("input"), str) and payload["input"].strip():
        return payload["input"].strip()
    if isinstance(payload.get("message"), dict):
        msg = payload["message"]
        if isinstance(msg.get("text"), str) and msg["text"].strip():
            return msg["text"].strip()
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="No text provided for TTS.",
    )


def _coerce_sample_rate(payload: dict[str, Any]) -> int:
    message = payload.get("message") if isinstance(payload.get("message"), dict) else {}
    candidates = [
        message.get("sampleRate"),
        payload.get("sampleRate"),
        payload.get("sample_rate"),
        24000,
    ]
    for value in candidates:
        try:
            sample_rate = int(value)
            if sample_rate > 0:
                return sample_rate
        except (TypeError, ValueError):
            continue
    return 24000


def _extract_language(payload: dict[str, Any]) -> str:
    language = payload.get("language") or payload.get("target_language_code")
    return normalize_language_code(language if isinstance(language, str) else None)


def _resolve_sarvam_speaker(target_language_code: str, speaker_override: str | None = None) -> str:
    if speaker_override:
        normalized = speaker_override.strip()
        if normalized in SUPPORTED_SARVAM_SPEAKERS:
            return normalized
        print(
            f"[TTS] Ignoring invalid SARVAM_TTS_SPEAKER override '{speaker_override}'. "
            "Falling back to language default."
        )

    language_speaker = get_language_speaker(target_language_code)
    if language_speaker in SUPPORTED_SARVAM_SPEAKERS:
        return language_speaker

    print(
        f"[TTS] Default speaker '{language_speaker}' for language "
        f"{target_language_code} is invalid. Falling back to {DEFAULT_SARVAM_SPEAKER}."
    )
    return DEFAULT_SARVAM_SPEAKER


def _wav_to_raw_pcm_mono_16bit(audio_bytes: bytes, target_sample_rate: int) -> bytes:
    # Sarvam returns WAV in base64. Vapi custom-voice expects raw 16-bit mono PCM stream.
    if not audio_bytes.startswith(b"RIFF"):
        return audio_bytes

    with wave.open(io.BytesIO(audio_bytes), "rb") as wav_file:
        channels = wav_file.getnchannels()
        sample_width = wav_file.getsampwidth()
        frame_rate = wav_file.getframerate()
        frames = wav_file.readframes(wav_file.getnframes())

    if sample_width != 2:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Sarvam audio sample width {sample_width} is unsupported. Expected 16-bit PCM.",
        )

    pcm = frames
    if channels == 2:
        if audioop is not None:
            pcm = audioop.tomono(pcm, sample_width, 0.5, 0.5)
        else:
            # Python 3.13 fallback: average stereo samples into mono.
            stereo_samples = struct.iter_unpack("<hh", pcm)
            mono_samples = [(left + right) // 2 for left, right in stereo_samples]
            pcm = struct.pack("<" + "h" * len(mono_samples), *mono_samples)
        channels = 1
    elif channels != 1:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Sarvam audio channel count {channels} is unsupported. Expected mono/stereo.",
        )

    if frame_rate != target_sample_rate:
        if audioop is not None:
            pcm, _ = audioop.ratecv(
                pcm,
                sample_width,
                channels,
                frame_rate,
                target_sample_rate,
                None,
            )
        else:
            # Nearest-neighbor resampling fallback for Python 3.13 environments.
            sample_count = len(pcm) // 2
            if sample_count > 0:
                samples = struct.unpack("<" + "h" * sample_count, pcm)
                ratio = target_sample_rate / frame_rate
                out_count = max(1, int(sample_count * ratio))
                remapped = [samples[min(sample_count - 1, int(i / ratio))] for i in range(out_count)]
                pcm = struct.pack("<" + "h" * len(remapped), *remapped)

    return pcm


def _resolve_sarvam_api_key() -> str:
    sarvam_api_key = os.getenv("SARVAM_API_KEY", "")
    if not sarvam_api_key:
        env_path = Path(__file__).resolve().parents[2] / ".env"
        file_key = str(dotenv_values(env_path).get("SARVAM_API_KEY", "")).strip()
        sarvam_api_key = file_key
    return sarvam_api_key


async def _synthesize_sarvam_wav(text: str, sample_rate: int, target_language_code: str = "en-IN") -> bytes:
    sarvam_api_key = _resolve_sarvam_api_key()
    if not sarvam_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Sarvam API key is not configured.",
        )

    tts_model = os.getenv("SARVAM_TTS_MODEL", "bulbul:v3").strip() or "bulbul:v3"
    resolved_language = normalize_language_code(target_language_code)
    speaker_override = os.getenv("SARVAM_TTS_SPEAKER", "").strip()
    speaker = _resolve_sarvam_speaker(resolved_language, speaker_override)
    sarvam_payload = {
        "text": text,
        "target_language_code": resolved_language,
        "speaker": speaker,
        "pace": 1.0,
        "speech_sample_rate": sample_rate,
        "model": tts_model,
    }

    headers = {
        "api-subscription-key": sarvam_api_key,
        "Content-Type": "application/json",
    }

    timeout = httpx.Timeout(45.0, connect=15.0)
    try:
        print(f"[TTS] Synthesizing {len(text)} chars for {resolved_language} at {sample_rate}Hz")
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                SARVAM_TTS_URL,
                headers=headers,
                json=sarvam_payload,
            )
            response.raise_for_status()

            data = response.json()
            audios = data.get("audios") if isinstance(data, dict) else None
            if not isinstance(audios, list) or not audios or not isinstance(audios[0], str):
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Sarvam TTS returned no audio payload.",
                )

            return base64.b64decode(audios[0])
    except httpx.HTTPError as exc:
        response_text = ""
        if isinstance(exc, httpx.HTTPStatusError) and exc.response is not None:
            response_text = exc.response.text[:500]
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Sarvam TTS unavailable: {exc}. Response: {response_text}",
        ) from exc


@router.post("/voice/sarvam")
async def sarvam_voice_proxy(request: Request) -> Response:
    """
    Vapi-compatible endpoint: returns raw 16-bit PCM mono stream.
    """
    payload = await request.json()
    text = _extract_text(payload)
    requested_sample_rate = _coerce_sample_rate(payload)
    target_language_code = _extract_language(payload)
    wav_bytes = await _synthesize_sarvam_wav(text, requested_sample_rate, target_language_code)
    pcm_bytes = _wav_to_raw_pcm_mono_16bit(wav_bytes, requested_sample_rate)
    return Response(content=pcm_bytes, media_type="application/octet-stream")


@router.post("/voice/sarvam-browser")
async def sarvam_voice_browser(request: Request) -> Response:
    """
    Browser-friendly endpoint: returns WAV audio for direct HTMLAudio playback.
    """
    payload = await request.json()
    text = _extract_text(payload)
    sample_rate = _coerce_sample_rate(payload)
    target_language_code = _extract_language(payload)
    wav_bytes = await _synthesize_sarvam_wav(text, sample_rate, target_language_code)
    return Response(content=wav_bytes, media_type="audio/wav")
