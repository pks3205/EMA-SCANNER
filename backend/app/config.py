"""Application configuration. Secrets come from environment variables only."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(ROOT / ".env", Path(".env")),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "EMA OI RADAR"
    app_env: Literal["development", "production", "test"] = "development"
    log_level: str = "INFO"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: str = "*"

    data_provider: Literal["mock", "angelone"] = "mock"
    mock_force_open: bool = True

    angel_api_key: str = ""
    angel_client_code: str = ""
    angel_pin: str = ""
    angel_totp_secret: str = ""
    angel_base_url: str = "https://apiconnect.angelone.in"
    angel_instrument_master_url: str = (
        "https://margincalculator.angelbroking.com/OpenAPI_File/files/OpenAPIScripMaster.json"
    )

    database_url: str = f"sqlite:///{(ROOT / 'data' / 'ema_radar.db').as_posix()}"
    redis_url: str = ""

    auto_scan_enabled: bool = True
    auto_scan_interval_seconds: int = 30
    auto_scan_universe: str = "NIFTY500"
    auto_scan_timeframe: str = "5m"
    auto_scan_top_n: int = 5
    auto_scan_min_interval_seconds: int = 15

    ema_compression_extreme: float = 0.50
    ema_compression_tight: float = 1.00
    ema_compression_moderate: float = 2.00
    rvol_lookback: int = 20
    rvol_low: float = 0.75
    rvol_normal: float = 1.25
    rvol_elevated: float = 2.00
    default_pcr_min: float = 1.00
    default_pcr_max: float = 1.20
    default_rvol_min: float = 1.25
    default_compression_max: float = 1.00
    liquidity_min_price: float = 20.0
    liquidity_min_avg_volume: float = 50_000
    zone_proximity_pct: float = 0.35

    score_w_ema_structure: float = 25
    score_w_ema_compression: float = 20
    score_w_volume: float = 20
    score_w_oi: float = 15
    score_w_mtf: float = 10
    score_w_regime: float = 5
    score_w_liquidity: float = 5

    data_dir: Path = Field(default=ROOT / "data")
    parquet_dir: Path = Field(default=ROOT / "data" / "parquet")

    @field_validator("auto_scan_interval_seconds")
    @classmethod
    def _interval_floor(cls, v: int) -> int:
        return max(int(v), 5)

    @property
    def cors_origin_list(self) -> list[str]:
        raw = self.cors_origins.strip()
        if raw == "*":
            return ["*"]
        return [o.strip() for o in raw.split(",") if o.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def angel_configured(self) -> bool:
        return bool(
            self.angel_api_key
            and self.angel_client_code
            and self.angel_pin
            and self.angel_totp_secret
        )

    def score_weights(self) -> dict[str, float]:
        return {
            "ema_structure": self.score_w_ema_structure,
            "ema_compression": self.score_w_ema_compression,
            "volume": self.score_w_volume,
            "oi": self.score_w_oi,
            "mtf": self.score_w_mtf,
            "regime": self.score_w_regime,
            "liquidity": self.score_w_liquidity,
        }

    def ensure_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.parquet_dir.mkdir(parents=True, exist_ok=True)
        (self.data_dir / "logs").mkdir(parents=True, exist_ok=True)
        (self.data_dir / "cache").mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    s.ensure_dirs()
    return s
