"""Donanım kataloğu ve ilan başlığından kanonik ürün eşleştirme."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from .text import tokens

DATA = Path(__file__).parent / "data" / "hardware.json"

# Bir alias'ın hemen ardından bu tokenlar gelirse daha spesifik bir model kastediliyordur.
_VARIANT_SUFFIX = {
    "x", "xt", "xtx", "x3d", "ti", "super", "s", "k", "kf", "f", "gre", "pro", "max",
    "ultra", "plus", "p", "mini", "fe", "lite",
}


@dataclass
class Product:
    id: str
    kind: str  # gpu | cpu | phone
    name: str
    release_year: int
    perf_index: float | None = None
    vram_gb: int | None = None
    tdp_w: int | None = None
    aliases: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass
class Match:
    product: Product
    confidence: float
    alias: str


@lru_cache(maxsize=1)
def load_catalog() -> dict[str, Product]:
    raw = json.loads(DATA.read_text(encoding="utf-8"))
    out: dict[str, Product] = {}
    for kind in ("gpu", "cpu", "phone"):
        for p in raw[kind]:
            out[p["id"]] = Product(
                id=p["id"], kind=kind, name=p["name"], release_year=p["release_year"],
                perf_index=p.get("perf_index"), vram_gb=p.get("vram_gb"), tdp_w=p.get("tdp_w"),
                aliases=p.get("aliases", []), notes=p.get("notes", []),
            )
    return out


def get(product_id: str) -> Product | None:
    return load_catalog().get(product_id)


@lru_cache(maxsize=1)
def _alias_index() -> list[tuple[list[str], Product, str]]:
    idx = []
    for p in load_catalog().values():
        for a in set(p.aliases + [p.name]):
            idx.append((tokens(a), p, a))
    # Uzun alias önce
    idx.sort(key=lambda x: -len(x[0]))
    return idx


def find_all(text: str, kinds: set[str] | None = None) -> list[Match]:
    """Metinde geçen tüm katalog ürünlerini bulur (her ürün en fazla bir kez)."""
    toks = tokens(text)
    found: dict[str, Match] = {}
    for atoks, prod, alias in _alias_index():
        if kinds and prod.kind not in kinds:
            continue
        n = len(atoks)
        for i in range(len(toks) - n + 1):
            if toks[i:i + n] != atoks:
                continue
            nxt = toks[i + n] if i + n < len(toks) else None
            if nxt in _VARIANT_SUFFIX:
                continue
            # 'gb' öncesi rakam VRAM varyantını belirtir: '3060 8 gb' gibi durumlar 12GB alias'ına uymaz
            conf = min(1.0, 0.55 + 0.12 * n + (0.1 if any(c.isalpha() for c in "".join(atoks)) else 0))
            if prod.id not in found or found[prod.id].confidence < conf:
                found[prod.id] = Match(prod, conf, alias)
            break
    # Aynı tür içinde başka bir eşleşmenin alt kümesi olanları ele (ör. '3060' vs '3060 ti')
    return sorted(found.values(), key=lambda m: -m.confidence)


def best_match(text: str, kind: str | None) -> Match | None:
    kinds = {kind} if kind in ("gpu", "cpu", "phone") else None
    ms = find_all(text, kinds)
    return ms[0] if ms else None
