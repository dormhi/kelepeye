"""Core ayarları: hepsi ortam değişkeninden (bkz. .env.example)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


@dataclass
class CoreSettings:
    # Backend -> Core iç anahtarı. Boşsa yalnızca yerel geliştirme için anahtarsız çalışır.
    core_key: str = field(default_factory=lambda: _env("KELEPEYE_CORE_KEY"))
    # Tek model: OpenAI uyumlu uç nokta (DeepSeek v4.1 flash)
    llm_base_url: str = field(default_factory=lambda: _env("KELEPEYE_LLM_BASE_URL"))
    llm_api_key: str = field(default_factory=lambda: _env("KELEPEYE_LLM_API_KEY"))
    llm_model: str = field(default_factory=lambda: _env("KELEPEYE_LLM_MODEL"))
    llm_timeout_s: float = field(default_factory=lambda: float(_env("KELEPEYE_LLM_TIMEOUT", "30") or 30))
    # Anlatım: template (varsayılan, model yok) | llm
    narrator: str = field(default_factory=lambda: (_env("KELEPEYE_NARRATOR", "template") or "template").lower())
    # Kullanım kayıtları (ilan metni ve kişisel veri tutulmaz)
    db_path: str = field(default_factory=lambda: _env("KELEPEYE_CORE_DB", str(ROOT / "data" / "core.db")))

    def llm_configured(self) -> bool:
        return bool(self.llm_base_url and self.llm_model)
