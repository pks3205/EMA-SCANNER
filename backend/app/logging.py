"""Structured logging. Secrets are redacted."""

from __future__ import annotations

import logging
import re
import sys
from typing import Any

import structlog

_SECRET_KEYS = {
    "api_key",
    "apikey",
    "authorization",
    "password",
    "pin",
    "totp",
    "totp_secret",
    "jwt",
    "feed_token",
    "feedtoken",
    "refresh_token",
    "accesstoken",
    "access_token",
    "client_code",
    "clientcode",
    "x-privatekey",
    "secret",
}

_REDACT_RE = re.compile(
    r"(api[_-]?key|authorization|bearer|totp|jwt|feed[_-]?token|password|pin)\s*[:=]\s*\S+",
    re.IGNORECASE,
)


def _redact_value(key: str, value: Any) -> Any:
    if key.lower().replace("-", "_") in _SECRET_KEYS:
        return "***REDACTED***"
    if isinstance(value, str) and _REDACT_RE.search(value):
        return _REDACT_RE.sub(r"\1=***REDACTED***", value)
    return value


def _redact_event(_: Any, __: str, event_dict: dict[str, Any]) -> dict[str, Any]:
    return {k: _redact_value(k, v) for k, v in event_dict.items()}


def setup_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, level.upper(), logging.INFO),
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            _redact_event,
            structlog.dev.ConsoleRenderer() if sys.stderr.isatty() else structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, level.upper(), logging.INFO)
        ),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name)
