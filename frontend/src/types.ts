export type Urgency = "HIGH" | "MEDIUM" | "LOW";
export type UrgencyLevel = Urgency;

export type LanguageCode =
  | "en-IN" | "hi-IN" | "bn-IN" | "ta-IN" | "te-IN"
  | "kn-IN" | "ml-IN" | "mr-IN" | "gu-IN" | "pa-IN" | "od-IN";

export interface Hospital {
  name: string;
  address: string;
  phone: string;
  website: string;
  maps_link: string;
  distance_km: number;
}

export interface ConditionScore {
  condition: string;
  score: number;
  key_indicators: string;
}

export interface AnalyzeRequest {
  text: string;
  location?: string;
  patient_name?: string;
  preferred_date?: string;
  language?: LanguageCode;
}

export interface AnalyzeResponse {
  symptoms: string[];
  explanation: string;
  urgency: Urgency;
  predictions: string[];
  condition_scores: ConditionScore[];
  action: string;
  empathy_message: string;
  specialist: string;
  appointment_timing: string;
  preparation_tips: string[];
  hospitals: Hospital[];
  clinical_differential_report?: string | null;
  disclaimer: string;
}

// aliases kept for VoiceCall / useAnalyze compatibility
export type SymptomInput = AnalyzeRequest;
export type SymptomOutput = AnalyzeResponse;

export interface AnalyzeState {
  data: AnalyzeResponse | null;
  loading: boolean;
  error: string | null;
}
