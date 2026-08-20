"""Select mock or Angel One from configuration. Never mix silently."""

from __future__ import annotations

from app.config import Settings, get_settings
from app.providers.angelone import AngelOneMarketDataProvider
from app.providers.base import FullMarketProvider
from app.providers.mock import MockMarketDataProvider

_provider: FullMarketProvider | None = None


def get_provider(settings: Settings | None = None) -> FullMarketProvider:
    global _provider
    if _provider is not None:
        return _provider
    settings = settings or get_settings()
    if settings.data_provider == "angelone" and settings.angel_configured:
        _provider = AngelOneMarketDataProvider(settings)
    else:
        _provider = MockMarketDataProvider(force_open=settings.mock_force_open)
    return _provider


def set_provider(provider: FullMarketProvider) -> None:
    global _provider
    _provider = provider


def reset_provider() -> None:
    global _provider
    _provider = None
