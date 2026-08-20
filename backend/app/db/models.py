"""Relational schema for configuration, scanners, alerts and research — not tick storage."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.timeutil import now_ist


def _now() -> datetime:
    return now_ist()


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, default="local")
    display_name: Mapped[str] = mapped_column(String(128), default="Local Operator")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    watchlists: Mapped[list[Watchlist]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Watchlist(Base):
    __tablename__ = "watchlists"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    user: Mapped[User] = relationship(back_populates="watchlists")
    items: Mapped[list[WatchlistItem]] = relationship(back_populates="watchlist", cascade="all, delete-orphan")

    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_watchlist_name"),)


class WatchlistItem(Base):
    __tablename__ = "watchlist_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    watchlist_id: Mapped[int] = mapped_column(ForeignKey("watchlists.id"), nullable=False)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    watchlist: Mapped[Watchlist] = relationship(back_populates="items")

    __table_args__ = (UniqueConstraint("watchlist_id", "symbol", name="uq_watchlist_symbol"),)


class SavedScanner(Base):
    __tablename__ = "saved_scanners"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    is_preset: Mapped[bool] = mapped_column(Boolean, default=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    query_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)
    conditions: Mapped[list[ScannerCondition]] = relationship(
        back_populates="scanner", cascade="all, delete-orphan"
    )


class ScannerCondition(Base):
    __tablename__ = "scanner_conditions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    scanner_id: Mapped[int] = mapped_column(ForeignKey("saved_scanners.id"), nullable=False)
    field: Mapped[str] = mapped_column(String(64), nullable=False)
    op: Mapped[str] = mapped_column(String(16), nullable=False)
    value_json: Mapped[str] = mapped_column(Text, nullable=False)
    scanner: Mapped[SavedScanner] = relationship(back_populates="conditions")


class ScannerRun(Base):
    __tablename__ = "scanner_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    scanner_name: Mapped[str] = mapped_column(String(80), default="default")
    mode: Mapped[str] = mapped_column(String(16), default="live")  # live | historical | replay | manual
    universe: Mapped[str] = mapped_column(String(32), default="NIFTY500")
    timeframe: Mapped[str] = mapped_column(String(8), default="5m")
    status: Mapped[str] = mapped_column(String(16), default="IDLE")  # IDLE RUNNING COMPLETED FAILED
    scanned: Mapped[int] = mapped_column(Integer, default=0)
    universe_size: Mapped[int] = mapped_column(Integer, default=0)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    as_of: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (Index("ix_runs_started", "started_at"),)


class InstrumentMaster(Base):
    __tablename__ = "instrument_master"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), default="")
    exchange: Mapped[str] = mapped_column(String(8), default="NSE")
    token: Mapped[str] = mapped_column(String(32), default="")
    sector: Mapped[str] = mapped_column(String(64), default="")
    industry: Mapped[str] = mapped_column(String(80), default="")
    is_fno: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    in_nifty50: Mapped[bool] = mapped_column(Boolean, default=False)
    in_nifty100: Mapped[bool] = mapped_column(Boolean, default=False)
    in_nifty500: Mapped[bool] = mapped_column(Boolean, default=True)
    lot_size: Mapped[int] = mapped_column(Integer, default=0)
    tick_size: Mapped[float] = mapped_column(Float, default=0.05)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class MarketRegimeRow(Base):
    __tablename__ = "market_regime"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    as_of: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)
    nifty_trend: Mapped[str] = mapped_column(String(24), default="Unknown")
    banknifty_trend: Mapped[str] = mapped_column(String(24), default="Unknown")
    vix: Mapped[float | None] = mapped_column(Float, nullable=True)
    vix_regime: Mapped[str] = mapped_column(String(24), default="Unknown")
    breadth_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    regime: Mapped[str] = mapped_column(String(24), default="Unknown")
    source: Mapped[str] = mapped_column(String(24), default="mock")
    payload_json: Mapped[str] = mapped_column(Text, default="{}")


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    scanner_id: Mapped[int | None] = mapped_column(ForeignKey("saved_scanners.id"), nullable=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True)
    title: Mapped[str] = mapped_column(String(160), default="")
    body: Mapped[str] = mapped_column(Text, default="")
    channel: Mapped[str] = mapped_column(String(24), default="browser")
    score: Mapped[float] = mapped_column(Float, default=0)
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)
    delivered: Mapped[bool] = mapped_column(Boolean, default=False)
    cooldown_key: Mapped[str] = mapped_column(String(80), default="", index=True)


class TrackedSetup(Base):
    __tablename__ = "tracked_setups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True)
    scanner_name: Mapped[str] = mapped_column(String(80), default="default")
    timeframe: Mapped[str] = mapped_column(String(8), default="5m")
    entry_price: Mapped[float] = mapped_column(Float, default=0)
    score: Mapped[float] = mapped_column(Float, default=0)
    quality: Mapped[str] = mapped_column(String(32), default="Watch")
    snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    status: Mapped[str] = mapped_column(String(24), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    events: Mapped[list[SetupEvent]] = relationship(back_populates="setup", cascade="all, delete-orphan")


class SetupEvent(Base):
    __tablename__ = "setup_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    setup_id: Mapped[int] = mapped_column(ForeignKey("tracked_setups.id"), nullable=False)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)
    price: Mapped[float] = mapped_column(Float, default=0)
    note: Mapped[str] = mapped_column(String(160), default="")
    kind: Mapped[str] = mapped_column(String(32), default="mark")
    setup: Mapped[TrackedSetup] = relationship(back_populates="events")


class SystemStatusRow(Base):
    __tablename__ = "system_status"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    state: Mapped[str] = mapped_column(String(16), default="gray")  # green yellow red gray
    label: Mapped[str] = mapped_column(String(80), default="")
    detail: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class DataQualityRow(Base):
    __tablename__ = "data_quality"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(64), unique=True)
    status: Mapped[str] = mapped_column(String(16), default="unknown")
    detail: Mapped[str] = mapped_column(Text, default="")
    last_success: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    extra_json: Mapped[str] = mapped_column(Text, default="{}")


class Top5Snapshot(Base):
    __tablename__ = "top5_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    taken_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)
    universe: Mapped[str] = mapped_column(String(32), default="NIFTY500")
    timeframe: Mapped[str] = mapped_column(String(8), default="5m")
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)


class AppSetting(Base):
    __tablename__ = "app_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    value_json: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    detail: Mapped[str] = mapped_column(Text, default="")
