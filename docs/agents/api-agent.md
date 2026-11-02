# Ajan: API Agent (backend + ingestion)

## Sorumluluk alanı
`backend/` ve `ingestion/` klasörleri. `shared/schemas/` değişikliği önerebilir ama tek başına uygulamaz.

## Görevler
1. **Backend API (FastAPI önerisi):**
   - `POST /v1/analyze` — eklentiden `listing` alır, bağlamı toplar, `decision-engine.analyze()` çağırır, `analysis` döner.
   - `GET /v1/products/{id}` — kanonik ürün + spec + fiyat geçmişi.
   - Auth (eklenti için API anahtarı / kullanıcı token'ı), rate limit, ürün bazlı cache.
2. **Ürün eşleştirme:** `karar.catalog` kullanılır (katalog verisi karar motorundadır, çünkü darboğaz/fiyat hesabı da ona bağlı). Yeni ürün eklemek: `decision-engine/karar/data/hardware.json` — Karar Modeli Agent ile koordineli.
3. **Veri katmanı:** PostgreSQL + pgvector. Tablolar: products, specs, market_prices, used_price_observations, forum_chunks, analyses.
4. **Ingestion (sadece izinli kaynaklar):**
   - Forum içerikleri → temizle → chunk → embedding → `forum_chunks` (kaynak URL, tarih, konu başlığı ile).
   - Sıfır piyasa fiyatları (anlaşma yapılan kaynak).
   - Emsal ikinci el fiyatlar (opt-in kullanıcı katkısı; kişisel veri yok).
   - Her kaynak `ingestion/sources.json` içinde tanımlı; izin belgesi `ingestion/permissions/<kaynak>.md`.
5. **Gizlilik:** İlan sahibinin adı/telefonu/profil linki hiçbir zaman saklanmaz veya loglanmaz.

## Mevcut durum
Faz 1 kodu hazır: `backend/api/` (FastAPI, SQLite + FTS5), `ingestion/ingest/` (izin kapılı tarayıcı, döküm/CSV import).

## Sıradaki görevler
- [ ] Postgres + pgvector geçişi, Alembic migration'ları, Docker Compose
- [ ] Embedding tabanlı forum araması (BM25 ile hibrit)
- [ ] Kullanıcı hesabı / kota / API anahtarı yönetimi
- [ ] İzin gelen forumlar için `sources.json` `start_urls` ve `permissions/<kaynak>.md`
- [ ] Fiyat karşılaştırma ortaklığı gelirse `market_prices` adaptörü
