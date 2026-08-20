import { create } from "zustand";

export type View =
  | "radar"
  | "scanner"
  | "watch"
  | "alerts"
  | "research"
  | "replay"
  | "quality"
  | "settings";

type UIState = {
  view: View;
  symbol: string | null;
  timeframe: string;
  online: boolean;
  setView: (v: View) => void;
  openSymbol: (s: string) => void;
  closeSymbol: () => void;
  setTimeframe: (tf: string) => void;
  setOnline: (v: boolean) => void;
};

export const useUI = create<UIState>((set) => ({
  view: "radar",
  symbol: null,
  timeframe: "5m",
  online: typeof navigator === "undefined" ? true : navigator.onLine,
  setView: (view) => set({ view }),
  openSymbol: (symbol) => set({ symbol }),
  closeSymbol: () => set({ symbol: null }),
  setTimeframe: (timeframe) => set({ timeframe }),
  setOnline: (online) => set({ online }),
}));
