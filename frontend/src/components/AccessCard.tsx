import { useQuery } from "@tanstack/react-query";
import { endpoints } from "../api/client";

export function AccessCard() {
  const access = useQuery({ queryKey: ["access"], queryFn: endpoints.access });
  const here = typeof window === "undefined" ? "" : window.location.origin;
  const d = access.data || {};
  const copy = (text: string) => navigator.clipboard?.writeText(text).catch(() => undefined);

  return (
    <section className="panel p-3">
      <div className="text-[11px] uppercase tracking-[0.2em] text-gold">App kahan hai?</div>
      <p className="mt-2 text-sm text-slate-200">
        App yahi browser mein khuli hai — alag Play Store APK nahi hai. Ye PWA dashboard hai.
      </p>

      <div className="mt-3 grid gap-3 md:grid-cols-2">
        <div className="rounded border border-line bg-ink-800 p-3">
          <div className="text-[10px] uppercase tracking-wider text-slate-500">Laptop</div>
          <div className="mt-1 font-mono text-sm text-gold break-all">{here || "http://localhost:5173"}</div>
          <button className="mt-2 text-[11px] text-ice" onClick={() => copy(here)}>
            Copy
          </button>
          <p className="mt-2 text-[11px] text-slate-500">
            Isi machine par Chrome/Edge mein ye URL kholo. Backend <span className="font-mono">:8000</span> par
            chal raha hona chahiye.
          </p>
        </div>
        <div className="rounded border border-line bg-ink-800 p-3">
          <div className="text-[10px] uppercase tracking-wider text-slate-500">Android / mobile (same Wi-Fi)</div>
          {(d.android || []).length === 0 && (
            <div className="mt-1 font-mono text-sm text-slate-400">http://LAPTOP-IP:5173</div>
          )}
          {(d.android || []).map((u: string) => (
            <div key={u} className="mt-1 flex items-center justify-between gap-2">
              <span className="font-mono text-sm text-gold break-all">{u}</span>
              <button className="text-[11px] text-ice" onClick={() => copy(u)}>
                Copy
              </button>
            </div>
          ))}
          <p className="mt-2 text-[11px] text-slate-500">
            Phone Chrome mein ye URL kholo. Menu → <b>Add to Home Screen</b> se app ki tarah install ho jaayegi.
            Phone se <span className="font-mono">localhost</span> mat kholna.
          </p>
        </div>
      </div>
    </section>
  );
}
