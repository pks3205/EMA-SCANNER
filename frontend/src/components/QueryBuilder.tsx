import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { endpoints } from "../api/client";

type Pred = { field: string; op: string; value: any; value_to?: any };

const FIELDS = [
  ["ema_compression", "EMA compression %"],
  ["ema_alignment", "EMA alignment"],
  ["ema_slope5", "EMA5 slope %"],
  ["rvol", "RVOL"],
  ["pcr", "PCR"],
  ["oi_structure", "OI structure"],
  ["price_vs_ema200", "Price vs EMA200"],
  ["liquidity", "Liquidity"],
  ["mtf", "MTF summary"],
  ["sector", "Sector"],
];

const OPS = ["lte", "gte", "eq", "between", "in", "lt", "gt"];

const emptyPred = (): Pred => ({ field: "ema_compression", op: "lte", value: 1 });

export function QueryBuilder() {
  const qc = useQueryClient();
  const presets = useQuery({ queryKey: ["presets"], queryFn: endpoints.presets });
  const saved = useQuery({ queryKey: ["scanners"], queryFn: endpoints.scanners });
  const [universe, setUniverse] = useState("NIFTY500");
  const [timeframe, setTimeframe] = useState("5m");
  const [combinator, setCombinator] = useState<"AND" | "OR">("AND");
  const [preds, setPreds] = useState<Pred[]>([
    { field: "ema_compression", op: "lte", value: 1 },
    { field: "rvol", op: "gte", value: 1.25 },
  ]);
  const [pcrMin, setPcrMin] = useState(1.0);
  const [pcrMax, setPcrMax] = useState(1.2);
  const [includeNonFno, setIncludeNonFno] = useState(true);
  const [mtfOn, setMtfOn] = useState(true);
  const [liqOn, setLiqOn] = useState(true);
  const [applyPcr, setApplyPcr] = useState(true);
  const [name, setName] = useState("Custom Scanner");
  const [runOut, setRunOut] = useState<any>(null);

  const query = {
    universe,
    timeframe,
    combinator,
    predicates: preds,
    include_non_fno: includeNonFno,
    mtf_confirmation: mtfOn,
    liquidity_filter: liqOn,
    apply_pcr: applyPcr,
    pcr_min: pcrMin,
    pcr_max: pcrMax,
    name,
  };

  const run = useMutation({
    mutationFn: () => endpoints.run({ query }),
    onSuccess: (d) => setRunOut(d),
  });
  const save = useMutation({
    mutationFn: () => endpoints.saveScanner({ name, description: name, query }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["scanners"] }),
  });

  const applyPreset = (p: any) => {
    setUniverse(p.universe);
    setTimeframe(p.timeframe);
    setCombinator(p.combinator || "AND");
    setPreds(p.predicates?.length ? p.predicates : [emptyPred()]);
    setIncludeNonFno(p.include_non_fno !== false);
    setMtfOn(!!p.mtf_confirmation);
    setLiqOn(!!p.liquidity_filter);
    setApplyPcr(p.apply_pcr !== false);
    setPcrMin(p.pcr_min ?? 1);
    setPcrMax(p.pcr_max ?? 1.2);
    setName(p.name || "Preset");
  };

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-2">
        {Object.entries(presets.data || {}).map(([k, v]) => (
          <button
            key={k}
            onClick={() => applyPreset(v)}
            className="rounded border border-line bg-ink-800 px-2 py-1 text-[11px] uppercase tracking-wide text-slate-300 hover:border-gold/40"
          >
            {k}
          </button>
        ))}
      </div>

      <div className="panel grid gap-3 p-3 md:grid-cols-4">
        <label className="text-xs">
          <span className="text-slate-500">Universe</span>
          <select
            className="mt-1 w-full rounded bg-ink-800 px-2 py-1"
            value={universe}
            onChange={(e) => setUniverse(e.target.value)}
          >
            {["NIFTY50", "NIFTY100", "NIFTY500", "FNO", "ALL"].map((u) => (
              <option key={u}>{u}</option>
            ))}
          </select>
        </label>
        <label className="text-xs">
          <span className="text-slate-500">Timeframe</span>
          <select
            className="mt-1 w-full rounded bg-ink-800 px-2 py-1"
            value={timeframe}
            onChange={(e) => setTimeframe(e.target.value)}
          >
            {["1m", "5m", "15m", "30m", "1H", "4H", "1D"].map((u) => (
              <option key={u}>{u}</option>
            ))}
          </select>
        </label>
        <label className="text-xs">
          <span className="text-slate-500">Combine</span>
          <select
            className="mt-1 w-full rounded bg-ink-800 px-2 py-1"
            value={combinator}
            onChange={(e) => setCombinator(e.target.value as "AND" | "OR")}
          >
            <option>AND</option>
            <option>OR</option>
          </select>
        </label>
        <label className="text-xs">
          <span className="text-slate-500">Name</span>
          <input
            className="mt-1 w-full rounded bg-ink-800 px-2 py-1"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        </label>
      </div>

      <div className="space-y-2">
        {preds.map((p, i) => (
          <div key={i} className="flex flex-wrap items-center gap-2 rounded border border-line bg-ink-850 p-2">
            <select
              className="rounded bg-ink-800 px-2 py-1 text-xs"
              value={p.field}
              onChange={(e) => {
                const n = [...preds];
                n[i] = { ...p, field: e.target.value };
                setPreds(n);
              }}
            >
              {FIELDS.map(([k, l]) => (
                <option key={k} value={k}>
                  {l}
                </option>
              ))}
            </select>
            <select
              className="rounded bg-ink-800 px-2 py-1 text-xs"
              value={p.op}
              onChange={(e) => {
                const n = [...preds];
                n[i] = { ...p, op: e.target.value };
                setPreds(n);
              }}
            >
              {OPS.map((o) => (
                <option key={o}>{o}</option>
              ))}
            </select>
            <input
              className="w-28 rounded bg-ink-800 px-2 py-1 font-mono text-xs"
              value={p.value ?? ""}
              onChange={(e) => {
                const n = [...preds];
                const raw = e.target.value;
                n[i] = { ...p, value: raw === "" ? "" : Number.isNaN(Number(raw)) ? raw : Number(raw) };
                setPreds(n);
              }}
            />
            {p.op === "between" && (
              <input
                className="w-28 rounded bg-ink-800 px-2 py-1 font-mono text-xs"
                value={p.value_to ?? ""}
                onChange={(e) => {
                  const n = [...preds];
                  n[i] = { ...p, value_to: Number(e.target.value) };
                  setPreds(n);
                }}
              />
            )}
            <button className="text-xs text-bear" onClick={() => setPreds(preds.filter((_, j) => j !== i))}>
              remove
            </button>
          </div>
        ))}
        <button className="text-xs text-gold" onClick={() => setPreds([...preds, emptyPred()])}>
          + condition
        </button>
      </div>

      <div className="flex flex-wrap items-center gap-4 text-xs">
        <label className="flex items-center gap-1">
          <input type="checkbox" checked={includeNonFno} onChange={(e) => setIncludeNonFno(e.target.checked)} />
          Include non-F&O
        </label>
        <label className="flex items-center gap-1">
          <input type="checkbox" checked={mtfOn} onChange={(e) => setMtfOn(e.target.checked)} />
          MTF confirmation
        </label>
        <label className="flex items-center gap-1">
          <input type="checkbox" checked={liqOn} onChange={(e) => setLiqOn(e.target.checked)} />
          Liquidity filter
        </label>
        <label className="flex items-center gap-1">
          <input type="checkbox" checked={applyPcr} onChange={(e) => setApplyPcr(e.target.checked)} />
          PCR AUTO
        </label>
        <label className="flex items-center gap-1">
          PCR
          <input
            type="number"
            step="0.01"
            className="w-16 rounded bg-ink-800 px-1 py-0.5 font-mono"
            value={pcrMin}
            onChange={(e) => setPcrMin(Number(e.target.value))}
          />
          –
          <input
            type="number"
            step="0.01"
            className="w-16 rounded bg-ink-800 px-1 py-0.5 font-mono"
            value={pcrMax}
            onChange={(e) => setPcrMax(Number(e.target.value))}
          />
        </label>
      </div>

      <div className="flex flex-wrap gap-2">
        <button
          onClick={() => {
            setPreds([
              { field: "ema_compression", op: "lte", value: 1 },
              { field: "rvol", op: "gte", value: 1.25 },
            ]);
            setPcrMin(1);
            setPcrMax(1.2);
            setUniverse("NIFTY500");
            setTimeframe("5m");
          }}
          className="rounded border border-line px-3 py-1.5 text-xs uppercase tracking-wider"
        >
          Reset
        </button>
        <button
          onClick={() => save.mutate()}
          className="rounded border border-gold/40 px-3 py-1.5 text-xs uppercase tracking-wider text-gold"
        >
          Save
        </button>
        <button
          onClick={() => run.mutate()}
          className="rounded bg-gold px-3 py-1.5 text-xs uppercase tracking-wider text-ink-950"
        >
          Scan
        </button>
      </div>

      {run.isError && <div className="text-sm text-bear">{(run.error as Error).message}</div>}
      {runOut && (
        <div className="text-xs text-slate-400">
          Matched {runOut.matched} / scanned {runOut.scanned} in {runOut.duration_ms} ms
          <div className="mt-2 grid gap-1">
            {(runOut.results || []).slice(0, 15).map((r: any) => (
              <div key={r.symbol} className="flex justify-between font-mono">
                <span>{r.symbol}</span>
                <span className="text-gold">{r.score?.total}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="panel p-3">
        <div className="mb-2 text-[11px] uppercase tracking-wider text-slate-500">Saved scanners</div>
        <div className="space-y-1 text-xs">
          {(saved.data?.items || []).map((s: any) => (
            <div key={s.id} className="flex items-center justify-between">
              <button className="text-left text-slate-200" onClick={() => applyPreset(s.query)}>
                {s.name} {s.is_default ? "(default)" : ""}
              </button>
              <div className="flex gap-2">
                <button
                  className="text-slate-500"
                  onClick={() => endpoints.duplicateScanner(s.id).then(() => qc.invalidateQueries({ queryKey: ["scanners"] }))}
                >
                  dup
                </button>
                {!s.is_default && (
                  <button
                    className="text-bear"
                    onClick={() => endpoints.deleteScanner(s.id).then(() => qc.invalidateQueries({ queryKey: ["scanners"] }))}
                  >
                    del
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
