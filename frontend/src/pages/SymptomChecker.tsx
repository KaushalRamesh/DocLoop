import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { Activity, AlertTriangle, Calendar, Mail, MapPin, Mic, User, X } from "lucide-react";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { Alert } from "../components/ui/Alert";
import { useAnalyze } from "../hooks/useAnalyze";
import { DEFAULT_LANGUAGE, SARVAM_LANGUAGE_OPTIONS } from "../languages";
import { calculateUrgency } from "../utils/urgencyCalculator";
import type { LanguageCode } from "../types";

const COMMON_SYMPTOMS = [
    "Fever", "Headache", "Fatigue", "Nausea", "Cough",
    "Body aches", "Loss of appetite", "Weakness", "Vomiting", "Dizziness",
];

export default function SymptomChecker() {
    const [selected, setSelected] = useState<string[]>([]);
    const [custom, setCustom] = useState("");
    const [location, setLocation] = useState("");
    const [patientName, setPatientName] = useState("");
    const [email, setEmail] = useState("");
    const [preferredDate, setPreferredDate] = useState(() => new Date().toISOString().slice(0, 10));
    const [language, setLanguage] = useState<LanguageCode>(DEFAULT_LANGUAGE);
    const [formError, setFormError] = useState("");

    const { loading, error, runAnalysis } = useAnalyze();
    const navigate = useNavigate();

    function toggleSymptom(s: string) {
        setSelected(prev => prev.includes(s) ? prev.filter(x => x !== s) : [...prev, s]);
    }

    function addCustom() {
        const t = custom.trim();
        if (t && !selected.includes(t)) { setSelected(prev => [...prev, t]); setCustom(""); }
    }

    async function onSubmit(e: FormEvent) {
        e.preventDefault();
        if (selected.length === 0) { setFormError("Please select or enter at least one symptom."); return; }
        if (!patientName.trim()) { setFormError("Patient name is required."); return; }
        if (!location.trim()) { setFormError("Location is required for nearby hospital search."); return; }
        setFormError("");

        const text = selected.join(", ");
        const result = await runAnalysis(text, location.trim(), patientName.trim(), preferredDate, language);
        if (result) {
            sessionStorage.setItem("docloop_result", JSON.stringify({
                result, patientName: patientName.trim(), preferredDate, language,
                email: email.trim(), symptomSummary: text.slice(0, 320),
            }));
            navigate("/results");
        }
    }

    const urgency = calculateUrgency(selected);

    const stagger = { animate: { transition: { staggerChildren: 0.04 } } };
    const pill = { initial: { opacity: 0, scale: 0.9 }, animate: { opacity: 1, scale: 1 } };

    return (
        <div className="min-h-screen bg-gray-50 dark:bg-gray-900 transition-colors duration-300 py-10">
            <div className="max-w-7xl mx-auto px-6">
                <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="mb-8">
                    <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">Symptom Checker</h1>
                    <p className="text-gray-500 dark:text-gray-400">Select your symptoms and provide details for an AI-powered educational assessment.</p>
                </motion.div>

                <div className="grid lg:grid-cols-3 gap-8">
                    <div className="lg:col-span-2 space-y-6">
                        <form onSubmit={onSubmit} className="space-y-6" noValidate>
                            {/* Symptom pills */}
                            <Card className="p-6">
                                <h2 className="font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
                                    <Activity size={16} className="text-cyan-500" /> Select Symptoms
                                </h2>
                                <motion.div variants={stagger} initial="initial" animate="animate" className="flex flex-wrap gap-2 mb-4">
                                    {COMMON_SYMPTOMS.map(s => (
                                        <motion.button
                                            key={s} variants={pill} type="button" whileTap={{ scale: 0.93 }}
                                            onClick={() => toggleSymptom(s)}
                                            className={`px-3 py-1.5 rounded-full text-sm font-medium border transition-all cursor-pointer ${selected.includes(s)
                                                    ? "bg-cyan-500 border-cyan-500 text-white shadow-sm shadow-cyan-500/30"
                                                    : "bg-white dark:bg-gray-700 border-gray-200 dark:border-gray-600 text-gray-700 dark:text-gray-300 hover:border-cyan-400 dark:hover:border-cyan-500"
                                                }`}
                                        >
                                            {s}
                                        </motion.button>
                                    ))}
                                </motion.div>

                                <div className="flex gap-2">
                                    <input
                                        value={custom}
                                        onChange={e => setCustom(e.target.value)}
                                        onKeyDown={e => e.key === "Enter" && (e.preventDefault(), addCustom())}
                                        placeholder="Add custom symptom and press Enter..."
                                        aria-label="Custom symptom input"
                                        className="flex-1 px-4 py-2.5 rounded-xl border border-gray-200 dark:border-gray-600 bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-400 dark:placeholder-gray-500 text-sm focus:outline-none focus:ring-2 focus:ring-cyan-500/40 focus:border-cyan-500 transition-colors"
                                    />
                                    <Button type="button" variant="secondary" size="sm" onClick={addCustom}>Add</Button>
                                </div>

                                <AnimatePresence>
                                    {selected.length > 0 && (
                                        <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} exit={{ opacity: 0, height: 0 }} className="mt-4 pt-4 border-t border-gray-100 dark:border-gray-700">
                                            <p className="text-xs text-gray-500 dark:text-gray-400 mb-2 font-medium">Selected ({selected.length}):</p>
                                            <div className="flex flex-wrap gap-2">
                                                {selected.map(s => (
                                                    <motion.span key={s} initial={{ opacity: 0, scale: 0.8 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0, scale: 0.8 }}
                                                        className="inline-flex items-center gap-1 px-3 py-1 rounded-full bg-cyan-50 dark:bg-cyan-950/40 text-cyan-700 dark:text-cyan-400 text-sm border border-cyan-200 dark:border-cyan-800">
                                                        {s}
                                                        <button type="button" onClick={() => toggleSymptom(s)} aria-label={`Remove ${s}`} className="hover:text-red-500 transition-colors cursor-pointer ml-0.5">
                                                            <X size={12} />
                                                        </button>
                                                    </motion.span>
                                                ))}
                                            </div>
                                            {urgency === "HIGH" && (
                                                <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="mt-3">
                                                    <Alert variant="error">High-risk symptoms detected — please seek immediate medical attention or call 112.</Alert>
                                                </motion.div>
                                            )}
                                        </motion.div>
                                    )}
                                </AnimatePresence>
                            </Card>

                            {/* Patient details */}
                            <Card className="p-6">
                                <h2 className="font-semibold text-gray-900 dark:text-white mb-4">Patient Details</h2>
                                <div className="grid sm:grid-cols-2 gap-4">
                                    {[
                                        { icon: User, label: "Patient Name *", value: patientName, set: setPatientName, placeholder: "Full name", type: "text", req: true },
                                        { icon: MapPin, label: "Location *", value: location, set: setLocation, placeholder: "City or locality", type: "text", req: true },
                                        { icon: Mail, label: "Email", value: email, set: setEmail, placeholder: "you@example.com", type: "email", req: false },
                                        { icon: Calendar, label: "Follow-up Date", value: preferredDate, set: setPreferredDate, placeholder: "", type: "date", req: false },
                                    ].map(({ icon: Icon, label, value, set, placeholder, type }) => (
                                        <div key={label}>
                                            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1.5">
                                                <Icon size={13} className="inline mr-1.5 text-cyan-500" />{label}
                                            </label>
                                            <input
                                                type={type} value={value} onChange={e => set(e.target.value)}
                                                placeholder={placeholder}
                                                min={type === "date" ? new Date().toISOString().slice(0, 10) : undefined}
                                                className="w-full px-4 py-2.5 rounded-xl border border-gray-200 dark:border-gray-600 bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-400 dark:placeholder-gray-500 text-sm focus:outline-none focus:ring-2 focus:ring-cyan-500/40 focus:border-cyan-500 transition-colors"
                                            />
                                        </div>
                                    ))}
                                    <div>
                                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1.5">
                                            <Mic size={13} className="inline mr-1.5 text-cyan-500" />Voice Language
                                        </label>
                                        <select value={language} onChange={e => setLanguage(e.target.value as LanguageCode)}
                                            className="w-full px-4 py-2.5 rounded-xl border border-gray-200 dark:border-gray-600 bg-white dark:bg-gray-700 text-gray-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-cyan-500/40 focus:border-cyan-500 transition-colors">
                                            {SARVAM_LANGUAGE_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
                                        </select>
                                    </div>
                                </div>
                            </Card>

                            <AnimatePresence>
                                {(formError || error) && (
                                    <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}>
                                        <Alert variant="error">{formError || error}</Alert>
                                    </motion.div>
                                )}
                            </AnimatePresence>

                            <Button type="submit" size="lg" disabled={loading} className="w-full">
                                {loading
                                    ? <motion.span animate={{ opacity: [1, 0.4, 1] }} transition={{ repeat: Infinity, duration: 1.2 }}>Analyzing with AI...</motion.span>
                                    : <><Activity size={18} /> Analyze Symptoms</>}
                            </Button>

                            <p className="text-xs text-center text-gray-400">This is not a medical diagnosis. Please consult a professional.</p>
                        </form>
                    </div>

                    {/* Sidebar */}
                    <div className="space-y-6">
                        <Card className="overflow-hidden">
                            <img src="https://images.unsplash.com/photo-1505751172876-fa1923c5c528?w=400&q=80" alt="Medical stethoscope healthcare" className="w-full h-40 object-cover" />
                            <div className="p-5">
                                <h3 className="font-semibold text-gray-900 dark:text-white mb-3">How It Works</h3>
                                {["Select your symptoms", "AI analyses with CrewAI pipeline", "Get urgency assessment", "Book with right specialist"].map((step, i) => (
                                    <div key={step} className="flex items-start gap-3 mb-3">
                                        <span className="w-6 h-6 rounded-full bg-cyan-500 text-white text-xs font-bold flex items-center justify-center shrink-0 mt-0.5">{i + 1}</span>
                                        <p className="text-sm text-gray-600 dark:text-gray-400">{step}</p>
                                    </div>
                                ))}
                            </div>
                        </Card>

                        <Alert variant="warning">
                            <p className="font-semibold mb-1">Important Notice</p>
                            <p className="text-xs leading-relaxed">This tool provides educational information only. For emergencies, call 112 immediately. Do not delay seeking professional medical care.</p>
                        </Alert>
                    </div>
                </div>
            </div>
        </div>
    );
}
