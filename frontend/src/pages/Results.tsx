import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from "recharts";
import { AlertTriangle, ArrowLeft, CalendarCheck, MapPin, Phone } from "lucide-react";
import { Card } from "../components/ui/Card";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Alert } from "../components/ui/Alert";
import VoiceCall from "../components/VoiceCall";
import { URGENCY_CONFIG } from "../utils/urgencyCalculator";
import type { AnalyzeResponse, LanguageCode } from "../types";

interface SessionData {
    result: AnalyzeResponse;
    patientName: string;
    preferredDate: string;
    language: LanguageCode;
    email: string;
    symptomSummary: string;
}

const MOCK_HOSPITALS = [
    { name: "St. Martha's Hospital", address: "Nrupathunga Rd, Bengaluru", phone: "+91 80 2227 7777", distance_km: 1.2, maps_link: "https://maps.google.com" },
    { name: "Sparsh Hospital", address: "Infantry Rd, Bengaluru", phone: "+91 80 4600 4600", distance_km: 2.8, maps_link: "https://maps.google.com" },
    { name: "Bhavatprabhu Hospitals", address: "Rajajinagar, Bengaluru", phone: "+91 80 2347 0000", distance_km: 4.1, maps_link: "https://maps.google.com" },
];

const MOCK_CONDITIONS: Record<string, { conditions: string[]; icd: { code: string; name: string; reasoning: string }[] }> = {
    HIGH: { conditions: ["Acute Coronary Syndrome", "Pulmonary Embolism", "Hypertensive Crisis"], icd: [{ code: "I21.9", name: "Acute myocardial infarction", reasoning: "High-risk symptom cluster" }, { code: "I26.9", name: "Pulmonary embolism", reasoning: "Breathing difficulty pattern" }] },
    MEDIUM: { conditions: ["Viral Syndrome", "Tension Headache", "Gastroenteritis", "Dehydration"], icd: [{ code: "J06.9", name: "Acute upper respiratory infection", reasoning: "Multiple moderate symptoms" }, { code: "G44.2", name: "Tension-type headache", reasoning: "Headache with fatigue" }] },
    LOW: { conditions: ["Common Cold", "Mild Viral Infection", "Fatigue Syndrome"], icd: [{ code: "J00", name: "Acute nasopharyngitis", reasoning: "Mild symptom presentation" }, { code: "R53.83", name: "Other fatigue", reasoning: "Low-risk symptom cluster" }] },
};

const BAR_COLOR = (score: number) => score >= 60 ? "#ef4444" : score >= 35 ? "#f59e0b" : "#22c55e";

const stagger = { animate: { transition: { staggerChildren: 0.08 } } };
const fadeUp = { initial: { opacity: 0, y: 16 }, animate: { opacity: 1, y: 0 } };

export default function Results() {
    const [data, setData] = useState<SessionData | null>(null);
    const navigate = useNavigate();

    useEffect(() => {
        const raw = sessionStorage.getItem("docloop_result");
        if (!raw) { navigate("/symptom-checker"); return; }
        try { setData(JSON.parse(raw)); } catch { navigate("/symptom-checker"); }
    }, [navigate]);

    if (!data) return null;

    const { result, patientName, preferredDate, language, email, symptomSummary } = data;
    const urgency = result.urgency as "HIGH" | "MEDIUM" | "LOW";
    const uc = URGENCY_CONFIG[urgency] ?? URGENCY_CONFIG.LOW;
    const mock = MOCK_CONDITIONS[urgency] ?? MOCK_CONDITIONS.LOW;
    const hospitals = result.hospitals?.length ? result.hospitals : MOCK_HOSPITALS;

    const chartData = result.condition_scores?.length
        ? result.condition_scores.map(cs => ({ name: cs.condition, score: cs.score }))
        : mock.conditions.map((c, i) => ({ name: c, score: Math.max(20, 72 - i * 14) }));

    return (
        <div className="min-h-screen bg-gray-50 dark:bg-gray-900 transition-colors duration-300 py-10">
            <div className="max-w-7xl mx-auto px-6">
                <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="mb-8 flex items-center gap-4">
                    <Button variant="ghost" size="sm" onClick={() => navigate("/symptom-checker")} className="gap-1.5">
                        <ArrowLeft size={15} /> Back
                    </Button>
                    <div>
                        <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Analysis Results</h1>
                        <p className="text-sm text-gray-500 dark:text-gray-400">Educational assessment — not a medical diagnosis</p>
                    </div>
                </motion.div>

                <div className="grid lg:grid-cols-3 gap-8">
                    {/* Main */}
                    <motion.div variants={stagger} initial="initial" animate="animate" className="lg:col-span-2 space-y-6">
                        {/* Urgency */}
                        <motion.div variants={fadeUp}>
                            <Card className={`p-6 ${uc.border} ${uc.bg}`}>
                                <div className="flex items-center justify-between flex-wrap gap-4">
                                    <div className="flex items-center gap-3">
                                        <AlertTriangle size={22} className={uc.color} />
                                        <div>
                                            <p className="text-xs text-gray-500 dark:text-gray-400 uppercase tracking-wider font-medium mb-1">Urgency Level</p>
                                            <Badge variant={urgency.toLowerCase() as "high" | "medium" | "low"} className="text-sm px-3 py-1">{urgency}</Badge>
                                        </div>
                                    </div>
                                    <p className="text-gray-700 dark:text-gray-300 text-sm max-w-md leading-relaxed">{result.explanation || "Based on your symptoms, an assessment has been generated."}</p>
                                </div>
                                {result.empathy_message && <p className="mt-3 text-sm text-gray-600 dark:text-gray-400 italic border-t border-gray-200 dark:border-gray-700 pt-3">{result.empathy_message}</p>}
                            </Card>
                        </motion.div>

                        {/* Symptoms + Conditions */}
                        <motion.div variants={fadeUp} className="grid sm:grid-cols-2 gap-6">
                            <Card className="p-6">
                                <h2 className="font-semibold text-gray-900 dark:text-white mb-4">Extracted Symptoms</h2>
                                <ul className="space-y-2">
                                    {(result.symptoms?.length ? result.symptoms : symptomSummary.split(", ")).map(s => (
                                        <li key={s} className="flex items-start gap-2 text-sm text-gray-700 dark:text-gray-300">
                                            <span className={`mt-2 w-1.5 h-1.5 rounded-full ${uc.dot} shrink-0`} />{s}
                                        </li>
                                    ))}
                                </ul>
                            </Card>
                            <Card className="p-6">
                                <h2 className="font-semibold text-gray-900 dark:text-white mb-4">Possible Conditions</h2>
                                <ul className="space-y-2">
                                    {(result.predictions?.length ? result.predictions : mock.conditions).map(p => (
                                        <li key={p} className="flex items-start gap-2 text-sm text-gray-700 dark:text-gray-300">
                                            <span className="mt-2 w-1.5 h-1.5 rounded-full bg-blue-500 shrink-0" />{p}
                                        </li>
                                    ))}
                                </ul>
                            </Card>
                        </motion.div>

                        {/* Chart */}
                        <motion.div variants={fadeUp}>
                            <Card className="p-6">
                                <h2 className="font-semibold text-gray-900 dark:text-white mb-1">Condition Likelihood Scores</h2>
                                <p className="text-xs text-gray-400 mb-5">Educational scores only — not a diagnosis.</p>
                                <ResponsiveContainer width="100%" height={Math.max(160, chartData.length * 40)}>
                                    <BarChart data={chartData} layout="vertical" margin={{ left: 8, right: 40 }}>
                                        <XAxis type="number" domain={[0, 100]} tick={{ fill: "#9ca3af", fontSize: 11 }} />
                                        <YAxis type="category" dataKey="name" width={180} tick={{ fill: "#6b7280", fontSize: 11 }} />
                                        <Tooltip
                                            contentStyle={{ background: "#1f2937", border: "1px solid #374151", borderRadius: 8, fontSize: 12 }}
                                            labelStyle={{ color: "#f9fafb", fontWeight: 600 }}
                                            formatter={(val) => [`${val ?? 0}%`, "Score"]}
                                        />
                                        <Bar dataKey="score" radius={[0, 6, 6, 0]}>
                                            {chartData.map((e, i) => <Cell key={i} fill={BAR_COLOR(e.score)} />)}
                                        </Bar>
                                    </BarChart>
                                </ResponsiveContainer>
                            </Card>
                        </motion.div>

                        {/* Next steps */}
                        <motion.div variants={fadeUp}>
                            <Card className="p-6">
                                <h2 className="font-semibold text-gray-900 dark:text-white mb-4">Recommended Next Steps</h2>
                                <p className="text-sm text-gray-700 dark:text-gray-300 mb-4 leading-relaxed">{result.action || "Please consult a healthcare professional for proper evaluation."}</p>
                                <div className="grid sm:grid-cols-2 gap-3 mb-4">
                                    <div className="rounded-xl bg-gray-50 dark:bg-gray-700/50 px-4 py-3">
                                        <p className="text-xs text-gray-400 mb-1">Recommended Specialist</p>
                                        <p className="font-semibold text-cyan-600 dark:text-cyan-400 text-sm">{result.specialist || "Primary Care Physician"}</p>
                                    </div>
                                    <div className="rounded-xl bg-gray-50 dark:bg-gray-700/50 px-4 py-3">
                                        <p className="text-xs text-gray-400 mb-1">Appointment Timing</p>
                                        <p className="font-semibold text-gray-900 dark:text-white text-sm">{result.appointment_timing || "Within 3–7 days"}</p>
                                    </div>
                                </div>
                                {result.preparation_tips?.length > 0 && (
                                    <ul className="space-y-1.5">
                                        {result.preparation_tips.map(tip => (
                                            <li key={tip} className="flex items-start gap-2 text-xs text-gray-500 dark:text-gray-400">
                                                <span className="mt-1.5 w-1 h-1 rounded-full bg-gray-400 shrink-0" />{tip}
                                            </li>
                                        ))}
                                    </ul>
                                )}
                            </Card>
                        </motion.div>

                        {/* Clinical differential */}
                        <motion.div variants={fadeUp}>
                            <Card className="p-6">
                                <h2 className="font-semibold text-gray-900 dark:text-white mb-4">
                                    Clinical Differential Diagnosis <span className="text-xs font-normal text-gray-400 ml-1">(Clinician Reference)</span>
                                </h2>
                                <div className="space-y-3">
                                    {(result.clinical_differential_report
                                        ? [{ code: "See report", name: "Full differential below", reasoning: result.clinical_differential_report }]
                                        : mock.icd
                                    ).map(item => (
                                        <div key={item.code} className="flex items-start gap-3 p-3 rounded-xl bg-gray-50 dark:bg-gray-700/50">
                                            <Badge variant="cyan" className="shrink-0 mt-0.5">{item.code}</Badge>
                                            <div>
                                                <p className="text-sm font-medium text-gray-900 dark:text-white">{item.name}</p>
                                                <p className="text-xs text-gray-500 dark:text-gray-400 mt-0.5">{item.reasoning}</p>
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            </Card>
                        </motion.div>

                        {/* Voice */}
                        <motion.div variants={fadeUp}>
                            <Card className="p-6">
                                <h2 className="font-semibold text-gray-900 dark:text-white mb-4">Live Voice Consultation</h2>
                                <VoiceCall patientName={patientName || "Patient"} urgency={result.urgency} symptomsummary={symptomSummary} preferredDate={preferredDate} sessionType="triage" email={email || undefined} language={language} />
                            </Card>
                        </motion.div>

                        <Alert variant="warning">This is not a medical diagnosis. Please consult a qualified healthcare professional for proper medical advice and treatment.</Alert>
                    </motion.div>

                    {/* Sidebar */}
                    <div className="space-y-6">
                        <Card className="p-6">
                            <h3 className="font-semibold text-gray-900 dark:text-white mb-4">Consultation Summary</h3>
                            <div className="space-y-3 text-sm mb-5">
                                {[
                                    { label: "Patient", value: patientName || "—" },
                                    { label: "Urgency", value: urgency, isUrgency: true },
                                    { label: "Specialist", value: result.specialist || "Primary Care" },
                                    { label: "Timing", value: result.appointment_timing || "Within 3–7 days" },
                                ].map(({ label, value, isUrgency }) => (
                                    <div key={label} className="flex justify-between items-center">
                                        <span className="text-gray-500 dark:text-gray-400">{label}</span>
                                        {isUrgency
                                            ? <Badge variant={urgency.toLowerCase() as "high" | "medium" | "low"}>{value}</Badge>
                                            : <span className="font-medium text-gray-900 dark:text-white text-right max-w-36 text-xs">{value}</span>}
                                    </div>
                                ))}
                            </div>
                            <Button className="w-full gap-2" onClick={() => navigate("/appointments", { state: { patientName, specialist: result.specialist, urgency } })}>
                                <CalendarCheck size={15} /> Book Appointment
                            </Button>
                        </Card>

                        <Card className="p-6">
                            <h3 className="font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
                                <MapPin size={15} className="text-cyan-500" /> Nearby Hospitals
                            </h3>
                            <div className="space-y-3">
                                {hospitals.map(h => (
                                    <div key={h.name} className="rounded-xl border border-gray-100 dark:border-gray-700 p-3">
                                        <p className="font-medium text-gray-900 dark:text-white text-sm">{h.name}</p>
                                        <p className="text-xs text-gray-500 dark:text-gray-400 mt-0.5">{h.address}</p>
                                        <div className="flex items-center gap-3 mt-1.5">
                                            <span className="text-xs text-cyan-600 dark:text-cyan-400 font-medium">{h.distance_km} km</span>
                                            <span className="flex items-center gap-1 text-xs text-gray-500 dark:text-gray-400"><Phone size={10} />{h.phone}</span>
                                        </div>
                                        <a href={h.maps_link} target="_blank" rel="noreferrer" className="text-xs text-cyan-500 hover:underline mt-1 inline-block">Open in Maps →</a>
                                    </div>
                                ))}
                            </div>
                        </Card>
                    </div>
                </div>
            </div>
        </div>
    );
}
