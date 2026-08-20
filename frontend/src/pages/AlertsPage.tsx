import { useQuery } from "@tanstack/react-query";
import { endpoints } from "../api/client";
import { useUI } from "../stores/ui";

export function AlertsPage() {
  const { data } = useQuery({ queryKey: ["alerts"], queryFn: endpoints.alerts, refetchInterval: 8000 });
  const open = useUI((s) => s.openSymbol);
  return (
    <div className="space-y-3">
      <h1 className="text-[11px] uppercase tracking-[0.22em] text-gold">Alerts</h1>
      <p className="text-xs text-slate-500">
        Browser channel active. Telegram adapter is architected but not required for local operation.
        Cooldown prevents spam.
      </p>
      <div className="space-y-2">
        {(data?.items || []).map((a: any) => (
          <button
            key={a.id}
            onClick={() => open(a.symbol)}
            className="panel w-full whitespace-pre-wrap p-3 text-left text-xs"
          >
            <div className="flex justify-between text-gold">
              <span>{a.title}</span>
              <span className="font-mono text-slate-500">{a.created_at?.slice(11, 19)}</span>
            </div>
            <div className="mt-1 text-slate-400">{a.body}</div>
          </button>
        ))}
        {(!data?.items || data.items.length === 0) && (
          <div className="text-sm text-slate-500">No alerts yet. Auto-scan will raise them when Top 5 changes.</div>
        )}
      </div>
    </div>
  );
}
