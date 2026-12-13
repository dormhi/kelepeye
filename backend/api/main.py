"""FastAPI uygulaması.

Çalıştırma:  uvicorn api.main:app --reload --port 8787   (backend/ klasöründen)
"""
from __future__ import annotations

import logging
import threading
import time
from collections import defaultdict, deque

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from karar import __version__ as engine_version
from karar import catalog
from karar.models import Analysis, Listing

from . import service
from .config import Settings, get_settings
from .db import connect
from .providers import prices

logging.basicConfig(level=logging.INFO)


class AnalyzeRequest(BaseModel):
    listing: Listing
    share_price: bool = Field(False, description="Kullanıcı onayı: ilan fiyatı anonim olarak emsal havuzuna eklensin")
    use_cache: bool = True


class MarketPriceIn(BaseModel):
    product_id: str
    price: float = Field(gt=0)
    source: str
    url: str | None = None
    currency: str = "TRY"


def create_app(settings: Settings | None = None, core_http=None) -> FastAPI:
    settings = settings or get_settings()
    if settings.core_url and core_http is None:
        import httpx  # Core'a giden bağlantılar tek istemciden (havuzlu) yapılır
        core_http = httpx.Client(timeout=settings.core_timeout_s)
    conn = connect(settings.db_path)
    lock = threading.Lock()
    hits: dict[str, deque] = defaultdict(deque)

    app = FastAPI(title="KelepEye API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=r"^chrome-extension://[a-p]{32}$|^http://localhost(:\d+)?$",
        allow_methods=["GET", "POST"], allow_headers=["*"],
    )

    def auth(request: Request, x_api_key: str | None = Header(default=None)) -> str:
        if settings.api_keys and x_api_key not in settings.api_keys:
            raise HTTPException(401, "Geçersiz API anahtarı")
        ident = x_api_key or (request.client.host if request.client else "anon")
        now = time.time()
        q = hits[ident]
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= settings.rate_limit_per_minute:
            raise HTTPException(429, "Çok fazla istek; bir dakika sonra tekrar deneyin")
        q.append(now)
        return ident

    def admin(x_admin_key: str | None = Header(default=None)) -> None:
        if not settings.admin_key or x_admin_key != settings.admin_key:
            raise HTTPException(403, "Yetkisiz")

    @app.get("/health")
    def health():
        n = conn.execute("SELECT count(*) FROM forum_chunks").fetchone()[0]
        return {"ok": True, "engine": engine_version, "forum_chunks": n}

    @app.post("/v1/analyze", response_model=Analysis, response_model_exclude_none=True)
    def analyze(req: AnalyzeRequest, _: str = Depends(auth)):
        # SQLite bağlantısı paylaşımlı; yazmaları sırala. (Postgres'e geçince havuz kullanılacak.)
        with lock:
            return service.analyze_listing(conn, settings, req.listing, req.share_price, req.use_cache, core_http)

    @app.get("/v1/products/search")
    def product_search(q: str, kind: str | None = None, _: str = Depends(auth)):
        ms = catalog.find_all(q, {kind} if kind else None)[:10]
        return [{"id": m.product.id, "name": m.product.name, "confidence": round(m.confidence, 2)} for m in ms]

    @app.get("/v1/products/{product_id:path}")
    def product(product_id: str, _: str = Depends(auth)):
        p = catalog.get(product_id)
        if not p:
            raise HTTPException(404, "Ürün bulunamadı")
        mp = prices.latest_market_price(conn, p.id)
        comps = prices.comparables(conn, p.id, settings.comparables_window_days)
        history = conn.execute(
            """SELECT date(observed_at) AS day, min(price) AS min, avg(price) AS avg, count(*) AS n
               FROM price_observations WHERE product_id = ? GROUP BY day ORDER BY day DESC LIMIT 90""",
            (p.id,)).fetchall()
        return {
            "product": p.__dict__, "new_market_price": mp[0] if mp else None,
            "new_market_source": mp[1] if mp else None, "comparables": comps.model_dump(),
            "price_history": [dict(r) for r in history],
        }

    @app.post("/v1/admin/market-prices", dependencies=[Depends(admin)])
    def add_market_prices(items: list[MarketPriceIn]):
        bad = [i.product_id for i in items if not catalog.get(i.product_id)]
        if bad:
            raise HTTPException(422, f"Bilinmeyen ürün id: {bad}")
        with lock:
            for i in items:
                prices.add_market_price(conn, i.product_id, i.price, i.source, i.url, i.currency)
        return {"added": len(items)}

    @app.get("/v1/admin/stats", dependencies=[Depends(admin)])
    def stats():
        q = lambda sql: conn.execute(sql).fetchone()[0]  # noqa: E731
        return {
            "analyses": q("SELECT count(*) FROM analyses"),
            "observations": q("SELECT count(*) FROM price_observations"),
            "market_prices": q("SELECT count(*) FROM market_prices"),
            "forum_chunks_by_source": {r[0]: r[1] for r in conn.execute(
                "SELECT source, count(*) FROM forum_chunks GROUP BY source")},
        }

    app.state.conn = conn
    return app


app = create_app()
