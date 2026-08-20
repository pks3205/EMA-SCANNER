import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { endpoints } from "../api/client";
import { ResultsTable } from "../components/ResultsTable";

export function ReplayPage() {
  const [date, setDate] = useState("2026-08-20");
  const [time, setTime] = useState("14:30");
  const [universe, setUniverse] = useState("NIFTY50");
  const [timeframe, setTimeframe] = useState("5m");
  const run = useMutation({
    mutationFn: () => endpoints.replay({ date, time, universe, timeframe }),
  });
  const results = ((run.data as any)?.results || []).map((r: any) => ({
    symbol: r.symbol,
    name: r.name,
    price: r.price,
    change_pct: r.change_pct,
    ema_compression: r.ema?.compression_pct,
    ema_alignment: r.ema?.alignment,
    rvol: r.volume?.rvol,
    pcr: r.pcr_display,
    oi_structure: r.oi_display,
    mtf: r.mtf?.summary,
    price_zone: r.zones?.primary,
    score: r.score?.total,
    quality: r.quality,
    status: r.lifecycle,
    warnings: r.warnings,
    is_fno: r.is_fno,
    sector: r.sector,
    freshness: r.freshness,
  }));
  return (
    <div className="space-y-3">
      <h1 className="text-[11px] uppercase tracking-[0.22em] text-gold">Historical scanner / replay</h1>
      <p className="text-xs text-slate-500">
        Uses only bars with timestamp ≤ as-of. Labelled REPLAY — not live. Designed so future backtests can hook in.
      </p>
      <div className="flex flex-wrap gap-2 text-xs">
        <input className="rounded bg-ink-800 px-2 py-1" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
        <input className="rounded bg-ink-800 px-2 py-1" type="time" value={time} onChange={(e) => setTime(e.target.value)} />
        <select className="rounded bg-ink-800 px-2 py-1" value={universe} onChange={(e) => setUniverse(e.target.value)}>
          {["NIFTY50", "NIFTY100", "NIFTY500"].map((u) => (
            <option key={u}>{u}</option>
          ))}
        </select>
        <select className="rounded bg-ink-800 px-2 py-1" value={timeframe} onChange={(e) => setTimeframe(e.target.value)}>
          {["5m", "15m", "1D"].map((u) => (
            <option key={u}>{u}</option>
          ))}
        </select>
        <button className="rounded bg-gold px-3 py-1 text-ink-950" onClick={() => run.mutate()}>
          Replay
        </button>
      </div>
      {(run.data as any)?.label && (
        <div className="chip bg-warn/15 text-warn">{(run.data as any).label} — {(run.data as any).disclaimer}</div>
      )}
      <ResultsTable rows={results} />
    </div>
  );
}
