import { useState } from "react";
import { analyzeSymptoms, getApiErrorMessage } from "../api";
import type { AnalyzeResponse, LanguageCode } from "../types";

export function useAnalyze() {
  const [result, setResult] = useState<AnalyzeResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function runAnalysis(
    text: string,
    location?: string,
    patientName?: string,
    preferredDate?: string,
    language?: LanguageCode
  ): Promise<AnalyzeResponse | null> {
    setLoading(true);
    setError(null);
    try {
      const data = await analyzeSymptoms({ text, location, patient_name: patientName, preferred_date: preferredDate, language });
      setResult(data);
      return data;
    } catch (err) {
      setError(getApiErrorMessage(err, "An unexpected error occurred. Please try again."));
      setResult(null);
      return null;
    } finally {
      setLoading(false);
    }
  }

  function reset() {
    setResult(null);
    setError(null);
  }

  return { result, loading, error, runAnalysis, reset };
}
