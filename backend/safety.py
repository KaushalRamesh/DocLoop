"""
safety.py — Input sanitisation utilities using Bleach.
"""

from __future__ import annotations

import bleach

MAX_INPUT_LENGTH: int = 500

# Phrases that immediately elevate urgency to HIGH
RED_FLAG_PHRASES: list[str] = [
    "chest pain",
    "shortness of breath",
    "short of breath",
    "can't breathe",
    "cannot breathe",
    "unconscious",
    "passed out",
    "severe bleeding",
    "heavy bleeding",
    "confusion",
    "confused",
    "cannot walk",
    "can't walk",
    "stroke",
    "heart attack",
    "seizure",
    "unresponsive",
]


def sanitise_input(raw: str) -> str:
    """
    Strip all HTML tags and attributes using Bleach, then cap to MAX_INPUT_LENGTH.

    Args:
        raw: The raw user-supplied string.

    Returns:
        A cleaned, length-limited string safe for downstream processing.
    """
    # bleach.clean with no allowed tags strips all markup
    cleaned: str = bleach.clean(raw, tags=[], attributes={}, strip=True)
    return cleaned[:MAX_INPUT_LENGTH]


def contains_red_flag(text: str) -> bool:
    """
    Return True if the sanitised text contains any known red-flag emergency phrases.

    Args:
        text: Already-sanitised symptom text.

    Returns:
        True if an emergency phrase is detected.
    """
    lower_text = text.lower()
    return any(phrase in lower_text for phrase in RED_FLAG_PHRASES)
