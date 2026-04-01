import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { Activity, ArrowRight, Brain, CalendarCheck, CheckCircle, Clock, Shield, Users } from "lucide-react";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";

const stagger = { animate: { transition: { staggerChildren: 0.1 } } };
const fadeUp = { initial: { opacity: 0, y: 24 }, animate: { opacity: 1, y: 0, transition: { duration: 0.4 } } };

const stats = [
    { icon: Users, value: "50K+", label: "Symptoms Analyzed" },
    { icon: CheckCircle, value: "98%", label: "Patient Satisfaction" },
    { icon: Clock, value: "24/7", label: "Available Support" },
];

const features = [
    { icon: Brain, title: "AI Symptom Analysis", desc: "Multi-agent CrewAI pipeline analyses your symptoms with clinical precision and urgency assessment.", color: "text-cyan-500", bg: "bg-cyan-50 dark:bg-cyan-950/40" },
    { icon: CalendarCheck, title: "Easy Appointment Booking", desc: "Book with the right specialist based on your triage results. Choose your preferred time slot instantly.", color: "text-blue-500", bg: "bg-blue-50 dark:bg-blue-950/40" },
    { icon: Shield, title: "Safety First", desc: "Automatic red-flag detection escalates serious conditions immediately. Your safety is our top priority.", color: "text-emerald-500", bg: "bg-emerald-50 dark:bg-emerald-950/40" },
];

export default function Home() {
    const navigate = useNavigate();
    return (
        <div className="min-h-screen bg-gray-50 dark:bg-gray-900 transition-colors duration-300">
            {/* Hero */}
            <section className="relative overflow-hidden bg-gradient-to-br from-cyan-50 via-white to-blue-50 dark:from-gray-900 dark:via-gray-900 dark:to-gray-800">
                <div className="absolute inset-0 pointer-events-none" style={{ background: "radial-gradient(ellipse at 80% 10%, rgba(6,182,212,0.12), transparent 60%)" }} />
                <div className="max-w-7xl mx-auto px-6 py-20 lg:py-28 grid lg:grid-cols-2 gap-12 items-center">
                    <motion.div variants={stagger} initial="initial" animate="animate">
                        <motion.div variants={fadeUp} className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-cyan-100 dark:bg-cyan-950/60 text-cyan-700 dark:text-cyan-400 text-xs font-semibold mb-6 border border-cyan-200 dark:border-cyan-800">
                            <Activity size={12} /> CrewAI + FastAPI Clinical Workflow
                        </motion.div>
                        <motion.h1 variants={fadeUp} className="text-5xl lg:text-6xl font-extrabold text-gray-900 dark:text-white leading-tight tracking-tight mb-6">
                            Your Health,{" "}
                            <span className="bg-gradient-to-r from-cyan-500 to-blue-600 bg-clip-text text-transparent">Simplified</span>
                        </motion.h1>
                        <motion.p variants={fadeUp} className="text-lg text-gray-600 dark:text-gray-400 mb-8 max-w-lg leading-relaxed">
                            Educational symptom analysis powered by a multi-agent AI pipeline. Get instant triage assessment and connect with the right specialist.
                        </motion.p>
                        <motion.div variants={fadeUp} className="flex gap-3 flex-wrap">
                            <Button size="lg" onClick={() => navigate("/symptom-checker")}>
                                Start Symptom Check <ArrowRight size={16} />
                            </Button>
                            <Button size="lg" variant="secondary" onClick={() => navigate("/appointments")}>
                                Book Appointment
                            </Button>
                        </motion.div>
                    </motion.div>

                    <motion.div initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 0.25, duration: 0.5 }}>
                        <img
                            src="https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?w=700&q=80"
                            alt="Doctor patient consultation"
                            className="rounded-3xl shadow-2xl w-full object-cover h-80 lg:h-96"
                        />
                    </motion.div>
                </div>
            </section>

            {/* Stats */}
            <section className="bg-white dark:bg-gray-800/50 border-y border-gray-200 dark:border-gray-700/60">
                <div className="max-w-7xl mx-auto px-6 py-10">
                    <motion.div initial="initial" whileInView="animate" viewport={{ once: true }} variants={stagger} className="grid grid-cols-3 gap-8">
                        {stats.map(({ icon: Icon, value, label }) => (
                            <motion.div key={label} variants={fadeUp} className="text-center">
                                <div className="inline-flex items-center justify-center w-10 h-10 rounded-xl bg-cyan-50 dark:bg-cyan-950/40 mb-3">
                                    <Icon size={20} className="text-cyan-500" />
                                </div>
                                <p className="text-3xl font-extrabold text-gray-900 dark:text-white">{value}</p>
                                <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">{label}</p>
                            </motion.div>
                        ))}
                    </motion.div>
                </div>
            </section>

            {/* Features */}
            <section className="max-w-7xl mx-auto px-6 py-20">
                <motion.div initial={{ opacity: 0, y: 20 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} className="text-center mb-12">
                    <h2 className="text-3xl font-bold text-gray-900 dark:text-white mb-3">Everything you need</h2>
                    <p className="text-gray-500 dark:text-gray-400 max-w-xl mx-auto">From symptom analysis to appointment booking, we've got your health journey covered.</p>
                </motion.div>
                <div className="grid lg:grid-cols-3 gap-6">
                    {features.map(({ icon: Icon, title, desc, color, bg }, i) => (
                        <Card key={title} hover delay={i * 0.1} className="p-6">
                            <div className={`w-12 h-12 rounded-2xl ${bg} flex items-center justify-center mb-4`}>
                                <Icon size={22} className={color} />
                            </div>
                            <h3 className="font-semibold text-gray-900 dark:text-white mb-2">{title}</h3>
                            <p className="text-sm text-gray-500 dark:text-gray-400 leading-relaxed">{desc}</p>
                        </Card>
                    ))}
                </div>
            </section>

            {/* CTA */}
            <section className="bg-gradient-to-r from-cyan-500 to-blue-600 py-16">
                <motion.div initial={{ opacity: 0, y: 20 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} className="max-w-3xl mx-auto px-6 text-center">
                    <h2 className="text-3xl font-bold text-white mb-4">Ready to check your symptoms?</h2>
                    <p className="text-cyan-100 mb-8 text-sm">Get an AI-powered educational assessment in minutes. Always consult a licensed clinician for medical advice.</p>
                    <Button size="lg" variant="secondary" onClick={() => navigate("/symptom-checker")} className="!bg-white !text-cyan-600 hover:!bg-cyan-50 border-0">
                        Get Started <ArrowRight size={16} />
                    </Button>
                </motion.div>
            </section>

            <footer className="bg-gray-100 dark:bg-gray-900 border-t border-gray-200 dark:border-gray-800 py-6 text-center">
                <p className="text-xs text-gray-400 max-w-2xl mx-auto px-6">
                    This is not a medical diagnosis. ClawBot Health is for educational purposes only. Please consult a qualified healthcare professional for medical concerns.
                </p>
            </footer>
        </div>
    );
}
