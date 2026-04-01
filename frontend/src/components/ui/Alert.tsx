import type { ReactNode } from "react";
import { AlertTriangle, CheckCircle, Info, XCircle } from "lucide-react";

interface Props {
    children: ReactNode;
    variant?: "info" | "warning" | "error" | "success";
    className?: string;
}

const config = {
    info: { icon: Info, cls: "bg-blue-50 dark:bg-blue-950/30 border-blue-200 dark:border-blue-800/60 text-blue-800 dark:text-blue-300" },
    warning: { icon: AlertTriangle, cls: "bg-amber-50 dark:bg-amber-950/30 border-amber-200 dark:border-amber-800/60 text-amber-800 dark:text-amber-300" },
    error: { icon: XCircle, cls: "bg-red-50 dark:bg-red-950/30 border-red-200 dark:border-red-800/60 text-red-800 dark:text-red-300" },
    success: { icon: CheckCircle, cls: "bg-green-50 dark:bg-green-950/30 border-green-200 dark:border-green-800/60 text-green-800 dark:text-green-300" },
};

export function Alert({ children, variant = "info", className = "" }: Props) {
    const { icon: Icon, cls } = config[variant];
    return (
        <div className={`flex items-start gap-3 rounded-xl border px-4 py-3 text-sm ${cls} ${className}`}>
            <Icon size={16} className="shrink-0 mt-0.5" />
            <div>{children}</div>
        </div>
    );
}
