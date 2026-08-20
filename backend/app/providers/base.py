"""Provider abstractions. Scanner engine never talks to Angel One directly."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal

Timeframe = Literal["1m", "3m", "5m", "15m", "30m", "1H", "4H", "1D", "1W"]

SUPPORTED_TIMEFRAMES: tuple[str, ...] = ("1m", "3m", "5m", "15m", "30m", "1H", "4H", "1D", "1W")

# Angel One historical intervals. 4H and 1W are not native — we resample.
ANGEL_INTERVAL = {
    "1m": "ONE_MINUTE",
    "3m": "THREE_MINUTE",
    "5m": "FIVE_MINUTE",
    "15m": "FIFTEEN_MINUTE",
    "30m": "THIRTY_MINUTE",
    "1H": "ONE_HOUR",
    "1D": "ONE_DAY",
}


@dataclass
class OHLCV:
    timestamp: datetime
    symbol: str
    exchange: str
    open: float
    high: float
    low: float
    close: float
    volume: float
    timeframe: str
    source_ts: datetime | None = None
    ingest_ts: datetime | None = None


@dataclass
class OIRecord:
    timestamp: datetime
    symbol: str
    expiry: str | None
    strike: float | None
    option_type: str | None  # CE / PE / FUT / UND
    open_interest: float
    oi_change: float | None
    volume: float | None
    last_price: float | None
    implied_volatility: float | None
    underlying_price: float | None
    source_ts: datetime | None = None
    ingest_ts: datetime | None = None


@dataclass
class Quote:
    symbol: str
    ltp: float
    open: float | None = None
    high: float | None = None
    low: float | None = None
    close: float | None = None
    volume: float | None = None
    timestamp: datetime | None = None


@dataclass
class ProviderStatus:
    name: str
    connected: bool
    mode: str
    detail: str = ""
    last_success: datetime | None = None
    last_error: str | None = None
    rate_limited: bool = False
    extra: dict[str, Any] = field(default_factory=dict)


class MarketDataProvider(ABC):
    name: str = "base"

    @abstractmethod
    def status(self) -> ProviderStatus: ...

    @abstractmethod
    def connect(self) -> ProviderStatus: ...

    @abstractmethod
    def disconnect(self) -> None: ...


class InstrumentProvider(ABC):
    @abstractmethod
    def list_instruments(self) -> list[dict]: ...

    @abstractmethod
    def is_fno(self, symbol: str) -> bool: ...

    @abstractmethod
    def resolve_token(self, symbol: str, exchange: str = "NSE") -> str | None: ...


class HistoricalDataProvider(ABC):
    @abstractmethod
    def get_ohlcv(
        self,
        symbol: str,
        timeframe: str,
        *,
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int | None = None,
    ) -> list[OHLCV]: ...

    def supported_timeframes(self) -> tuple[str, ...]:
        return SUPPORTED_TIMEFRAMES


class LiveMarketDataProvider(ABC):
    @abstractmethod
    def get_quote(self, symbol: str) -> Quote | None: ...

    def get_quotes(self, symbols: list[str]) -> dict[str, Quote]:
        out: dict[str, Quote] = {}
        for s in symbols:
            q = self.get_quote(s)
            if q:
                out[s] = q
        return out


class OpenInterestProvider(ABC):
    @abstractmethod
    def get_oi_summary(self, symbol: str) -> dict | None:
        """Return aggregated call/put OI for the nearest expiry, or None if unavailable."""
        ...


class FullMarketProvider(
    MarketDataProvider,
    InstrumentProvider,
    HistoricalDataProvider,
    LiveMarketDataProvider,
    OpenInterestProvider,
    ABC,
):
    """Composite used by the application."""
