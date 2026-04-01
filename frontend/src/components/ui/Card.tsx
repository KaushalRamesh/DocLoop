import { motion } from "framer-motion";
import type { ReactNode } from "react";

interface Props {
    children: ReactNode;
    className?: string;
    hover?: boolean;
    delay?: number;
    onClick?: () => void;
}

export function Card({ children, className = "", hover = false, delay = 0, onClick }: Props) {
    return (
        <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35, delay }}
            whileHover={hover ? { y: -4, transition: { duration: 0.2 } } : undefined}
            onClick={onClick}
            className={`rounded-2xl border border-gray-200 dark:border-gray-700/60 bg-white dark:bg-gray-800 shadow-sm ${className}`}
        >
            {children}
        </motion.div>
    );
}
