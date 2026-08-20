"""Realistic mock market data so the entire dashboard runs without broker credentials."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

import numpy as np

from app.providers.base import (
    OHLCV,
    FullMarketProvider,
    ProviderStatus,
    Quote,
)
from app.services.universe import BY_SYMBOL, INSTRUMENTS, Instrument
from app.timeutil import IST, now_ist, previous_trading_day, session_bounds

PATTERNS = (
    "compressed_bullish",
    "compressed_bearish",
    "breakout_watch",
    "long_buildup",
    "short_buildup",
    "short_covering",
    "long_unwinding",
    "trending_bull",
    "trending_bear",
    "mixed",
    "low_liquidity",
    "stale_oi",
)


def _to_dt64(times: list[datetime]) -> np.ndarray:
    """Store timezone-aware datetimes as UTC epoch ns (no tz warning, comparable)."""
    ns = np.array([int(t.timestamp() * 1_000_000_000) for t in times], dtype=np.int64)
    return ns.astype("datetime64[ns]")


def _seed(symbol: str) -> int:
    import hashlib

    return int(hashlib.md5(symbol.encode("utf-8")).hexdigest()[:8], 16)


def _pattern_for(idx: int, inst: Instrument) -> str:
    # Deterministic assignment so demos are stable across process restarts.
    if inst.symbol in {"RELIANCE", "TCS", "HDFCBANK", "INFY", "ICICIBANK"}:
        return "compressed_bullish"
    if inst.symbol in {"TATASTEEL", "HINDALCO", "JSWSTEEL", "VEDL", "SAIL"}:
        return "compressed_bearish"
    if inst.symbol in {"SBIN", "MARUTI", "LT", "BEL", "HAL"}:
        return "long_buildup"
    if inst.symbol in {"ADANIENT", "ADANIPORTS", "ADANIGREEN"}:
        return "short_buildup"
    if inst.symbol in {"ITC", "HINDUNILVR", "BRITANNIA"}:
        return "short_covering"
    if inst.symbol in {"WIPRO", "TECHM"}:
        return "long_unwinding"
    if inst.symbol in {"PAYTM", "JUSTDIAL", "WATERBASE"}:
        return "low_liquidity"
    if inst.symbol in {"YESBANK"}:
        return "stale_oi"
    if inst.symbol in {"TRENT", "ZOMATO", "DIXON"}:
        return "breakout_watch"
    cycle = PATTERNS
    return cycle[idx % len(cycle)]


def _base_price(symbol: str) -> float:
    rng = np.random.default_rng(_seed(symbol) ^ 17)
    return float(rng.uniform(80, 4200))


@dataclass
class _Series:
    ts: np.ndarray  # datetime64[ns]
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    volume: np.ndarray


class MockMarketDataProvider(FullMarketProvider):
    name = "mock"

    def __init__(self, force_open: bool = True) -> None:
        self.force_open = force_open
        self._connected = False
        self._last_success = None
        self._series: dict[tuple[str, str], _Series] = {}
        self._oi: dict[str, dict[str, Any]] = {}
        self._pattern: dict[str, str] = {}
        self._quotes: dict[str, Quote] = {}
        self._tick = 0
        self._built = False
        self._index_series: dict[str, _Series] = {}

    # ----- lifecycle -------------------------------------------------
    def connect(self) -> ProviderStatus:
        if not self._built:
            self._build_universe()
            self._built = True
        self._connected = True
        self._last_success = now_ist()
        return self.status()

    def disconnect(self) -> None:
        self._connected = False

    def status(self) -> ProviderStatus:
        return ProviderStatus(
            name="mock",
            connected=self._connected,
            mode="mock",
            detail="Mock provider — no broker credentials required.",
            last_success=self._last_success,
            extra={"instruments": len(INSTRUMENTS), "tick": self._tick, "force_open": self.force_open},
        )

    # ----- instruments -----------------------------------------------
    def list_instruments(self) -> list[dict]:
        return [i.as_dict() for i in INSTRUMENTS]

    def is_fno(self, symbol: str) -> bool:
        inst = BY_SYMBOL.get(symbol)
        return bool(inst and inst.is_fno)

    def resolve_token(self, symbol: str, exchange: str = "NSE") -> str | None:
        inst = BY_SYMBOL.get(symbol)
        return inst.token if inst else None

    # ----- history ---------------------------------------------------
    def get_ohlcv(
        self,
        symbol: str,
        timeframe: str,
        *,
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int | None = None,
    ) -> list[OHLCV]:
        ser = self._series.get((symbol, timeframe))
        if ser is None:
            return []
        ingest = now_ist()
        rows: list[OHLCV] = []
        ts = ser.ts.astype("datetime64[ms]").astype(np.int64)
        for i in range(ser.close.size):
            t = datetime.fromtimestamp(ts[i] / 1000.0, tz=IST)
            if start and t < start:
                continue
            if end and t > end:
                continue
            rows.append(
                OHLCV(
                    timestamp=t,
                    symbol=symbol,
                    exchange="NSE",
                    open=float(ser.open[i]),
                    high=float(ser.high[i]),
                    low=float(ser.low[i]),
                    close=float(ser.close[i]),
                    volume=float(ser.volume[i]),
                    timeframe=timeframe,
                    source_ts=t,
                    ingest_ts=ingest,
                )
            )
        if limit:
            rows = rows[-limit:]
        return rows

    def get_quote(self, symbol: str) -> Quote | None:
        return self._quotes.get(symbol)

    def get_oi_summary(self, symbol: str) -> dict | None:
        inst = BY_SYMBOL.get(symbol)
        if not inst or not inst.is_fno:
            return None
        return self._oi.get(symbol)

    def index_closes(self, name: str) -> np.ndarray:
        ser = self._index_series.get(name)
        return ser.close if ser is not None else np.array([])

    def pattern(self, symbol: str) -> str:
        return self._pattern.get(symbol, "mixed")

    # ----- live increment --------------------------------------------
    def step(self, dt: float = 0.0008) -> None:
        """Advance last bar slightly — used by auto-scan to simulate a live tape."""
        self._tick += 1
        rng = np.random.default_rng(10_000 + self._tick)
        for inst in INSTRUMENTS:
            for tf in ("1m", "3m", "5m", "15m", "30m", "1H"):
                ser = self._series.get((inst.symbol, tf))
                if ser is None or ser.close.size == 0:
                    continue
                shock = float(rng.normal(0, dt))
                # Compressed names stay tight; trending names drift
                pat = self._pattern.get(inst.symbol, "mixed")
                drift = 0.0
                if "bull" in pat or pat in ("long_buildup", "short_covering", "breakout_watch"):
                    drift = abs(dt) * 0.15
                elif "bear" in pat or pat in ("short_buildup", "long_unwinding"):
                    drift = -abs(dt) * 0.15
                new_c = max(0.05, float(ser.close[-1]) * (1.0 + drift + shock))
                ser.close[-1] = new_c
                ser.high[-1] = max(ser.high[-1], new_c)
                ser.low[-1] = min(ser.low[-1], new_c)
                ser.volume[-1] = max(1.0, ser.volume[-1] * float(rng.uniform(0.98, 1.04)))
            q = self._quotes.get(inst.symbol)
            ser5 = self._series.get((inst.symbol, "5m"))
            if q and ser5 is not None:
                px = float(ser5.close[-1])
                self._quotes[inst.symbol] = Quote(
                    symbol=inst.symbol,
                    ltp=px,
                    open=q.open,
                    high=max(q.high or px, px),
                    low=min(q.low or px, px),
                    close=px,
                    volume=float(ser5.volume[-1]),
                    timestamp=now_ist(),
                )
            if inst.is_fno and inst.symbol in self._oi:
                oi = self._oi[inst.symbol]
                oi["call_oi"] = max(1.0, oi["call_oi"] * float(rng.uniform(0.997, 1.003)))
                oi["put_oi"] = max(1.0, oi["put_oi"] * float(rng.uniform(0.997, 1.003)))
        self._last_success = now_ist()

    # ----- builders --------------------------------------------------
    def _build_universe(self) -> None:
        now = now_ist()
        session_start, _ = session_bounds(now.date())
        # Build a 5m timestamp grid covering ~12 trading sessions ending at "now".
        bars_5m = 12 * 75  # 75 five-minute bars per session
        ts_5m = self._intraday_index(session_start, bars_5m, minutes=5)
        ts_1d = self._daily_index(now, 260)

        for idx, inst in enumerate(INSTRUMENTS):
            pat = _pattern_for(idx, inst)
            self._pattern[inst.symbol] = pat
            px0 = _base_price(inst.symbol)
            daily = self._make_ohlc(inst.symbol, ts_1d, px0, pat, "1D")
            self._series[(inst.symbol, "1D")] = daily
            self._series[(inst.symbol, "1W")] = self._resample(daily, "1W")

            intra = self._make_ohlc(inst.symbol, ts_5m, float(daily.close[-1]), pat, "5m")
            self._series[(inst.symbol, "5m")] = intra
            self._series[(inst.symbol, "1m")] = self._make_ohlc(
                inst.symbol, self._intraday_index(session_start, 200, minutes=1), float(intra.close[-1]), pat, "1m"
            )
            self._series[(inst.symbol, "3m")] = self._resample(intra, "3m")
            self._series[(inst.symbol, "15m")] = self._resample(intra, "15m")
            self._series[(inst.symbol, "30m")] = self._resample(intra, "30m")
            self._series[(inst.symbol, "1H")] = self._resample(intra, "1H")
            self._series[(inst.symbol, "4H")] = self._resample(intra, "4H")

            last = float(intra.close[-1])
            self._quotes[inst.symbol] = Quote(
                symbol=inst.symbol,
                ltp=last,
                open=float(intra.open[-75]) if intra.open.size >= 75 else float(intra.open[0]),
                high=float(np.max(intra.high[-75:])) if intra.high.size else last,
                low=float(np.min(intra.low[-75:])) if intra.low.size else last,
                close=last,
                volume=float(np.sum(intra.volume[-75:])) if intra.volume.size else 0,
                timestamp=now,
            )
            if inst.is_fno:
                self._oi[inst.symbol] = self._make_oi(inst, pat, last)

        # Benchmarks
        self._index_series["NIFTY"] = self._make_ohlc("NIFTY", ts_1d, 22500, "trending_bull", "1D")
        self._index_series["BANKNIFTY"] = self._make_ohlc("BANKNIFTY", ts_1d, 48500, "mixed", "1D")
        self._index_series["INDIAVIX"] = self._make_ohlc("INDIAVIX", ts_1d, 13.2, "mixed", "1D")

    def _intraday_index(self, session_start: datetime, n: int, minutes: int) -> np.ndarray:
        # Walk backwards across sessions.
        times: list[datetime] = []
        cur = session_start
        # start near "now" aligned
        now = now_ist()
        # align to timeframe
        minute = (now.minute // minutes) * minutes
        cur = now.replace(second=0, microsecond=0, minute=minute)
        if cur.hour > 15 or (cur.hour == 15 and cur.minute > 30):
            cur = cur.replace(hour=15, minute=30)
        if cur.hour < 9 or (cur.hour == 9 and cur.minute < 15):
            cur = cur.replace(hour=9, minute=15)
        while len(times) < n:
            t = cur.time()
            if t.hour > 15 or (t.hour == 15 and t.minute > 30) or t.hour < 9 or (t.hour == 9 and t.minute < 15):
                # jump to previous session close
                prev = previous_trading_day(cur.date())
                cur = datetime(prev.year, prev.month, prev.day, 15, 30, tzinfo=IST)
                continue
            times.append(cur)
            cur -= timedelta(minutes=minutes)
        times.reverse()
        return _to_dt64(times)

    def _daily_index(self, now: datetime, n: int) -> np.ndarray:
        days: list[datetime] = []
        d = now.date()
        from app.timeutil import is_trading_day

        while len(days) < n:
            if is_trading_day(d):
                days.append(datetime(d.year, d.month, d.day, 15, 30, tzinfo=IST))
            d -= timedelta(days=1)
        days.reverse()
        return _to_dt64(days)

    def _make_ohlc(self, symbol: str, ts: np.ndarray, px0: float, pattern: str, tf: str) -> _Series:
        n = int(ts.size)
        rng = np.random.default_rng(_seed(symbol + ":" + tf))
        mu, sigma, vol_mult = self._stats(pattern)
        # Intraday: smaller sigma
        if tf not in ("1D", "1W"):
            sigma *= 0.35
            mu *= 0.25
        rets = rng.normal(mu, sigma, n)
        # Force compression: mean-revert the last 80 bars tightly around a level
        if pattern.startswith("compressed") or pattern in ("breakout_watch", "long_buildup", "short_buildup"):
            k = min(90, n)
            rets[-k:] = rng.normal(0.00002 if "bull" in pattern or "long" in pattern else -0.00002, sigma * 0.22, k)
        if pattern == "breakout_watch" and n > 5:
            rets[-3:] = np.abs(rng.normal(0.0015, 0.0004, 3))
        closes = px0 * np.cumprod(1.0 + rets)
        closes = np.maximum(closes, 1.0)
        noise = np.abs(rng.normal(0, np.maximum(closes * 0.0015, 0.01), n))
        opens = np.empty(n)
        opens[0] = px0
        opens[1:] = closes[:-1]
        highs = np.maximum(opens, closes) + noise
        lows = np.maximum(0.05, np.minimum(opens, closes) - noise)
        # Volume
        base_vol = 80_000 if pattern != "low_liquidity" else 8_000
        if BY_SYMBOL.get(symbol) and BY_SYMBOL[symbol].in_nifty50:
            base_vol *= 8
        vol = rng.lognormal(mean=np.log(base_vol), sigma=0.35, size=n)
        if pattern != "low_liquidity":
            # last bar elevated RVOL for setup names
            if pattern in (
                "compressed_bullish",
                "compressed_bearish",
                "breakout_watch",
                "long_buildup",
                "short_buildup",
                "short_covering",
                "long_unwinding",
            ):
                vol[-1] = float(np.mean(vol[-21:-1])) * float(rng.uniform(1.4, 2.6))
                vol[-2] = float(np.mean(vol[-22:-2])) * float(rng.uniform(1.1, 1.6))
        return _Series(ts=ts, open=opens, high=highs, low=lows, close=closes, volume=vol)

    def _stats(self, pattern: str) -> tuple[float, float, float]:
        table = {
            "compressed_bullish": (0.00015, 0.0045, 1.6),
            "compressed_bearish": (-0.00012, 0.0045, 1.5),
            "breakout_watch": (0.0002, 0.006, 1.8),
            "long_buildup": (0.0004, 0.007, 1.4),
            "short_buildup": (-0.0004, 0.007, 1.4),
            "short_covering": (0.00035, 0.008, 1.3),
            "long_unwinding": (-0.0003, 0.008, 1.2),
            "trending_bull": (0.00055, 0.012, 1.1),
            "trending_bear": (-0.0005, 0.012, 1.1),
            "mixed": (0.0, 0.011, 1.0),
            "low_liquidity": (0.0, 0.018, 0.3),
            "stale_oi": (0.0001, 0.01, 1.0),
        }
        return table.get(pattern, (0.0, 0.01, 1.0))

    def _resample(self, src: _Series, tf: str) -> _Series:
        # Simple grouping by N source bars. 5m source assumed for intra; 1D for weekly.
        factor = {
            "3m": 1,  # from 5m this is approximate; we still produce a series
            "15m": 3,
            "30m": 6,
            "1H": 12,
            "4H": 48,
            "1W": 5,
        }.get(tf, 1)
        n = src.close.size
        if factor <= 1 or n < factor:
            return src
        m = n // factor
        sl = slice(n - m * factor, n)

        def grp(arr: np.ndarray, how: str) -> np.ndarray:
            x = arr[sl].reshape(m, factor)
            if how == "first":
                return x[:, 0]
            if how == "last":
                return x[:, -1]
            if how == "max":
                return x.max(axis=1)
            if how == "min":
                return x.min(axis=1)
            if how == "sum":
                return x.sum(axis=1)
            return x[:, -1]

        return _Series(
            ts=grp(src.ts.astype("datetime64[ns]").astype(np.int64), "last").astype("datetime64[ns]"),
            open=grp(src.open, "first"),
            high=grp(src.high, "max"),
            low=grp(src.low, "min"),
            close=grp(src.close, "last"),
            volume=grp(src.volume, "sum"),
        )

    def _make_oi(self, inst: Instrument, pattern: str, last: float) -> dict[str, Any]:
        rng = np.random.default_rng(_seed(inst.symbol) ^ 99)
        call = float(rng.uniform(1.2e6, 8e6))
        # Target PCR in 1.00–1.20 for compressed / buildup demo names so default scan matches
        if pattern in ("compressed_bullish", "long_buildup", "breakout_watch", "short_covering"):
            pcr = float(rng.uniform(1.02, 1.18))
        elif pattern in ("compressed_bearish", "short_buildup", "long_unwinding"):
            pcr = float(rng.uniform(0.72, 0.95))
        else:
            pcr = float(rng.uniform(0.7, 1.4))
        put = call * pcr
        if pattern == "long_buildup":
            chg_call, chg_put, px_chg = 3.2, 4.1, 0.55
        elif pattern == "short_buildup":
            chg_call, chg_put, px_chg = 4.0, 2.2, -0.62
        elif pattern == "short_covering":
            chg_call, chg_put, px_chg = -3.5, -2.8, 0.48
        elif pattern == "long_unwinding":
            chg_call, chg_put, px_chg = -2.9, -3.4, -0.51
        else:
            chg_call, chg_put, px_chg = 1.1, 1.4, 0.22
        expiry = (now_ist() + timedelta(days=(3 - now_ist().weekday()) % 7 or 7)).strftime("%d-%b-%Y")
        return {
            "symbol": inst.symbol,
            "expiry": expiry,
            "call_oi": call,
            "put_oi": put,
            "call_oi_change": call * chg_call / 100.0,
            "put_oi_change": put * chg_put / 100.0,
            "price_change_pct": px_chg,
            "underlying_price": last,
            "stale": pattern == "stale_oi",
            "source_ts": now_ist() - (timedelta(hours=6) if pattern == "stale_oi" else timedelta(seconds=5)),
        }
