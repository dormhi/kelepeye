"""Demo sayfası için analiz anlık görüntüsü üretir.

Statik sitede backend yok; bu yüzden extension/demo/ içindeki kurgusal ilanlar ve örnek
sıfır fiyatlar karar motorundan (LLM kapalı, şablon özet) geçirilir ve sonuç
site/demo/data.js dosyasına yazılır. Sayıların hepsi deterministik motordan gelir.

Çalıştırma (repo kökünden):  KARAR_LLM=off python site/tools/build_demo_data.py
"""
from __future__ import annotations

import json
import os
from pathlib import Path

os.environ.setdefault("KARAR_LLM", "off")

from karar import __version__, analyze, catalog  # noqa: E402
from karar.models import AnalysisContext, Listing  # noqa: E402

from karar.models import UserContext  # noqa: E402

# Demoda seçilebilen sistemler: ekran kartı ilanında işlemci, işlemci ilanında ekran kartı.
# Her kombinasyon motordan önceden hesaplanır (site statik; tarayıcıda hesap yapılmaz).
CPUS = ["Ryzen 5 2600", "Ryzen 5 3600", "Core i5-10400F", "Ryzen 5 5600", "Core i5-12400F",
        "Core i5-13600K", "Ryzen 7 5800X3D", "Ryzen 7 7800X3D", "Core i7-14700K"]
GPUS = ["GeForce GTX 1660 Super", "GeForce RTX 3060 12GB", "GeForce RTX 4070 Super",
        "Radeon RX 7800 XT", "GeForce RTX 4080 Super"]
RESOLUTIONS = ["1080p", "1440p", "4k"]

ROOT = Path(__file__).resolve().parents[2]
DEMO = ROOT / "extension" / "demo"
OUT = ROOT / "site" / "demo" / "data.js"


def _run(listing: Listing, ctx: AnalysisContext) -> dict:
    a = json.loads(analyze(listing, ctx).model_dump_json(exclude_none=True))
    # Zaman damgası çıkarılır: aynı girdi her zaman aynı dosyayı üretsin (CI karşılaştırması).
    a.get("meta", {}).pop("generated_at", None)
    a.pop("generated_at", None)
    return a


def _systems(listing: Listing, ctx: AnalysisContext) -> dict | None:
    """Ekran kartı/işlemci ilanları için: yalnızca ürün sonucu + her sistem kombinasyonunun farkı."""
    if listing.category not in ("gpu", "cpu"):
        return None
    field, options = ("current_cpu", CPUS) if listing.category == "gpu" else ("current_gpu", GPUS)
    base = _run(listing.model_copy(update={"user_context": None}), ctx)
    variants = {}
    for part in options:
        for res in RESOLUTIONS:
            uc = UserContext(use_case="gaming", target_resolution=res, **{field: part})
            full = _run(listing.model_copy(update={"user_context": uc}), ctx)
            # Yalnızca yalnızca-ürün sonucundan farklı alanlar saklanır (dosya küçük kalsın)
            variants[f"{part}|{res}"] = {k: v for k, v in full.items() if base.get(k) != v}
    uc = listing.user_context
    default = {"part": getattr(uc, field), "res": uc.target_resolution} if uc and getattr(uc, field) else None
    if default and default["part"] not in options:
        raise SystemExit(f"Demo varsayılanı listede yok: {default['part']}")
    return {"field": field, "options": options, "resolutions": RESOLUTIONS, "default": default,
            "product_only": base, "variants": variants}


def build() -> dict:
    listings = json.loads((DEMO / "listings.json").read_text(encoding="utf-8"))["listings"]
    market = json.loads((DEMO / "market-prices.json").read_text(encoding="utf-8"))
    prices = {p["product_id"]: p["price"] for p in market["prices"]}
    scenarios = []
    for item in listings:
        listing = Listing.model_validate(item["listing"])
        match = catalog.best_match(listing.title + " " + " ".join(listing.attributes.values()), listing.category)
        pid = match.product.id if match else None
        ctx = AnalysisContext(product_id=pid, product_confidence=match.confidence if match else None,
                              new_market_price=prices.get(pid), new_market_source=market["source"] if pid in prices else None)
        analysis = _run(listing, ctx)
        systems = _systems(listing, ctx)
        scenarios.append({
            "title": item["demo_title"],
            "hint": item["demo_hint"],
            "listing": listing.model_dump(exclude_none=True),
            "analysis": analysis,
            **({"systems": systems} if systems else {}),
        })
    return {"engine_version": __version__, "scenarios": scenarios}


def main() -> None:
    data = build()
    body = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    OUT.write_text("// Otomatik üretildi: site/tools/build_demo_data.py — elle düzenlemeyin.\n"
                   f"window.KELEPEYE_DEMO = {body};\n", encoding="utf-8")
    for s in data["scenarios"]:
        print(f"{s['title']}: {s['analysis']['verdict']}")


if __name__ == "__main__":
    main()
