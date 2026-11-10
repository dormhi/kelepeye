# CLAUDE.md — KelepEye

**KelepEye** — ikinci el bilgisayar/elektronik ilanlarını (sahibinden, letgo) analiz eden Chrome eklentisi + backend + karar motoru.
Ayrıntılı plan: `docs/PLAN.md`.

**Bağlam:** complaintr.com ekibi bünyesinde, mentor ve API desteğiyle yürüyen bir girişim; ticari ama açık kaynak ve ücretsiz olması planlanan bir ürün. Tüm veri erişimi resmi yollardan (kurumsal API başvuruları, forum sahiplerinin izni). Yeni bir veri kaynağı her zaman bir resmi API/izin adaptörü olarak eklenir — bkz. `docs/PLAN.md` §0 ve §10. Marka kullanımı: §9.

## Ajanlar ve klasör sahipliği
- **Ana oturum:** `extension/`, `site/` (kelepeye.dormhi.com), `docs/PLAN.md`, koordinasyon.
- **Karar Modeli Agent:** yalnızca `decision-engine/` — bkz. `docs/agents/decision-engine.md`.
- **API Agent:** yalnızca `backend/` ve `ingestion/` — bkz. `docs/agents/api-agent.md`.
- Bir ajan kendi klasörü dışındaki dosyaları değiştirmez; ihtiyaç varsa `docs/PLAN.md` içinde not bırakır.

## Sözleşme
- Ajanlar arası tek arayüz: `shared/schemas/listing.schema.json` ve `shared/schemas/analysis.schema.json`.
- Şema değişikliği: `version` alanı artırılır, değişiklik `docs/CHANGELOG-schemas.md`'ye yazılır, diğer tarafın kodu/testleri güncellenir.

## Kurallar
- LLM sayı üretmez; fiyat/risk/darboğaz deterministik katmandan gelir. LLM yalnızca anlatır.
- İlandan yapılan alıntılar birebir olmalı; forum iddiaları kaynak URL olmadan gösterilmez.
- Satıcının kişisel verisi (ad, telefon, profil) toplanmaz, gönderilmez, loglanmaz.
- Veri yalnızca izinli kaynaklardan toplanır; her kaynak için `ingestion/permissions/<kaynak>.md` (izin yoksa ingestion çalışmaz).
- Her yeni modül testle gelir. Commit mesajları Türkçe veya İngilizce, kısa ve açıklayıcı.
