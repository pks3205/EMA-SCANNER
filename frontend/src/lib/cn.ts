import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function fmt(n: number | null | undefined, d = 2) {
  if (n === null || n === undefined || Number.isNaN(n)) return "—";
  return n.toLocaleString("en-IN", { minimumFractionDigits: d, maximumFractionDigits: d });
}

export function fmtPx(n: number | null | undefined) {
  return fmt(n, 2);
}

export function alignColor(v?: string | null) {
  if (v === "Bullish" || v === "Lean Bullish") return "text-bull";
  if (v === "Bearish" || v === "Lean Bearish") return "text-bear";
  if (v === "Conflict") return "text-warn";
  return "text-slate-400";
}

export function qualityColor(q?: string | null) {
  if (q === "Excellent") return "bg-bull/15 text-bull";
  if (q === "Strong") return "bg-bull/10 text-bull";
  if (q === "Developing") return "bg-ice/10 text-ice";
  if (q === "Watch") return "bg-gold/10 text-gold";
  if (q === "Weak") return "bg-bear/10 text-bear";
  return "bg-white/5 text-slate-400";
}

export function lightDot(state?: string) {
  if (state === "green") return "bg-bull";
  if (state === "yellow") return "bg-warn";
  if (state === "red") return "bg-bear";
  return "bg-slate-500";
}
