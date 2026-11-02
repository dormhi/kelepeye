# Ajan: API Agent (backend + ingestion)

## Sorumluluk alanı
`backend/` ve `ingestion/` klasörleri. `shared/schemas/` değişikliği önerebilir ama tek başına uygulamaz.

## Görevler
1. **Backend API (FastAPI önerisi):**
   - `POST /v1/analyze` — eklentiden `listing` alır, bağlamı toplar, `decision-engine.analyze()` çağırır, `analysis` döner.
   - `GET /v1/products/{id}` — kanonik ürün + spec + fiyat geçmişi.
   - Auth (eklenti için API anahtarı / kullanıcı token'ı), rate limit, ürün bazlı cache.
2. **Ürün eşleştirme:** "rtx3060 12 gb msi ventus" → `gpu/nvidia/rtx-3060-12gb` (+ partner model). Katalog + fuzzy + gerekirse küçük model.
3. **Veri katmanı:** PostgreSQL + pgvector. Tablolar: products, specs, market_prices, used_price_observations, forum_chunks, analyses.
4. **Ingestion (sadece izinli kaynaklar):**
   - Forum içerikleri → temizle → chunk → embedding → `forum_chunks` (kaynak URL, tarih, konu başlığı ile).
   - Sıfır piyasa fiyatları (anlaşma yapılan kaynak).
   - Emsal ikinci el fiyatlar (opt-in kullanıcı katkısı; kişisel veri yok).
   - Her kaynak için `ingestion/sources/<kaynak>/` + izin belgesi referansı `ingestion/sources/<kaynak>/PERMISSION.md`.
5. **Gizlilik:** İlan sahibinin adı/telefonu/profil linki hiçbir zaman saklanmaz veya loglanmaz.

## İlk görevler (Faz 1)
- [ ] `listing.schema.json` v0.1'i gözden geçir
- [ ] FastAPI iskeleti + `/v1/analyze` (karar motoru mock ile) + testler
- [ ] DB şeması + migration'lar (Alembic)
- [ ] GPU kanonik kataloğu (en az son 4 nesil NVIDIA/AMD/Intel) ve eşleştirici
- [ ] Docker Compose (api + postgres)
