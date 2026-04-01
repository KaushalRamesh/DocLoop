import { NavLink } from "react-router-dom";
import { motion } from "framer-motion";
import { Activity, CalendarCheck, ClipboardList, Home } from "lucide-react";
import { ThemeToggle } from "./ThemeToggle";

const links = [
    { to: "/", label: "Home", icon: Home },
    { to: "/symptom-checker", label: "Checker", icon: Activity },
    { to: "/results", label: "Results", icon: ClipboardList },
    { to: "/appointments", label: "Appointments", icon: CalendarCheck },
];

export function Navigation() {
    return (
        <motion.header
            initial={{ y: -64, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            transition={{ duration: 0.4, ease: "easeOut" }}
            className="sticky top-0 z-50 border-b border-gray-200 dark:border-gray-700/60 bg-white/80 dark:bg-gray-900/80 backdrop-blur-md"
        >
            <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
                <NavLink to="/" className="flex items-center gap-2 no-underline group">
                    <motion.div whileHover={{ rotate: 20 }} transition={{ type: "spring", stiffness: 300 }}>
                        <Activity size={22} className="text-cyan-500" />
                    </motion.div>
                    <span className="font-bold text-lg text-gray-900 dark:text-white">
                        Doc<span className="text-cyan-500">Loop</span>
                    </span>
                </NavLink>

                <nav className="flex items-center gap-1" aria-label="Main navigation">
                    {links.map(({ to, label, icon: Icon }) => (
                        <NavLink
                            key={to}
                            to={to}
                            end={to === "/"}
                            className={({ isActive }) =>
                                `flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium transition-colors no-underline ${isActive
                                    ? "bg-cyan-50 dark:bg-cyan-950/50 text-cyan-600 dark:text-cyan-400"
                                    : "text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white hover:bg-gray-100 dark:hover:bg-gray-800"
                                }`
                            }
                        >
                            <Icon size={15} />
                            <span className="hidden sm:inline">{label}</span>
                        </NavLink>
                    ))}
                    <div className="ml-2">
                        <ThemeToggle />
                    </div>
                </nav>
            </div>
        </motion.header>
    );
}
