import type { ResultRow } from "../api/client";
import { alignColor, fmt, qualityColor } from "../lib/cn";
import { useUI } from "../stores/ui";

export function ResultsTable({ rows }: { rows?: ResultRow[] }) {
  const open = useUI((s) => s.openSymbol);
  return (
    <section className="panel overflow-hidden">
      <header className="border-b border-line px-3 py-2 text-[11px] uppercase tracking-[0.2em] text-slate-500">
        Scanner results
      </header>
      <div className="hidden overflow-x-auto lg:block">
        <table className="w-full min-w-[900px] text-left text-xs">
          <thead className="sticky top-0 bg-ink-850 text-[10px] uppercase tracking-wider text-slate-500">
            <tr>
              {[
                "Symbol",
                "Price",
                "EMA Comp",
                "Align",
                "RVOL",
                "PCR",
                "OI Structure",
                "MTF",
                "Zone",
                "Score",
                "Status",
                "Warnings",
              ].map((h) => (
                <th key={h} className="px-2 py-2 font-medium">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {(rows || []).map((r) => (
              <tr
                key={r.symbol}
                onClick={() => open(r.symbol)}
                className="cursor-pointer border-t border-line/70 hover:bg-white/[0.03]"
              >
                <td className="px-2 py-2 font-mono">
                  {r.symbol}
                  {!r.is_fno && <span className="ml-1 text-[10px] text-slate-500">cash</span>}
                </td>
                <td className="px-2 py-2 font-mono">{fmt(r.price)}</td>
                <td className="px-2 py-2 font-mono">
                  {r.ema_compression != null ? `${fmt(r.ema_compression)}%` : "—"}
                </td>
                <td className={`px-2 py-2 ${alignColor(r.ema_alignment)}`}>{r.ema_alignment}</td>
                <td className="px-2 py-2 font-mono">{r.rvol != null ? `${fmt(r.rvol)}x` : "—"}</td>
                <td className="px-2 py-2 font-mono">{r.pcr}</td>
                <td className="px-2 py-2">{r.oi_structure}</td>
                <td className={`px-2 py-2 ${alignColor(r.mtf)}`}>{r.mtf}</td>
                <td className="px-2 py-2 text-slate-400">{r.price_zone || "—"}</td>
                <td className="px-2 py-2 font-mono text-gold">{fmt(r.score, 0)}</td>
                <td className="px-2 py-2">
                  <span className={`chip ${qualityColor(r.quality)}`}>{r.quality}</span>
                </td>
                <td className="px-2 py-2 text-[10px] text-warn">{(r.warnings || []).slice(0, 2).join(" · ")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="grid gap-2 p-2 lg:hidden">
        {(rows || []).map((r) => (
          <button
            key={r.symbol}
            onClick={() => open(r.symbol)}
            className="rounded-lg border border-line bg-ink-800 px-3 py-2 text-left"
          >
            <div className="flex items-center justify-between">
              <span className="font-mono">{r.symbol}</span>
              <span className={`chip ${qualityColor(r.quality)}`}>{fmt(r.score, 0)} {r.quality}</span>
            </div>
            <div className="mt-1 flex flex-wrap gap-x-3 text-[11px] text-slate-400">
              <span>{fmt(r.price)}</span>
              <span className={alignColor(r.ema_alignment)}>{r.ema_alignment}</span>
              <span>RVOL {r.rvol != null ? fmt(r.rvol) : "—"}</span>
              <span>PCR {r.pcr}</span>
            </div>
          </button>
        ))}
        {(!rows || rows.length === 0) && (
          <div className="px-3 py-6 text-center text-sm text-slate-500">No matches for current scanner.</div>
        )}
      </div>
    </section>
  );
}
