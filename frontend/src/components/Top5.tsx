import type { AutoscanStatus, TopRow } from "../api/client";
import { alignColor, fmt, qualityColor } from "../lib/cn";
import { useUI } from "../stores/ui";

function changeMark(c?: string) {
  if (c === "NEW ENTRY") return { t: "NEW", cls: "text-ice" };
  if (c === "MOVED UP") return { t: "↑", cls: "text-bull" };
  if (c === "MOVED DOWN") return { t: "↓", cls: "text-bear" };
  if (c === "DROPPED OUT") return { t: "OUT", cls: "text-slate-500" };
  return { t: "—", cls: "text-slate-500" };
}

export function Top5({
  rows,
  status,
}: {
  rows?: TopRow[];
  status?: AutoscanStatus;
}) {
  const open = useUI((s) => s.openSymbol);
  const live = status?.market !== "MARKET CLOSED";
  return (
    <section className="panel overflow-hidden">
      <header className="flex items-center justify-between border-b border-line px-3 py-2">
        <div>
          <div className="text-[11px] uppercase tracking-[0.2em] text-gold">Top 5 live setups</div>
          <div className="text-[11px] text-slate-500">
            Ranked by explainable 0–100 score · {status?.universe} · {status?.timeframe}
          </div>
        </div>
        <span className={`chip ${live ? "bg-bull/15 text-bull" : "bg-white/5 text-slate-400"}`}>
          {live ? (status?.simulated ? "SIMULATED" : "LIVE") : "MARKET CLOSED"}
        </span>
      </header>

      <div className="hidden md:block">
        <table className="w-full text-left text-xs">
          <thead className="text-[10px] uppercase tracking-wider text-slate-500">
            <tr>
              {["#", "Symbol", "Price", "Score", "Comp", "Align", "RVOL", "PCR", "OI", "MTF", "Quality", ""].map((h) => (
                <th key={h} className="px-2 py-2 font-medium">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {(rows || []).map((r) => {
              const m = changeMark(r.change);
              return (
                <tr
                  key={r.symbol}
                  onClick={() => open(r.symbol)}
                  className="cursor-pointer border-t border-line/70 hover:bg-white/[0.03]"
                >
                  <td className="px-2 py-2 font-mono text-gold">
                    {r.rank} <span className={m.cls}>{m.t}</span>
                  </td>
                  <td className="px-2 py-2 font-mono">{r.symbol}</td>
                  <td className="px-2 py-2 font-mono">{fmt(r.price)}</td>
                  <td className="px-2 py-2 font-mono text-gold">{fmt(r.score, 0)}</td>
                  <td className="px-2 py-2 font-mono">{r.ema_compression != null ? `${fmt(r.ema_compression)}%` : "—"}</td>
                  <td className={`px-2 py-2 ${alignColor(r.ema_alignment)}`}>{r.ema_alignment}</td>
                  <td className="px-2 py-2 font-mono">{r.rvol != null ? `${fmt(r.rvol)}x` : "—"}</td>
                  <td className="px-2 py-2 font-mono">{r.pcr}</td>
                  <td className="px-2 py-2">{r.oi_structure}</td>
                  <td className={`px-2 py-2 ${alignColor(r.mtf)}`}>{r.mtf}</td>
                  <td className="px-2 py-2">
                    <span className={`chip ${qualityColor(r.quality)}`}>{r.quality}</span>
                  </td>
                  <td className="px-2 py-2 text-[10px] text-slate-500">{r.freshness}</td>
                </tr>
              );
            })}
            {(!rows || rows.length === 0) && (
              <tr>
                <td colSpan={12} className="px-3 py-6 text-center text-slate-500">
                  No setups currently match the default scanner. Waiting for next scan.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="grid gap-2 p-2 md:hidden">
        {(rows || []).map((r) => {
          const m = changeMark(r.change);
          return (
            <button
              key={r.symbol}
              onClick={() => open(r.symbol)}
              className="rounded-lg border border-line bg-ink-800 px-3 py-2 text-left"
            >
              <div className="flex items-center justify-between">
                <div className="font-mono text-gold">
                  #{r.rank} {r.symbol} <span className={m.cls}>{m.t}</span>
                </div>
                <span className={`chip ${qualityColor(r.quality)}`}>{r.quality}</span>
              </div>
              <div className="mt-1 flex flex-wrap gap-x-3 gap-y-1 font-mono text-[11px] text-slate-300">
                <span>Score {fmt(r.score, 0)}</span>
                <span>Comp {r.ema_compression != null ? `${fmt(r.ema_compression)}%` : "—"}</span>
                <span>RVOL {r.rvol != null ? `${fmt(r.rvol)}x` : "—"}</span>
                <span>PCR {r.pcr}</span>
              </div>
            </button>
          );
        })}
      </div>
    </section>
  );
}
