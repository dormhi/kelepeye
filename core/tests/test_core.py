"""KelepEye Core testleri. Ağ yok: model uç noktası httpx.MockTransport ile taklit edilir."""
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from karar import narrative
from karar.models import AnalysisContext, Listing
from kelepeye_core import pipeline
from kelepeye_core.app import create_app
from kelepeye_core.config import CoreSettings
from kelepeye_core.llm import LLMClient, extract_json
from kelepeye_core.usage import UsageStore

LISTING = Listing.model_validate({
    "source": "sahibinden", "listing_id": "1", "url": "https://www.sahibinden.com/ilan/1",
    "title": "MSI RTX 3080 Ventus 3X 10GB", "price": 14500, "currency": "TRY", "category": "gpu",
    "description": "Oyunda kullanıldı. Ufak bir fan sesi var. Faturası yok.", "attributes": {"Marka": "MSI"},
})
CTX = AnalysisContext(product_id="gpu/nvidia/rtx-3080-10gb", new_market_price=24000, new_market_source="test")

GOOD = {"summary": "Kart makul ama fan sesi pazarlık sebebi.", "extra_findings": [],
        "questions_for_seller": ["Fan sesi ne zamandan beri var?"], "inspection_checklist": []}


def completion(content: str, finish="stop", model="deepseek-v4.1-flash"):
    return {"model": model, "choices": [{"message": {"role": "assistant", "content": content}, "finish_reason": finish}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 20}}


def client_with(responses):
    """responses: sırayla dönecek httpx.Response veya istisna listesi."""
    calls = []

    def handler(request):
        calls.append(json.loads(request.content))
        r = responses[min(len(calls) - 1, len(responses) - 1)]
        if isinstance(r, Exception):
            raise r
        return r

    llm = LLMClient("https://model.example/v1", "k", "deepseek-v4.1-flash", http=httpx.Client(transport=httpx.MockTransport(handler)))
    return llm, calls


def ok(content, **kw):
    return httpx.Response(200, json=completion(content, **kw))


SCHEMA = narrative.OUTPUT_SCHEMA


# ---------------- model istemcisi
def test_extract_json_strips_think_and_text():
    assert extract_json('<think>düşünüyorum {"a":1}</think>\nİşte: {"summary": "x"} teşekkürler') == {"summary": "x"}
    assert extract_json("JSON yok") is None
    assert extract_json("[1,2]") is None


def test_valid_response():
    llm, calls = client_with([ok(json.dumps(GOOD))])
    r = llm.chat_json(step="narrate", system="s", user="u", schema=SCHEMA)
    assert r.data == GOOD and r.error is None and r.usage.outcome == "ok"
    assert r.usage.input_tokens == 100 and r.model == "deepseek-v4.1-flash"
    body = calls[0]
    assert body["response_format"] == {"type": "json_object"} and "JSON Şemasına" in body["messages"][0]["content"]


def test_invalid_then_valid_retries_once():
    llm, calls = client_with([ok("bozuk {yanıt"), ok(json.dumps(GOOD))])
    r = llm.chat_json(step="narrate", system="s", user="u", schema=SCHEMA)
    assert r.data == GOOD and len(calls) == 2
    assert "kullanılamadı" in calls[1]["messages"][-1]["content"]
    assert r.usage.input_tokens == 200  # iki çağrının toplamı


def test_invalid_twice_gives_up():
    llm, calls = client_with([ok("hiç json yok")])
    r = llm.chat_json(step="narrate", system="s", user="u", schema=SCHEMA)
    assert r.data is None and r.usage.outcome == "invalid_output" and len(calls) == 2


def test_schema_violation_rejected():
    bad = dict(GOOD, extra_findings=[{"kind": "uydurma", "severity": "high", "title": "t", "quote": "",
                                      "explanation": "e", "evidence_ids": []}])
    llm, _ = client_with([ok(json.dumps(bad))])
    r = llm.chat_json(step="narrate", system="s", user="u", schema=SCHEMA)
    assert r.data is None and "şemaya uymuyor" in r.error


def test_server_error_retried_once_then_ok():
    llm, calls = client_with([httpx.Response(503), ok(json.dumps(GOOD))])
    assert llm.chat_json(step="n", system="s", user="u", schema=SCHEMA).data == GOOD and len(calls) == 2


def test_connection_error_fails_open():
    llm, calls = client_with([httpx.ConnectError("yok")])
    r = llm.chat_json(step="n", system="s", user="u", schema=SCHEMA)
    assert r.data is None and r.usage.outcome == "error" and "bağlantı" in r.error and len(calls) == 2


def test_client_error_not_retried():
    llm, calls = client_with([httpx.Response(429)])
    r = llm.chat_json(step="n", system="s", user="u", schema=SCHEMA)
    assert r.data is None and r.error == "model hatası 429" and len(calls) == 1


def test_truncated_response():
    llm, _ = client_with([ok('{"summary": "yarım', finish="length")])
    assert llm.chat_json(step="n", system="s", user="u", schema=SCHEMA).error == "yanıt kesildi"


def test_not_configured():
    r = LLMClient("", "", "").chat_json(step="n", system="s", user="u", schema=SCHEMA)
    assert r.data is None and r.error == "model yapılandırılmamış"


# ---------------- akış
def settings(**kw):
    return CoreSettings(core_key=kw.get("core_key", ""), llm_base_url="https://model.example/v1", llm_api_key="k",
                        llm_model="deepseek-v4.1-flash", narrator=kw.get("narrator", "llm"), db_path=":memory:")


def test_template_mode_makes_no_model_call():
    llm, calls = client_with([ok(json.dumps(GOOD))])
    a = pipeline.run(LISTING, CTX, settings(narrator="template"), llm, UsageStore(":memory:"))
    assert calls == [] and a.meta["narrator"] == "template" and a.meta["degraded"] == []
    assert [t["step"] for t in a.meta["trace"]] == ["engine"]


def test_llm_mode_uses_model_summary_and_records_usage():
    usage = UsageStore(":memory:")
    llm, _ = client_with([ok(json.dumps(GOOD))])
    a = pipeline.run(LISTING, CTX, settings(), llm, usage)
    assert a.summary == GOOD["summary"] and a.meta["narrator"] == "deepseek-v4.1-flash"
    assert "Fan sesi ne zamandan beri var?" in a.questions_for_seller
    assert [t["step"] for t in a.meta["trace"]] == ["engine", "narrate", "validate"] and a.meta["degraded"] == []
    s = usage.summary()["by_step"]
    assert s == [{"step": "narrate", "outcome": "ok", "calls": 1, "input_tokens": 100, "output_tokens": 20, "avg_ms": s[0]["avg_ms"]}]


def test_invented_price_in_summary_is_rejected():
    fake = dict(GOOD, summary="Bu karta en fazla 9.999 TL ver.")  # motorun üretmediği bir tutar
    llm, _ = client_with([ok(json.dumps(fake))])
    a = pipeline.run(LISTING, CTX, settings(), llm, UsageStore(":memory:"))
    assert "9.999" not in a.summary and "summary_rejected" in a.meta["degraded"]
    assert a.pricing.fair_price is not None  # fiyat her zaman motordan


def test_invented_quote_is_dropped():
    fake = dict(GOOD, extra_findings=[{"kind": "risk", "severity": "high", "title": "Uydurma",
                                       "quote": "kart yanmış durumda", "explanation": "e", "evidence_ids": []}])
    llm, _ = client_with([ok(json.dumps(fake))])
    a = pipeline.run(LISTING, CTX, settings(), llm, UsageStore(":memory:"))
    assert all(f.title != "Uydurma" for f in a.findings) and a.meta["validation"]["dropped_findings"] == 1


def test_model_down_falls_back_to_template():
    llm, _ = client_with([httpx.ConnectError("yok")])
    a = pipeline.run(LISTING, CTX, settings(), llm, UsageStore(":memory:"))
    assert a.meta["narrator"] == "template" and "model_unavailable" in a.meta["degraded"]
    assert a.summary and a.verdict in ("buy", "negotiate", "avoid", "insufficient_data")


def test_llm_mode_without_model_config():
    s = settings()
    s.llm_base_url = ""
    a = pipeline.run(LISTING, CTX, s, LLMClient("", "", ""), UsageStore(":memory:"))
    assert "model_not_configured" in a.meta["degraded"]


def test_same_result_as_engine_without_model():
    from karar import analyze
    llm, _ = client_with([httpx.ConnectError("yok")])
    a = pipeline.run(LISTING, CTX, settings(narrator="template"), llm, UsageStore(":memory:"))
    b = analyze(LISTING, CTX, use_llm=False)
    assert a.model_dump(exclude={"meta"}) == b.model_dump(exclude={"meta"})


# ---------------- servis
@pytest.fixture
def core():
    llm, _ = client_with([ok(json.dumps(GOOD))])
    return TestClient(create_app(settings(core_key="gizli", narrator="template"), llm, UsageStore(":memory:")))


def test_internal_key_required(core):
    body = {"listing": LISTING.model_dump(mode="json"), "context": CTX.model_dump(mode="json")}
    assert core.post("/v1/analyze", json=body).status_code == 401
    assert core.post("/v1/analyze", json=body, headers={"X-Core-Key": "yanlis"}).status_code == 401
    r = core.post("/v1/analyze", json=body, headers={"X-Core-Key": "gizli"})
    assert r.status_code == 200 and r.json()["meta"]["core_version"]
    assert core.get("/v1/usage").status_code == 401


def test_health_has_no_secrets(core):
    h = core.get("/health").json()
    assert h["ok"] and h["narrator"] == "template" and h["model_configured"] is True
    assert "gizli" not in json.dumps(h)  # iç anahtar ve model anahtarı sağlık yanıtında yok


def test_rejects_personal_fields(core):
    bad = dict(LISTING.model_dump(mode="json"), seller_phone="0555")
    assert core.post("/v1/analyze", json={"listing": bad}, headers={"X-Core-Key": "gizli"}).status_code == 422
