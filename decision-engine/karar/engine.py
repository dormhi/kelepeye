"""Karar motoru giriş noktası: analyze(listing, context) -> Analysis"""
from __future__ import annotations

from datetime import datetime, timezone

from . import __version__, bottleneck, catalog, narrative, pricing, rules
from .models import (Analysis, AnalysisContext, Evidence, Finding, Listing, Pricing,
                     ProductRef)

BASE_QUESTIONS = {
    "gpu": [
        "Kartın faturası ve ilk alım tarihi nedir? İlk sahibi misiniz?",
        "Mining'de veya 7/24 render/AI işinde kullanıldı mı?",
        "Hiç tamir gördü mü, fan veya termal pad değişti mi?",
        "Oyun altında sıcaklık (GPU + hotspot + bellek) değerlerini gösteren bir ekran görüntüsü atabilir misiniz?",
    ],
    "cpu": [
        "İşlemci hangi anakartta, hangi soğutucuyla kullanıldı? Hız aşırtma yapıldı mı?",
        "Pinler/kontakt yüzeyi sağlam mı? Yakın plan fotoğraf atabilir misiniz?",
        "Fatura ve kutusu var mı?",
    ],
    "phone": [
        "e-Devlet'ten IMEI kayıt durumu temiz mi? Cihaz Türkiye'den mi alındı?",
        "Pil sağlığı yüzde kaç? Ayarlar ekranının fotoğrafını atabilir misiniz?",
        "Hiç parça değişimi yapıldı mı (ekran, pil, kamera)? 'Bilinmeyen parça' uyarısı var mı?",
        "iCloud/Google hesabından çıkış yapıldı mı?",
    ],
    "laptop": [
        "Pil döngü sayısı ve sağlık durumu nedir?",
        "Hiç tamir gördü mü, kasa açıldı mı? Menteşeler sağlam mı?",
        "Oyun/yük altında sıcaklıklar ve fan sesi nasıl?",
        "Fatura ve garanti durumu nedir?",
    ],
    "desktop": [
        "Parçaların faturaları var mı? Hangi parçalar ne zaman alındı?",
        "Güç kaynağının marka/modeli nedir?",
        "Mining veya 7/24 kullanım oldu mu?",
    ],
}
BASE_CHECKS = {
    "gpu": [
        "Kartı kendi gözünle bir sistemde 15-20 dk stres testinde (ör. FurMark/3DMark) çalıştır; artifact ve sıcaklığı izle.",
        "GPU-Z ile model, BIOS sürümü ve bellek tipini doğrula.",
        "Güç konnektörlerinde erime/kararma, PCB'de bükülme ve vida izlerine bak.",
        "Fanları tek tek dinle; rulman sesi veya tıkırtı olmamalı.",
    ],
    "cpu": ["Pinleri/kontaktları büyüteçle kontrol et.", "Bir sistemde açılıp stres testinde stabil kaldığını gör."],
    "phone": [
        "*#06# ile IMEI'yi kutu ve faturayla karşılaştır; e-Devlet'ten sorgula.",
        "Ayarlar > Genel > Hakkında'da parça geçmişini kontrol et (iPhone).",
        "Face ID/Touch ID, kameralar, hoparlör, mikrofon ve şarjı test et.",
        "Hesaplardan çıkış yapılıp sıfırlandığını gör.",
    ],
    "laptop": [
        "Ekranda ölü piksel testini yap; menteşeleri açıp kapat.",
        "Tüm portları ve klavyeyi test et; pil raporunu al.",
        "10 dk yük altında sıcaklık ve fan sesini kontrol et.",
    ],
    "desktop": ["Sistemi açıp BIOS'ta parçaları doğrula.", "Stres testinde sıcaklık ve stabiliteyi kontrol et."],
}

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}


def _product_for(listing: Listing, ctx: AnalysisContext):
    if ctx.product_id:
        p = catalog.get(ctx.product_id)
        if p:
            return p, ctx.product_confidence or 0.9
    m = catalog.best_match(listing.title + " " + " ".join(listing.attributes.values()), listing.category)
    if m:
        return m.product, m.confidence
    return None, None


def _store_findings(ctx: AnalysisContext) -> list[Finding]:
    r = ctx.store_reviews
    if not r or r.rating is None:
        return []
    ev = [Evidence(source="google", url=r.url, title=r.name)] if r.url else []
    if r.rating < 3.5 and (r.review_count or 0) >= 5:
        return [Finding(kind="risk", severity="medium", title=f"Mağaza puanı düşük ({r.rating:.1f}/5)",
                        explanation=f"{r.name} için {r.review_count} Google yorumunun ortalaması düşük; yorumlarda iade/garanti şikâyetlerine bak.",
                        evidence=ev, rule_id="store_rating_low")]
    if r.rating >= 4.3 and (r.review_count or 0) >= 20:
        return [Finding(kind="positive", severity="low", title=f"Mağaza puanı iyi ({r.rating:.1f}/5)",
                        explanation=f"{r.name}, {r.review_count} Google yorumunda yüksek puana sahip.",
                        evidence=ev, rule_id="store_rating_good")]
    return []


def analyze(listing: Listing, ctx: AnalysisContext | None = None, use_llm: bool | None = None) -> Analysis:
    ctx = ctx or AnalysisContext()
    product, match_conf = _product_for(listing, ctx)
    related = [p for p in (catalog.get(i) for i in ctx.related_product_ids) if p]
    if not related and listing.category in ("laptop", "desktop"):
        related = [m.product for m in catalog.find_all(listing.full_text, {"cpu", "gpu"})][:2]

    findings = rules.run_rules(listing)
    bneck, tech = bottleneck.analyze(listing, product, related)
    findings += tech
    findings += _store_findings(ctx)

    price = pricing.compute(listing, ctx, product, findings)
    findings += pricing.price_findings(listing, price)

    if ctx.forum_evidence:
        findings.append(Finding(kind="technical", severity="info",
                                title=f"Forumlarda {len(ctx.forum_evidence)} ilgili tartışma",
                                explanation="Bu ürünle ilgili forum kaynakları bulundu; ayrıntılar kaynak linklerinde.",
                                evidence=ctx.forum_evidence[:3], rule_id="forum_refs"))

    verdict, conf = pricing.decide(listing, price, findings, match_conf)
    findings.sort(key=lambda f: (SEVERITY_ORDER[f.severity], f.kind == "positive"))

    a = Analysis(
        product=ProductRef(canonical_id=product.id, display_name=product.name, match_confidence=round(match_conf, 2)) if product else None,
        verdict=verdict, confidence=conf, pricing=price, findings=findings, bottleneck=bneck,
        questions_for_seller=list(BASE_QUESTIONS.get(listing.category, [])),
        inspection_checklist=list(BASE_CHECKS.get(listing.category, [])),
        summary="",
        meta={"engine_version": __version__, "generated_at": datetime.now(timezone.utc).isoformat(), "narrator": "template"},
    )
    a.summary = narrative.template_summary(a, listing)

    if use_llm is None:
        use_llm = narrative.llm_enabled()
    if use_llm:
        data = narrative.narrate(a, listing, ctx.forum_evidence, ctx.store_reviews)
        if "error" in data:
            a.meta["llm_error"] = data["error"]
        else:
            a.meta["validation"] = narrative.apply_llm(a, listing, ctx.forum_evidence, data)
            a.meta["narrator"] = data.get("_model", narrative.MODEL)
    return a


__all__ = ["analyze", "Analysis", "AnalysisContext", "Listing", "Pricing"]
