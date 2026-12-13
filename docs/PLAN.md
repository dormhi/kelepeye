# KelepEye — Proje Planı

> Ürün adı: **KelepEye** ("kelep-ay" diye okunur; kelepir + eye) · kelepeye.com · Slogan: *Kelepir mi, kazık mı? KelepEye'a sor.*
> Durum: Faz 1 MVP kodu tamam (yerel test edildi), demo ve site yayında · Son güncelleme: 2026-11-11

## 0. Proje bağlamı ve erişim stratejisi

- **Statü:** complaintr.com ekibi bünyesinde, ekip liderinin mentorluğu ve yapay zeka API desteğiyle yürütülen bir girişim. Bireysel hobi projesi değil; ticari bir ürün.
- **Model:** Açık kaynak ve kullanıcıya ücretsiz sunulması planlanıyor.
- **Veri erişimi (karar: 2026-11-11, mentor görüşüyle):**
  - **İlan siteleri (sahibinden, letgo vb.): kullanıcı tarafında sayfa okuma.** Büyük ilan siteleri üçüncü taraflara ilan okuma API'si vermiyor; benzer eklentiler de bu yolla çalışıyor. Eklenti yalnızca kullanıcının kendi açtığı ilan sayfasını, kendi tarayıcısında okur. Bu yöntem hukuken gri bölgede ama savunulabilir; aşağıdaki sınırlar bu yüzden kural niteliğindedir.
  - **Forumlar: yalnızca izinle.** Forum içeriğini sunucuda toplayıp dizinlemek veri tabanı hakkı (FSEK m.80) kapsamına girer. İzin kapısı (`ingestion/permissions/<kaynak>.md`) değişmez. Donanım Arşivi (Yusuf İpek) somut ürün/demo bekliyor; demo hazır.
  - **Sıfır fiyat ve Google:** Fiyat karşılaştırma siteleriyle ortaklık/API ve Google Places API (resmi).
  - **Sahibinden / Letgo ile iletişim:** İzin şartı değil, iş birliği amaçlı. Bir ortaklık olursa resmi adaptör `backend/api/providers/` altına eklenir.
- **Hukuk ve KVKK desteği:** Ekip girişiminden (complaintr.com) alınıyor. Reklam/ticari kullanım konusu yayından önce avukatla netleştirilecek (§11).

### Sayfa okuma sınırları (kural)
1. **Tarama yok:** Eklenti yalnızca kullanıcının açtığı sayfayı okur. Arka planda başka ilan açmaz, sayfa listesi gezmez, sunucu tarafında ilan sitelerine istek atılmaz, bot/erişim korumaları aşılmaz.
2. **Satıcıyla işimiz yok:** Satıcı adı, telefonu, profili okunmaz; açıklamadaki iletişim bilgileri maskelenir; hiçbiri gönderilmez, saklanmaz, loglanmaz.
3. **İlan metni kalıcı saklanmaz:** Backend ilan metnini yalnızca analiz için işler. Analiz önbelleği kısa süreli tutulur ve süresi dolunca silinir.
4. **Emsal havuzu en az veriyle:** Yalnızca kullanıcı onayıyla (opt-in); ürün kimliği, fiyat, tarih, şehir, risk etiketleri ve tekrar sayımı önlemek için ilan kimliğinin tek yönlü özeti. İlan numarası, URL, başlık veya açıklama tutulmaz. Kayıtlar sınırlı süre saklanır.
5. **İlan içeriği yeniden yayınlanmaz:** İlan metni/fotoğrafı KelepEye sitesinde veya başka bir yerde gösterilmez; panelde yalnızca analiz için kısa, birebir alıntılar yer alır.
6. **Marka:** Site adları ve logoları ortaklık izlenimi verecek şekilde kullanılmaz.
7. **Geri adım hazırlığı:** Bir site itiraz ederse (ihtar, kullanım koşulu değişikliği) ilgili ayrıştırıcı hızla kapatılabilmeli; kaynak başına açma/kapama ayarı tutulur.

> **Çekirdek (KelepEye Core):** tek yapay zekâ motoru; kararlar, mimari ve kilometre taşları [`CORE.md`](CORE.md)'de (2026-11-11). Sistemde tek model var: DeepSeek v4.1 flash. Jev yalnızca geliştirme sırasında tasarım danışmanı, ürünün parçası değil.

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
| İlan sayfası (sahibinden, letgo) | Analiz edilen ilanın kendisi | Kullanıcı tarafında sayfa okuma (§0 sınırları) | ✅ Ayrıştırıcılar hazır — canlı sayfada doğrulanmadı |
| İkinci el emsaller | Emsal fiyat aralığı | Kullanıcıların açtığı ilanların fiyatları (anonim, opt-in, §0 kural 4) | ✅ Kod hazır (opt-in, IQR uç değer temizliği) |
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
- [x] Ayrıştırıcıların gerçek sahibinden/letgo sayfalarında doğrulanması (2026-11-11; 4 sahibinden + 2 letgo ilanı, kullanıcının kendi Chrome'unda). Bulunan ve düzeltilenler:
  - sahibinden: özellik tablosu `dl > div > dt/dd` yapısına geçmiş (eskiden boş geliyordu); konum `p.classifiedLocation`; fiyat ve sayfa yolu JSON-LD'den. **Kategori, tüm kategorileri içeren site menüsünden okunuyordu** (her ilan "ekran kartı" sayılabilirdi) → JSON-LD `BreadcrumbList`. Satıcı türü "Kimden" alanından; mağaza adı yalnızca mağaza ilanında, boş kalıp öğeler atlanarak.
  - letgo: `data-aut-id` öğeleri kalkmış (eski seçiciler hiç çalışmıyordu) → `listing-name`, `listing-feature-list-item`, `listing-description`, `summary-lower`; JSON-LD'deki `offers.seller` satıcı adı içerdiği için okunmuyor; letgo'da güvenilir mağaza işareti yok → `seller_type: unknown`.
  - İlan tarihi artık okunuyor (`posted_at`, "08 Kasım 2026" ve "13 Eki 2026" biçimleri).
  - Gerçek sayfalar repoya kaydedilmedi (satıcı verisi ve başkasının içeriği); yapıyı taklit eden kurgusal test sayfaları + `extension/tests/parsers.mjs`.
  - Not: sahibinden ilk girişte bot doğrulaması gösteriyor; Claude'un kendi tarayıcısında insan girişiyle bile geçilemedi. Eklenti kullanıcının oturumunda çalıştığı için etkilenmez.
- [ ] Gerçek Claude API anahtarıyla anlatım katmanının denenmesi
- [ ] 100 gerçek ilanlık değerlendirme seti (elle etiketlenmiş: makul fiyat + karar)

- [x] Site: kelepeye.dormhi.com tanıtım sayfası + `/demo` (kurgusal ilan sitesi üzerinde eklenti akışı), `site/`, `web` dalından yayın (2026-11-10)
- [x] Demo modu: panelde "Örnek ilanlarla dene", 5 kurgusal senaryo, ayrı demo veritabanı (`extension/demo/`) (2026-11-10)

**Sayfa okuma sınırlarına uyum (§0, 2026-11-11 denetimi):** Kural 1, 2, 5, 6 kodda karşılanıyor (eklenti yalnızca kendi backend'ine istek atıyor; satıcı alanları okunmuyor, açıklamadaki telefon/e-posta maskeleniyor; backend ilan sitelerine istek atmıyor). Eksikler:
- [ ] *API Agent — kural 3:* `analyses` tablosu hiç temizlenmiyor; analiz yükü ilandan birebir alıntılar içerdiği için `ANALYSIS_CACHE_HOURS` dolan kayıtlar silinmeli (uygulama açılışında ve periyodik).
- [ ] *API Agent — kural 4:* `price_observations` için saklama süresi yok; emsal penceresinin (`COMPARABLES_WINDOW_DAYS`) belirgin ötesindeki kayıtlar silinmeli (öneri: 180 gün).
- [x] *Ana oturum — kural 7:* Kaynak başına kapatma eklentide hazır (2026-11-11): Ayarlar → Siteler'de sahibinden/letgo açma/kapama; kapalı sitede sayfa hiç ayrıştırılmaz, analiz reddedilir, panel durumu söyler. Test: `extension/tests/sources.mjs`.
- [ ] *API Agent — kural 7:* Uzaktan kapatma uç noktası `GET /v1/sources` → `{"disabled": ["letgo"]}` (eklentinin API anahtarıyla, önbelleklenebilir). Liste ortam değişkeninden okunabilir (ör. `DISABLED_SOURCES=letgo`). Eklenti yanıtı 6 saat önbellekler; uç nokta yokken (404) hiçbir kaynak kapalı sayılmaz.

**Ajanlara notlar (2026-11-10):**
- *Karar Modeli Agent:* `overclock` kuralı olumsuzlamayı yakalamıyor. "overclock yapılmadı" ifadesi "Hız aşırtma ile kullanılmış" bulgusu üretiyor. Diğer kurallardaki gibi bir `unless` deseni gerekiyor.
- *Karar Modeli Agent:* Fiyat adil değerin çok altındayken ve ilanda kapora ya da yurt dışı cihaz gibi dolandırıcılık sinyalleri varken "Fiyat piyasanın altında" bulgusu **olumlu** olarak gösteriliyor (demo senaryosu 4). Bu durumda bulgu "şüpheli" olmalı: piyasanın çok altındaki fiyat başlı başına bir dolandırıcılık işareti.
- *Karar Modeli Agent:* Yaş garanti süresinden çıkarıldığında amortisman metni yuvarlanmıyor: "Garantisi 14 ay daha devam ediyor" → "1.16667 yıllık kullanım amortismanı" (`pricing.basis` ve özet). Yıl/ay olarak yuvarlanmalı.
- ~~*API Agent:* `jsonschema` backend test bağımlılıklarında yoktu~~ → 2026-12-14 `backend` dev bağımlılığına ve CI kurulumuna eklendi.

**Darboğaz ve kullanıcı sistemi (2026-11-11):** Darboğaz için kullanıcının sistemi yalnızca kendi girdiği ayarlardan gelir (işlemci, ekran kartı, çözünürlük, kullanım); eklenti bilgisayarı taramaz. Panelde "Senin sistemin" satırı: ekran kartı ilanında işlemci, işlemci ilanında ekran kartı gösterilir; "Sistemime göre değerlendir" kapatılınca ilan yalnızca ürün olarak değerlendirilir ve hiçbir kullanıcı bilgisi gönderilmez. Sistem girilmemişse satır bunu söyler ve ayarlara götürür. Laptop/masaüstü ilanları kendi içindeki parçalarla değerlendirilir. Site demosunda sistem seçimi var: ekran kartı ilanlarında 9 işlemci, işlemci ilanında 5 ekran kartı ve 3 çözünürlük; her kombinasyon motordan önceden hesaplanır, "Belirtme" yalnızca ürün demektir (senaryo 3: Ryzen 5 2600 ile PAZARLIK YAP, 7800X3D ile veya yalnızca ürün olarak AL). Test: `extension/tests/system.mjs`.

**KelepEye Core M0 (2026-12-14):** `core/` servisi yazıldı (OpenAI uyumlu tek model istemcisi, JSON doğrulama ve bir kez yeniden deneme, fail-open, kullanım kaydı, `meta.trace`/`meta.degraded`, iç anahtar, Dockerfile). Koordinasyon notu — ana oturum M0 için sahiplik dışı iki küçük değişiklik yaptı: `backend/api/service.py` + `config.py` + `main.py` (`KELEPEYE_CORE_URL` tanımlıysa analiz Core'a gider, ulaşılamazsa motor yerelde modelsiz çalışır ve `core_unreachable` işaretlenir; tanımlı değilse eski yol), `decision-engine/karar/narrative.py` (`build_user_message` takma adı). Şema 0.3.0 (`meta` alanları). Sırada M1 (ekran kartı uçtan uca).
- [ ] *Karar Modeli Agent:* Core devreye girince `narrative.narrate` (Anthropic çağrısı) ve `anthropic` bağımlılığı kaldırılabilir; yerel yol yalnızca şablonla çalışmalı.

**Model kararı (2026-11-11):** Claude modelleri bu iş için gereğinden güçlü ve pahalı. Sistemde **tek bir dil modeli** çalışır: **DeepSeek v4.1 flash** (büyük ihtimalle opencode'un ücretsiz uç noktası; OpenAI uyumlu API). Seçenekli kararlar, web fiyat gözlemleri ve anlatım bu modelle; ayrıntı [`CORE.md`](CORE.md). Model anahtarı yalnızca Core'da; eklenti sağlayıcıyı bilmez.
- [ ] *Core Agent — model istemcisi:* OpenAI uyumlu tek istemci (`KELEPEYE_LLM_BASE_URL`, `KELEPEYE_LLM_API_KEY`, `KELEPEYE_LLM_MODEL`), JSON çıktı doğrulaması, fail-open; varsayılan anlatım şablon (`KELEPEYE_NARRATOR=template`).
- [ ] *Karar Modeli Agent:* `narrative.py` şablon özet ve denetim (uydurma sayı, ilanda olmayan alıntı, kaynaksız iddia) kütüphane olarak kalır; Anthropic'e bağlı LLM çağrısı Core'un model istemcisine taşınır. Testler ağsız: sahte model yanıtlarıyla (geçerli, şemadışı, uydurma sayı, zaman aşımı).
- [ ] *Değerlendirme:* 100 ilanlık set kurulunca şablon ile DeepSeek v4.1 flash aynı ilanlarda karşılaştırılır: şemaya uyma oranı, denetimden geçme oranı, Türkçe kalitesi (elle puan), gecikme ve ilan başı maliyet.
- [ ] *Karar Modeli Agent — gerçek ilan başlıklarıyla katalog eşleşmesi (2026-11-11):*
  - "3900X / RTX 3080 / X570 / 32GB Komple Sistem" (masaüstü) → hiçbir parça bulunamadı: Ryzen 9 3900X katalogda yok ve "RTX 3080" bu başlıkta yakalanmadı (aynı ifade laptop başlığında yakalanıyor).
  - Laptop ilanlarında ekran kartı masaüstü kartıyla eşleşiyor (laptop "RTX 3060" → `gpu/nvidia/rtx-3060-12gb`). Laptop GPU'ları daha zayıf ve ucuz; fiyat ve darboğaz yanlış çıkar. Faz 2 laptop kategorisinde mobil GPU/CPU (ör. i7-10750H, "Laptop GPU") ayrı ürün olmalı.
  - Özellik tablosu artık dolu geliyor (ör. "İşlemci: AMD Ryzen 9 3900X", "Ekran Kartı Modeli: RTX 4060"); eşleşmede başlıktan önce bu alanlar kullanılabilir.
- [ ] *KVKK ve kullanım koşulları:* Ücretsiz uç noktanın ticari/sunucu tarafı kullanıma izin verip vermediği, hız sınırları, verinin saklanıp eğitimde kullanılıp kullanılmadığı ve işlendiği yer ekip hukuk desteğiyle gözden geçirilir; gizlilik metninde sağlayıcı adı geçer. Giden veri: satıcı bilgisinden arındırılmış ilan metni ve kullanıcının isteğe bağlı sistem bilgisi. Varsa ücretli API katmanı tercih edilir.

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
1. **Sahibinden/Letgo verisi:** Sayfa okuma gri bölgede (kullanım koşulları, FSEK m.80 veri tabanı hakkı). Risk, §0'daki sınırlarla düşük tutulur: tarama yok, ilan metni saklanmaz, emsal havuzu en az veriyle ve opt-in. Asıl risk alanı emsal havuzunun büyümesi ve reklamla birlikte ticari kullanım; ikisi de yayından önce avukatla gözden geçirilecek. Site tarafında engelleme veya ihtar ihtimaline karşı ayrıştırıcılar kaynak başına kapatılabilir olmalı.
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
| Sahibinden | İş birliği (izin şartı değil, §0) | ⬜ İsteğe bağlı tanıtım maili |
| Letgo | İş birliği (izin şartı değil, §0) | ⬜ İsteğe bağlı tanıtım maili |
| Donanım Arşivi (Yusuf İpek) | Forum içerik erişimi (tercihen döküm/API) | ⏳ Talep edildi; somut ürün/demo bekleniyor |
| DonanımHaber | Forum içerik erişimi | ⬜ |
| Techolay | Forum içerik erişimi | ⬜ |
| Akakçe / Cimri / Epey | Sıfır fiyat API'si | ⬜ |
| Google Cloud | Places API (New) kotası | ⬜ |
| Anthropic | Claude API (ekip lideri desteği) | ⏳ |

**Her API/izin/iş birliği görüşmesinde sorulacak:** Ürün ücretsiz ve açık kaynak, gelir bağlamsal reklamdan (§11). Verinin reklam gösterilen bir arayüzde kullanılmasına ve ticari kullanıma izin var mı? Atıf/gösterim koşulları neler?

## 11. Gelir modeli

Ürün ücretsiz ve açık kaynak (AGPL-3.0); gelir ileride eklenti panelindeki küçük, bağlamsal reklamlardan. Lisans reklamın kaldırıldığı çatalları engellemez; gelirin korunması marka tescili (§9), resmi veri erişimi ve backend ile sağlanır.

**Kurallar:**
1. **Karar bağımsızlığı:** Reklam ve reklamveren bilgisi deterministik karar motoruna, fiyat tahminine ve LLM anlatımına hiçbir şekilde girdi olmaz. Analiz kodu reklam modülünü import etmez; bu bir testle korunur.
2. **Ayrı ve etiketli:** Reklam, karar/fiyat kartından görsel olarak ayrı bir alanda durur ve "Reklam" olarak etiketlenir. Satış ortaklığı (affiliate) linkleri de aynı şekilde işaretlenir.
3. **Yalnızca kendi arayüzümüzde:** Reklam sahibinden/letgo sayfalarının içine enjekte edilmez; yalnızca eklentinin kendi panelinde gösterilir (Chrome Web Store politikası).
4. **Takipsiz, bağlamsal:** Kullanıcı profillenmez, izleyen reklam ağı kullanılmaz. Reklam yalnızca bakılan ilanın kategorisine göre seçilir (ör. ekran kartı ilanında termal macun). KVKK ve "kişisel veri toplanmaz" ilkesiyle uyumlu.
5. **Kaynak koşulları:** Reklam, verisinin yanında gösterimi sözleşmeyle yasaklanmış bir kaynağın (API/forum) içeriğiyle aynı ekranda gösterilmez (§10'daki başvuru notu).
