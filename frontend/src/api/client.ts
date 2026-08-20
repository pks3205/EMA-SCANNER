export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(init?.headers || {}),
      },
    });
  } catch {
    throw new Error(
      "Backend nahi mil raha (port 8000). Dusri PowerShell mein uvicorn chalao, phir F5 dabaao.",
    );
  }
  if (!res.ok) {
    let detail = "";
    try {
      const body = await res.json();
      detail = body.error || (typeof body.detail === "string" ? body.detail : "") || "";
    } catch {
      /* ignore */
    }
    if (res.status === 500 || res.status === 502 || res.status === 503 || !detail) {
      throw new Error(
        detail ||
          "Backend nahi chal raha (port 8000). Pehle uvicorn start karo, 10 second wait, phir page Refresh (F5).",
      );
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const endpoints = {
  health: () => api("/health"),
  status: () => api<StatusPayload>("/api/v1/status"),
  top: () => api<TopPayload>("/api/v1/scanner/top"),
  results: () => api<ResultsPayload>("/api/v1/scanner/results"),
  scanNow: () => api<unknown>("/api/v1/scanner/now", { method: "POST" }),
  run: (body: unknown) => api<unknown>("/api/v1/scanner/run", { method: "POST", body: JSON.stringify(body) }),
  symbol: (s: string, tf = "5m") => api<any>(`/api/v1/symbols/${s}?timeframe=${tf}`),
  candles: (s: string, tf = "5m") => api<CandlePayload>(`/api/v1/candles/${s}?timeframe=${tf}`),
  regime: () => api<any>("/api/v1/market-regime"),
  universes: () => api<any>("/api/v1/universes"),
  symbols: (q: string) => api<any>(`/api/v1/symbols?q=${encodeURIComponent(q)}`),
  sectors: () => api<any>("/api/v1/sectors"),
  scanners: () => api<any>("/api/v1/scanners"),
  saveScanner: (body: unknown) => api("/api/v1/scanners", { method: "POST", body: JSON.stringify(body) }),
  deleteScanner: (id: number) => api(`/api/v1/scanners/${id}`, { method: "DELETE" }),
  duplicateScanner: (id: number) => api(`/api/v1/scanners/${id}/duplicate`, { method: "POST" }),
  watchlists: () => api<any>("/api/v1/watchlists"),
  addWatch: (id: number, symbol: string) =>
    api(`/api/v1/watchlists/${id}/items`, { method: "POST", body: JSON.stringify({ symbol }) }),
  removeWatch: (id: number, symbol: string) => api(`/api/v1/watchlists/${id}/items/${symbol}`, { method: "DELETE" }),
  createWatchlist: (name: string) =>
    api("/api/v1/watchlists", { method: "POST", body: JSON.stringify({ name }) }),
  alerts: () => api<any>("/api/v1/alerts"),
  setups: () => api<any>("/api/v1/setups"),
  track: (symbol: string, timeframe: string) =>
    api("/api/v1/setups", { method: "POST", body: JSON.stringify({ symbol, timeframe }) }),
  stats: () => api<any>("/api/v1/setups/stats"),
  replay: (body: unknown) => api("/api/v1/replay", { method: "POST", body: JSON.stringify(body) }),
  quality: () => api<any>("/api/v1/data-quality"),
  settings: () => api<any>("/api/v1/settings"),
  putSettings: (body: unknown) => api("/api/v1/settings", { method: "PUT", body: JSON.stringify(body) }),
  defaultQuery: () => api<any>("/api/v1/scanner/default"),
  presets: () => api<any>("/api/v1/scanner/presets"),
  broker: () => api<any>("/api/v1/broker"),
  brokerConnect: (body: unknown) =>
    api<any>("/api/v1/broker/connect", { method: "POST", body: JSON.stringify(body) }),
  brokerDisconnect: () => api<any>("/api/v1/broker/disconnect", { method: "POST" }),
  brokerForget: () => api<any>("/api/v1/broker/forget", { method: "POST" }),
  access: () => api<any>("/api/v1/access"),
};

export type StatusPayload = {
  app: string;
  clock: string;
  phase: string;
  provider: string;
  indicators: Record<string, { state: string; label: string; detail: string }>;
  autoscan: AutoscanStatus;
  quality: any;
  regime: any;
  broker?: { mode: string; connected: boolean; configured: boolean };
};

export type AutoscanStatus = {
  auto_scan: string;
  state: string;
  last_scan: string | null;
  next_scan: string | null;
  countdown_s: number | null;
  universe: string;
  timeframe: string;
  scanned: number;
  universe_size: number;
  data: string;
  scanner: string;
  market: string;
  phase: string;
  simulated: boolean;
  duration_ms: number;
  error: string | null;
  top_n: number;
  interval: number;
  dropped: string[];
};

export type TopRow = {
  rank: number;
  symbol: string;
  name: string;
  price: number;
  score: number;
  quality: string;
  ema_compression: number;
  ema_alignment: string;
  rvol: number;
  pcr: string;
  oi_structure: string;
  mtf: string;
  freshness: string;
  is_fno: boolean;
  change: string;
  why: { headline: string; facts: string[]; warnings: string[]; components: any[]; disclaimer: string };
  warnings: string[];
};

export type TopPayload = { top: TopRow[]; status: AutoscanStatus; label: string };

export type ResultRow = {
  symbol: string;
  name: string;
  price: number;
  change_pct: number | null;
  ema_compression: number | null;
  ema_alignment: string;
  rvol: number | null;
  pcr: string;
  oi_structure: string;
  mtf: string;
  price_zone: string | null;
  score: number;
  quality: string;
  status: string;
  warnings: string[];
  is_fno: boolean;
  sector: string;
  freshness: string;
};

export type ResultsPayload = { status: AutoscanStatus; results: ResultRow[]; matched: number };

export type CandlePayload = {
  symbol: string;
  timeframe: string;
  bars: { time: number; open: number; high: number; low: number; close: number; volume: number }[];
  ema: Record<string, (number | null)[]>;
};
