# ikinciel-analiz

Sahibinden ve Letgo'daki ikinci el bilgisayar/elektronik ilanlarını (ekran kartı, işlemci, laptop, telefon) analiz eden,
yapay zeka destekli Chrome eklentisi. İlanı, piyasa fiyatını, ikinci el emsalleri ve forum bilgisini birleştirip
**al / pazarlık yap / alma** kararı, adil fiyat, teklif fiyatı ve gerekçeli özet üretir.

| Klasör | İçerik |
|---|---|
| `extension/` | Chrome MV3 eklentisi (ilan parser'ları + side panel) |
| `backend/` | API (analiz uç noktası, ürün eşleştirme, DB) |
| `decision-engine/` | Karar modeli: risk, fiyat, darboğaz, LLM özet |
| `ingestion/` | İzinli kaynaklardan veri toplama |
| `shared/schemas/` | Modüller arası JSON sözleşmeleri |
| `docs/` | Plan ve ajan görev tanımları |

Plan: [docs/PLAN.md](docs/PLAN.md)
