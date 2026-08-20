import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { endpoints } from "../api/client";
import { AngelConnect } from "../components/AngelConnect";
import { AccessCard } from "../components/AccessCard";

export function SettingsPage() {
  const qc = useQueryClient();
  const { data } = useQuery({ queryKey: ["settings"], queryFn: endpoints.settings });
  const a = data?.autoscan || {};
  const [interval, setInterval] = useState<number | "">(a.interval || 30);
  const put = useMutation({
    mutationFn: (body: unknown) => endpoints.putSettings(body),
    onSuccess: () => qc.invalidateQueries(),
  });
  return (
    <div className="space-y-3">
      <h1 className="text-[11px] uppercase tracking-[0.22em] text-gold">Settings</h1>
      <AngelConnect />
      <AccessCard />
      <section className="panel space-y-3 p-3 text-sm">
        <label className="flex items-center justify-between">
          Auto scan
          <input
            type="checkbox"
            checked={a.auto_scan === "ON"}
            onChange={(e) => put.mutate({ auto_scan: e.target.checked })}
          />
        </label>
        <label className="flex items-center justify-between gap-3">
          Interval (min 15s)
          <input
            type="number"
            min={15}
            className="w-24 rounded bg-ink-800 px-2 py-1 font-mono"
            value={interval}
            onChange={(e) => setInterval(Number(e.target.value))}
            onBlur={() => put.mutate({ interval })}
          />
        </label>
        <label className="flex items-center justify-between">
          Universe
          <select
            className="rounded bg-ink-800 px-2 py-1"
            value={a.universe || "NIFTY500"}
            onChange={(e) => put.mutate({ universe: e.target.value })}
          >
            {["NIFTY50", "NIFTY100", "NIFTY500", "FNO"].map((u) => (
              <option key={u}>{u}</option>
            ))}
          </select>
        </label>
        <label className="flex items-center justify-between">
          Timeframe
          <select
            className="rounded bg-ink-800 px-2 py-1"
            value={a.timeframe || "5m"}
            onChange={(e) => put.mutate({ timeframe: e.target.value })}
          >
            {["5m", "15m", "30m", "1H", "1D"].map((u) => (
              <option key={u}>{u}</option>
            ))}
          </select>
        </label>
        <label className="flex items-center justify-between">
          Top N
          <input
            type="number"
            min={1}
            max={25}
            className="w-24 rounded bg-ink-800 px-2 py-1 font-mono"
            defaultValue={a.top_n || 5}
            onBlur={(e) => put.mutate({ top_n: Number(e.target.value) })}
          />
        </label>
      </section>
      <section className="panel p-3 text-xs text-slate-400">
        <div className="mb-2 uppercase tracking-wider text-slate-500">Provider</div>
        <div>Mode: {data?.provider}</div>
        <div>Angel One configured: {String(data?.angel_configured)}</div>
        <p className="mt-2">
          Credentials are never entered in the browser. Set ANGEL_* variables in the backend <span className="font-mono">.env</span>.
        </p>
        <div className="mt-3 uppercase tracking-wider text-slate-500">Score weights</div>
        <pre className="mt-1 font-mono text-[11px]">{JSON.stringify(data?.weights, null, 2)}</pre>
        <div className="mt-3 uppercase tracking-wider text-slate-500">Thresholds</div>
        <pre className="mt-1 font-mono text-[11px]">{JSON.stringify(data?.thresholds, null, 2)}</pre>
      </section>
    </div>
  );
}
