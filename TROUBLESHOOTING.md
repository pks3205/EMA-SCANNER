# Troubleshooting

**UI loads but data is empty**  
Wait for the first backend bootstrap (mock candle generation). Check `/health` and `/api/v1/status`.

**“A scan is already running”**  
Expected. The engine refuses overlapping jobs. Wait for COMPLETED/FAILED.

**MARKET CLOSED**  
IST session is 09:15–15:30 weekdays. Mock mode can still scan when `MOCK_FORCE_OPEN=true` (SIMULATED badge). Manual SCAN NOW always allowed.

**Angel One login failed**  
Check env vars locally. Never paste them into chat. Session is valid until ~midnight IST; the provider refreshes JWT on 401.

**DATA UPDATE DELAYED**  
Provider rate limit. The scanner backs off; it will not request-storm SmartAPI.

**Android cannot open the dashboard**  
Use the laptop LAN IP, not localhost. Confirm both processes bind 0.0.0.0 and the firewall allows 5173.

**PWA will not install**  
Chrome on Android, served from the Vite/PWA origin, HTTPS in production. `beforeinstallprompt` is shown in-app when the browser fires it.

**Stale results look “live”**  
They should not. Top 5 carries a freshness field and MARKET CLOSED / SIMULATED / REPLAY labels. File a bug if LIVE appears on closed-market cached rows in Angel One mode.

**Tests fail on missing module**  
Run pytest with `PYTHONPATH=backend` from repo root or `cd backend && PYTHONPATH=. pytest`.
