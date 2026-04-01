"""
agents.py — CrewAI agent definitions for the symptom checker pipeline.
"""

from __future__ import annotations

import os

from dotenv import load_dotenv
from crewai import Agent, LLM

load_dotenv()

SYSTEM_GUARDRAIL = (
    "You are part of an educational symptom checker. "
    "Never provide definitive diagnosis. "
    "Use plain language and include safety disclaimers. "
    "Do NOT output any internal reasoning, <think> tags, or chain-of-thought. "
    "Output ONLY the final answer."
)

# Provider-agnostic LLM — Sarvam preferred, CLAWBOT legacy fallback
sarvam_base  = os.environ.get("SARVAM_BASE_URL", "").rstrip("/")
sarvam_key   = os.environ.get("SARVAM_API_KEY", "")
sarvam_model = os.environ.get("SARVAM_MODEL", "sarvam-m")

full_url     = os.environ.get("CLAWBOT_URL", "")
legacy_base  = full_url.replace("/chat/completions", "").rstrip("/")

resolved_base  = sarvam_base or legacy_base or None
resolved_key   = sarvam_key or os.environ.get("CLAWBOT_KEY", "no-key")
resolved_model = sarvam_model or os.environ.get("CLAWBOT_MODEL", "sarvam-m")
max_tokens     = int(os.environ.get("CLAWBOT_MAX_TOKENS", "512"))

_llm = LLM(
    model=resolved_model,
    base_url=resolved_base,
    api_key=resolved_key,
    max_tokens=max_tokens,
    temperature=0.2,
)


def _agent(role: str, goal: str) -> Agent:
    return Agent(
        role=role,
        goal=goal,
        backstory=SYSTEM_GUARDRAIL,
        llm=_llm,
        verbose=False,
        allow_delegation=False,
        max_iter=1,           # single-shot — no ReAct retry loop
        max_retry_limit=0,    # no retries that re-inject system messages
    )


extraction_agent  = _agent("ExtractionAgent",       "Extract concise symptom entities from free text")
safety_agent      = _agent("SafetyAgent",            "Identify dangerous red flags and emergency risk")
researcher_agent  = _agent("ResearcherAgent",        "Summarise relevant physiology for the symptom set")
explanation_agent = _agent("ExplanationAgent",       "Explain likely physiology in non-technical language")
triage_agent      = _agent("TriageAgent",            "Assign urgency level HIGH, MEDIUM, or LOW with rationale")
prediction_agent  = _agent("PredictionAgent",        "Suggest common possible conditions for education")
followup_agent    = _agent("FollowUpAgent",          "Create practical next steps and an empathy message")
appointment_agent = _agent("AppointmentCoordinator", "Recommend specialist, timing, and preparation tips")
diagnosis_agent   = _agent("DiagnosisAgent",         "Produce a clinician-only differential diagnosis report")
