import os
from dataclasses import dataclass, field


def _list(name, default):
    raw = os.getenv(name)
    return [item.strip() for item in raw.split(",") if item.strip()] if raw else default


@dataclass(frozen=True)
class Settings:
    app_name: str = "Labor Force Participation API"
    version: str = "1.0.0"
    api_prefix: str = "/api/v1"
    cors_origins: list = field(default_factory=lambda: _list(
        "LFPR_CORS_ORIGINS", ["http://localhost:5173", "http://127.0.0.1:5173"]))


settings = Settings()
