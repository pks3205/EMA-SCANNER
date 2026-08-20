import { useQuery } from "@tanstack/react-query";
import { endpoints } from "../api/client";

export function QualityPage() {
  const { data } = useQuery({ queryKey: ["quality"], queryFn: endpoints.quality, refetchInterval: 7000 });
  const q = data?.quality || {};
  const p = data?.provider || {};
  return (
    <div className="space-y-3">
      <h1 className="text-[11px] uppercase tracking-[0.22em] text-gold">Data quality</h1>
      <p className="text-xs text-slate-500">Stale data is never silently treated as live.</p>
      <div className="grid gap-2 md:grid-cols-2">
        {Object.entries({
          "OHLC freshness": q.ohlc_freshness,
          "OI freshness": q.oi_freshness,
          "Instrument master": q.instrument_master_freshness,
          "Last success": q.last_success,
          Symbols: q.symbols,
          "Missing candles": q.missing_candles,
          Provider: q.provider,
          "Rate limited": String(q.rate_limited),
          "Provider connected": String(p.connected),
          "Last provider error": p.last_error || "none",
        }).map(([k, v]) => (
          <div key={k} className="panel p-3 text-xs">
            <div className="text-slate-500">{k}</div>
            <div className="mt-1 font-mono text-slate-200">{String(v)}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
