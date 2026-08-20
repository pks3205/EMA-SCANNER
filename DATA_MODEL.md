# Data model

## Normalized market models

**OHLCV** — `timestamp, symbol, exchange, open, high, low, close, volume, timeframe, source_ts, ingest_ts`

**OI** — `timestamp, symbol, expiry, strike, option_type, open_interest, oi_change, volume, last_price, implied_volatility, underlying_price, source_ts, ingest_ts`

Bars from different timestamps are never mixed without an explicit as-of clip.

## SQL tables (SQLAlchemy)

`users`, `watchlists`, `watchlist_items`, `saved_scanners`, `scanner_conditions`, `scanner_runs`, `instrument_master`, `market_regime`, `alerts`, `tracked_setups`, `setup_events`, `system_status`, `data_quality`, `top5_snapshots`, `app_settings`, `audit_logs`

Indexes on symbol, timestamp, timeframe, expiry, token as applicable.

Candle bodies live in the in-memory store (and optional parquet under `data/parquet`). This avoids over-normalizing ticks.

Local default: SQLite at `data/ema_radar.db`. Production: set `DATABASE_URL=postgresql+psycopg://...`.
