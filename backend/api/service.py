"""Analiz orkestrasyonu: bağlamı topla -> karar motorunu çağır -> önbellekle."""
from __future__ import annotations

import hashlib
import json
import logging
import sqlite3

import httpx

from karar import analyze as engine_analyze
from karar import catalog
from karar.models import Analysis, AnalysisContext, Listing

from .config import Settings
from .providers import forum, google_places, prices

log = logging.getLogger(__name__)


def cache_key(listing: Listing) -> str:
    raw = json.dumps({
        "s": listing.source, "id": listing.listing_id, "p": listing.price, "t": listing.title,
        "d": listing.description, "a": listing.attributes,
        "u": listing.user_context.model_dump() if listing.user_context else None,
    }, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def build_context(conn: sqlite3.Connection, settings: Settings, listing: Listing) -> AnalysisContext:
    ctx = AnalysisContext()
    text = listing.title + " " + " ".join(listing.attributes.values())
    m = catalog.best_match(text, listing.category)
    if m:
        ctx.product_id, ctx.product_confidence = m.product.id, m.confidence
    if listing.category in ("laptop", "desktop"):
        ctx.related_product_ids = [x.product.id for x in catalog.find_all(listing.full_text, {"cpu", "gpu"})][:2]

    if ctx.product_id:
        mp = prices.latest_market_price(conn, ctx.product_id)
        if mp:
            ctx.new_market_price, ctx.new_market_source = mp
        ctx.comparables = prices.comparables(conn, ctx.product_id, settings.comparables_window_days,
                                             exclude_hash=prices.listing_hash(listing.source, listing.listing_id))

    # Forum kanıtları: ana ürün + (laptop/masaüstü için) içindeki parçalar
    evidence = []
    for pid in [ctx.product_id, *ctx.related_product_ids]:
        p = catalog.get(pid) if pid else None
        if p:
            evidence += forum.search(conn, p, limit=6)
    for i, e in enumerate(evidence[:10], 1):
        e.id = f"e{i}"
    ctx.forum_evidence = evidence[:10]

    if listing.seller_type == "store" and listing.store_name:
        ctx.store_reviews = google_places.fetch_store_reviews(conn, settings.google_places_key,
                                                              listing.store_name, listing.city)
    return ctx


def run_analysis(settings: Settings, listing: Listing, ctx: AnalysisContext,
                 core_http: httpx.Client | None = None) -> Analysis:
    """Analizi Core'da çalıştırır (KELEPEYE_CORE_URL tanımlıysa); Core'a ulaşılamazsa motor yerelde
    modelsiz çalışır ve `meta.degraded` işaretlenir. Core tanımlı değilse eski yerel yol."""
    if not settings.core_url:
        return engine_analyze(listing, ctx)
    url = settings.core_url.rstrip("/") + "/v1/analyze"
    headers = {"X-Core-Key": settings.core_key} if settings.core_key else {}
    body = {"listing": listing.model_dump(mode="json"), "context": ctx.model_dump(mode="json")}
    try:
        if core_http is not None:
            r = core_http.post(url, json=body, headers=headers, timeout=settings.core_timeout_s)
        else:
            with httpx.Client(timeout=settings.core_timeout_s) as http:
                r = http.post(url, json=body, headers=headers)
        if r.status_code == 200:
            return Analysis.model_validate(r.json())
        log.warning("Core yanıtı %s", r.status_code)
    except (httpx.HTTPError, ValueError) as e:
        log.warning("Core'a ulaşılamadı: %s", type(e).__name__)
    a = engine_analyze(listing, ctx, use_llm=False)
    a.meta["degraded"] = ["core_unreachable"]
    return a


def analyze_listing(conn: sqlite3.Connection, settings: Settings, listing: Listing,
                    share_price: bool = False, use_cache: bool = True,
                    core_http: httpx.Client | None = None) -> Analysis:
    key = cache_key(listing)
    if use_cache:
        row = conn.execute(
            "SELECT payload FROM analyses WHERE cache_key = ? AND created_at >= datetime('now', ?)",
            (key, f"-{settings.analysis_cache_hours} hours")).fetchone()
        if row:
            a = Analysis.model_validate_json(row["payload"])
            a.meta["cached"] = True
            return a

    ctx = build_context(conn, settings, listing)
    a = run_analysis(settings, listing, ctx, core_http)

    if share_price and ctx.product_id and listing.currency == "TRY":
        flags = sorted({f.severity for f in a.findings if f.kind in ("risk", "suspicious")})
        prices.add_observation(conn, ctx.product_id, listing.source, listing.listing_id, listing.price,
                               flags, listing.city)
        a.meta["price_shared"] = True

    conn.execute("INSERT OR REPLACE INTO analyses(cache_key, product_id, verdict, payload) VALUES (?,?,?,?)",
                 (key, ctx.product_id, a.verdict, a.model_dump_json()))
    conn.commit()
    return a
