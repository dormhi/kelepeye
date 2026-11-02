"""Sıfır piyasa fiyatı ve ikinci el emsal fiyat sağlayıcıları.

Sıfır fiyatlar `market_prices` tablosundan okunur. Bu tablo:
  - admin uç noktası (POST /v1/admin/market-prices),
  - CSV import (ingestion: `python -m ingest market-prices dosya.csv`),
  - anlaşma yapılan fiyat karşılaştırma kaynaklarının adaptörleri
ile doldurulur. Anlaşması olmayan sitelerden fiyat kazıma (scraping) yapılmaz.
"""
from __future__ import annotations

import hashlib
import sqlite3
import statistics

from karar.models import Comparables


def latest_market_price(conn: sqlite3.Connection, product_id: str, max_age_days: int = 30) -> tuple[float, str] | None:
    """Son N gündeki kayıtların en düşüğü (piyasada bulunabilir en iyi sıfır fiyat)."""
    row = conn.execute(
        """SELECT price, source FROM market_prices
           WHERE product_id = ? AND currency = 'TRY' AND observed_at >= datetime('now', ?)
           ORDER BY price ASC LIMIT 1""",
        (product_id, f"-{max_age_days} days"),
    ).fetchone()
    return (row["price"], row["source"]) if row else None


def add_market_price(conn: sqlite3.Connection, product_id: str, price: float, source: str, url: str | None = None,
                     currency: str = "TRY") -> None:
    conn.execute("INSERT INTO market_prices(product_id, price, currency, source, url) VALUES (?,?,?,?,?)",
                 (product_id, price, currency, source, url))
    conn.commit()


def listing_hash(source: str, listing_id: str) -> str:
    return hashlib.sha256(f"{source}:{listing_id}".encode()).hexdigest()[:32]


def add_observation(conn: sqlite3.Connection, product_id: str, source: str, listing_id: str, price: float,
                    risk_flags: list[str], city: str | None) -> None:
    conn.execute(
        """INSERT OR IGNORE INTO price_observations(product_id, source, listing_hash, price, risk_flags, city)
           VALUES (?,?,?,?,?,?)""",
        (product_id, source, listing_hash(source, listing_id), price, " ".join(sorted(risk_flags)), city),
    )
    conn.commit()


def comparables(conn: sqlite3.Connection, product_id: str, window_days: int, exclude_hash: str | None = None) -> Comparables:
    """Riskli (kritik bulgulu) gözlemler hariç, son N gündeki emsal fiyat dağılımı.

    Aynı ilanın birden fazla fiyatı varsa (fiyat düşürme) en günceli alınır.
    """
    rows = conn.execute(
        """SELECT listing_hash, price, risk_flags FROM price_observations
           WHERE product_id = ? AND observed_at >= datetime('now', ?)
           ORDER BY observed_at ASC""",
        (product_id, f"-{window_days} days"),
    ).fetchall()
    latest: dict[str, float] = {}
    for r in rows:
        if r["listing_hash"] == exclude_hash or "critical" in r["risk_flags"].split():
            continue
        latest[r["listing_hash"]] = r["price"]
    prices = sorted(latest.values())
    if not prices:
        return Comparables()
    # Uç değer temizliği (IQR)
    if len(prices) >= 5:
        q1, _, q3 = statistics.quantiles(prices, n=4)
        iqr = q3 - q1
        prices = [p for p in prices if q1 - 1.5 * iqr <= p <= q3 + 1.5 * iqr] or prices
    if len(prices) == 1:
        return Comparables(count=1, p25=prices[0], median=prices[0], p75=prices[0])
    q = statistics.quantiles(prices, n=4, method="inclusive")
    return Comparables(count=len(prices), p25=round(q[0]), median=round(statistics.median(prices)), p75=round(q[2]))
