import { AnimatePresence, motion } from "framer-motion";
import { Moon, Sun } from "lucide-react";
import { useTheme } from "../contexts/ThemeContext";

export function ThemeToggle() {
    const { theme, toggle } = useTheme();
    return (
        <motion.button
            onClick={toggle}
            whileTap={{ scale: 0.85 }}
            aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
            className="relative w-9 h-9 rounded-xl flex items-center justify-center border border-gray-200 dark:border-gray-700 bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors cursor-pointer overflow-hidden"
        >
            <AnimatePresence mode="wait" initial={false}>
                <motion.span
                    key={theme}
                    initial={{ y: -20, opacity: 0, rotate: -90 }}
                    animate={{ y: 0, opacity: 1, rotate: 0 }}
                    exit={{ y: 20, opacity: 0, rotate: 90 }}
                    transition={{ duration: 0.2 }}
                    className="absolute flex items-center justify-center"
                >
                    {theme === "dark"
                        ? <Sun size={16} className="text-yellow-400" />
                        : <Moon size={16} className="text-blue-500" />}
                </motion.span>
            </AnimatePresence>
        </motion.button>
    );
}
