from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


@dataclass
class Settings:
    db_path: str = field(default_factory=lambda: os.environ.get("DB_PATH", str(ROOT / "data" / "app.db")))
    # Virgülle ayrılmış API anahtarları. Boşsa auth devre dışı (sadece yerel geliştirme).
    api_keys: set[str] = field(default_factory=lambda: {k.strip() for k in os.environ.get("API_KEYS", "").split(",") if k.strip()})
    admin_key: str | None = field(default_factory=lambda: os.environ.get("ADMIN_KEY") or None)
    google_places_key: str | None = field(default_factory=lambda: os.environ.get("GOOGLE_PLACES_API_KEY") or None)
    analysis_cache_hours: int = field(default_factory=lambda: int(os.environ.get("ANALYSIS_CACHE_HOURS", "12")))
    comparables_window_days: int = field(default_factory=lambda: int(os.environ.get("COMPARABLES_WINDOW_DAYS", "60")))
    rate_limit_per_minute: int = field(default_factory=lambda: int(os.environ.get("RATE_LIMIT_PER_MIN", "30")))
    cors_origins: list[str] = field(default_factory=lambda: os.environ.get("CORS_ORIGINS", "chrome-extension://*").split(","))
    # KelepEye Core (iç servis). Tanımlıysa analiz Core'da yapılır; boşsa motor yerelde çalışır (eski yol).
    core_url: str | None = field(default_factory=lambda: os.environ.get("KELEPEYE_CORE_URL") or None)
    core_key: str | None = field(default_factory=lambda: os.environ.get("KELEPEYE_CORE_KEY") or None)
    core_timeout_s: float = field(default_factory=lambda: float(os.environ.get("KELEPEYE_CORE_TIMEOUT", "45")))


def get_settings() -> Settings:
    return Settings()
