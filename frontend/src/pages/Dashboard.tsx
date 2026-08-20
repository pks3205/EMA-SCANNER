import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { endpoints } from "../api/client";
import { Top5 } from "../components/Top5";
import { ResultsTable } from "../components/ResultsTable";
import { AngelConnect } from "../components/AngelConnect";
import { AccessCard } from "../components/AccessCard";
import { alignColor, fmt } from "../lib/cn";

export function Dashboard() {
  const qc = useQueryClient();
  const status = useQuery({ queryKey: ["status"], queryFn: endpoints.status, refetchInterval: 5000 });
  const top = useQuery({ queryKey: ["top"], queryFn: endpoints.top, refetchInterval: 5000 });
  const results = useQuery({ queryKey: ["results"], queryFn: endpoints.results, refetchInterval: 8000 });
  const scan = useMutation({
    mutationFn: endpoints.scanNow,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["top"] });
      qc.invalidateQueries({ queryKey: ["results"] });
      qc.invalidateQueries({ queryKey: ["status"] });
    },
  });
  const a = status.data?.autoscan;
  const regime = status.data?.regime || {};

  return (
    <div className="space-y-3">
      <section className="panel flex flex-wrap items-center justify-between gap-3 p-3">
        <div>
          <div className="text-[11px] uppercase tracking-[0.2em] text-slate-500">Market regime</div>
          <div className="mt-1 flex flex-wrap gap-4 text-sm">
            <span>
              NIFTY <b className={alignColor(regime.nifty_trend)}>{regime.nifty_trend || "—"}</b>
            </span>
            <span>
              BANKNIFTY <b className={alignColor(regime.banknifty_trend)}>{regime.banknifty_trend || "—"}</b>
            </span>
            <span>
              VIX <b className="font-mono">{fmt(regime.vix)}</b> {regime.vix_regime}
            </span>
            <span>
              Breadth <b className="font-mono">{fmt(regime.breadth_pct, 0)}%</b>
            </span>
            <span>
              Regime <b>{regime.regime}</b>
            </span>
          </div>
          <div className="mt-1 text-[11px] text-slate-500">Contextual only — not a trade signal.</div>
        </div>
        <button
          onClick={() => scan.mutate()}
          disabled={scan.isPending}
          className="rounded bg-gold px-3 py-2 text-xs font-semibold uppercase tracking-wider text-ink-950 disabled:opacity-50"
        >
          {scan.isPending ? "Scanning…" : "Scan now"}
        </button>
      </section>

      {a?.error && (
        <div className="rounded border border-bear/40 bg-bear/10 px-3 py-2 text-sm text-bear">{a.error}</div>
      )}
      {a?.data === "Delayed" && (
        <div className="rounded border border-warn/40 bg-warn/10 px-3 py-2 text-sm text-warn">DATA UPDATE DELAYED</div>
      )}

      <div className="grid gap-3 lg:grid-cols-2">
        <AngelConnect />
        <AccessCard />
      </div>

      <Top5 rows={top.data?.top} status={a} />
      <ResultsTable rows={results.data?.results} />
    </div>
  );
}
