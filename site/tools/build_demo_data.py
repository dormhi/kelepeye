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

ROOT = Path(__file__).resolve().parents[2]
DEMO = ROOT / "extension" / "demo"
OUT = ROOT / "site" / "demo" / "data.js"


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
        analysis = json.loads(analyze(listing, ctx).model_dump_json(exclude_none=True))
        # Zaman damgası çıkarılır: aynı girdi her zaman aynı dosyayı üretsin (CI karşılaştırması).
        analysis.get("meta", {}).pop("generated_at", None)
        analysis.pop("generated_at", None)
        scenarios.append({
            "title": item["demo_title"],
            "hint": item["demo_hint"],
            "listing": listing.model_dump(exclude_none=True),
            "analysis": analysis,
        })
    return {"engine_version": __version__, "scenarios": scenarios}


def main() -> None:
    data = build()
    body = json.dumps(data, ensure_ascii=False, indent=1)
    OUT.write_text("// Otomatik üretildi: site/tools/build_demo_data.py — elle düzenlemeyin.\n"
                   f"window.KELEPEYE_DEMO = {body};\n", encoding="utf-8")
    for s in data["scenarios"]:
        print(f"{s['title']}: {s['analysis']['verdict']}")


if __name__ == "__main__":
    main()
