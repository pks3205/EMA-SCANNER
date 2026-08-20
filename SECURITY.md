# Security

- Secrets live in environment variables / `.env` (gitignored). Frontend never receives API keys, PIN, TOTP, JWT, feed tokens.
- Logs redact `api_key`, `authorization`, `jwt`, `totp`, `pin`, `feed_token`, `password`, `client_code`.
- Scanner queries are a closed Pydantic schema. No `eval`, no user Python, no SQL string concatenation for filters.
- CORS is configurable (`CORS_ORIGINS`). Development may use `*`; production should list HTTPS origins.
- SQLAlchemy bound parameters for all persistence.
- Rate-limit token bucket on Angel One requests; overlapping scans are locked out.
- Audit log rows for scanner create/update/delete and settings changes.
- Error responses are operator-safe: “Angel One market-data connection failed. Scanner results may be stale.” Technical traces stay in logs.
- Architecture is authentication-ready (local user row exists). Do not expose the API to the public internet without an auth gateway and HTTPS.
