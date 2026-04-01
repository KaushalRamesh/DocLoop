import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { Button } from "../components/ui/Button";

export default function NotFound() {
    const navigate = useNavigate();
    return (
        <div className="min-h-screen bg-gray-50 dark:bg-gray-900 flex items-center justify-center px-6 transition-colors duration-300">
            <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="text-center">
                <p className="text-9xl font-extrabold text-cyan-500 mb-4 leading-none">404</p>
                <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">Page not found</h1>
                <p className="text-gray-500 dark:text-gray-400 mb-8">The page you're looking for doesn't exist.</p>
                <Button onClick={() => navigate("/")}>Go Home</Button>
            </motion.div>
        </div>
    );
}
