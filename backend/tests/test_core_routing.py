"""Backend → KelepEye Core iletimi. Core gerçek uygulamasıyla (TestClient) çalışır; ağ yok."""
import json
import os
from pathlib import Path

import httpx
import jsonschema
import pytest

os.environ["KARAR_LLM"] = "off"

from fastapi.testclient import TestClient  # noqa: E402

from api.config import Settings  # noqa: E402
from api.main import create_app  # noqa: E402

core_app = pytest.importorskip("kelepeye_core.app")
from kelepeye_core.config import CoreSettings  # noqa: E402
from kelepeye_core.llm import LLMClient  # noqa: E402
from kelepeye_core.usage import UsageStore  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
H = {"X-API-Key": "k1"}
LISTING = {
    "source": "sahibinden", "listing_id": "1234567", "url": "https://www.sahibinden.com/ilan/1234567",
    "title": "MSI RTX 3080 Ventus 3X 10GB", "price": 14500, "currency": "TRY", "category": "gpu",
    "description": "Oyunda kullanıldı, mining yapılmadı. Faturası yok. Ufak bir fan sesi var.",
    "attributes": {"Marka": "MSI"}, "seller_type": "individual",
}


def backend(tmp_path, name, core_url=None, core_key=None, core_http=None):
    s = Settings(db_path=str(tmp_path / f"{name}.db"), api_keys={"k1"}, admin_key="adm", google_places_key=None,
                 analysis_cache_hours=12, comparables_window_days=60, rate_limit_per_minute=100, cors_origins=[],
                 core_url=core_url, core_key=core_key)
    c = TestClient(create_app(s, core_http=core_http))
    c.post("/v1/admin/market-prices", headers={"X-Admin-Key": "adm"},
           json=[{"product_id": "gpu/nvidia/rtx-3080-10gb", "price": 26000, "source": "test"}])
    return c


@pytest.fixture
def core():
    s = CoreSettings(core_key="ic-anahtar", llm_base_url="", llm_api_key="", llm_model="", narrator="template", db_path=":memory:")
    return TestClient(core_app.create_app(s, LLMClient("", "", ""), UsageStore(":memory:")))


def test_via_core_matches_local_engine(tmp_path, core):
    local = backend(tmp_path, "local").post("/v1/analyze", json={"listing": LISTING}, headers=H)
    via = backend(tmp_path, "core", "http://core", "ic-anahtar", core).post("/v1/analyze", json={"listing": LISTING}, headers=H)
    assert local.status_code == via.status_code == 200
    a, b = local.json(), via.json()
    assert b["meta"]["core_version"] and b["meta"]["degraded"] == []
    assert [t["step"] for t in b["meta"]["trace"]] == ["engine"]
    a.pop("meta"), b.pop("meta")
    assert a == b  # Core'a taşımak sonucu değiştirmez


def test_via_core_matches_shared_schema(tmp_path, core):
    schema = json.loads((ROOT / "shared" / "schemas" / "analysis.schema.json").read_text())
    r = backend(tmp_path, "core", "http://core", "ic-anahtar", core).post("/v1/analyze", json={"listing": LISTING}, headers=H)
    jsonschema.validate(r.json(), schema)


def test_core_unreachable_falls_back(tmp_path):
    def down(request):
        raise httpx.ConnectError("Core kapalı")

    c = backend(tmp_path, "down", "http://core", "ic-anahtar", httpx.Client(transport=httpx.MockTransport(down)))
    r = c.post("/v1/analyze", json={"listing": LISTING}, headers=H)
    assert r.status_code == 200
    j = r.json()
    assert j["meta"]["degraded"] == ["core_unreachable"] and j["meta"]["narrator"] == "template"
    assert j["pricing"]["fair_price"]  # analiz yine de tam


def test_wrong_core_key_falls_back(tmp_path, core):
    r = backend(tmp_path, "badkey", "http://core", "yanlis", core).post("/v1/analyze", json={"listing": LISTING}, headers=H)
    assert r.status_code == 200 and r.json()["meta"]["degraded"] == ["core_unreachable"]


def test_core_sends_no_extra_fields(tmp_path):
    seen = []

    def spy(request):
        seen.append(json.loads(request.content))
        return httpx.Response(503)

    backend(tmp_path, "spy", "http://core", "k", httpx.Client(transport=httpx.MockTransport(spy))).post(
        "/v1/analyze", json={"listing": LISTING}, headers=H)
    body = seen[0]
    assert set(body) == {"listing", "context"}
    assert "seller_phone" not in json.dumps(body) and body["listing"]["title"] == LISTING["title"]
