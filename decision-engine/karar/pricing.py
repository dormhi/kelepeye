"""Deterministik fiyat modeli: adil fiyat, teklif fiyatı, vazgeçme fiyatı."""
from __future__ import annotations

import re

from .catalog import Product
from .models import AnalysisContext, Finding, Listing, Pricing
from .text import fold

# Kategori bazlı amortisman: (ilk yıl kalan oran, sonraki her yıl çarpanı, taban)
DEPRECIATION = {
    "gpu": (0.78, 0.85, 0.18),
    "cpu": (0.80, 0.86, 0.20),
    "phone": (0.72, 0.80, 0.12),
    "laptop": (0.70, 0.82, 0.12),
    "desktop": (0.75, 0.84, 0.15),
    "other": (0.70, 0.82, 0.10),
}

MAX_TOTAL_RISK_DISCOUNT = 0.70  # risk indirimleri toplamı en fazla %70


def round_price(x: float) -> float:
    step = 50 if x < 10_000 else 100 if x < 50_000 else 250
    return float(round(x / step) * step)


def depreciated_value(new_price: float, category: str, age_years: float) -> float:
    first, per_year, floor = DEPRECIATION.get(category, DEPRECIATION["other"])
    if age_years <= 1:
        r = 1 - (1 - first) * max(age_years, 0.25)
    else:
        r = first * per_year ** (age_years - 1)
    return new_price * max(r, floor)


_AGE_RX = re.compile(r"\b(\d{1,2}|bir|iki|uc|dort|bes|alti)\s*(yil|sene|ay)(dir|lik|luk)?\b")
_AGE_WORDS = {"bir": 1, "iki": 2, "uc": 3, "dort": 4, "bes": 5, "alti": 6}
DEFAULT_USAGE_YEARS = 2.5


def usage_age(listing: Listing, product: Product | None, current_year: int) -> tuple[float, bool]:
    """İlanda belirtilen kullanım süresi (yıl). Yoksa tahmini (çıkış yılından bu yana, en fazla 2.5 yıl)."""
    m = _AGE_RX.search(fold(listing.description))
    if m:
        n = _AGE_WORDS.get(m.group(1)) or int(m.group(1))
        years = n / 12 if m.group(2) == "ay" else float(n)
        if 0 < years <= 15:
            return years, True
    since_release = max(0.5, current_year - product.release_year) if product else DEFAULT_USAGE_YEARS
    return min(since_release, DEFAULT_USAGE_YEARS), False


def _fmt_age(y: float) -> str:
    return f"{round(y * 12)} aylık" if y < 1 else f"{y:g} yıllık"


def compute(listing: Listing, ctx: AnalysisContext, product: Product | None,
            findings: list[Finding]) -> Pricing:
    comps = ctx.comparables
    basis_parts: list[str] = []
    base: float | None = None

    if comps.count >= 3 and comps.median:
        base = comps.median
        basis_parts.append(f"{comps.count} ikinci el emsalin medyanı")
        # Sıfır fiyatı da varsa emsali makul bantta tut (sıfırın %95'ini aşamaz)
        if ctx.new_market_price:
            base = min(base, ctx.new_market_price * 0.95)
    elif ctx.new_market_price:
        # Bugünkü sıfır fiyat zaten ürünün yaşını yansıtır; amortisman kullanım süresine göre uygulanır.
        age, stated = usage_age(listing, product, ctx.current_year)
        base = depreciated_value(ctx.new_market_price, listing.category, age)
        basis_parts.append(f"güncel sıfır fiyat ({ctx.new_market_source or 'piyasa'}) üzerinden "
                           f"{_fmt_age(age)} kullanım amortismanı{'' if stated else ' (tahmini)'}")
        if 0 < comps.count < 3 and comps.median:
            base = (base + comps.median) / 2
            basis_parts.append(f"{comps.count} emsal ile harmanlandı")

    pricing = Pricing(listed_price=listing.price, new_market_price=ctx.new_market_price,
                      used_comparables=comps)
    if base is None:
        pricing.basis = "Yeterli fiyat verisi yok"
        return pricing

    # Risk indirimleri (yüzde) -> TL'ye çevir
    total_pct = 0.0
    for f in findings:
        if f.price_impact and f.price_impact < 0:
            total_pct += -f.price_impact
    total_pct = min(total_pct, MAX_TOTAL_RISK_DISCOUNT * 100)
    for f in findings:
        if f.price_impact:
            f.price_impact = -round_price(base * (-f.price_impact) / 100) if f.price_impact < 0 else 0.0
    fair = base * (1 - total_pct / 100)
    if total_pct:
        basis_parts.append(f"ilandaki risklerden toplam %{total_pct:.0f} indirim")

    pricing.fair_price = round_price(fair)
    pricing.offer_price = round_price(min(listing.price, fair) * 0.92)
    pricing.walk_away_price = round_price(fair * 1.05)
    pricing.basis = "; ".join(basis_parts)
    return pricing


def price_findings(listing: Listing, pricing: Pricing) -> list[Finding]:
    """Fiyat konumuna göre ek bulgular (şüpheli ucuzluk, pahalılık)."""
    out: list[Finding] = []
    fair = pricing.fair_price
    if not fair:
        return out
    ratio = listing.price / fair if fair else 1
    if ratio < 0.6:
        out.append(Finding(kind="suspicious", severity="high", title="Fiyat şüpheli derecede düşük",
                           explanation=f"İlan fiyatı adil değerin yaklaşık %{ratio*100:.0f}'i. Bu seviyede fiyatlar çoğunlukla dolandırıcılık, gizlenmiş arıza veya çalıntı ürün işaretidir.",
                           rule_id="price_too_low"))
    elif ratio <= 0.95:
        out.append(Finding(kind="positive", severity="medium", title="Fiyat piyasanın altında",
                           explanation=f"İlan fiyatı adil değerin %{ratio*100:.0f}'i seviyesinde.", rule_id="price_good"))
    elif ratio > 1.15:
        out.append(Finding(kind="value_reducer", severity="medium", title="Fiyat piyasanın üstünde",
                           explanation=f"İlan fiyatı adil değerin %{ratio*100:.0f}'i seviyesinde; bu fiyattan almak için bir gerekçe (garanti, ek parça) olmalı.",
                           rule_id="price_high"))
    if pricing.new_market_price and listing.price >= pricing.new_market_price * 0.9:
        out.append(Finding(kind="value_reducer", severity="high", title="Sıfır fiyatına çok yakın",
                           explanation="İkinci el fiyat sıfır ürün fiyatına çok yakın; garantili sıfır ürün almak daha mantıklı.",
                           rule_id="near_new_price"))
    return out


def decide(listing: Listing, pricing: Pricing, findings: list[Finding], match_conf: float | None) -> tuple[str, float]:
    has_critical = any(f.severity == "critical" and f.kind in ("risk", "suspicious") for f in findings)
    high_risks = sum(1 for f in findings if f.severity == "high" and f.kind in ("risk", "suspicious"))
    medium_risks = sum(1 for f in findings if f.severity == "medium" and f.kind in ("risk", "suspicious", "value_reducer"))
    # Kullanıcının sistemiyle ciddi uyumsuzluk (ör. ağır darboğaz) da doğrudan "al" demeyi engeller
    high_risks += sum(1 for f in findings if f.severity == "high" and f.rule_id == "bottleneck")
    if medium_risks >= 2:
        high_risks += 1

    if pricing.fair_price is None:
        verdict = "avoid" if has_critical else "insufficient_data"
    elif has_critical or any(f.rule_id == "price_too_low" for f in findings):
        verdict = "avoid"
    elif listing.price <= pricing.fair_price and high_risks == 0:
        verdict = "buy"
    elif listing.price <= pricing.fair_price * 1.15:
        verdict = "negotiate"
    else:
        verdict = "avoid"

    conf = 0.35
    if match_conf:
        conf += 0.25 * match_conf
    if pricing.used_comparables.count >= 3:
        conf += 0.2
    if pricing.new_market_price:
        conf += 0.1
    if has_critical:
        conf = max(conf, 0.8)
    return verdict, round(min(conf, 0.95), 2)
