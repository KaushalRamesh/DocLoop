"""
crewflow.py — Orchestrates the CrewAI pipeline and parses outputs into SymptomOutput.
"""

from __future__ import annotations

import asyncio
import json
import re
from typing import Literal

from crewai import Crew, Process

from agents import (
    appointment_agent,
    diagnosis_agent,
    explanation_agent,
    extraction_agent,
    followup_agent,
    prediction_agent,
    researcher_agent,
    safety_agent,
    triage_agent,
)
from app.calling.sarvam_translate import translate_text
from models import DISCLAIMER, SymptomOutput
from safety import contains_red_flag
from tasks import build_tasks

# Hinglish auto-detection
_HINGLISH = frozenset([
    "mujhe", "muje", "mere", "mera", "hai", "hain", "kya", "bahut", "bohot",
    "dard", "bukhar", "sir", "pet", "seena", "khasi", "thakan", "chakkar",
    "ulti", "badan", "taklif", "pareshan", "theek", "zyada", "jyada",
])


def _is_hinglish(text: str) -> bool:
    words = set(re.findall(r"[a-zA-Z]+", text.lower()))
    return len(words & _HINGLISH) >= 2


def _strip_think(raw: str) -> str:
    """Remove <think> blocks, markdown bold/italic, and reasoning traces."""
    cleaned = re.sub(r"<think>.*?(?:</think>|$)", " ", raw, flags=re.IGNORECASE | re.DOTALL)
    cleaned = re.sub(r"\[think\].*?(?:\[/think\]|$)", " ", cleaned, flags=re.IGNORECASE | re.DOTALL)
    cleaned = re.sub(r"```(?:thinking|reasoning|analysis)[\s\S]*?```", " ", cleaned, flags=re.IGNORECASE)
    # Strip markdown bold (**text**) and italic (*text* / _text_)
    cleaned = re.sub(r"\*\*(.+?)\*\*", r"\1", cleaned)
    cleaned = re.sub(r"\*(.+?)\*", r"\1", cleaned)
    cleaned = re.sub(r"_(.+?)_", r"\1", cleaned)
    return " ".join(cleaned.split()).strip()


def _parse_list(raw: str) -> list[str]:
    raw = _strip_think(raw)
    # Try JSON array first
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [str(x).strip() for x in parsed if str(x).strip()]
    except (json.JSONDecodeError, ValueError):
        pass
    return [s.strip() for s in raw.split(",") if s.strip()]


def _parse_urgency(raw: str) -> Literal["HIGH", "MEDIUM", "LOW"]:
    upper = _strip_think(raw).upper()
    for level in ("HIGH", "MEDIUM", "LOW"):
        if level in upper:
            return level  # type: ignore[return-value]
    return "MEDIUM"


def _parse_followup(raw: str) -> tuple[str, str]:
    raw = _strip_think(raw)
    if "|||" in raw:
        parts = raw.split("|||", maxsplit=1)
        return parts[0].strip(), parts[1].strip()
    return raw.strip(), "You're doing the right thing by checking your symptoms."


def _parse_appointment(raw: str) -> tuple[str, str, list[str]]:
    raw = _strip_think(raw)
    # Try to extract JSON block
    match = re.search(r"\{[\s\S]*\}", raw)
    if match:
        try:
            data = json.loads(match.group(0))
            specialist = str(data.get("specialist", "Primary care physician")).strip()
            timing = str(data.get("appointment_timing", "Within 3-7 days")).strip()
            tips_raw = data.get("preparation_tips", [])
            tips = [str(t).strip() for t in tips_raw if str(t).strip()] if isinstance(tips_raw, list) else []
            return specialist, timing, tips
        except (json.JSONDecodeError, ValueError):
            pass
    return "Primary care physician", "Within 3-7 days", []


async def run_symptom_pipeline(sanitised_text: str, language: str | None = None) -> SymptomOutput:
    effective_language = language
    if (not effective_language or effective_language == "en-IN") and _is_hinglish(sanitised_text):
        effective_language = "hi-IN"

    tasks = build_tasks(sanitised_text, language=effective_language)

    crew = Crew(
        agents=[
            extraction_agent, safety_agent, researcher_agent,
            explanation_agent, triage_agent, prediction_agent,
            followup_agent, appointment_agent, diagnosis_agent,
        ],
        tasks=tasks,
        process=Process.sequential,
        verbose=False,
    )

    try:
        result = crew.kickoff()
        outs = result.tasks_output  # type: ignore[attr-defined]
    except Exception as exc:
        # LLM provider rejected the request — return a safe fallback
        print(f"[crewflow] crew.kickoff() failed: {exc}")
        raise RuntimeError(str(exc)) from exc

    def _raw(idx: int) -> str:
        return _strip_think(outs[idx].raw if len(outs) > idx else "")

    raw_symptoms   = _raw(0)
    raw_safety     = _raw(1)
    raw_explanation = _raw(3)
    raw_urgency    = _raw(4)
    raw_predictions = _raw(5)
    raw_followup   = _raw(6)
    raw_appointment = _raw(7)
    raw_diagnosis  = _raw(8)

    urgency = _parse_urgency(raw_urgency)
    if contains_red_flag(sanitised_text) or "HIGH" in raw_safety.upper():
        urgency = "HIGH"

    symptoms    = _parse_list(raw_symptoms)
    predictions = _parse_list(raw_predictions)
    action, empathy = _parse_followup(raw_followup)
    specialist, timing, tips = _parse_appointment(raw_appointment)

    # Translate patient-facing fields if non-English
    if effective_language and effective_language != "en-IN":
        explanation_out, action_out, empathy_out = await asyncio.gather(
            translate_text(raw_explanation, effective_language),
            translate_text(action, effective_language),
            translate_text(empathy, effective_language),
        )
    else:
        explanation_out, action_out, empathy_out = raw_explanation, action, empathy

    return SymptomOutput(
        symptoms=symptoms,
        explanation=explanation_out or "Unable to generate explanation at this time.",
        urgency=urgency,
        predictions=predictions,
        action=action_out or "Please consult a healthcare professional.",
        empathy_message=empathy_out,
        specialist=specialist,
        appointment_timing=timing,
        preparation_tips=tips,
        clinical_differential_report=raw_diagnosis or None,
        disclaimer=DISCLAIMER,
    )
