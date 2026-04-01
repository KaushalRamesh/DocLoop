import { Toaster } from "sonner";
import { Navigation } from "./components/Navigation";
import AppRoutes from "./routes";

export default function App() {
  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900 transition-colors duration-300">
      <Navigation />
      <main>
        <AppRoutes />
      </main>
      <Toaster position="bottom-right" richColors />
    </div>
  );
}
