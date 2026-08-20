import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { endpoints } from "./api/client";
import { Shell } from "./components/Shell";
import { StockDetail } from "./components/StockDetail";
import { useLive } from "./hooks/useLive";
import { Dashboard } from "./pages/Dashboard";
import { ScannerPage } from "./pages/ScannerPage";
import { WatchPage } from "./pages/WatchPage";
import { AlertsPage } from "./pages/AlertsPage";
import { ResearchPage } from "./pages/ResearchPage";
import { ReplayPage } from "./pages/ReplayPage";
import { QualityPage } from "./pages/QualityPage";
import { SettingsPage } from "./pages/SettingsPage";
import { useUI } from "./stores/ui";

export default function App() {
  useLive();
  const view = useUI((s) => s.view);
  const status = useQuery({ queryKey: ["status"], queryFn: endpoints.status, refetchInterval: 5000 });
  return (
    <Shell status={status.data}>
      {view === "radar" && <Dashboard />}
      {view === "scanner" && <ScannerPage />}
      {view === "watch" && <WatchPage />}
      {view === "alerts" && <AlertsPage />}
      {view === "research" && <ResearchPage />}
      {view === "replay" && <ReplayPage />}
      {view === "quality" && <QualityPage />}
      {view === "settings" && <SettingsPage />}
      <StockDetail />
      <InstallHint />
      {status.isError && (
        <div className="fixed bottom-20 left-3 right-3 z-50 rounded border border-bear/40 bg-ink-900 p-3 text-sm text-bear lg:left-56">
          {(status.error as Error).message || "Angel One / market-data connection failed. Scanner results may be stale."}
        </div>
      )}
    </Shell>
  );
}

function InstallHint() {
  const [evt, setEvt] = useState<any>(null);
  const [hidden, setHidden] = useState(false);
  useEffect(() => {
    const h = (e: any) => {
      e.preventDefault();
      setEvt(e);
    };
    window.addEventListener("beforeinstallprompt", h);
    return () => window.removeEventListener("beforeinstallprompt", h);
  }, []);
  if (!evt || hidden) return null;
  return (
    <div className="fixed bottom-20 right-3 z-40 max-w-xs rounded border border-gold/40 bg-ink-900 p-3 text-xs shadow-panel lg:bottom-4">
      <div className="text-gold">Install EMA OI RADAR</div>
      <div className="mt-1 text-slate-400">Add to home screen on Android for the PWA shell.</div>
      <div className="mt-2 flex gap-2">
        <button
          className="rounded bg-gold px-2 py-1 text-ink-950"
          onClick={async () => {
            evt.prompt();
            setHidden(true);
          }}
        >
          Install
        </button>
        <button className="text-slate-500" onClick={() => setHidden(true)}>
          Later
        </button>
      </div>
    </div>
  );
}
