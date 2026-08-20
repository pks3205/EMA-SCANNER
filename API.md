# API

Base: `http://localhost:8000`  
OpenAPI: `/api/docs`  JSON: `/api/openapi.json`

Frontend should call **relative** `/api/...` so LAN/PWA/previews work.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | liveness |
| GET | `/api/v1/status` | broker/MD/OI/DB/engine lights + autoscan |
| GET | `/api/v1/system` | booleans for future native clients |
| GET | `/api/v1/data-quality` | freshness, missing candles, rate limits |
| GET | `/api/v1/universes` | NIFTY 50/100/500, F&O, ALL |
| GET | `/api/v1/sectors` | sectors + industries |
| GET | `/api/v1/symbols` | search / filter |
| GET | `/api/v1/symbols/{symbol}` | full snapshot + why + score |
| GET | `/api/v1/candles/{symbol}` | OHLCV + EMA overlays |
| GET | `/api/v1/oi/{symbol}` | OI summary or Non-F&O |
| GET | `/api/v1/market-regime` | NIFTY / BNF / VIX / breadth |
| GET | `/api/v1/scanner/default` | default auto-scan query |
| GET | `/api/v1/scanner/presets` | named presets |
| GET | `/api/v1/scanner/top` | Top N live setups |
| GET | `/api/v1/scanner/results` | last matched table |
| POST | `/api/v1/scanner/now` | SCAN NOW (no overlapping job) |
| POST | `/api/v1/scanner/run` | ad-hoc validated query |
| CRUD | `/api/v1/scanners` | saved scanners + duplicate |
| CRUD | `/api/v1/watchlists` | watchlists / items |
| GET/POST | `/api/v1/alerts` | browser alerts (Telegram-ready) |
| GET/POST | `/api/v1/setups` | TRACK SETUP |
| GET | `/api/v1/setups/stats` | historical observations |
| POST | `/api/v1/replay` | as-of replay, no look-ahead |
| GET/PUT | `/api/v1/settings` | autoscan interval/universe/TF/Top N |
| WS | `/api/v1/ws` | `scanner_update`, `alert`, `data_quality`, `connection_status` |

Unknown query fields return HTTP 422. There is no code-execution endpoint.
