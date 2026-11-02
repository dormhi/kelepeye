# İkinci El Elektronik Analiz Asistanı — Proje Planı

> Çalışma adı: **ikinciel-analiz** (ürün adı sonra belirlenecek)
> Durum: Faz 1 MVP kodu tamam (yerel test edildi) · Son güncelleme: 2026-11-02

## 1. Hedef

Sahibinden, Letgo (sonra Dolap, Facebook Marketplace vb.) üzerinde **bilgisayar ve elektronik** ilanlarını
(ekran kartı, işlemci, laptop, telefon, hazır sistem) açan kullanıcıya, ilan sayfasının yanında bir panelde şunu veren Chrome eklentisi:

- **Karar:** Al / Pazarlık yap / Alma
- **Fiyat:** İlan fiyatı · sıfır piyasa fiyatı · ikinci el emsal aralığı · *bence olması gereken fiyat* · *teklif fiyatı* · *vazgeçme fiyatı*
- **Gerekçeler:** Hangi özellik iyi, hangi cümle şüpheli, hangi ifade değeri düşürüyor (ilan metninden alıntıyla)
- **Teknik değerlendirme:** Bilinen kronik sorunlar (forum bilgisi), darboğaz analizi, nesil/garanti/destek durumu
- **Satıcıya sorulacak sorular** ve kontrol listesi (test, fatura, IMEI, seri no vb.)

## 2. Mimari (üst seviye)

```
┌────────────────────┐      ┌─────────────────────────────┐
│ Chrome Eklentisi   │ HTTPS│ Backend API (FastAPI)       │
│ (MV3)              │─────▶│  /analyze  /products  /auth │
│ • content script   │      │  • ilan normalizasyonu      │
│   (sahibinden,     │◀─────│  • ürün eşleştirme          │
│    letgo parser)   │ JSON │  • fiyat servisi            │
│ • side panel UI    │      │  • RAG (forum bilgisi)      │
└────────────────────┘      │  • Karar Motoru çağrısı     │
                            └──────────┬──────────────────┘
                                       │
         ┌─────────────────────────────┼──────────────────────────┐
         ▼                             ▼                          ▼
┌─────────────────┐        ┌──────────────────────┐   ┌──────────────────────┐
│ PostgreSQL      │        │ Karar Motoru         │   │ Ingestion Workerları │
│ + pgvector      │        │ (decision-engine)    │   │ • forum içerikleri   │
│ • ürün kataloğu │        │ • kural tabanlı risk │   │   (izinli kaynaklar) │
│ • spec tabloları│        │ • fiyat modeli       │   │ • piyasa fiyatları   │
│ • fiyat geçmişi │        │ • darboğaz hesabı    │   │ • ikinci el emsaller │
│ • forum chunk'ları        │ • LLM özet/gerekçe   │   │ • yorum kaynakları   │
└─────────────────┘        └──────────────────────┘   └──────────────────────┘
```

**Temel ilke:** LLM *karar vermez, gerekçelendirir.* Fiyat tahmini, risk puanı ve darboğaz hesabı
deterministik/istatistiksel katmanda yapılır; LLM bu sayıları + forum kanıtlarını alıp okunabilir, alıntılı
ve tutarlı bir özet yazar. Böylece halüsinasyonlu fiyat ve "uydurma kronik sorun" riski düşer, sonuçlar test edilebilir olur.

## 3. Modüller ve sahiplik

| Modül | Klasör | Sahibi |
|---|---|---|
| Chrome eklentisi (parser + side panel) | `extension/` | Ana oturum (biz) |
| Backend API, auth, DB, entegrasyonlar | `backend/` | **API Agent** |
| Veri toplama (forum, fiyat, emsal) | `ingestion/` | **API Agent** |
| Karar modeli, risk, fiyat, darboğaz, prompt'lar | `decision-engine/` | **Karar Modeli Agent** |
| Ortak sözleşmeler (JSON Schema) | `shared/schemas/` | Ortak — değişiklik iki tarafın onayıyla |

Ajanların görev tanımları: [`docs/agents/decision-engine.md`](agents/decision-engine.md), [`docs/agents/api-agent.md`](agents/api-agent.md).
İki ajan arasındaki tek bağ `shared/schemas/` altındaki sözleşmedir: `listing.schema.json` (girdi) ve `analysis.schema.json` (çıktı).

## 4. Veri kaynakları ve durumları

| Kaynak | Ne için | Erişim yolu | Durum |
|---|---|---|---|
| Donanım Arşivi forum | Kronik sorunlar, kullanıcı deneyimi, ikinci el tavsiyeleri | Site sahibinden izin (Yusuf İpek'e mail atıldı) → tercihen veri dump/API | ⏳ Yanıt bekleniyor (XenForo adaptörü + döküm içe aktarıcı hazır) |
| DonanımHaber forum | Aynı + ikinci el pazar başlıkları | İzin talebi gönderilecek | ⬜ |
| Techolay forum | Aynı | İzin talebi gönderilecek | ⬜ (adaptör hazır, izin kapısı kapalı) |
| Google yorumları | Mağaza satıcı puanı/yorumları | Places API (New), yer başına en fazla 5 yorum, 7 gün önbellek | ✅ Kod hazır — `GOOGLE_PLACES_API_KEY` gerekli |
| Sıfır piyasa fiyatı | Referans fiyat | Admin API + CSV import hazır; Akakçe/Cimri/Epey ile ortaklık/API görüşmesi | 🟡 Veri girişi bekliyor |
| İkinci el emsaller | Emsal fiyat aralığı | Eklentinin kullanıcı tarafında gördüğü ilanlar (anonim, opt-in) + izinli kaynaklar | ✅ Kod hazır (opt-in, IQR uç değer temizliği) |
| Spec veritabanı | Darboğaz, nesil, güç tüketimi | `decision-engine/karar/data/hardware.json` (63 GPU, 44 CPU, 32 telefon; yaklaşık endeksler) | ✅ v1 — ekip gözden geçirmeli |

## 5. Yol haritası

### Faz 0 — Temel ✅
- [x] Repo iskeleti, plan, ajan rolleri
- [x] `listing.schema.json` + `analysis.schema.json` (v0.2.0) ve backend'de şema sözleşme testi
- [x] CI (GitHub Actions: pytest)
- [ ] GitHub repo (bu oturumdan push için erişim bekleniyor)

### Faz 1 — MVP ✅ (kod) / 🟡 (gerçek veriyle doğrulama)
- [x] Eklenti: sahibinden + letgo ayrıştırıcıları, KVKK temizliği (telefon/e-posta gizleme, satıcı adı okunmaz)
- [x] Side panel: karar kartı, fiyat bandı, ana yorum, bulgular (alıntı + kanıt linki), satıcıya sorular, teslim kontrol listesi, ayarlar
- [x] Backend: `/v1/analyze`, ürün eşleştirme, emsal/sıfır fiyat, forum RAG (FTS5/BM25), Google Places, önbellek, API anahtarı, hız limiti
- [x] Karar motoru: 40+ risk kuralı (GPU/CPU/laptop/telefon/dolandırıcılık), fiyat modeli, darboğaz/VRAM/PSU analizi, Claude ile doğrulanmış anlatım
- [x] Ingestion: izin kapılı XenForo tarayıcı (robots.txt, hız sınırı), JSONL döküm içe aktarma, CSV fiyat import, kaynak silme
- [x] Uçtan uca test: Chromium'a yüklenen eklenti + çalışan backend ile fixture ilan
- [ ] Ayrıştırıcıların gerçek sahibinden/letgo sayfalarında doğrulanması (seçiciler canlı sayfada test edilmedi)
- [ ] Gerçek Claude API anahtarıyla anlatım katmanının denenmesi
- [ ] 100 gerçek ilanlık değerlendirme seti (elle etiketlenmiş: makul fiyat + karar)

### Faz 2 — Forum bilgisi + işlemci/laptop (4 hafta)
- [ ] İzni gelen forumların `start_urls` / döküm verisi ile doldurulması (altyapı hazır)
- [ ] BM25'e ek olarak embedding tabanlı arama (pgvector) — Postgres geçişiyle
- [ ] Forum kaynaklı "bilinen sorun" kartları (kaynak linkiyle)
- [ ] CPU, laptop kategorileri; darboğaz motoru (CPU↔GPU, çözünürlük bazlı)

### Faz 3 — Telefon + emsal fiyat + ürünleşme (4+ hafta)
- [ ] Telefon kategorisi (pil sağlığı, IMEI kayıt durumu uyarısı, yurt dışı cihaz, iCloud/FRP kilidi riskleri)
- [ ] Emsal fiyat havuzu ve fiyat geçmişi grafikleri
- [ ] Kullanıcı hesabı, kota, ödeme (freemium)
- [ ] Chrome Web Store yayını

## 6. Değerlendirme (eval) yaklaşımı
- Elle etiketlenmiş ilan seti → fiyat tahmini için MAPE, karar için doğruluk/F1.
- LLM çıktısı için: alıntılanan her ilan cümlesi gerçekten ilanda mı, verilen her sayı deterministik katmandan mı geliyor — otomatik kontrol.
- Forum iddiaları kaynak linki olmadan gösterilmez.

## 7. Riskler ve dikkat edilecekler
1. **Sahibinden/Letgo kullanım koşulları:** Platformlar toplu otomatik veri çekmeyi (crawling) yasaklıyor ve bot korumaları sert. Eklentinin kullanıcının *zaten açtığı* sayfayı okuması güvenli bölge; arka planda toplu ilan taraması hukuki ve teknik risk. Emsal verisini bu yüzden opt-in kullanıcı katkısı + izinli kaynaklarla kurmayı öneriyorum.
2. **Google yorumları:** Resmi Places API yer başına en fazla 5 yorum döndürüyor ve ürün yorumu değil mekân yorumu veriyor; "tamamını" toplamak ToS ihlali olur. Ürün yorumu için Hepsiburada/Trendyol/Amazon TR ile ortaklık ya da forumlar daha verimli olabilir.
3. **Forum izinleri:** İzin yazılı ve kapsamı net olmalı (ticari kullanım, saklama, gösterim, atıf). Mümkünse dump/API istenmeli; scraping yükü ve kırılganlık azalır.
4. **KVKK:** İlan sahibinin kişisel verisi (isim, telefon) backend'e gönderilmez; parser bu alanları atar.
5. **LLM maliyeti/gecikme:** Ürün bazlı cache (aynı model için forum özeti tekrar üretilmez), küçük model ile çıkarım + büyük model ile yalnızca son özet.
6. **Sorumluluk:** Panelde "tavsiye niteliğindedir" notu; kesin yargı yerine gerekçeli öneri dili.

## 8. Açık sorular (birlikte karar vereceğiz)
- [x] Backend dili: Python/FastAPI (uygulandı)
- [ ] LLM sağlayıcısı ve kendi modellerinizin rolü (ör. çıkarım/NER için kendi model, özet için büyük model)?
- [ ] Barındırma: kendi sunucu / bulut?
- [ ] complaintr.com altyapısından (auth, DB, scraping altyapısı) yeniden kullanılacak parça var mı?
- [ ] Ürün adı ve repo görünürlüğü (private öneriliyor)
