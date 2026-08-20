# Architecture

```
┌──────────────┐     relative /api      ┌─────────────────┐
│ React PWA    │ ─────────────────────► │ FastAPI          │
│ Vite+TS      │     /api/v1/ws         │ providers        │
│ TanStack Q   │ ◄───────────────────── │ scanner engines  │
└──────────────┘                        │ autoscan worker  │
                                        └────────┬────────┘
                                                 │
                          ┌──────────────────────┼──────────────┐
                          ▼                      ▼              ▼
                   MockProvider           AngelOneProvider   SQLite/PG
                   (default)              SmartAPI backend   + parquet cache
```

## Layers

1. **Providers** — `MarketDataProvider`, `HistoricalDataProvider`, `LiveMarketDataProvider`, `OpenInterestProvider`, `InstrumentProvider`. Implementations: `MockMarketDataProvider`, `AngelOneMarketDataProvider`. The scanner never imports SmartAPI types.
2. **Market store** — in-memory numpy candle sets per symbol/timeframe, incremental last-bar updates, as-of clipping for replay (look-ahead protection).
3. **Engines** — pure functions: EMA, volume, OI/PCR, zones, liquidity, MTF, regime, score, query matcher, lifecycle, explanations.
4. **Auto-scan** — APScheduler, 30s, single-flight lock (`IDLE/RUNNING/COMPLETED/FAILED`), IST market hours, Top 5 change detection.
5. **API / WebSocket** — versioned `/api/v1/*` for a future native Android client.
6. **Persistence** — SQLite locally, PostgreSQL-ready SQLAlchemy models for scanners, watchlists, alerts, tracked setups, snapshots. Tick data stays in memory/parquet, not over-normalized SQL.

## Time

All market-hours logic uses `Asia/Kolkata`. No UTC assumptions in session phase.

## Mock session

`MOCK_FORCE_OPEN=true` lets auto-scan run outside NSE hours so the demo is useful. The UI still shows IST clock and a SIMULATED badge. Live Angel One mode respects real market hours and will not hammer the broker overnight.

## Future NL query

`ScannerQuery` is a closed, validated schema. A future translator may map English → JSON. User Python is never `eval`'d.
