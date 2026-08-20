# EMA OI RADAR

Explainable **EMA + Volume + OI/PCR** market scanner for the Indian cash and F&O universe.

This is **not** a buy/sell signal generator. It never claims guaranteed profit, win rate, or breakouts. Every result is a rule-based setup with an auditable score breakdown and a factual **Why?** explanation.

Default auto-scan (starts with the backend):

- Universe: NIFTY 500 (mock universe is the available NSE subset)
- Timeframe: 5m
- EMA 5 / 20 / 50 / 100 / 200
- Compression ≤ 1.00%
- RVOL ≥ 1.25×
- PCR 1.00–1.20 **only when OI is available** (AUTO)
- Non-F&O stocks are **not rejected** — OI/PCR show `N/A — Non-F&O`
- Liquidity filter ON, MTF confirmation ON
- Refresh every 30s without overlapping jobs

## Quick start (laptop)

```bash
# 1. Python deps
cd backend
python3 -m venv ../.venv
source ../.venv/bin/activate          # Windows: ..\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Frontend deps
cd ../frontend
npm install

# 3. Icons (once)
cd ..
python3 scripts/make_icons.py

# 4. Run API (terminal A)
cd backend
PYTHONPATH=. python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000

# 5. Run UI (terminal B)
cd frontend
npm run dev
```

Open http://localhost:5173

The first boot generates mock candles for the full universe (a few seconds). The dashboard is usable immediately — no Angel One account required.

### Windows PowerShell

```powershell
cd backend
python -m venv ..\.venv
..\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd ..\frontend
npm install
cd ..\backend
$env:PYTHONPATH="."
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
# other terminal:
cd frontend
npm run dev
```

### Docker

```bash
docker compose up --build
```

## Android on the same LAN

1. Bind is already `0.0.0.0` (do not use 127.0.0.1).
2. Find the laptop IP (`ip addr` / `ipconfig`).
3. Allow ports **5173** (UI) and **8000** (API) through the laptop firewall.
4. On Android Chrome open `http://LAPTOP-IP:5173`
5. Add to Home Screen for the PWA.

The UI talks to the API through **relative** `/api` URLs (Vite proxies to the backend). Never point the browser at `localhost` when you are on the phone.

## Angel One — dashboard se connect

Radar page aur Settings dono par **Angel One SmartAPI** form hai.

1. API Key, Client code, PIN, TOTP secret yahi form mein daalo
2. **Connect** dabaao
3. Login backend par hota hai — secrets browser / localStorage mein nahi jaate
4. Fail ho to scanner Mock par hi rehta hai

Details chat mein mat bhejna.

## Mock mode vs Angel One

| Mode | How | Credentials |
| --- | --- | --- |
| **mock** (default) | `DATA_PROVIDER=mock` | none |
| **angelone** | `DATA_PROVIDER=angelone` plus env vars | backend `.env` only |

Copy `.env.example` → `.env`. **Never paste API keys, PIN, TOTP, JWT or feed tokens into chat or source.**

```
DATA_PROVIDER=angelone
ANGEL_API_KEY=...
ANGEL_CLIENT_CODE=...
ANGEL_PIN=...
ANGEL_TOTP_SECRET=...
```

If Angel One credentials are missing, the process stays on the mock provider.

## Tests

```bash
cd backend && PYTHONPATH=. python3 -m pytest -q
cd frontend && npm test && npm run typecheck
```

## Docs

- [ARCHITECTURE.md](ARCHITECTURE.md)
- [API.md](API.md)
- [DATA_MODEL.md](DATA_MODEL.md)
- [SCANNER_LOGIC.md](SCANNER_LOGIC.md)
- [SECURITY.md](SECURITY.md)
- [DEPLOYMENT.md](DEPLOYMENT.md)
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md)

OpenAPI UI: http://localhost:8000/api/docs
