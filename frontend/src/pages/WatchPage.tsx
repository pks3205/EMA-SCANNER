import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { endpoints } from "../api/client";
import { useUI } from "../stores/ui";

export function WatchPage() {
  const qc = useQueryClient();
  const open = useUI((s) => s.openSymbol);
  const { data } = useQuery({ queryKey: ["watch"], queryFn: endpoints.watchlists });
  const [q, setQ] = useState("");
  const [hits, setHits] = useState<any[]>([]);
  const lists = data?.items || [];
  const primary = lists[0];

  return (
    <div className="space-y-3">
      <h1 className="text-[11px] uppercase tracking-[0.22em] text-gold">Watchlists</h1>
      <div className="flex gap-2">
        <input
          value={q}
          onChange={async (e) => {
            setQ(e.target.value);
            if (e.target.value.length >= 1) {
              const r = await endpoints.symbols(e.target.value);
              setHits(r.items || []);
            } else setHits([]);
          }}
          placeholder="Search symbol"
          className="flex-1 rounded border border-line bg-ink-800 px-3 py-2 text-sm"
        />
        <button
          className="rounded border border-line px-3 text-xs"
          onClick={async () => {
            const name = prompt("Watchlist name");
            if (name) {
              await endpoints.createWatchlist(name);
              qc.invalidateQueries({ queryKey: ["watch"] });
            }
          }}
        >
          New list
        </button>
      </div>
      {hits.length > 0 && (
        <div className="panel divide-y divide-line">
          {hits.map((h) => (
            <button
              key={h.symbol}
              className="flex w-full items-center justify-between px-3 py-2 text-left text-sm"
              onClick={async () => {
                if (primary) await endpoints.addWatch(primary.id, h.symbol);
                qc.invalidateQueries({ queryKey: ["watch"] });
                setHits([]);
                setQ("");
              }}
            >
              <span className="font-mono">{h.symbol}</span>
              <span className="text-xs text-slate-500">{h.name}</span>
            </button>
          ))}
        </div>
      )}
      {lists.map((w: any) => (
        <section key={w.id} className="panel p-3">
          <div className="mb-2 text-sm">{w.name}</div>
          <div className="flex flex-wrap gap-2">
            {(w.symbols || []).map((s: string) => (
              <span key={s} className="inline-flex items-center gap-1 rounded bg-ink-800 px-2 py-1 font-mono text-xs">
                <button onClick={() => open(s)}>{s}</button>
                <button
                  className="text-bear"
                  onClick={async () => {
                    await endpoints.removeWatch(w.id, s);
                    qc.invalidateQueries({ queryKey: ["watch"] });
                  }}
                >
                  ×
                </button>
              </span>
            ))}
          </div>
        </section>
      ))}
    </div>
  );
}
