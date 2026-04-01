"""
tasks.py — CrewAI task definitions for the symptom checker pipeline.
"""

from __future__ import annotations

from crewai import Task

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

_LANG_MAP: dict[str, str] = {
    "hi-IN": "Hindi (Devanagari script)",
    "bn-IN": "Bengali",
    "ta-IN": "Tamil",
    "te-IN": "Telugu",
    "kn-IN": "Kannada",
    "ml-IN": "Malayalam",
    "mr-IN": "Marathi",
    "gu-IN": "Gujarati",
    "pa-IN": "Punjabi (Gurmukhi script)",
    "od-IN": "Odia",
}

_NO_THINK = (
    "\n\nIMPORTANT: Output ONLY the final answer. "
    "Do NOT include <think>, reasoning traces, or any internal monologue."
)


def _lang_suffix(language: str | None) -> str:
    if not language or language == "en-IN":
        return ""
    name = _LANG_MAP.get(language, language)
    return f"\n\nRespond in {name}."


def build_tasks(symptom_text: str, language: str | None = None) -> list[Task]:
    ls = _lang_suffix(language)

    extraction_task = Task(
        description=(
            f"Patient description: \"{symptom_text}\"\n"
            "Extract every symptom as a short comma-separated list. "
            "No explanations, no extra text." + _NO_THINK
        ),
        expected_output="Comma-separated symptom list, e.g.: headache, fever, nausea",
        agent=extraction_agent,
    )

    safety_task = Task(
        description=(
            "Review the extracted symptoms. "
            "If any red-flag is present (chest pain, shortness of breath, stroke, "
            "seizure, unconscious, severe bleeding, heart attack) output: URGENCY: HIGH\n"
            "Otherwise output: URGENCY: PENDING" + _NO_THINK
        ),
        expected_output="URGENCY: HIGH or URGENCY: PENDING",
        agent=safety_agent,
        context=[extraction_task],
    )

    research_task = Task(
        description=(
            "Using the extracted symptoms, write a brief physiological summary "
            "covering body systems involved and likely mechanisms. "
            "No disease names. Max 150 words." + _NO_THINK
        ),
        expected_output="Short physiological research summary.",
        agent=researcher_agent,
        context=[extraction_task],
    )

    explanation_task = Task(
        description=(
            "Using the symptoms and research summary, write a warm 3-sentence "
            "plain-language explanation for the patient. "
            "No disease names. No medical advice." + ls + _NO_THINK
        ),
        expected_output="3-sentence empathetic explanation for the patient.",
        agent=explanation_agent,
        context=[extraction_task, research_task],
    )

    triage_task = Task(
        description=(
            "Based on symptoms and safety result, assign urgency. "
            "Output exactly one word: HIGH, MEDIUM, or LOW." + _NO_THINK
        ),
        expected_output="HIGH, MEDIUM, or LOW",
        agent=triage_agent,
        context=[extraction_task, safety_task, research_task],
    )

    prediction_task = Task(
        description=(
            "List 3-5 common possible conditions that could cause these symptoms, "
            "for educational purposes only. "
            "Return a simple comma-separated list." + _NO_THINK
        ),
        expected_output="Comma-separated list of possible conditions, e.g.: Viral infection, Tension headache",
        agent=prediction_agent,
        context=[extraction_task, explanation_task],
    )

    followup_task = Task(
        description=(
            "Based on urgency and symptoms, provide:\n"
            "1. Actionable next steps calibrated to urgency level\n"
            "2. A warm empathy message (2 sentences)\n"
            "Separate them with |||" + ls + _NO_THINK
        ),
        expected_output="<next steps> ||| <empathy message>",
        agent=followup_agent,
        context=[extraction_task, triage_task],
    )

    appointment_task = Task(
        description=(
            "Based on the full analysis, recommend:\n"
            "- specialist type (e.g. General Practitioner, Cardiologist)\n"
            "- appointment timing (e.g. Within 24 hours, Within 3-7 days)\n"
            "- 3 preparation tips for the appointment\n"
            "Return as JSON with keys: specialist, appointment_timing, preparation_tips" + _NO_THINK
        ),
        expected_output='{"specialist": "...", "appointment_timing": "...", "preparation_tips": ["...", "...", "..."]}',
        agent=appointment_agent,
        context=[extraction_task, triage_task, prediction_task, followup_task],
    )

    diagnosis_task = Task(
        description=(
            "Produce a clinician-only differential diagnosis report. "
            "Include up to 5 ranked conditions with ICD-10 codes and reasoning. "
            "This is NOT shown to the patient." + _NO_THINK
        ),
        expected_output="Structured differential diagnosis report for clinician review.",
        agent=diagnosis_agent,
        context=[extraction_task, research_task, triage_task],
    )

    return [
        extraction_task,
        safety_task,
        research_task,
        explanation_task,
        triage_task,
        prediction_task,
        followup_task,
        appointment_task,
        diagnosis_task,
    ]
