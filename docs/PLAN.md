# KelepEye — Proje Planı

> Ürün adı: **KelepEye** ("kelep-ay" diye okunur; kelepir + eye) · kelepeye.com · Slogan: *Kelepir mi, kazık mı? KelepEye'a sor.*
> Durum: Faz 1 MVP kodu tamam (yerel test edildi) · Son güncelleme: 2026-11-02

## 0. Proje bağlamı ve erişim stratejisi

- **Statü:** complaintr.com ekibi bünyesinde, ekip liderinin mentorluğu ve yapay zeka API desteğiyle yürütülen bir girişim. Bireysel hobi projesi değil; kurumsal başvurularla ilerleyen ticari bir ürün.
- **Model:** Açık kaynak ve kullanıcıya ücretsiz sunulması planlanıyor.
- **Veri erişimi tamamen resmi yollardan:**
  - **Sahibinden:** Kurumsal API başvurusu. Sahibinden daha önce araç ilanlarını yapay zekayla değerlendiren bir ürüne onay verip API sağladı; emsal fiyat ve ilan verisinin ana kaynağı bu API olacak.
  - **Letgo:** Resmi başvuru gönderilecek; API politikası henüz bilinmiyor.
  - **Forumlar:** Yusuf İpek (mentor) kendi forumundan erişim talep edilebileceğini söyledi; forum sahipleri önce **somut bir ürün** görmek istiyor. Diğer forumlara da kurumsal başvuru yapılacak.
  - **Fiyat karşılaştırma ve Google:** Kurumsal API başvurusu ile.
- **Sonuç:** Her veri kaynağı bir "resmi API adaptörü" olarak eklenir. Eklentinin açık sayfayı okuması kullanıcı tarafında, API gelene kadar geçerli bir yol olarak kalır.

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

- [x] Site: kelepeye.dormhi.com tanıtım sayfası + `/demo` (kurgusal ilan sitesi üzerinde eklenti akışı), `site/`, `gh-pages` dalından yayın (2026-11-10)
- [x] Demo modu: panelde "Örnek ilanlarla dene", 5 kurgusal senaryo, ayrı demo veritabanı (`extension/demo/`) (2026-11-10)

**Ajanlara notlar (2026-11-10):**
- *Karar Modeli Agent:* `overclock` kuralı olumsuzlamayı yakalamıyor. "overclock yapılmadı" ifadesi "Hız aşırtma ile kullanılmış" bulgusu üretiyor. Diğer kurallardaki gibi bir `unless` deseni gerekiyor.
- *Karar Modeli Agent:* Fiyat adil değerin çok altındayken ve ilanda kapora ya da yurt dışı cihaz gibi dolandırıcılık sinyalleri varken "Fiyat piyasanın altında" bulgusu **olumlu** olarak gösteriliyor (demo senaryosu 4). Bu durumda bulgu "şüpheli" olmalı: piyasanın çok altındaki fiyat başlı başına bir dolandırıcılık işareti.
- *Karar Modeli Agent:* Yaş garanti süresinden çıkarıldığında amortisman metni yuvarlanmıyor: "Garantisi 14 ay daha devam ediyor" → "1.16667 yıllık kullanım amortismanı" (`pricing.basis` ve özet). Yıl/ay olarak yuvarlanmalı.
- *API Agent:* `backend/tests/test_api.py::test_response_matches_shared_schema` `jsonschema` kullanıyor ama paket `backend/pyproject.toml` bağımlılıklarında yok. Temiz kurulumda (CI dahil) test `ModuleNotFoundError` ile düşüyor.

### Faz 2 — Forum bilgisi + işlemci/laptop (4 hafta)
- [ ] İzni gelen forumların `start_urls` / döküm verisi ile doldurulması (altyapı hazır)
- [ ] BM25'e ek olarak embedding tabanlı arama (pgvector) — Postgres geçişiyle
- [ ] Forum kaynaklı "bilinen sorun" kartları (kaynak linkiyle)
- [ ] CPU, laptop kategorileri; darboğaz motoru (CPU↔GPU, çözünürlük bazlı)

### Faz 3 — Telefon + emsal fiyat + ürünleşme (4+ hafta)
- [ ] Telefon kategorisi (pil sağlığı, IMEI kayıt durumu uyarısı, yurt dışı cihaz, iCloud/FRP kilidi riskleri)
- [ ] Emsal fiyat havuzu ve fiyat geçmişi grafikleri
- [ ] Gelir: bağlamsal reklam alanı (eklenti panelinde, §11 kurallarıyla); kullanıcı hesabı/kota yalnızca gerekirse
- [ ] Chrome Web Store yayını

## 6. Değerlendirme (eval) yaklaşımı
- Elle etiketlenmiş ilan seti → fiyat tahmini için MAPE, karar için doğruluk/F1.
- LLM çıktısı için: alıntılanan her ilan cümlesi gerçekten ilanda mı, verilen her sayı deterministik katmandan mı geliyor — otomatik kontrol.
- Forum iddiaları kaynak linki olmadan gösterilmez.

## 7. Riskler ve dikkat edilecekler
1. **Sahibinden/Letgo verisi:** Toplu ilan verisi yalnızca resmi API ile alınacak (kurumsal başvuru, §0). API onayı gelene kadar emsaller, eklentinin kullanıcının açtığı sayfadan okuduğu ve kullanıcı onayıyla paylaşılan fiyatlardan oluşur. API gelince `backend/api/providers/` altına resmi adaptör eklenir ve sayfa okumaya bağımlılık azalır.
2. **Google yorumları:** Resmi Places API yer başına en fazla 5 yorum döndürüyor ve ürün yorumu değil mekân yorumu veriyor; "tamamını" toplamak ToS ihlali olur. Ürün yorumu için Hepsiburada/Trendyol/Amazon TR ile ortaklık ya da forumlar daha verimli olabilir.
3. **Forum izinleri:** İzin yazılı ve kapsamı net olmalı (ticari kullanım, saklama, gösterim, atıf). Mümkünse dump/API istenmeli; scraping yükü ve kırılganlık azalır.
4. **KVKK:** İlan sahibinin kişisel verisi (isim, telefon) backend'e gönderilmez; parser bu alanları atar.
5. **LLM maliyeti/gecikme:** Ürün bazlı cache (aynı model için forum özeti tekrar üretilmez), küçük model ile çıkarım + büyük model ile yalnızca son özet.
6. **Sorumluluk:** Panelde "tavsiye niteliğindedir" notu; kesin yargı yerine gerekçeli öneri dili.

## 8. Açık sorular (birlikte karar vereceğiz)
- [x] Backend dili: Python/FastAPI (uygulandı)
- [ ] LLM sağlayıcısı ve kendi modellerinizin rolü (ör. çıkarım/NER için kendi model, özet için büyük model)?
- [ ] Barındırma: kendi sunucu / bulut?
- [ ] complaintr.com altyapısından (auth, DB, barındırma) yeniden kullanılacak parça var mı?
- [x] Ürün adı: **KelepEye**, alan adı kelepeye.com (2026-11-02)
- [x] Açık kaynak lisansı: **AGPL-3.0** (`LICENSE`). Barındırılan kopyalar da kodu açmak zorunda; ileride çift lisans (ticari) seçeneği için repo public olunca katkıcılardan CLA alınacak. API anahtarları, izin belgeleri ve ortak veri dökümleri repoya girmez (2026-11-10).
- [ ] Repo görünürlüğü: başvurular sürerken private, ilk demo/sürümle public mi?

## 9. Marka

- **Ad:** KelepEye. "Kelep-ay" diye okunur; ekler okunuşa göre gelir: *KelepEye'a sor, KelepEye'dan bak, KelepEye'ın önerisi*.
- **Anlam:** kelepir + eye (göz). "Ay" sesi aynı zamanda AI'ı da çağrıştırır. Ürünün işi gerçek kelepiri sahte kelepirden ayırmak.
- **Slogan:** *Kelepir mi, kazık mı? KelepEye'a sor.* Yan sloganlar: "Kelepiri gör, kazığı sez." · "Almadan önce bir göz at."
- **Logo fikri:** göz biçimi, gözbebeği fiyat etiketi ya da ₺ işareti. Renkler: koyu lacivert ve fırsat yeşili.
- **Ana adres:** `kelepeye.com`.
  - Ek alınacaklar: `kelepeye.com.tr`, `kelepeye.app`.
  - GitHub: `dormhi/kelepeye`. Sosyal medya: `@kelepeye`.
- **Neden KelepAI değil:** kelepai.com park edilmiş. Edinmek uzun bir süreç, aynı okunuş da trafik kaybına yol açar; ad ile adresin birebir tutması tercih edildi (2026-11-02).
- **Kontrol listesi:**
  - [ ] kelepeye.com kaydı
  - [ ] TÜRKPATENT tescil araştırması ve başvurusu: sınıf 9, 35, 42
  - [ ] Chrome Web Store'da ad çakışması
  - [ ] Sosyal medya kullanıcı adları

## 10. Başvuru takibi

| Kurum | Ne isteniyor | Durum |
|---|---|---|
| Sahibinden | Kurumsal ilan/fiyat API'si | ⬜ Mail gönderilecek |
| Letgo | Kurumsal API | ⬜ Mail gönderilecek |
| Donanım Arşivi (Yusuf İpek) | Forum içerik erişimi (tercihen döküm/API) | ⏳ Talep edildi; somut ürün/demo bekleniyor |
| DonanımHaber | Forum içerik erişimi | ⬜ |
| Techolay | Forum içerik erişimi | ⬜ |
| Akakçe / Cimri / Epey | Sıfır fiyat API'si | ⬜ |
| Google Cloud | Places API (New) kotası | ⬜ |
| Anthropic | Claude API (ekip lideri desteği) | ⏳ |

**Her API/izin başvurusunda sorulacak:** Ürün ücretsiz ve açık kaynak, gelir bağlamsal reklamdan (§11). Verinin reklam gösterilen bir arayüzde kullanılmasına ve ticari kullanıma izin var mı? Atıf/gösterim koşulları neler?

## 11. Gelir modeli

Ürün ücretsiz ve açık kaynak (AGPL-3.0); gelir ileride eklenti panelindeki küçük, bağlamsal reklamlardan. Lisans reklamın kaldırıldığı çatalları engellemez; gelirin korunması marka tescili (§9), resmi veri erişimi ve backend ile sağlanır.

**Kurallar:**
1. **Karar bağımsızlığı:** Reklam ve reklamveren bilgisi deterministik karar motoruna, fiyat tahminine ve LLM anlatımına hiçbir şekilde girdi olmaz. Analiz kodu reklam modülünü import etmez; bu bir testle korunur.
2. **Ayrı ve etiketli:** Reklam, karar/fiyat kartından görsel olarak ayrı bir alanda durur ve "Reklam" olarak etiketlenir. Satış ortaklığı (affiliate) linkleri de aynı şekilde işaretlenir.
3. **Yalnızca kendi arayüzümüzde:** Reklam sahibinden/letgo sayfalarının içine enjekte edilmez; yalnızca eklentinin kendi panelinde gösterilir (Chrome Web Store politikası).
4. **Takipsiz, bağlamsal:** Kullanıcı profillenmez, izleyen reklam ağı kullanılmaz. Reklam yalnızca bakılan ilanın kategorisine göre seçilir (ör. ekran kartı ilanında termal macun). KVKK ve "kişisel veri toplanmaz" ilkesiyle uyumlu.
5. **Kaynak koşulları:** Reklam, verisinin yanında gösterimi sözleşmeyle yasaklanmış bir kaynağın (API/forum) içeriğiyle aynı ekranda gösterilmez (§10'daki başvuru notu).
