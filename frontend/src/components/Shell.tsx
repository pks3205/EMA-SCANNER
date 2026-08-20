import {
  Activity,
  Bell,
  Bookmark,
  Cog,
  Crosshair,
  Database,
  History,
  Radar,
} from "lucide-react";
import type { ReactNode } from "react";
import { useUI, type View } from "../stores/ui";
import { cn, lightDot } from "../lib/cn";
import type { StatusPayload } from "../api/client";

const NAV: { id: View; label: string; icon: typeof Radar }[] = [
  { id: "radar", label: "Radar", icon: Radar },
  { id: "scanner", label: "Scanner", icon: Crosshair },
  { id: "watch", label: "Watch", icon: Bookmark },
  { id: "alerts", label: "Alerts", icon: Bell },
  { id: "research", label: "Research", icon: Activity },
  { id: "replay", label: "Replay", icon: History },
  { id: "quality", label: "Quality", icon: Database },
  { id: "settings", label: "Settings", icon: Cog },
];

export function Shell({
  children,
  status,
}: {
  children: ReactNode;
  status?: StatusPayload;
}) {
  const view = useUI((s) => s.view);
  const setView = useUI((s) => s.setView);
  const online = useUI((s) => s.online);
  const a = status?.autoscan;
  const inds = status?.indicators || {};

  return (
    <div className="min-h-screen bg-ink-950 text-slate-100 scanlines">
      <aside className="fixed bottom-0 left-0 right-0 z-40 flex justify-around border-t border-line bg-ink-900/95 px-1 py-1 backdrop-blur lg:bottom-auto lg:right-auto lg:top-0 lg:h-full lg:w-52 lg:flex-col lg:justify-start lg:border-r lg:border-t-0 lg:px-3 lg:py-4">
        <div className="mb-6 hidden px-2 lg:block">
          <div className="text-[10px] uppercase tracking-[0.28em] text-gold">EMA OI</div>
          <div className="font-semibold tracking-[0.18em]">RADAR</div>
          <div className="mt-1 text-[10px] text-slate-500">Indian market structure</div>
        </div>
        {NAV.map((n) => {
          const Icon = n.icon;
          const active = view === n.id;
          const mobile = ["radar", "scanner", "watch", "alerts", "settings"].includes(n.id);
          return (
            <button
              key={n.id}
              onClick={() => setView(n.id)}
              className={cn(
                "flex flex-col items-center gap-0.5 rounded px-2 py-1 text-[10px] uppercase tracking-wide lg:mb-1 lg:flex-row lg:gap-2 lg:px-2 lg:py-2 lg:text-xs",
                active ? "text-gold lg:bg-white/5" : "text-slate-500",
                !mobile && "hidden lg:flex",
              )}
            >
              <Icon size={16} />
              {n.label}
            </button>
          );
        })}
      </aside>

      <header className="sticky top-0 z-30 border-b border-line bg-ink-900/90 backdrop-blur lg:pl-52">
        <div className="flex flex-wrap items-center justify-between gap-2 px-3 py-2">
          <div className="lg:hidden">
            <div className="text-[10px] uppercase tracking-[0.28em] text-gold">EMA OI RADAR</div>
          </div>
          <div className="flex flex-wrap items-center gap-3 font-mono text-[11px] text-slate-400">
            <span>{status?.clock?.slice(11, 19)} IST</span>
            <span className="uppercase text-gold">{a?.market || status?.phase}</span>
            <span>
              AUTO SCAN{" "}
              <b className={a?.auto_scan === "ON" ? "text-bull" : "text-slate-500"}>{a?.auto_scan || "—"}</b>
            </span>
            <span>
              Last {a?.last_scan ? a.last_scan.slice(11, 19) : "—"} · next {a?.countdown_s ?? "—"}s
            </span>
            <span>
              {a?.universe} {a?.scanned}/{a?.universe_size} · {a?.data}
            </span>
            <span className={a?.scanner === "Healthy" ? "text-bull" : a?.scanner === "Error" ? "text-bear" : "text-warn"}>
              {a?.scanner}
            </span>
            <span className={online ? "text-bull" : "text-bear"}>{online ? "ONLINE" : "OFFLINE"}</span>
          </div>
        </div>
        <div className="flex flex-wrap gap-3 border-t border-line/70 px-3 py-1 text-[10px] uppercase tracking-wider text-slate-500">
          {Object.entries(inds).map(([k, v]) => (
            <span key={k} className="inline-flex items-center gap-1">
              <i className={cn("inline-block h-1.5 w-1.5 rounded-full", lightDot(v.state))} />
              {v.label}
            </span>
          ))}
        </div>
      </header>

      <main className="safe-bottom px-3 py-3 lg:pl-56">{children}</main>
    </div>
  );
}
