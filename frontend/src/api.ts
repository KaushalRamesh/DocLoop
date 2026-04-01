import axios from "axios";
import type { AnalyzeRequest, AnalyzeResponse, LanguageCode, UrgencyLevel } from "./types";

// In production VITE_BACKEND_URL points to the Render backend (e.g. https://clawbot-backend.onrender.com)
// In dev the vite proxy handles /api -> http://127.0.0.1:8000
const BACKEND = (import.meta.env.VITE_BACKEND_URL as string | undefined)?.replace(/\/$/, "") ?? "";

const client = axios.create({
  baseURL: BACKEND ? `${BACKEND}` : "/api",
  timeout: 120_000,
});

// ── Symptom analysis ──────────────────────────────────────────────────────

export async function analyzeSymptoms(payload: AnalyzeRequest): Promise<AnalyzeResponse> {
  const response = await client.post<AnalyzeResponse>("/analyze", payload);
  return response.data;
}

// ── Error helper ──────────────────────────────────────────────────────────

export function getApiErrorMessage(error: unknown, fallback: string): string {
  if (!axios.isAxiosError(error)) {
    return error instanceof Error ? error.message : fallback;
  }
  const detail = error.response?.data?.detail;
  if (typeof detail === "string" && detail.trim()) return detail.trim();
  if (Array.isArray(detail)) {
    const msg = detail
      .map((d: any) => (typeof d?.msg === "string" ? d.msg : ""))
      .filter(Boolean)
      .join("; ");
    if (msg) return msg;
  }
  if (error.response?.status === 429) return "Too many requests. Please wait a moment.";
  if (error.response?.status === 503) return "AI service temporarily unavailable.";
  return error.message || fallback;
}

// ── Voice session types ───────────────────────────────────────────────────

export interface VoiceSessionRequestPayload {
  patient_name: string;
  urgency: UrgencyLevel;
  symptoms_summary: string;
  preferred_date: string;
  session_type?: "triage" | "booking";
  language?: LanguageCode;
  email?: string;
}

export interface VoiceSessionResponsePayload {
  system_prompt: string;
  first_message: string;
  session_id: string;
}

export interface SessionResultPayload {
  session_id: string;
  transcript: Array<{ role: string; text: string }>;
  duration_seconds: number;
  urgency: UrgencyLevel;
  patient_name: string;
  session_type?: "triage" | "booking";
  language?: LanguageCode;
  completed: boolean;
  email?: string;
}

export interface SessionResultResponsePayload {
  status: "ok";
  message: string;
  session_id: string;
  email_confirmation?: string;
}

export interface SarvamReplyRequestPayload {
  session_id: string;
  user_message: string;
  language?: LanguageCode;
}

export interface SarvamReplyResponsePayload {
  session_id: string;
  assistant_message: string;
}

// ── Voice session API calls ───────────────────────────────────────────────

function voiceBase(): string {
  if (BACKEND) return `${BACKEND}/api/v1`;
  return import.meta.env.DEV ? "/api/api/v1" : "/api/v1";
}

function authHeaders(): Record<string, string> {
  const token = localStorage.getItem("careloop_jwt") || (import.meta.env.VITE_JWT_TOKEN as string);
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export async function startVoiceSession(
  payload: VoiceSessionRequestPayload
): Promise<VoiceSessionResponsePayload> {
  const res = await axios.post<VoiceSessionResponsePayload>(
    `${voiceBase()}/start-voice-session`,
    payload,
    { timeout: 20_000, headers: { "Content-Type": "application/json", ...authHeaders() } }
  );
  return res.data;
}

export async function submitVoiceSessionResult(
  payload: SessionResultPayload
): Promise<SessionResultResponsePayload> {
  const res = await axios.post<SessionResultResponsePayload>(
    `${voiceBase()}/session-result`,
    payload,
    { timeout: 20_000, headers: { "Content-Type": "application/json", ...authHeaders() } }
  );
  return res.data;
}

export async function getSarvamReply(
  payload: SarvamReplyRequestPayload
): Promise<SarvamReplyResponsePayload> {
  const res = await axios.post<SarvamReplyResponsePayload>(
    `${voiceBase()}/sarvam-reply`,
    payload,
    { timeout: 30_000, headers: { "Content-Type": "application/json", ...authHeaders() } }
  );
  return res.data;
}