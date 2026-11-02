"""Kaynak yapılandırması ve izin kontrolü.

Her kaynak `ingestion/sources.json` içinde tanımlıdır. Bir kaynak ancak `permission.granted == true` ise
işlenir; izin belgesi `ingestion/permissions/<kaynak>.md` dosyasında tutulur.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

CONFIG = Path(__file__).resolve().parents[1] / "sources.json"
PERMISSIONS_DIR = Path(__file__).resolve().parents[1] / "permissions"


class PermissionError_(Exception):
    pass


@dataclass
class Selectors:
    thread_link: str = ""
    next_page: str = ""
    thread_title: str = ""
    post_body: str = ""
    post_date: str = ""
    thread_next_page: str = ""


@dataclass
class Source:
    name: str
    display_name: str
    base_url: str
    software: str
    mode: str  # "dump" | "crawl" | "api"
    granted: bool
    granted_by: str | None
    granted_at: str | None
    scope: str | None
    start_urls: list[str] = field(default_factory=list)
    selectors: Selectors = field(default_factory=Selectors)
    delay_seconds: float = 3.0
    max_threads_per_run: int = 200
    max_pages_per_thread: int = 20
    respect_robots: bool = True

    def require_permission(self) -> None:
        if not self.granted:
            raise PermissionError_(
                f"'{self.name}' için yazılı izin kaydı yok. İzin gelince sources.json'da permission.granted=true yapın "
                f"ve izin metnini {PERMISSIONS_DIR / (self.name + '.md')} dosyasına ekleyin.")
        doc = PERMISSIONS_DIR / f"{self.name}.md"
        if not doc.exists():
            raise PermissionError_(f"İzin belgesi eksik: {doc}")


def load_sources(path: Path = CONFIG) -> dict[str, Source]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    out = {}
    for s in raw["sources"]:
        perm = s.get("permission", {})
        crawl = s.get("crawl", {})
        out[s["name"]] = Source(
            name=s["name"], display_name=s["display_name"], base_url=s["base_url"], software=s.get("software", "unknown"),
            mode=s.get("mode", "dump"), granted=bool(perm.get("granted")), granted_by=perm.get("granted_by"),
            granted_at=perm.get("granted_at"), scope=perm.get("scope"),
            start_urls=crawl.get("start_urls", []), selectors=Selectors(**crawl.get("selectors", {})),
            delay_seconds=crawl.get("delay_seconds", 3.0), max_threads_per_run=crawl.get("max_threads_per_run", 200),
            max_pages_per_thread=crawl.get("max_pages_per_thread", 20), respect_robots=crawl.get("respect_robots", True),
        )
    return out
