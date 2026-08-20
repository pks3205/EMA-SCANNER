"""Runtime Angel One connect/disconnect.

Credentials are accepted from the dashboard over the same-origin API, held
only on the backend process (and optionally a 0600 file under data/), and
NEVER written to the browser, localStorage, logs, or API responses.
"""

from __future__ import annotations

import json
import os
import socket
from pathlib import Path
from typing import Any

from app.config import ROOT, Settings
from app.logging import get_logger
from app.providers.angelone import AngelOneMarketDataProvider
from app.providers.factory import get_provider, set_provider
from app.providers.mock import MockMarketDataProvider
from app.timeutil import now_ist, to_iso

log = get_logger("ema.broker")

RUNTIME_FILE = ROOT / "data" / ".angel_runtime.json"


def mask_tail(value: str, keep: int = 4) -> str:
    if not value:
        return ""
    if len(value) <= keep:
        return "•" * len(value)
    return "•" * (len(value) - keep) + value[-keep:]


def runtime_path(settings: Settings) -> Path:
    return Path(settings.data_dir) / ".angel_runtime.json"


def load_runtime(settings: Settings) -> dict[str, str]:
    path = runtime_path(settings)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {}
        return {k: str(v) for k, v in data.items() if isinstance(v, str)}
    except Exception:  # noqa: BLE001
        log.warning("could not read runtime credential file")
        return {}


def save_runtime(settings: Settings) -> None:
    path = runtime_path(settings)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "api_key": settings.angel_api_key,
        "client_code": settings.angel_client_code,
        "pin": settings.angel_pin,
        "totp_secret": settings.angel_totp_secret,
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def clear_runtime(settings: Settings) -> None:
    path = runtime_path(settings)
    try:
        if path.is_file():
            path.unlink()
    except OSError:
        pass


def apply_saved_credentials(settings: Settings) -> bool:
    data = load_runtime(settings)
    if not data:
        return False
    settings.angel_api_key = data.get("api_key", "") or settings.angel_api_key
    settings.angel_client_code = data.get("client_code", "") or settings.angel_client_code
    settings.angel_pin = data.get("pin", "") or settings.angel_pin
    settings.angel_totp_secret = data.get("totp_secret", "") or settings.angel_totp_secret
    return settings.angel_configured


def apply_credentials(
    settings: Settings,
    *,
    api_key: str,
    client_code: str,
    pin: str,
    totp_secret: str,
    persist: bool,
) -> None:
    settings.angel_api_key = api_key.strip()
    settings.angel_client_code = client_code.strip()
    settings.angel_pin = pin.strip()
    settings.angel_totp_secret = totp_secret.strip()
    settings.data_provider = "angelone"
    if persist:
        save_runtime(settings)


def broker_public_status(settings: Settings, provider) -> dict[str, Any]:
    st = provider.status() if provider is not None else None
    saved = load_runtime(settings)
    configured = settings.angel_configured or bool(
        saved.get("api_key") and saved.get("client_code") and saved.get("pin") and saved.get("totp_secret")
    )
    mode = st.mode if st else settings.data_provider
    connected = bool(st and st.connected and mode == "angelone")
    return {
        "mode": mode,
        "connected": connected,
        "configured": configured,
        "has_saved": bool(saved.get("client_code")),
        "client_code_masked": mask_tail(settings.angel_client_code or saved.get("client_code", "")),
        "detail": st.detail if st else "Mock provider",
        "last_error": st.last_error if st else None,
        "last_success": to_iso(st.last_success) if st and st.last_success else None,
        "instruments": (st.extra or {}).get("instruments", 0) if st else 0,
        "note": (
            "Credentials stay on this laptop's backend only. "
            "They are never stored in the browser or returned by the API."
        ),
    }


def connect_angel(app, *, creds: dict[str, str] | None, persist: bool, use_saved: bool) -> dict[str, Any]:
    settings: Settings = app.state.settings
    if settings.app_env == "test":
        return {
            "ok": False,
            "connected": False,
            "mode": "mock",
            "message": "Test environment does not call Angel One.",
            "broker": broker_public_status(settings, app.state.provider),
        }

    if use_saved:
        if not apply_saved_credentials(settings) and not settings.angel_configured:
            return {
                "ok": False,
                "connected": False,
                "mode": getattr(app.state.provider, "name", "mock"),
                "message": "No saved Angel One details on this laptop. Fill the form and press Connect.",
                "broker": broker_public_status(settings, app.state.provider),
            }
    elif creds is not None:
        apply_credentials(
            settings,
            api_key=creds["api_key"],
            client_code=creds["client_code"],
            pin=creds["pin"],
            totp_secret=creds["totp_secret"],
            persist=persist,
        )
    else:
        return {
            "ok": False,
            "connected": False,
            "mode": "mock",
            "message": "Missing Angel One details.",
            "broker": broker_public_status(settings, app.state.provider),
        }

    if not settings.angel_configured:
        return {
            "ok": False,
            "connected": False,
            "mode": "mock",
            "message": "API key, client code, PIN and TOTP secret are all required.",
            "broker": broker_public_status(settings, app.state.provider),
        }

    provider = AngelOneMarketDataProvider(settings)
    status = provider.connect()
    if not status.connected:
        try:
            provider.disconnect()
        except Exception:  # noqa: BLE001
            pass
        log.warning("angel connect failed")
        return {
            "ok": False,
            "connected": False,
            "mode": app.state.provider.name if app.state.provider else "mock",
            "message": (
                status.last_error
                or "Angel One login failed. Check API key, client code, PIN and TOTP. Scanner stays on Mock."
            ),
            "broker": broker_public_status(settings, app.state.provider),
        }

    old = app.state.provider
    try:
        if old is not None and old is not provider:
            old.disconnect()
    except Exception:  # noqa: BLE001
        pass
    set_provider(provider)
    app.state.provider = provider
    store = app.state.store
    store.provider = provider
    store.provider_status = status
    settings.data_provider = "angelone"
    log.info("angel one session established", instruments=status.extra.get("instruments"))
    return {
        "ok": True,
        "connected": True,
        "mode": "angelone",
        "message": "Angel One connected. JWT/feed token stay on the backend. Dashboard never receives secrets.",
        "broker": broker_public_status(settings, provider),
        "connected_at": to_iso(now_ist()),
    }


def disconnect_angel(app) -> dict[str, Any]:
    settings: Settings = app.state.settings
    old = app.state.provider
    try:
        if old is not None:
            old.disconnect()
    except Exception:  # noqa: BLE001
        pass
    settings.data_provider = "mock"
    mock = MockMarketDataProvider(force_open=settings.mock_force_open)
    mock.connect()
    set_provider(mock)
    app.state.provider = mock
    store = app.state.store
    store.provider = mock
    store.provider_status = mock.status()
    log.info("switched provider to mock")
    return {
        "ok": True,
        "connected": False,
        "mode": "mock",
        "message": "Disconnected. Scanner is back on Mock data. Saved details on this laptop were not deleted.",
        "broker": broker_public_status(settings, mock),
    }


def forget_angel(app) -> dict[str, Any]:
    settings: Settings = app.state.settings
    out = disconnect_angel(app)
    settings.angel_api_key = ""
    settings.angel_client_code = ""
    settings.angel_pin = ""
    settings.angel_totp_secret = ""
    clear_runtime(settings)
    out["message"] = "Angel One details removed from this laptop. Scanner is on Mock."
    out["broker"] = broker_public_status(settings, app.state.provider)
    return out


def lan_urls(ui_port: int = 5173, api_port: int = 8000) -> dict[str, Any]:
    ips: list[str] = []
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("8.8.8.8", 80))
        ips.append(sock.getsockname()[0])
        sock.close()
    except Exception:  # noqa: BLE001
        pass
    try:
        host = socket.gethostname()
        for info in socket.getaddrinfo(host, None, socket.AF_INET):
            ip = info[4][0]
            if ip and not ip.startswith("127."):
                ips.append(ip)
    except Exception:  # noqa: BLE001
        pass
    uniq: list[str] = []
    for ip in ips:
        if ip not in uniq:
            uniq.append(ip)
    return {
        "laptop": [f"http://127.0.0.1:{ui_port}", f"http://localhost:{ui_port}"],
        "android": [f"http://{ip}:{ui_port}" for ip in uniq],
        "api": [f"http://127.0.0.1:{api_port}"] + [f"http://{ip}:{api_port}" for ip in uniq],
        "ips": uniq,
        "ui_port": ui_port,
        "api_port": api_port,
        "hint": (
            "Laptop browser: http://localhost:5173. "
            "Android Chrome on the same Wi-Fi: http://LAPTOP-IP:5173. "
            "Add to Home Screen for the PWA."
        ),
    }


# Keep get_provider imported for type checkers / reload.
_ = get_provider
