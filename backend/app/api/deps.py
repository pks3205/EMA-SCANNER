from __future__ import annotations

from typing import Any

from fastapi import Request


def store(request: Request):
    return request.app.state.store


def autoscan(request: Request):
    return request.app.state.autoscan


def alerts(request: Request):
    return request.app.state.alerts


def hub(request: Request):
    return request.app.state.hub


def settings_obj(request: Request) -> Any:
    return request.app.state.settings
