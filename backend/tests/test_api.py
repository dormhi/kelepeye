import os

import httpx
import pytest

os.environ["KARAR_LLM"] = "off"

from fastapi.testclient import TestClient  # noqa: E402

from api.config import Settings  # noqa: E402
from api.main import create_app  # noqa: E402
from api.providers import google_places, prices  # noqa: E402
from ingest.store import insert_thread  # noqa: E402


@pytest.fixture
def app(tmp_path):
    s = Settings(db_path=str(tmp_path / "t.db"), api_keys={"k1"}, admin_key="adm", google_places_key=None,
                 analysis_cache_hours=12, comparables_window_days=60, rate_limit_per_minute=100, cors_origins=[])
    return create_app(s)


@pytest.fixture
def client(app):
    return TestClient(app)


H = {"X-API-Key": "k1"}

LISTING = {
    "source": "sahibinden", "listing_id": "1234567", "url": "https://www.sahibinden.com/ilan/1234567",
    "title": "MSI RTX 3080 Ventus 3X 10GB", "price": 14500, "currency": "TRY", "category": "gpu",
    "description": "Oyunda kullanıldı, mining yapılmadı. Faturası yok.", "attributes": {"Marka": "MSI"},
    "seller_type": "individual",
}


def test_auth_required(client):
    r = client.post("/v1/analyze", json={"listing": LISTING})
    assert r.status_code == 401


def test_rejects_unknown_fields(client):
    bad = dict(LISTING, seller_phone="0555")
    r = client.post("/v1/analyze", json={"listing": bad}, headers=H)
    assert r.status_code == 422  # kişisel veri alanları sözleşmede yok


def test_full_flow(app, client):
    conn = app.state.conn
    # forum bilgisi
    insert_thread(conn, "donanimarsivi", "https://forum.example/threads/rtx-3080-isinma.1/", "RTX 3080 bellek ısınması",
                  "2024-01-01", ["RTX 3080 kartımda GDDR6X bellek sıcaklığı 104 dereceye çıkıyor, termal pad değiştirince düzeldi. " * 2])
    insert_thread(conn, "donanimarsivi", "https://forum.example/threads/rtx-3080-ti.2/", "RTX 3080 Ti sorunu",
                  "2024-01-01", ["3080 Ti kartımda coil whine sorunu var, bu sadece Ti modeli ile ilgili bir mesaj. " * 2])
    # sıfır fiyat + emsaller
    r = client.post("/v1/admin/market-prices", headers={"X-Admin-Key": "adm"},
                    json=[{"product_id": "gpu/nvidia/rtx-3080-10gb", "price": 26000, "source": "test"}])
    assert r.status_code == 200
    for i, p in enumerate([13000, 14000, 15000, 15500, 16000]):
        prices.add_observation(conn, "gpu/nvidia/rtx-3080-10gb", "sahibinden", f"x{i}", p, [], None)

    r = client.post("/v1/analyze", json={"listing": LISTING, "share_price": True}, headers=H)
    assert r.status_code == 200, r.text
    a = r.json()
    assert a["product"]["canonical_id"] == "gpu/nvidia/rtx-3080-10gb"
    assert a["pricing"]["used_comparables"]["count"] == 5
    assert a["pricing"]["new_market_price"] == 26000
    assert a["verdict"] in ("buy", "negotiate", "avoid")
    forum = [f for f in a["findings"] if f.get("rule_id") == "forum_refs"]
    assert forum and all("rtx-3080-isinma" in e["url"] for e in forum[0]["evidence"])  # Ti mesajı gelmemeli
    assert a["meta"]["price_shared"] is True

    # önbellek
    r2 = client.post("/v1/analyze", json={"listing": LISTING}, headers=H)
    assert r2.json()["meta"].get("cached") is True

    # paylaşılan fiyat emsale eklendi
    p = client.get("/v1/products/gpu/nvidia/rtx-3080-10gb", headers=H).json()
    assert p["comparables"]["count"] == 6


def test_product_search(client):
    r = client.get("/v1/products/search", params={"q": "rx 6700 xt"}, headers=H)
    assert r.json()[0]["id"] == "gpu/amd/rx-6700-xt"


def test_admin_forbidden(client):
    assert client.get("/v1/admin/stats").status_code == 403


def test_comparables_outlier_and_critical_filter(app):
    conn = app.state.conn
    pid = "gpu/amd/rx-6600"
    for i, p in enumerate([7000, 7200, 7400, 7600, 7800, 1000]):
        prices.add_observation(conn, pid, "sahibinden", f"o{i}", p, [], None)
    prices.add_observation(conn, pid, "sahibinden", "crit", 2000, ["critical"], None)
    c = prices.comparables(conn, pid, 60)
    assert c.count == 5 and c.median == 7400


def test_google_places_parsing(app):
    def handler(req: httpx.Request):
        assert req.headers["X-Goog-Api-Key"] == "gk"
        return httpx.Response(200, json={"places": [{
            "displayName": {"text": "Örnek Bilgisayar"}, "rating": 3.1, "userRatingCount": 42,
            "googleMapsUri": "https://maps.google.com/?cid=1",
            "reviews": [{"text": {"text": "Garanti sürecinde çok sorun yaşadım."}}],
        }]})
    c = httpx.Client(transport=httpx.MockTransport(handler))
    r = google_places.fetch_store_reviews(app.state.conn, "gk", "Örnek Bilgisayar", "İstanbul", client=c)
    assert r.rating == 3.1 and r.review_count == 42 and r.reviews
    # önbellekten gelir (istemci verilmeden)
    r2 = google_places.fetch_store_reviews(app.state.conn, "gk", "Örnek Bilgisayar", "İstanbul")
    assert r2.name == "Örnek Bilgisayar"


def test_response_matches_shared_schema(client):
    import json
    from pathlib import Path

    import jsonschema
    root = Path(__file__).resolve().parents[2] / "shared" / "schemas"
    r = client.post("/v1/analyze", json={"listing": LISTING}, headers=H)
    jsonschema.validate(r.json(), json.loads((root / "analysis.schema.json").read_text()))
    jsonschema.validate(LISTING, json.loads((root / "listing.schema.json").read_text()))
