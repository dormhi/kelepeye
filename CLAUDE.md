# CLAUDE.md — KelepEye

**KelepEye** — ikinci el bilgisayar/elektronik ilanlarını (sahibinden, letgo) analiz eden Chrome eklentisi + backend + karar motoru.
Ayrıntılı plan: `docs/PLAN.md`.

**Bağlam:** complaintr.com ekibi bünyesinde, mentor ve API desteğiyle yürüyen bir girişim; ticari ama açık kaynak ve ücretsiz olması planlanan bir ürün. İlan siteleri kullanıcı tarafında sayfa okuma ile (yalnızca kullanıcının açtığı sayfa, tarama yok); forumlar ve diğer sunucu tarafı kaynaklar yalnızca izin veya resmi API ile — bkz. `docs/PLAN.md` §0 (sayfa okuma sınırları) ve §10. Hukuk/KVKK desteği ekip girişiminden. Marka kullanımı: §9.

## Ajanlar ve klasör sahipliği
- **Ana oturum:** `extension/`, `site/` (kelepeye.dormhi.com), `docs/PLAN.md`, koordinasyon.
- **Core Agent:** yalnızca `core/` (tek yapay zekâ motoru; model çağrıları, akış, fiyat zekâsı) — bkz. `docs/CORE.md`.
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
- Eklenti ve backend ilan sitelerini taramaz: yalnızca kullanıcının açtığı sayfa okunur; ilan metni kalıcı saklanmaz; emsal havuzu opt-in ve en az veriyle (PLAN §0).
- Sunucu tarafında toplanan veri (forum vb.) yalnızca izinli kaynaklardan; her kaynak için `ingestion/permissions/<kaynak>.md` (izin yoksa ingestion çalışmaz).
- Her yeni modül testle gelir. Commit mesajları Türkçe veya İngilizce, kısa ve açıklayıcı.
