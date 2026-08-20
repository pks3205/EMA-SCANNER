import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { X, BookmarkPlus } from "lucide-react";
import { endpoints } from "../api/client";
import { useUI } from "../stores/ui";
import { alignColor, fmt, qualityColor } from "../lib/cn";
import { CandleChart } from "./Chart";

const TFS = ["1m", "5m", "15m", "30m", "1H", "4H", "1D"];

export function StockDetail() {
  const symbol = useUI((s) => s.symbol);
  const tf = useUI((s) => s.timeframe);
  const setTf = useUI((s) => s.setTimeframe);
  const close = useUI((s) => s.closeSymbol);
  const qc = useQueryClient();
  const { data, isLoading, error } = useQuery({
    queryKey: ["symbol", symbol, tf],
    queryFn: () => endpoints.symbol(symbol!, tf),
    enabled: !!symbol,
  });
  const candles = useQuery({
    queryKey: ["candles", symbol, tf],
    queryFn: () => endpoints.candles(symbol!, tf),
    enabled: !!symbol,
  });
  const track = useMutation({
    mutationFn: () => endpoints.track(symbol!, tf),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["setups"] }),
  });

  if (!symbol) return null;
  const ema = data?.ema || {};
  const oi = data?.oi || {};
  const vol = data?.volume || {};
  const score = data?.score || {};
  const why = data?.why || {};

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/50" onClick={close}>
      <aside
        className="flex h-full w-full max-w-xl flex-col overflow-y-auto border-l border-line bg-ink-900"
        onClick={(e) => e.stopPropagation()}
      >
        <header className="sticky top-0 z-10 flex items-start justify-between gap-3 border-b border-line bg-ink-900/95 px-4 py-3 backdrop-blur">
          <div>
            <div className="flex items-center gap-2">
              <h2 className="font-mono text-lg tracking-wide">{symbol}</h2>
              <span className={`chip ${qualityColor(data?.quality)}`}>{data?.quality || "—"}</span>
              {!data?.is_fno && <span className="chip bg-white/5 text-slate-400">Non-F&O</span>}
            </div>
            <div className="text-xs text-slate-400">{data?.name}</div>
            <div className="mt-1 font-mono text-2xl text-gold">{fmt(data?.price)}</div>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => track.mutate()}
              className="inline-flex items-center gap-1 rounded border border-gold/40 px-2 py-1 text-[11px] uppercase tracking-wider text-gold"
            >
              <BookmarkPlus size={12} /> Track setup
            </button>
            <button onClick={close} className="rounded p-1 text-slate-400 hover:bg-white/5">
              <X size={16} />
            </button>
          </div>
        </header>

        <div className="flex flex-wrap gap-1 px-4 py-2">
          {TFS.map((t) => (
            <button
              key={t}
              onClick={() => setTf(t)}
              className={`rounded px-2 py-0.5 font-mono text-[11px] ${
                tf === t ? "bg-gold text-ink-950" : "bg-ink-800 text-slate-400"
              }`}
            >
              {t}
            </button>
          ))}
        </div>

        <div className="px-3">
          <CandleChart data={candles.data} />
          <div className="mt-1 flex flex-wrap gap-2 px-1 text-[10px] text-slate-500">
            <span className="text-[#d4b36a]">EMA5</span>
            <span className="text-[#7dc4ff]">EMA20</span>
            <span className="text-[#3ecf8e]">EMA50</span>
            <span className="text-[#c084fc]">EMA100</span>
            <span className="text-[#f07178]">EMA200</span>
          </div>
        </div>

        {isLoading && <div className="p-4 text-sm text-slate-400">Loading snapshot…</div>}
        {error && <div className="p-4 text-sm text-bear">{(error as Error).message}</div>}

        {data && (
          <div className="space-y-4 p-4">
            <section className="grid grid-cols-3 gap-2 text-center">
              <Metric label="Score" value={`${fmt(score.total, 0)}/100`} />
              <Metric label="Compression" value={ema.compression_pct != null ? `${fmt(ema.compression_pct)}%` : "—"} />
              <Metric label="RVOL" value={vol.rvol != null ? `${fmt(vol.rvol)}x` : "—"} />
            </section>

            <section className="panel p-3">
              <h3 className="mb-2 text-[11px] uppercase tracking-[0.16em] text-slate-500">EMA structure</h3>
              <div className="grid grid-cols-5 gap-2 font-mono text-xs">
                {[5, 20, 50, 100, 200].map((p) => (
                  <div key={p} className="rounded bg-ink-800 px-2 py-1">
                    <div className="text-[10px] text-slate-500">EMA{p}</div>
                    <div>{fmt(ema[`ema${p}` as "ema5"])}</div>
                  </div>
                ))}
              </div>
              <div className="mt-2 flex flex-wrap gap-3 text-xs">
                <span className={alignColor(ema.alignment)}>Alignment {ema.alignment}</span>
                <span className="text-slate-400">vs EMA200 {ema.price_vs_ema200}</span>
                <span className="text-slate-400">{ema.compression_bucket}</span>
              </div>
            </section>

            <section className="panel p-3">
              <h3 className="mb-2 text-[11px] uppercase tracking-[0.16em] text-slate-500">Volume / OI / PCR</h3>
              <div className="grid grid-cols-2 gap-2 text-xs">
                <div>RVOL {vol.rvol != null ? `${fmt(vol.rvol)}x` : "—"} ({vol.bucket})</div>
                <div>Volume state {vol.state}</div>
                <div>OI {data.is_fno ? oi.structure : "N/A — Non-F&O"}</div>
                <div>PCR {data.is_fno ? (oi.pcr != null ? fmt(oi.pcr) : "N/A") : "N/A — Non-F&O"}</div>
              </div>
              <p className="mt-2 text-[11px] text-slate-500">
                OI structure is a classification of price vs OI change, not a prediction.
              </p>
            </section>

            <section className="panel p-3">
              <h3 className="mb-2 text-[11px] uppercase tracking-[0.16em] text-slate-500">MTF / Zones / Regime</h3>
              <div className="flex flex-wrap gap-2 text-[11px]">
                {Object.entries(data.mtf?.frames || {}).map(([k, v]) => (
                  <span key={k} className={`chip bg-ink-800 ${alignColor(String(v))}`}>
                    {k} {String(v)}
                  </span>
                ))}
              </div>
              <div className="mt-2 text-xs text-slate-400">
                Zone: {data.zones?.primary || "—"}{" "}
                {(data.zones?.nearby || []).length ? `(nearby ${(data.zones.nearby || []).join(", ")})` : ""}
              </div>
              <div className="mt-1 text-xs text-slate-400">Regime {data.regime?.regime}</div>
            </section>

            <section className="panel p-3">
              <h3 className="mb-2 text-[11px] uppercase tracking-[0.16em] text-gold">Why this stock?</h3>
              <ul className="space-y-1 text-xs text-slate-200">
                {(why.facts || []).map((f: string) => (
                  <li key={f}>· {f}</li>
                ))}
              </ul>
              {(why.warnings || []).length > 0 && (
                <div className="mt-2 space-y-1 text-xs text-warn">
                  {(why.warnings || []).map((w: string) => (
                    <div key={w}>! {w}</div>
                  ))}
                </div>
              )}
              <div className="mt-3 space-y-1">
                {(score.components || []).map((c: any) => (
                  <div key={c.key} className="flex items-center justify-between font-mono text-[11px] text-slate-400">
                    <span>
                      +{fmt(c.points, 1)} {c.label}
                    </span>
                    <span className="max-w-[60%] truncate text-right text-slate-500">{c.reason}</span>
                  </div>
                ))}
              </div>
              <p className="mt-3 text-[11px] leading-relaxed text-slate-500">{why.disclaimer}</p>
            </section>
          </div>
        )}
      </aside>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="panel px-2 py-2">
      <div className="text-[10px] uppercase tracking-wider text-slate-500">{label}</div>
      <div className="font-mono text-sm text-slate-100">{value}</div>
    </div>
  );
}
