# KelepEye Core

Ürünün tek yapay zekâ motoru: iç ağda çalışan Python servisi. Plan ve kararlar: [`docs/CORE.md`](../docs/CORE.md).

- Deterministik karar motoru (`decision-engine/karar`) kütüphane olarak çağrılır; fiyat, risk ve darboğaz oradan gelir.
- Tek model (DeepSeek v4.1 flash), OpenAI uyumlu uç nokta; model yalnızca anlatır, çıktısı şemaya göre doğrulanır ve denetlenir.
- Model kapalı, yapılandırılmamış ya da hatalıysa analiz durmaz: şablon özet kullanılır, `meta.degraded` işaretlenir.
- Kullanım kaydı (`core_usage`): adım, model, token, süre, sonuç. İlan metni ve kişisel veri tutulmaz.

## Çalıştırma

```bash
pip install -e decision-engine -e core
```

```bash
KELEPEYE_CORE_KEY=yerel-anahtar uvicorn kelepeye_core.app:create_app --factory --port 8790
```

Backend'i Core'a bağlamak için backend'de `KELEPEYE_CORE_URL=http://127.0.0.1:8790` ve aynı `KELEPEYE_CORE_KEY`.

Modelle anlatım: `KELEPEYE_NARRATOR=llm`, `KELEPEYE_LLM_BASE_URL`, `KELEPEYE_LLM_API_KEY`, `KELEPEYE_LLM_MODEL` (bkz. `.env.example`).

Docker (derleme bağlamı depo kökü):

```bash
docker build -f core/Dockerfile -t kelepeye-core .
```

## Uç noktalar (iç)

| Uç nokta | Açıklama |
|---|---|
| `GET /health` | Sürüm, anlatım modu, model yapılandırılmış mı (anahtar içermez) |
| `POST /v1/analyze` | `{listing, context}` → analiz; `X-Core-Key` gerekir |
| `GET /v1/usage` | Adım ve sonuca göre çağrı/token/süre özeti; `X-Core-Key` gerekir |

## Test

```bash
KARAR_LLM=off pytest -q core/tests
```
