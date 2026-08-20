import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { endpoints } from "../api/client";

const empty = { api_key: "", client_code: "", pin: "", totp_secret: "" };

export function AngelConnect() {
  const qc = useQueryClient();
  const broker = useQuery({ queryKey: ["broker"], queryFn: endpoints.broker, refetchInterval: 8000 });
  const [form, setForm] = useState(empty);
  const [persist, setPersist] = useState(true);
  const [msg, setMsg] = useState<string | null>(null);

  const connect = useMutation({
    mutationFn: (body: unknown) => endpoints.brokerConnect(body),
    onSuccess: (d: any) => {
      setMsg(d.message || (d.ok ? "Connected" : "Failed"));
      if (d.ok) setForm(empty);
      qc.invalidateQueries({ queryKey: ["broker"] });
      qc.invalidateQueries({ queryKey: ["status"] });
      qc.invalidateQueries({ queryKey: ["settings"] });
    },
    onError: (e: Error) => setMsg(e.message),
  });

  const disconnect = useMutation({
    mutationFn: endpoints.brokerDisconnect,
    onSuccess: (d: any) => {
      setMsg(d.message);
      qc.invalidateQueries();
    },
  });

  const forget = useMutation({
    mutationFn: endpoints.brokerForget,
    onSuccess: (d: any) => {
      setMsg(d.message);
      setForm(empty);
      qc.invalidateQueries();
    },
  });

  const b = broker.data || {};
  const connected = !!b.connected;
  const field = (key: keyof typeof empty, label: string, extra?: string) => (
    <label className="block text-xs">
      <span className="text-slate-500">{label}</span>
      <input
        type={key === "client_code" ? "text" : "password"}
        autoComplete="off"
        autoCorrect="off"
        spellCheck={false}
        value={form[key]}
        placeholder={extra}
        onChange={(e) => setForm({ ...form, [key]: e.target.value })}
        className="mt-1 w-full rounded border border-line bg-ink-800 px-2 py-1.5 font-mono text-sm"
      />
    </label>
  );

  return (
    <section className="panel p-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <div className="text-[11px] uppercase tracking-[0.2em] text-gold">Angel One SmartAPI</div>
          <div className="mt-1 text-sm">
            {connected ? (
              <span className="text-bull">Connected{b.client_code_masked ? ` · ${b.client_code_masked}` : ""}</span>
            ) : (
              <span className="text-slate-400">Not connected · scanner is on Mock data</span>
            )}
          </div>
        </div>
        <span className={`chip ${connected ? "bg-bull/15 text-bull" : "bg-white/5 text-slate-400"}`}>
          {connected ? "BROKER LIVE" : "MOCK"}
        </span>
      </div>

      <p className="mt-2 text-[11px] leading-relaxed text-slate-500">
        Details yahi form mein daalo aur <b className="text-slate-300">Connect</b> dabaao. API key, PIN, TOTP
        secret browser / localStorage mein save nahi hote — sirf is laptop ke backend par rehte hain. JWT
        aur feed token kabhi UI ko nahi bheje jaate.
      </p>

      {!connected && (
        <div className="mt-3 grid gap-2 md:grid-cols-2">
          {field("api_key", "API Key", "SmartAPI app API key")}
          {field("client_code", "Client code", "Angel client ID")}
          {field("pin", "PIN", "4-digit PIN")}
          {field("totp_secret", "TOTP secret", "Authenticator QR secret, not the 6-digit code")}
        </div>
      )}

      <label className="mt-3 flex items-center gap-2 text-xs text-slate-400">
        <input type="checkbox" checked={persist} onChange={(e) => setPersist(e.target.checked)} />
        Is laptop par save rakho (gitignored file, 0600) taaki restart ke baad Connect with saved chal sake
      </label>

      <div className="mt-3 flex flex-wrap gap-2">
        {!connected && (
          <button
            disabled={connect.isPending}
            onClick={() =>
              connect.mutate({
                ...form,
                persist,
                use_saved: false,
              })
            }
            className="rounded bg-gold px-3 py-1.5 text-xs font-semibold uppercase tracking-wider text-ink-950 disabled:opacity-50"
          >
            {connect.isPending ? "Connecting…" : "Connect"}
          </button>
        )}
        {!connected && b.has_saved && (
          <button
            disabled={connect.isPending}
            onClick={() => connect.mutate({ use_saved: true, persist })}
            className="rounded border border-gold/40 px-3 py-1.5 text-xs uppercase tracking-wider text-gold disabled:opacity-50"
          >
            Connect with saved
          </button>
        )}
        {connected && (
          <button
            onClick={() => disconnect.mutate()}
            className="rounded border border-line px-3 py-1.5 text-xs uppercase tracking-wider"
          >
            Disconnect
          </button>
        )}
        {b.has_saved && (
          <button onClick={() => forget.mutate()} className="text-xs text-bear">
            Forget saved details
          </button>
        )}
      </div>

      {msg && <div className={`mt-2 text-xs ${connected ? "text-bull" : "text-slate-400"}`}>{msg}</div>}
      {b.last_error && !connected && <div className="mt-1 text-xs text-bear">{b.last_error}</div>}

      <ol className="mt-3 list-decimal space-y-1 pl-4 text-[11px] text-slate-500">
        <li>
          <a className="text-ice underline" href="https://smartapi.angelone.in" target="_blank" rel="noreferrer">
            smartapi.angelone.in
          </a>{" "}
          par app banao → API key copy karo
        </li>
        <li>Client code = Angel One client ID</li>
        <li>PIN = trading PIN</li>
        <li>TOTP secret = QR se mila secret (6-digit code nahi — secret)</li>
      </ol>
    </section>
  );
}
