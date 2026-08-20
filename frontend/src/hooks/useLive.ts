import { useEffect } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useUI } from "../stores/ui";

export function useLive() {
  const qc = useQueryClient();
  const setOnline = useUI((s) => s.setOnline);

  useEffect(() => {
    const on = () => setOnline(true);
    const off = () => setOnline(false);
    window.addEventListener("online", on);
    window.addEventListener("offline", off);

    let ws: WebSocket | null = null;
    let delay = 1000;
    let stopped = false;

    const connect = () => {
      if (stopped) return;
      const proto = location.protocol === "https:" ? "wss" : "ws";
      ws = new WebSocket(`${proto}://${location.host}/api/v1/ws`);
      ws.onopen = () => {
        delay = 1000;
      };
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data);
          if (msg.type === "scanner_update" || msg.type === "alert" || msg.type === "data_quality") {
            qc.invalidateQueries();
          }
        } catch {
          /* ignore */
        }
      };
      ws.onclose = () => {
        if (stopped) return;
        setTimeout(connect, delay);
        delay = Math.min(delay * 1.7, 15000);
      };
      ws.onerror = () => ws?.close();
    };
    connect();
    return () => {
      stopped = true;
      window.removeEventListener("online", on);
      window.removeEventListener("offline", off);
      ws?.close();
    };
  }, [qc, setOnline]);
}
