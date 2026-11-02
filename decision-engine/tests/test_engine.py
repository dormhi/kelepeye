import os

import pytest

os.environ["KARAR_LLM"] = "off"

from karar import analyze  # noqa: E402
from karar.catalog import best_match, find_all  # noqa: E402
from karar.models import AnalysisContext, Comparables, Listing, Pricing, UserContext  # noqa: E402
from karar.narrative import apply_llm, summary_numbers_ok  # noqa: E402
from karar.text import fold, quote_in_text  # noqa: E402


def L(title, desc, price=10000, category="gpu", **kw):
    return Listing(source="sahibinden", listing_id="1", url="https://www.sahibinden.com/ilan/1",
                   title=title, price=price, category=category, description=desc, **kw)


def rule_ids(a):
    return {f.rule_id for f in a.findings}


# ---------------- eşleştirme

@pytest.mark.parametrize("text,kind,expected", [
    ("MSI RTX3060Ti Gaming X", "gpu", "gpu/nvidia/rtx-3060-ti"),
    ("Asus RTX 3060 12GB Dual", "gpu", "gpu/nvidia/rtx-3060-12gb"),
    ("RTX 4070 Ti Super 16GB", "gpu", "gpu/nvidia/rtx-4070-ti-super"),
    ("RTX 4070 Ti", "gpu", "gpu/nvidia/rtx-4070-ti"),
    ("Sapphire RX 6700 XT Pulse", "gpu", "gpu/amd/rx-6700-xt"),
    ("Ryzen 7 5800X3D kutulu", "cpu", "cpu/amd/ryzen-7-5800x3d"),
    ("Ryzen 5 5600X", "cpu", "cpu/amd/ryzen-5-5600x"),
    ("Ryzen 5 5600 tray", "cpu", "cpu/amd/ryzen-5-5600"),
    ("iPhone 13 Pro 256 GB", "phone", "phone/apple/iphone-13-pro"),
    ("Temiz iPhone 13 128GB", "phone", "phone/apple/iphone-13"),
    ("İntel i5 12400F", "cpu", "cpu/intel/i5-12400f"),
])
def test_matching(text, kind, expected):
    m = best_match(text, kind)
    assert m and m.product.id == expected


def test_1080p_not_gtx1080():
    assert not find_all("RX 6600 1080p oyunlarda harika", {"gpu"}) or \
        all(m.product.id != "gpu/nvidia/gtx-1080" for m in find_all("RX 6600 1080p oyunlarda harika", {"gpu"}))


def test_fold_keeps_length():
    s = "İŞLEMCİ Çok Güzel ığüşöç"
    assert len(fold(s)) == len(s)


# ---------------- kurallar

def test_mining_denial_vs_usage():
    a = analyze(L("RTX 3080", "Mining yapılmadı, oyunda kullanıldı."))
    assert "mining_denied" in rule_ids(a) and "mining_used" not in rule_ids(a)
    b = analyze(L("RTX 3080", "6 ay mining rig içinde çalıştı."))
    assert "mining_used" in rule_ids(b)


def test_critical_makes_avoid():
    ctx = AnalysisContext(comparables=Comparables(count=5, p25=9000, median=10000, p75=11000))
    a = analyze(L("RTX 3070", "Ekranda çizgi oluyor bazen, ona göre alın.", price=5000), ctx)
    assert a.verdict == "avoid"
    assert any(f.rule_id == "artifact" and f.quote for f in a.findings)


def test_quote_is_verbatim():
    desc = "Kart temiz. Faturası yoktur ama kutusu var. Pazarlık yok."
    listing = L("RX 6600", desc)
    a = analyze(listing)
    quoted = [f for f in a.findings if f.quote]
    assert quoted
    for f in quoted:
        assert quote_in_text(f.quote, listing.full_text)


def test_phone_rules():
    ctx = AnalysisContext(comparables=Comparables(count=4, median=30000, p25=28000, p75=32000))
    a = analyze(L("iPhone 13", "Pil sağlığı %78. Yurt dışından getirildi, kayıtsız.", price=25000, category="phone"), ctx)
    ids = rule_ids(a)
    assert "battery_health" in ids and "imei_unregistered" in ids
    assert a.pricing.fair_price < 30000


def test_scam_deposit():
    a = analyze(L("RTX 4090", "Kargo ile gönderirim, kapora atarsanız ayırırım.", price=30000))
    assert a.verdict == "avoid"


def test_negated_scratch_not_flagged():
    a = analyze(L("iPhone 14", "Çizik yoktur, kırık yoktur.", category="phone"))
    assert "scratches" not in rule_ids(a) and "cracked" not in rule_ids(a)


# ---------------- fiyat & karar

def test_buy_when_cheap_and_clean():
    ctx = AnalysisContext(comparables=Comparables(count=10, p25=9000, median=10000, p75=11000))
    a = analyze(L("RX 6600", "Garantisi devam ediyor, faturalı.", price=9200), ctx)
    assert a.verdict == "buy"
    assert a.pricing.offer_price <= 9200


def test_too_cheap_is_suspicious():
    ctx = AnalysisContext(comparables=Comparables(count=10, p25=9000, median=10000, p75=11000))
    a = analyze(L("RX 6600", "Temiz.", price=4000), ctx)
    assert a.verdict == "avoid" and "price_too_low" in rule_ids(a)


def test_new_price_depreciation():
    ctx = AnalysisContext(new_market_price=20000, new_market_source="test", current_year=2026)
    a = analyze(L("RTX 4060", "Temiz.", price=12000), ctx)
    assert a.pricing.fair_price and 8000 < a.pricing.fair_price < 17000


def test_insufficient_data():
    a = analyze(L("Bilinmeyen kart", "Temiz.", category="other"))
    assert a.verdict == "insufficient_data" and a.pricing.fair_price is None


def test_bottleneck():
    a = analyze(L("RTX 4090", "Temiz", price=60000, user_context=UserContext(current_cpu="Ryzen 5 1600", target_resolution="1080p")))
    assert a.bottleneck and a.bottleneck.assessment == "severe"


# ---------------- LLM doğrulama

def test_summary_number_validation():
    p = Pricing(listed_price=14500, fair_price=13000, offer_price=12000, walk_away_price=13700)
    assert summary_numbers_ok("Fiyatı 14.500 TL ama bence 13.000 TL olmalı, 12.000 TL teklif et.", p, [])
    assert not summary_numbers_ok("Bence 11.000 TL eder.", p, [])


def test_apply_llm_drops_fabricated_quotes():
    listing = L("RX 6600", "Kart temiz, faturası var.")
    a = analyze(listing, use_llm=False)
    n = len(a.findings)
    rep = apply_llm(a, listing, [], {
        "summary": "Karar: AL. Bence 99.999 TL eder.",
        "extra_findings": [
            {"kind": "positive", "severity": "low", "title": "Faturalı", "quote": "faturası var", "explanation": "x", "evidence_ids": []},
            {"kind": "risk", "severity": "high", "title": "Uydurma", "quote": "kart yanık kokuyor", "explanation": "x", "evidence_ids": []},
            {"kind": "risk", "severity": "high", "title": "Kanıtsız", "quote": "", "explanation": "x", "evidence_ids": ["e9"]},
        ],
        "questions_for_seller": ["Kaç ay kullanıldı?"], "inspection_checklist": [],
    })
    assert len(a.findings) == n + 1
    assert rep["dropped_findings"] == 2 and rep["summary_rejected"]
    assert "Kaç ay kullanıldı?" in a.questions_for_seller


def test_usage_age_from_description():
    from karar.pricing import usage_age
    from karar.catalog import get
    p = get("gpu/nvidia/rtx-3080-10gb")
    assert usage_age(L("RTX 3080", "Kart 2 yıldır kullanılıyor."), p, 2026) == (2.0, True)
    assert usage_age(L("RTX 3080", "6 aylık, garantili."), p, 2026) == (0.5, True)
    years, stated = usage_age(L("RTX 3080", "Temiz kart."), p, 2026)
    assert years == 2.5 and not stated  # eski üründe bile tahmini kullanım 2.5 yılı geçmez


def test_multiple_medium_risks_block_buy():
    ctx = AnalysisContext(comparables=Comparables(count=10, p25=14000, median=16000, p75=17000))
    a = analyze(L("RTX 3080", "Mining yapılmadı. Faturası yok. Fanda tıkırtı sesi var.", price=13000), ctx)
    assert a.verdict == "negotiate"
