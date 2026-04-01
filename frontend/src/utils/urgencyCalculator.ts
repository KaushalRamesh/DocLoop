export type Urgency = "HIGH" | "MEDIUM" | "LOW";

const HIGH_RISK_KEYWORDS = [
    "chest pain", "difficulty breathing", "severe headache", "can't breathe",
    "cannot breathe", "shortness of breath", "unconscious", "stroke",
    "heart attack", "seizure", "cancer", "tumor", "malignancy",
];

const MEDIUM_RISK_KEYWORDS = [
    "fever", "vomiting", "dizziness", "fatigue", "weakness", "nausea",
    "body aches", "loss of appetite", "cough",
];

export function calculateUrgency(symptoms: string[]): Urgency {
    const text = symptoms.join(" ").toLowerCase();
    if (HIGH_RISK_KEYWORDS.some(k => text.includes(k))) return "HIGH";
    const mediumCount = MEDIUM_RISK_KEYWORDS.filter(k => text.includes(k)).length;
    if (symptoms.length >= 4 || mediumCount >= 3) return "MEDIUM";
    return "LOW";
}

export const URGENCY_CONFIG = {
    HIGH: {
        label: "HIGH",
        color: "text-red-600 dark:text-red-400",
        bg: "bg-red-50 dark:bg-red-950/30",
        border: "border-red-200 dark:border-red-800/60",
        badge: "bg-red-100 dark:bg-red-900/40 text-red-700 dark:text-red-300",
        dot: "bg-red-500",
    },
    MEDIUM: {
        label: "MEDIUM",
        color: "text-amber-600 dark:text-amber-400",
        bg: "bg-amber-50 dark:bg-amber-950/30",
        border: "border-amber-200 dark:border-amber-800/60",
        badge: "bg-amber-100 dark:bg-amber-900/40 text-amber-700 dark:text-amber-300",
        dot: "bg-amber-500",
    },
    LOW: {
        label: "LOW",
        color: "text-green-600 dark:text-green-400",
        bg: "bg-green-50 dark:bg-green-950/30",
        border: "border-green-200 dark:border-green-800/60",
        badge: "bg-green-100 dark:bg-green-900/40 text-green-700 dark:text-green-300",
        dot: "bg-green-500",
    },
} as const;
