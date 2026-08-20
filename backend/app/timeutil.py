"""Indian market-hours helpers. All market logic uses Asia/Kolkata."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from enum import Enum
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    IST = ZoneInfo("Asia/Kolkata")
    UTC = ZoneInfo("UTC")
except ZoneInfoNotFoundError:
    # Windows without tzdata still gets a fixed IST offset.
    IST = timezone(timedelta(hours=5, minutes=30))
    UTC = timezone.utc

PRE_OPEN_START = time(9, 0)
PRE_OPEN_END = time(9, 15)
SESSION_OPEN = time(9, 15)
CLOSING_START = time(15, 20)
SESSION_CLOSE = time(15, 30)
POST_CLOSE_END = time(16, 0)


class SessionPhase(str, Enum):
    PRE_MARKET = "pre_market"
    MARKET_OPEN = "market_open"
    NORMAL_SESSION = "normal_session"
    CLOSING_PERIOD = "closing_period"
    MARKET_CLOSED = "market_closed"


def now_ist(at: datetime | None = None) -> datetime:
    if at is None:
        return datetime.now(IST)
    if at.tzinfo is None:
        return at.replace(tzinfo=IST)
    return at.astimezone(IST)


def to_iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=IST)
    return dt.isoformat()


def parse_iso(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=IST)
    return dt.astimezone(IST)


def is_weekend(d: date) -> bool:
    return d.weekday() >= 5


# Limited static NSE holiday calendar (extend in production via instrument/exchange feed).
# These are well-known NSE holidays; unknown future dates fall back to weekday logic.
NSE_HOLIDAYS: set[date] = {
    date(2025, 1, 26),
    date(2025, 3, 14),
    date(2025, 3, 31),
    date(2025, 4, 10),
    date(2025, 4, 14),
    date(2025, 4, 18),
    date(2025, 5, 1),
    date(2025, 8, 15),
    date(2025, 8, 27),
    date(2025, 10, 2),
    date(2025, 10, 21),
    date(2025, 10, 22),
    date(2025, 11, 5),
    date(2025, 12, 25),
    date(2026, 1, 26),
    date(2026, 3, 3),
    date(2026, 3, 26),
    date(2026, 4, 3),
    date(2026, 4, 14),
    date(2026, 5, 1),
    date(2026, 8, 15),
    date(2026, 10, 2),
    date(2026, 11, 12),
    date(2026, 12, 25),
}


def is_trading_day(d: date) -> bool:
    return not is_weekend(d) and d not in NSE_HOLIDAYS


def session_phase(at: datetime | None = None) -> SessionPhase:
    now = now_ist(at)
    if not is_trading_day(now.date()):
        return SessionPhase.MARKET_CLOSED
    t = now.time()
    if PRE_OPEN_START <= t < PRE_OPEN_END:
        return SessionPhase.PRE_MARKET
    if SESSION_OPEN <= t < time(9, 30):
        return SessionPhase.MARKET_OPEN
    if time(9, 30) <= t < CLOSING_START:
        return SessionPhase.NORMAL_SESSION
    if CLOSING_START <= t < SESSION_CLOSE:
        return SessionPhase.CLOSING_PERIOD
    return SessionPhase.MARKET_CLOSED


def is_market_open(at: datetime | None = None) -> bool:
    return session_phase(at) in {
        SessionPhase.MARKET_OPEN,
        SessionPhase.NORMAL_SESSION,
        SessionPhase.CLOSING_PERIOD,
    }


def previous_trading_day(d: date | None = None) -> date:
    cur = (d or now_ist().date()) - timedelta(days=1)
    while not is_trading_day(cur):
        cur -= timedelta(days=1)
    return cur


def session_bounds(d: date | None = None) -> tuple[datetime, datetime]:
    day = d or now_ist().date()
    start = datetime.combine(day, SESSION_OPEN, tzinfo=IST)
    end = datetime.combine(day, SESSION_CLOSE, tzinfo=IST)
    return start, end
