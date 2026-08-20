# Deployment

## Local (this repo)

See README. SQLite + mock provider. Bind `0.0.0.0`.

## Docker Compose

`docker compose up --build` starts API `:8000` and UI `:5173` (or nginx on `:80` in production overlay).

## Production notes

1. `APP_ENV=production`
2. `DATA_PROVIDER=angelone` and inject secrets via the orchestrator (not files in git).
3. `DATABASE_URL=postgresql+psycopg://...`
4. Optional `REDIS_URL` (not required).
5. Terminate TLS in front of the API (Caddy/nginx). PWA install and Android Chrome require HTTPS in production.
6. Set `CORS_ORIGINS` to the real UI origin.
7. Persist `data/` (sqlite/parquet) on a volume.
8. The FastAPI app will serve `frontend/dist` if present, so a single container can host API+UI behind one origin.

## LAN development (Android)

- API `--host 0.0.0.0 --port 8000`
- Vite `--host 0.0.0.0 --port 5173`
- Phone: `http://<laptop-ip>:5173`
- Firewall: allow 5173/8000 TCP
- Do not hardcode the laptop IP in source.
