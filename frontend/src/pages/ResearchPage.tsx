import { useQuery } from "@tanstack/react-query";
import { endpoints } from "../api/client";
import { fmt } from "../lib/cn";
import { useUI } from "../stores/ui";

export function ResearchPage() {
  const setups = useQuery({ queryKey: ["setups"], queryFn: endpoints.setups });
  const stats = useQuery({ queryKey: ["stats"], queryFn: endpoints.stats });
  const open = useUI((s) => s.openSymbol);
  return (
    <div className="space-y-3">
      <h1 className="text-[11px] uppercase tracking-[0.22em] text-gold">Tracked setups / research</h1>
      <p className="text-xs text-slate-500">{stats.data?.disclaimer}</p>
      <section className="panel grid gap-3 p-3 md:grid-cols-3">
        {Object.entries(stats.data?.after || {}).map(([k, v]: any) => (
          <div key={k} className="rounded bg-ink-800 p-2 text-xs">
            <div className="text-slate-500">After {k}</div>
            <div className="font-mono">n={v.n} positive {fmt(v.positive_pct, 1)}%</div>
            <div className="text-slate-400">avg {fmt(v.average)} · med {fmt(v.median)}</div>
          </div>
        ))}
      </section>
      <div className="space-y-1">
        {(setups.data?.items || []).map((s: any) => (
          <button
            key={s.id}
            onClick={() => open(s.symbol)}
            className="panel flex w-full items-center justify-between px-3 py-2 text-left text-xs"
          >
            <span className="font-mono">
              {s.symbol} {s.timeframe}
            </span>
            <span>
              {fmt(s.entry_price)} · score {fmt(s.score, 0)} · {s.quality}
            </span>
          </button>
        ))}
      </div>
    </div>
  );
}
