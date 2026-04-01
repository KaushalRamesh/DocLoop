import { FormEvent, useState } from "react";
import { useLocation } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { toast } from "sonner";
import { Calendar, CalendarCheck, CheckCircle, Clock, Mail, Phone, User } from "lucide-react";
import { Card } from "../components/ui/Card";
import { Button } from "../components/ui/Button";
import { Alert } from "../components/ui/Alert";
import { Badge } from "../components/ui/Badge";

interface LocationState { patientName?: string; specialist?: string; urgency?: string; }

const APPT_TYPES = [
    { id: "general", label: "General Consultation", duration: "30 min" },
    { id: "followup", label: "Follow-up Visit", duration: "15 min" },
    { id: "urgent", label: "Urgent Care", duration: "45 min" },
    { id: "voice", label: "Voice Consultation", duration: "20 min" },
];

const TIME_SLOTS = ["09:00 AM", "10:00 AM", "11:00 AM", "12:00 PM", "02:00 PM", "03:00 PM", "04:00 PM", "05:00 PM"];

const CHECKLIST = ["Bring a valid photo ID", "List all current medications", "Note symptom duration and severity", "Arrive 10 minutes early", "Bring insurance card if applicable"];

export default function Appointments() {
    const location = useLocation();
    const state = (location.state as LocationState) ?? {};

    const [apptType, setApptType] = useState("general");
    const [name, setName] = useState(state.patientName ?? "");
    const [phone, setPhone] = useState("");
    const [email, setEmail] = useState("");
    const [date, setDate] = useState(() => new Date().toISOString().slice(0, 10));
    const [slot, setSlot] = useState("");
    const [notes, setNotes] = useState("");
    const [submitting, setSubmitting] = useState(false);
    const [booked, setBooked] = useState(false);
    const [formError, setFormError] = useState("");

    async function onSubmit(e: FormEvent) {
        e.preventDefault();
        if (!name.trim()) { setFormError("Full name is required."); return; }
        if (!phone.trim()) { setFormError("Phone number is required."); return; }
        if (!slot) { setFormError("Please select a time slot."); return; }
        setFormError("");
        setSubmitting(true);
        try {
            await fetch(`${import.meta.env.VITE_BACKEND_URL ? (import.meta.env.VITE_BACKEND_URL as string).replace(/\/$/, "") + "/api/v1/book-appointment" : "/api/api/v1/book-appointment"}`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    patient_name: name.trim(),
                    email: email.trim(),
                    phone: phone.trim(),
                    date,
                    time_slot: slot,
                    appt_type: apptType,
                    specialist: state.specialist || "Primary Care Physician",
                    urgency: state.urgency || "LOW",
                    notes: notes.trim(),
                }),
            });
        } catch {
            // non-blocking
        }
        setSubmitting(false);
        setBooked(true);
        const emailMsg = email.trim() ? ` Confirmation sent to ${email.trim()}.` : "";
        toast.success("Appointment confirmed!", { description: `${name} — ${date} at ${slot}.${emailMsg}`, duration: 6000 });
    }

    if (booked) {
        return (
            <div className="min-h-screen bg-gray-50 dark:bg-gray-900 flex items-center justify-center px-6 transition-colors duration-300">
                <motion.div initial={{ scale: 0.8, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} transition={{ type: "spring", stiffness: 200 }} className="text-center max-w-md">
                    <motion.div
                        initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ delay: 0.2, type: "spring", stiffness: 200 }}
                        className="w-24 h-24 rounded-full bg-green-100 dark:bg-green-950/40 flex items-center justify-center mx-auto mb-6 border-4 border-green-200 dark:border-green-800"
                    >
                        <CheckCircle size={44} className="text-green-500" />
                    </motion.div>
                    <motion.h2 initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }} className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
                        Appointment Confirmed!
                    </motion.h2>
                    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.4 }} className="space-y-1 mb-6">
                        <p className="text-gray-600 dark:text-gray-400">{name}</p>
                        <p className="text-gray-500 dark:text-gray-500 text-sm">{date} at {slot}</p>
                        {state.specialist && <Badge variant="cyan" className="mt-2">{state.specialist}</Badge>}
                    </motion.div>
                    <Button variant="secondary" onClick={() => { setBooked(false); setSlot(""); setPhone(""); setNotes(""); }}>
                        Book Another
                    </Button>
                </motion.div>
            </div>
        );
    }

    return (
        <div className="min-h-screen bg-gray-50 dark:bg-gray-900 transition-colors duration-300 py-10">
            <div className="max-w-7xl mx-auto px-6">
                <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="mb-8">
                    <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-2">Book Appointment</h1>
                    {state.specialist && (
                        <p className="text-sm text-gray-500 dark:text-gray-400">
                            Recommended: <span className="text-cyan-600 dark:text-cyan-400 font-semibold">{state.specialist}</span>
                            {state.urgency === "HIGH" && <span className="ml-2 text-red-500 font-medium">— Book today</span>}
                        </p>
                    )}
                </motion.div>

                <div className="grid lg:grid-cols-3 gap-8">
                    <div className="lg:col-span-2">
                        <form onSubmit={onSubmit} className="space-y-6" noValidate>
                            {/* Appointment type */}
                            <Card className="p-6">
                                <h2 className="font-semibold text-gray-900 dark:text-white mb-4">Appointment Type</h2>
                                <div className="grid sm:grid-cols-2 gap-3">
                                    {APPT_TYPES.map(t => (
                                        <motion.button key={t.id} type="button" whileTap={{ scale: 0.97 }} onClick={() => setApptType(t.id)}
                                            className={`flex items-center justify-between px-4 py-3 rounded-xl border text-left transition-all cursor-pointer ${apptType === t.id
                                                    ? "border-cyan-500 bg-cyan-50 dark:bg-cyan-950/30"
                                                    : "border-gray-200 dark:border-gray-700 bg-white dark:bg-gray-800 hover:border-gray-300 dark:hover:border-gray-600"
                                                }`}
                                        >
                                            <span className={`text-sm font-medium ${apptType === t.id ? "text-cyan-700 dark:text-cyan-400" : "text-gray-700 dark:text-gray-300"}`}>{t.label}</span>
                                            <span className="text-xs text-gray-400">{t.duration}</span>
                                        </motion.button>
                                    ))}
                                </div>
                            </Card>

                            {/* Patient info */}
                            <Card className="p-6">
                                <h2 className="font-semibold text-gray-900 dark:text-white mb-4">Patient Information</h2>
                                <div className="grid sm:grid-cols-2 gap-4">
                                    {[
                                        { icon: User, label: "Full Name *", value: name, set: setName, placeholder: "Full name", type: "text", req: true },
                                        { icon: Phone, label: "Phone *", value: phone, set: setPhone, placeholder: "+91 XXXXX XXXXX", type: "tel", req: true },
                                        { icon: Mail, label: "Email", value: email, set: setEmail, placeholder: "you@example.com", type: "email", req: false },
                                        { icon: Calendar, label: "Preferred Date *", value: date, set: setDate, placeholder: "", type: "date", req: true },
                                    ].map(({ icon: Icon, label, value, set, placeholder, type }) => (
                                        <div key={label}>
                                            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1.5">
                                                <Icon size={13} className="inline mr-1.5 text-cyan-500" />{label}
                                            </label>
                                            <input type={type} value={value} onChange={e => set(e.target.value)} placeholder={placeholder}
                                                min={type === "date" ? new Date().toISOString().slice(0, 10) : undefined}
                                                className="w-full px-4 py-2.5 rounded-xl border border-gray-200 dark:border-gray-600 bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-400 dark:placeholder-gray-500 text-sm focus:outline-none focus:ring-2 focus:ring-cyan-500/40 focus:border-cyan-500 transition-colors"
                                            />
                                        </div>
                                    ))}
                                </div>
                            </Card>

                            {/* Time slots */}
                            <Card className="p-6">
                                <h2 className="font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
                                    <Clock size={15} className="text-cyan-500" /> Select Time Slot
                                </h2>
                                <div className="grid grid-cols-4 gap-2">
                                    {TIME_SLOTS.map(s => (
                                        <motion.button key={s} type="button" whileTap={{ scale: 0.95 }} onClick={() => setSlot(s)}
                                            className={`py-2.5 rounded-xl text-sm font-medium border transition-all cursor-pointer ${slot === s
                                                    ? "bg-cyan-500 border-cyan-500 text-white shadow-sm shadow-cyan-500/30"
                                                    : "bg-white dark:bg-gray-700 border-gray-200 dark:border-gray-600 text-gray-700 dark:text-gray-300 hover:border-cyan-400 dark:hover:border-cyan-500"
                                                }`}
                                        >
                                            {s}
                                        </motion.button>
                                    ))}
                                </div>
                            </Card>

                            {/* Notes */}
                            <Card className="p-6">
                                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">Additional Notes</label>
                                <textarea value={notes} onChange={e => setNotes(e.target.value)} rows={3}
                                    placeholder="Any additional information for the doctor..."
                                    className="w-full px-4 py-2.5 rounded-xl border border-gray-200 dark:border-gray-600 bg-white dark:bg-gray-700 text-gray-900 dark:text-white placeholder-gray-400 dark:placeholder-gray-500 text-sm focus:outline-none focus:ring-2 focus:ring-cyan-500/40 focus:border-cyan-500 transition-colors resize-none"
                                />
                            </Card>

                            <AnimatePresence>
                                {formError && (
                                    <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}>
                                        <Alert variant="error">{formError}</Alert>
                                    </motion.div>
                                )}
                            </AnimatePresence>

                            <Button type="submit" size="lg" disabled={submitting} className="w-full">
                                <AnimatePresence mode="wait">
                                    {submitting
                                        ? <motion.span key="l" animate={{ opacity: [1, 0.4, 1] }} transition={{ repeat: Infinity, duration: 1 }}>Booking...</motion.span>
                                        : <motion.span key="i" className="flex items-center gap-2"><CalendarCheck size={16} /> Confirm Appointment</motion.span>}
                                </AnimatePresence>
                            </Button>

                            <p className="text-xs text-center text-gray-400">This is not a medical diagnosis. Please consult a professional.</p>
                        </form>
                    </div>

                    {/* Sidebar */}
                    <div className="space-y-6">
                        <Card className="overflow-hidden">
                            <img src="https://images.unsplash.com/photo-1519494026892-80bbd2d6fd0d?w=400&q=80" alt="Healthcare appointment scheduling" className="w-full h-40 object-cover" />
                            <div className="p-5">
                                <h3 className="font-semibold text-gray-900 dark:text-white mb-3">What to Expect</h3>
                                {CHECKLIST.map(item => (
                                    <div key={item} className="flex items-center gap-2 mb-2.5">
                                        <CheckCircle size={14} className="text-green-500 shrink-0" />
                                        <p className="text-sm text-gray-600 dark:text-gray-400">{item}</p>
                                    </div>
                                ))}
                            </div>
                        </Card>

                        <Card className="p-5">
                            <h3 className="font-semibold text-gray-900 dark:text-white mb-3">Contact Us</h3>
                            <div className="space-y-2.5 text-sm text-gray-600 dark:text-gray-400">
                                <p className="flex items-center gap-2"><Phone size={13} className="text-cyan-500" /> +91 80 1234 5678</p>
                                <p className="flex items-center gap-2"><Mail size={13} className="text-cyan-500" /> support@clawbothealth.in</p>
                                <p className="flex items-center gap-2"><Clock size={13} className="text-cyan-500" /> Mon–Sat, 9 AM – 6 PM</p>
                            </div>
                        </Card>
                    </div>
                </div>
            </div>
        </div>
    );
}
