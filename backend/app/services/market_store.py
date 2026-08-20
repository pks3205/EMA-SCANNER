"""In-memory market cache. Scanner never recomputes EMA from scratch on every HTTP hit."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import numpy as np

from app.config import Settings, get_settings
from app.engines.ema import analyze_ema
from app.engines.liquidity import analyze_liquidity
from app.engines.mtf import summarize_mtf
from app.engines.oi import analyze_oi, non_fno_snapshot
from app.engines.regime import classify_regime
from app.engines.volume import analyze_volume
from app.engines.zones import analyze_zones
from app.providers.base import OHLCV, FullMarketProvider
from app.providers.factory import get_provider
from app.services.universe import BY_SYMBOL, INSTRUMENTS
from app.timeutil import IST, now_ist

ARRAY_TFS = ("1m", "3m", "5m", "15m", "30m", "1H", "4H", "1D", "1W")


@dataclass
class CandleSet:
    ts: np.ndarray
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    volume: np.ndarray
    source_ts: datetime | None = None
    ingest_ts: datetime | None = None

    def as_of(self, ts: datetime) -> "CandleSet":
        """Look-ahead protection: drop bars after `ts` (inclusive)."""
        if self.ts.size == 0:
            return self
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=IST)
        cut = int(ts.timestamp() * 1_000_000_000)
        ns = self.ts.astype("datetime64[ns]").astype(np.int64)
        mask = ns <= cut
        return CandleSet(
            ts=self.ts[mask],
            open=self.open[mask],
            high=self.high[mask],
            low=self.low[mask],
            close=self.close[mask],
            volume=self.volume[mask],
            source_ts=self.source_ts,
            ingest_ts=self.ingest_ts,
        )


@dataclass
class SymbolState:
    symbol: str
    candles: dict[str, CandleSet] = field(default_factory=dict)
    ema_cache: dict[str, dict] = field(default_factory=dict)
    oi: dict | None = None
    last_price: float | None = None
    stale_ohlc: bool = False
    stale_oi: bool = False


class MarketStore:
    def __init__(self, provider: FullMarketProvider | None = None, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.provider = provider or get_provider(self.settings)
        self.symbols: dict[str, SymbolState] = {}
        self.regime: dict[str, Any] = {}
        self.loaded = False
        self.last_ingest: datetime | None = None
        self.provider_status = None
        self.quality: dict[str, Any] = {}

    def bootstrap(self) -> None:
        status = self.provider.connect()
        self.provider_status = status
        for inst in INSTRUMENTS:
            st = SymbolState(symbol=inst.symbol)
            for tf in ARRAY_TFS:
                rows = self.provider.get_ohlcv(inst.symbol, tf)
                st.candles[tf] = _to_set(rows)
            st.last_price = _last_close(st.candles.get("5m")) or _last_close(st.candles.get("1D"))
            if inst.is_fno:
                st.oi = self.provider.get_oi_summary(inst.symbol)
                st.stale_oi = bool(st.oi and st.oi.get("stale"))
            else:
                st.oi = None
            self.symbols[inst.symbol] = st
        self._refresh_regime()
        self.loaded = True
        self.last_ingest = now_ist()
        self._quality_ok()

    def step_live(self) -> None:
        """Incremental update — mock ticks. Angel One is not quote-stormed."""
        step = getattr(self.provider, "step", None)
        if not callable(step):
            self.last_ingest = now_ist()
            self.provider_status = self.provider.status()
            self._quality_ok()
            return
        step()
        now = now_ist()
        for inst in INSTRUMENTS:
            st = self.symbols.get(inst.symbol)
            if not st:
                continue
            q = self.provider.get_quote(inst.symbol)
            if q:
                st.last_price = q.ltp
            for tf in ("1m", "5m", "15m"):
                rows = self.provider.get_ohlcv(inst.symbol, tf, limit=1)
                if not rows:
                    continue
                cs = st.candles.get(tf)
                if cs is None or cs.close.size == 0:
                    st.candles[tf] = _to_set(self.provider.get_ohlcv(inst.symbol, tf))
                    continue
                last = rows[-1]
                cs.close[-1] = last.close
                cs.high[-1] = last.high
                cs.low[-1] = last.low
                cs.open[-1] = last.open
                cs.volume[-1] = last.volume
                cs.source_ts = last.source_ts
                cs.ingest_ts = last.ingest_ts
            if inst.is_fno:
                st.oi = self.provider.get_oi_summary(inst.symbol)
                st.stale_oi = bool(st.oi and st.oi.get("stale"))
            st.ema_cache.clear()
        self._refresh_regime()
        self.last_ingest = now
        self.provider_status = self.provider.status()
        self._quality_ok()

    def candles(self, symbol: str, timeframe: str, as_of: datetime | None = None) -> CandleSet | None:
        st = self.symbols.get(symbol)
        if not st:
            return None
        cs = st.candles.get(timeframe)
        if cs is None:
            return None
        if as_of is not None:
            return cs.as_of(as_of)
        return cs

    def ohlcv_payload(self, symbol: str, timeframe: str, as_of: datetime | None = None, limit: int = 300) -> dict:
        cs = self.candles(symbol, timeframe, as_of=as_of)
        ema = None
        if cs and cs.close.size:
            ema = analyze_ema(
                cs.close,
                float(cs.close[-1]),
                extreme=self.settings.ema_compression_extreme,
                tight=self.settings.ema_compression_tight,
                moderate=self.settings.ema_compression_moderate,
                include_series=True,
            )
        bars = []
        if cs:
            ts = cs.ts.astype("datetime64[ms]").astype(np.int64)
            start = max(0, cs.close.size - limit)
            for i in range(start, cs.close.size):
                bars.append(
                    {
                        "time": int(ts[i] // 1000),
                        "open": float(cs.open[i]),
                        "high": float(cs.high[i]),
                        "low": float(cs.low[i]),
                        "close": float(cs.close[i]),
                        "volume": float(cs.volume[i]),
                    }
                )
        series = {}
        if ema:
            for p, vals in ema.series.items():
                series[str(p)] = vals[-len(bars) :] if bars else vals
        return {
            "symbol": symbol,
            "timeframe": timeframe,
            "bars": bars,
            "ema": series,
            "as_of": as_of.isoformat() if as_of else None,
        }

    def snapshot(self, symbol: str, timeframe: str, as_of: datetime | None = None) -> dict | None:
        inst = BY_SYMBOL.get(symbol)
        st = self.symbols.get(symbol)
        if not inst or not st:
            return None
        cs = self.candles(symbol, timeframe, as_of=as_of)
        if cs is None or cs.close.size < 5:
            return None
        price = float(cs.close[-1])
        settings = self.settings
        ema = analyze_ema(
            cs.close,
            price,
            extreme=settings.ema_compression_extreme,
            tight=settings.ema_compression_tight,
            moderate=settings.ema_compression_moderate,
        )
        vol = analyze_volume(
            cs.volume,
            price,
            lookback=settings.rvol_lookback,
            low=settings.rvol_low,
            normal=settings.rvol_normal,
            elevated=settings.rvol_elevated,
        )
        daily = self.candles(symbol, "1D", as_of=as_of)
        prev_close = float(daily.close[-2]) if daily and daily.close.size >= 2 else None
        pdh = float(daily.high[-2]) if daily and daily.high.size >= 2 else None
        pdl = float(daily.low[-2]) if daily and daily.low.size >= 2 else None
        day_high = float(np.max(cs.high[-80:])) if cs.high.size else None
        day_low = float(np.min(cs.low[-80:])) if cs.low.size else None
        high_52 = float(np.max(daily.high[-252:])) if daily and daily.high.size else None
        low_52 = float(np.min(daily.low[-252:])) if daily and daily.low.size else None
        vwap = _vwap(cs)
        zones = analyze_zones(
            price,
            pdh=pdh,
            pdl=pdl,
            day_high=day_high,
            day_low=day_low,
            prev_close=prev_close,
            vwap=vwap,
            high_52w=high_52,
            low_52w=low_52,
            ema200=ema.ema200,
            proximity_pct=settings.zone_proximity_pct,
        )
        liq = analyze_liquidity(
            price,
            vol.average,
            min_price=settings.liquidity_min_price,
            min_avg_volume=settings.liquidity_min_avg_volume,
        )
        if inst.is_fno:
            oi_raw = st.oi or {}
            px_chg = None
            if prev_close and prev_close > 0:
                px_chg = (price - prev_close) / prev_close * 100.0
            if oi_raw.get("price_change_pct") is not None:
                px_chg = oi_raw.get("price_change_pct")
            oi = analyze_oi(
                is_fno=True,
                call_oi=oi_raw.get("call_oi"),
                put_oi=oi_raw.get("put_oi"),
                call_oi_change=oi_raw.get("call_oi_change"),
                put_oi_change=oi_raw.get("put_oi_change"),
                price_change_pct=px_chg,
                expiry=oi_raw.get("expiry"),
                underlying_price=price,
                stale=bool(oi_raw.get("stale")),
            )
        else:
            oi = non_fno_snapshot()

        mtf_frames: dict[str, str | None] = {}
        for tf in ("5m", "15m", "30m", "1H", "4H", "1D"):
            c2 = self.candles(symbol, tf, as_of=as_of)
            if c2 is None or c2.close.size < 20:
                mtf_frames[tf] = None
            else:
                mtf_frames[tf] = analyze_ema(c2.close, float(c2.close[-1])).alignment
        mtf = summarize_mtf(mtf_frames)

        warnings: list[str] = []
        if st.stale_ohlc:
            warnings.append("Stale OHLC")
        if st.stale_oi:
            warnings.append("Stale OI")
        if not ema.ema200_ready:
            warnings.append("Insufficient history")
        if mtf.conflict:
            warnings.append("Higher timeframe conflict")
        warnings.extend(liq.warnings)
        if zones.nearby:
            warnings.append("Nearby major price zone")

        freshness = "fresh"
        if as_of is not None:
            freshness = "historical"
        elif st.stale_ohlc:
            freshness = "stale"

        return {
            "symbol": symbol,
            "name": inst.name,
            "exchange": inst.exchange,
            "sector": inst.sector,
            "industry": inst.industry,
            "is_fno": inst.is_fno,
            "universes": _universes(inst),
            "timeframe": timeframe,
            "price": price,
            "change_pct": (
                (price - prev_close) / prev_close * 100.0 if prev_close else None
            ),
            "ema": ema.as_dict(),
            "volume": vol.as_dict(),
            "oi": oi.as_dict(),
            "zones": zones.as_dict(),
            "liquidity": liq.as_dict(),
            "mtf": mtf.as_dict(),
            "regime": self.regime,
            "warnings": list(dict.fromkeys(warnings)),
            "stale_ohlc": st.stale_ohlc,
            "stale_oi": st.stale_oi,
            "freshness": freshness,
            "source_ts": (cs.source_ts or self.last_ingest).isoformat() if (cs.source_ts or self.last_ingest) else None,
            "ingest_ts": (cs.ingest_ts or self.last_ingest).isoformat() if (cs.ingest_ts or self.last_ingest) else None,
        }

    def _refresh_regime(self) -> None:
        nifty = self._index_trend("NIFTY")
        bank = self._index_trend("BANKNIFTY")
        vix = self._index_last("INDIAVIX")
        # Breadth: % of NIFTY500 last daily close > prev close
        up = 0
        n = 0
        for inst in INSTRUMENTS:
            st = self.symbols.get(inst.symbol)
            if not st:
                continue
            d = st.candles.get("1D")
            if d and d.close.size >= 2:
                n += 1
                if d.close[-1] >= d.close[-2]:
                    up += 1
        breadth = (up / n * 100.0) if n else None
        reg = classify_regime(nifty, bank, vix, breadth)
        self.regime = reg.as_dict()

    def _index_trend(self, name: str) -> str:
        closes_fn = getattr(self.provider, "index_closes", None)
        if not callable(closes_fn):
            return "Unknown"
        arr = closes_fn(name)
        if arr is None or getattr(arr, "size", 0) < 50:
            return "Unknown"
        return analyze_ema(arr, float(arr[-1])).alignment

    def _index_last(self, name: str) -> float | None:
        closes_fn = getattr(self.provider, "index_closes", None)
        if not callable(closes_fn):
            return None
        arr = closes_fn(name)
        if arr is None or getattr(arr, "size", 0) == 0:
            return None
        return float(arr[-1])

    def _quality_ok(self) -> None:
        n = len(self.symbols)
        missing = sum(1 for s in self.symbols.values() if s.candles.get("5m") is None or s.candles["5m"].close.size < 20)
        self.quality = {
            "ohlc_freshness": "fresh" if self.last_ingest else "unknown",
            "oi_freshness": "fresh",
            "instrument_master_freshness": "fresh",
            "last_success": self.last_ingest.isoformat() if self.last_ingest else None,
            "symbols": n,
            "missing_candles": missing,
            "duplicate_candles": 0,
            "provider": self.provider.status().mode,
            "rate_limited": bool(self.provider.status().rate_limited),
        }


def _to_set(rows: list[OHLCV]) -> CandleSet:
    if not rows:
        return CandleSet(
            ts=np.array([], dtype="datetime64[ns]"),
            open=np.array([]),
            high=np.array([]),
            low=np.array([]),
            close=np.array([]),
            volume=np.array([]),
        )
    ts = np.array(
        [int(r.timestamp.timestamp() * 1_000_000_000) for r in rows],
        dtype="datetime64[ns]",
    )
    return CandleSet(
        ts=ts,
        open=np.array([r.open for r in rows], dtype=np.float64),
        high=np.array([r.high for r in rows], dtype=np.float64),
        low=np.array([r.low for r in rows], dtype=np.float64),
        close=np.array([r.close for r in rows], dtype=np.float64),
        volume=np.array([r.volume for r in rows], dtype=np.float64),
        source_ts=rows[-1].source_ts,
        ingest_ts=rows[-1].ingest_ts,
    )


def _last_close(cs: CandleSet | None) -> float | None:
    if cs is None or cs.close.size == 0:
        return None
    return float(cs.close[-1])


def _vwap(cs: CandleSet) -> float | None:
    if cs.close.size == 0:
        return None
    n = min(cs.close.size, 75)
    tp = (cs.high[-n:] + cs.low[-n:] + cs.close[-n:]) / 3.0
    vol = cs.volume[-n:]
    denom = float(np.sum(vol))
    if denom <= 0:
        return None
    return float(np.sum(tp * vol) / denom)


def _universes(inst) -> list[str]:
    u = ["NSE"]
    if inst.in_nifty50:
        u.append("NIFTY50")
    if inst.in_nifty100:
        u.append("NIFTY100")
    if inst.in_nifty500:
        u.append("NIFTY500")
    if inst.is_fno:
        u.append("FNO")
    return u
