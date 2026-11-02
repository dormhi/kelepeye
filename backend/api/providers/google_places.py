"""Google Places API (New) ile mağaza puanı/yorumları.

Resmi API kullanılır; Google yer başına en fazla 5 yorum döndürür. Sonuçlar 7 gün önbelleklenir.
Sadece `seller_type == "store"` ve mağaza adı olan ilanlarda çağrılır (bireysel satıcı sorgulanmaz).
"""
from __future__ import annotations

import json
import logging
import sqlite3

import httpx

from karar.models import StoreReviews

log = logging.getLogger(__name__)

SEARCH_URL = "https://places.googleapis.com/v1/places:searchText"
FIELD_MASK = "places.id,places.displayName,places.rating,places.userRatingCount,places.reviews,places.googleMapsUri"


def _cache_get(conn: sqlite3.Connection, key: str) -> StoreReviews | None:
    row = conn.execute(
        "SELECT payload FROM store_reviews_cache WHERE store_key = ? AND fetched_at >= datetime('now','-7 days')",
        (key,)).fetchone()
    return StoreReviews.model_validate_json(row["payload"]) if row else None


def fetch_store_reviews(conn: sqlite3.Connection, api_key: str | None, store_name: str, city: str | None,
                        client: httpx.Client | None = None) -> StoreReviews | None:
    if not api_key or not store_name:
        return None
    key = f"{store_name.lower().strip()}|{(city or '').lower().strip()}"
    cached = _cache_get(conn, key)
    if cached:
        return cached
    query = f"{store_name} {city or ''} bilgisayar".strip()
    try:
        c = client or httpx.Client(timeout=8.0)
        r = c.post(SEARCH_URL, json={"textQuery": query, "languageCode": "tr", "regionCode": "TR", "pageSize": 1},
                   headers={"X-Goog-Api-Key": api_key, "X-Goog-FieldMask": FIELD_MASK})
        r.raise_for_status()
        places = r.json().get("places") or []
    except (httpx.HTTPError, ValueError) as e:
        log.warning("Google Places hatası: %s", e)
        return None
    if not places:
        return None
    p = places[0]
    res = StoreReviews(
        name=(p.get("displayName") or {}).get("text", store_name),
        rating=p.get("rating"),
        review_count=p.get("userRatingCount"),
        reviews=[(rv.get("text") or {}).get("text", "") for rv in (p.get("reviews") or []) if rv.get("text")][:5],
        url=p.get("googleMapsUri"),
    )
    conn.execute("INSERT OR REPLACE INTO store_reviews_cache(store_key, payload, fetched_at) VALUES (?,?,datetime('now'))",
                 (key, res.model_dump_json()))
    conn.commit()
    return res


def parse_cached(payload: str) -> StoreReviews:
    return StoreReviews.model_validate(json.loads(payload))
