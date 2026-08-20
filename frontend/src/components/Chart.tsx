import { useEffect, useRef } from "react";
import { createChart, ColorType, IChartApi, ISeriesApi } from "lightweight-charts";
import type { CandlePayload } from "../api/client";

const EMA_COLORS: Record<string, string> = {
  "5": "#d4b36a",
  "20": "#7dc4ff",
  "50": "#3ecf8e",
  "100": "#c084fc",
  "200": "#f07178",
};

export function CandleChart({ data }: { data?: CandlePayload }) {
  const ref = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const candleRef = useRef<ISeriesApi<"Candlestick"> | null>(null);

  useEffect(() => {
    if (!ref.current) return;
    const chart = createChart(ref.current, {
      layout: {
        background: { type: ColorType.Solid, color: "#10161f" },
        textColor: "#8b98a8",
        fontFamily: "IBM Plex Mono, monospace",
      },
      grid: {
        vertLines: { color: "#1c2533" },
        horzLines: { color: "#1c2533" },
      },
      rightPriceScale: { borderColor: "#243044" },
      timeScale: { borderColor: "#243044", timeVisible: true, secondsVisible: false },
      crosshair: { mode: 0 },
      width: ref.current.clientWidth,
      height: ref.current.clientHeight || 320,
    });
    const candle = chart.addCandlestickSeries({
      upColor: "#3ecf8e",
      downColor: "#f07178",
      borderVisible: false,
      wickUpColor: "#3ecf8e",
      wickDownColor: "#f07178",
    });
    const vol = chart.addHistogramSeries({
      priceFormat: { type: "volume" },
      priceScaleId: "vol",
    });
    chart.priceScale("vol").applyOptions({ scaleMargins: { top: 0.8, bottom: 0 } });
    chartRef.current = chart;
    candleRef.current = candle;

    const lines: Record<string, ISeriesApi<"Line">> = {};
    for (const p of ["5", "20", "50", "100", "200"]) {
      lines[p] = chart.addLineSeries({
        color: EMA_COLORS[p],
        lineWidth: p === "200" ? 2 : 1,
        priceLineVisible: false,
        lastValueVisible: true,
        title: `EMA${p}`,
      });
    }

    const apply = () => {
      if (!data?.bars?.length) return;
      candle.setData(
        data.bars.map((b) => ({
          time: b.time as never,
          open: b.open,
          high: b.high,
          low: b.low,
          close: b.close,
        })),
      );
      vol.setData(
        data.bars.map((b) => ({
          time: b.time as never,
          value: b.volume,
          color: b.close >= b.open ? "rgba(62,207,142,0.35)" : "rgba(240,113,120,0.35)",
        })),
      );
      for (const p of Object.keys(lines)) {
        const series = data.ema?.[p] || [];
        const pts = data.bars
          .map((b, i) => {
            const v = series[i];
            if (v === null || v === undefined) return null;
            return { time: b.time as never, value: v };
          })
          .filter(Boolean) as { time: never; value: number }[];
        lines[p].setData(pts);
      }
      chart.timeScale().fitContent();
    };
    apply();

    const ro = new ResizeObserver(() => {
      if (!ref.current) return;
      chart.applyOptions({ width: ref.current.clientWidth, height: ref.current.clientHeight || 320 });
    });
    ro.observe(ref.current);
    return () => {
      ro.disconnect();
      chart.remove();
    };
  }, [data]);

  return <div ref={ref} className="h-[320px] w-full" />;
}
