# KelepEye Core — çekirdek planı

> Durum: M0 tamamlandı (2026-12-14), M1 sırada · Sahibi: ana oturum (koordinasyon) · İlgili: [`PLAN.md`](PLAN.md), [`agents/decision-engine.md`](agents/decision-engine.md), [`agents/api-agent.md`](agents/api-agent.md)

KelepEye Core, ürünün **tek yapay zekâ motorudur**: model çağrıları, karar akışı, fiyat zekâsı, kullanım/maliyet takibi ve çıktı denetimi buradadır. complaintr'daki Core'un (`apps/core`) KelepEye karşılığıdır: yüzeyler (eklenti, site demosu, ileride sohbet) Core'u doğrudan değil backend üzerinden çağırır; Core dışarıya kapalıdır.

**Tek model:** Sistemde yalnızca bir dil modeli çalışır: **DeepSeek v4.1 flash** (büyük ihtimalle opencode'un ücretsiz sunduğu uç nokta üzerinden; OpenAI uyumlu API). Model ve uç nokta ortam değişkeniyle değiştirilebilir; kod belirli bir sağlayıcıya bağlı değildir.

> **Jev ürünün parçası değildir.** TypeSafe Jev (`typesafe/jev-1.13`) yalnızca geliştirme sırasında tasarım kararlarına ikinci görüş almak için kullanılan bir danışmandır. Aşağıdaki kararların bir kısmı Jev'e danışılarak alındı; olasılıklar kayıt için tutuldu. Çalışan sistemde Jev çağrısı yoktur.

## 1. Kararlar

| Konu | Karar | Kaynak |
|---|---|---|
| Model | **Tek model:** DeepSeek v4.1 flash; seçenekli kararlar, web fiyat gözlemleri ve anlatım aynı modelle. Model yoksa ya da çıktısı denetimden geçmezse kurallar ve şablon | Kullanıcı |
| Biçim | Ayrı, içeride çalışan **Python servisi** (`core/`); deterministik motor (`decision-engine/karar`) kütüphane olarak içinde kullanılır | Kullanıcı |
| Barındırma | **Ayrı bir sunucu** (complaintr'dan bağımsız); Docker imajı, dışa kapalı, yalnızca backend erişir | Kullanıcı |
| v1 kategorileri | GPU, CPU, RAM, SSD · hazır sistem · laptop · telefon · oyun konsolu · oyun kolu | Kullanıcı |
| Etkileşim | v1 yalnızca ilan analizi; mimari sohbete hazır (yüzey, yetki, koruma), sohbet sonra | Kullanıcı |
| İlk uçtan uca dilim | **Ekran kartı**; iskelet burada oturur, diğer kategoriler aynı akışa eklenir | Kullanıcı |
| **Seçenekli çıktı ilkesi** | Model hiçbir kararı serbest metinle vermez: ilan türü, ürün adayı, risk cümlesi, durum seviyesi hep **kodun verdiği seçenekler arasından** kimlik/numara olarak döner (JSON şeması, sabit değer listeleri). Listede olmayan cevap reddedilir, kurala düşülür. Böylece uydurma ürün, uydurma alıntı veya uydurma sayı yapısal olarak imkânsız | Tasarım (Jev danışmasında öne çıkan yaklaşım) |
| Akış sırası | Önce seçenekli çıkarım (ilan türü, ürün adayı) → deterministik kurallar ve fiyat → anlatım → çıktı denetimi | Jev danışması %83 |
| İlan türü kapısı | Fiyatlamadan önce ilan türü belirlenir; anlamsız türlerde (aranıyor, yalnızca takas…) fiyat verilmez | Jev danışması %87 |
| Fiyat kaynakları | (1) kullanıcı onaylı **emsal havuzu**, (2) **web araması** | Kullanıcı |
| Web fiyatı nasıl girer | Model yalnızca **kaynaklı gözlem** döndürür (URL, tarih, fiyatın geçtiği birebir alıntı); sayıyı deterministik ayrıştırıcı çıkarır, uç değerleri ayıklar, birleştirir; gösterilen her fiyatın kaynağı vardır | Jev danışması %100 |
| Web fiyatı riski | Ürün kimliği sabitlenmeden yüksek–çok yüksek → web araması yalnızca katalogdaki sabit ürün kimliği için yapılır | Jev danışması (3,43/4) |
| Kaynak birleştirme | **Önce emsal havuzu**, yeterli taze nokta yoksa web gözlemleri, o da yoksa sıfır fiyattan amortisman; kullanılan kaynak ve nokta sayısı her zaman gösterilir | Jev danışması %97 |
| Web araması ne zaman | **İkisi birden:** taze verisi olmayan ürün ilk analizde aranır ve 7 gün saklanır; en çok bakılan ürünler arka planda düzenli tazelenir | Kullanıcı |
| Hazır sistem | **Parça toplamı:** CPU, GPU, RAM, depolama bulunur; anakart/PSU/kasa sınıfına göre tahmin; toplam × sistem indirimi; bilinmeyen parça satıcıya soru olur | Jev danışması %96 |
| Laptop | **Model kataloğu**, model bilinmiyorsa mobil CPU/GPU sınıfından düşük güvenle | Kullanıcı |
| Telefon / konsol | Kimlik = **model + depolama** (konsolda diskli/dijital sürüm); riskler kurallardan (IMEI kaydı, iCloud/FRP kilidi, pil sağlığı, banlı konsol) | Jev danışması %91 |
| Risk tespiti | Regex kuralları (birebir alıntı) + model **cümle seçici** ikinci dedektör: seçenekler ilanın numaralı cümleleri, model yalnızca numara döndürür → alıntı her zaman birebir | Bayrak arkasında, değerlendirmeyle açılır |
| Durum seviyesi | Model ilan metninden sabit seviyelerden birini seçer (yeni · çok iyi · iyi · yıpranmış · arızalı); fiyat ayarına girdi | Bayrak arkasında, değerlendirmeyle karar |
| Model hata verirse | **Kurallarla devam:** güven düşürülür, `meta.degraded` içinde işaretlenir; analiz hiçbir zaman model yüzünden durmaz | Jev danışması %83 |

## 2. Mimari

```
Eklenti / site ──▶ Backend (FastAPI, herkese açık)          ──▶ KelepEye Core (iç ağ, Python)
                   kimlik, hız sınırı, kaynak kapatma,          ┌──────────────────────────────────────┐
                   emsal havuzuna yazma                         │ 0 Giriş: temizlik, sınırlar          │
                                                                │ 1 İlan türü kapısı   (kural → model) │
                                                                │ 2 Kimlik: katalog adayları (→ model) │
                                                                │ 3 Kanıt: risk kuralları (+ model)    │
                                                                │ 4 Değerleme (deterministik)          │
                                                                │ 5 Uyum / darboğaz                    │
                                                                │ 6 Karar + güven                      │
                                                                │ 7 Anlatım (model / şablon)           │
                                                                │ 8 Çıktı denetimi                     │
                                                                └──────────────────────────────────────┘
                                                                   │ Fiyat zekâsı (arka plan + önbellek)
                                                                   │ Model istemcisi, kullanım/maliyet
```

- **Backend** ince bir geçit olur: kimlik, hız sınırı, kaynak kapatma (`/v1/sources`), emsal havuzuna yazma. Analizi Core'a iç anahtarla (`KELEPEYE_CORE_KEY`) iletir.
- **Core** model anahtarını tutan **tek** yerdir. Backend ve eklenti hiçbir model anahtarı görmez.
- **`decision-engine/karar`** deterministik kütüphane olarak kalır (kurallar, fiyat, darboğaz, katalog); Core onu çağırır. "LLM sayı üretmez" kuralı bu ayrımla korunur.

### 2.1 İlan başına model çağrıları

İlan başına en fazla **iki** çağrı (maliyet ve gecikme için):

1. **Çıkarım çağrısı (adım 1–3, tek istek):** girdi = ilan başlığı, özellikler, numaralı cümleler ve koddan gelen seçenek listeleri (ilan türleri, katalog adayları, durum seviyeleri). Çıktı = JSON: `{listing_type, product_option, risk_sentence_ids[], condition}`; her alan yalnızca verilen seçeneklerden. Kural hızlı yolu kesin sonuç verdiyse (tek aday, açık ilan türü) bu çağrı atlanır.
2. **Anlatım çağrısı (adım 7):** deterministik sonuç (karar, fiyatlar, bulgular, alıntılar) Türkçe kısa özete çevrilir. Denetim adımı motorun üretmediği sayıyı, ilanda olmayan alıntıyı ve kaynaksız iddiayı yakalar; yakalanırsa şablon.

### 2.2 Akış adımları

| # | Adım | Ne yapar | Model | Hata olursa |
|---|---|---|---|---|
| 0 | Giriş | Kişisel veri temizliği sunucuda tekrar (telefon, e-posta), uzunluk sınırları, şema doğrulama | — | 422 |
| 1 | İlan türü | `satılık-çalışır`, `arızalı/parçalık`, `aranıyor`, `yalnızca takas`, `set/paket`, `alakasız`. Önce hızlı kurallar; belirsizse çıkarım çağrısı | Seçenekli | Kurallarla devam |
| 2 | Kimlik | Kategori: eklentinin JSON-LD sayfa yolu + başlık. Ürün: katalog takma adlarıyla adaylar; birden çok/belirsiz aday varsa model adaylardan birini seçer (uydurma ürün imkânsız). Sistem/laptop için parça listesi | Seçenekli | En yüksek güvenli aday, düşük güven |
| 3 | Kanıt | Regex risk kuralları (birebir alıntı). Bayrakla: cümle seçici, durum seviyesi | Seçenekli | Yalnızca regex |
| 4 | Değerleme | Kaynak sırası: emsal havuzu → web gözlemleri → sıfır fiyattan amortisman. Sistem: parça toplamı × indirim. Laptop: model, yoksa mobil parça sınıfı. Telefon/konsol: model + depolama (+ sürüm). Risk indirimleri. Her rakamın kaynağı `pricing.sources` içinde | — | Veri yoksa `insufficient_data` |
| 5 | Uyum | Parçalarda kullanıcının sistemi (isteğe bağlı), sistem/laptopta iç eşleşme; RAM nesli (DDR4/DDR5) ve SSD arayüzü (NVMe/SATA) uyumu | — | Atla |
| 6 | Karar | Deterministik karar ve güven; modelin kullanılamadığı adımlar güveni düşürür | — | — |
| 7 | Anlatım | `KELEPEYE_NARRATOR=template` (varsayılan) veya `llm` | Anlatım | Şablon |
| 8 | Denetim | Motorun üretmediği TL tutarı, ilanda geçmeyen alıntı, kaynaksız forum/web iddiası, sızan iç düşünce (complaintr `leak-guard` benzeri) → ilgili kısım atılır / şablona düşülür | — | Şablon |

### 2.3 Fiyat zekâsı (web gözlemleri)

1. **Tetik:** Katalogdaki sabit bir ürün kimliği için taze (≤7 gün) gözlem yoksa ilk analizde; ayrıca en çok bakılan N ürün için arka plan işi.
2. **Arama:** DeepSeek'in kendi web erişimi yok; arama bir **arama API'si** ile yapılır (seçimi açık konu). Sonuç sayfaları/özetleri modele verilir.
3. **Gözlem çıkarma:** Model yalnızca bir **JSON listesi** döndürür: `{url, tarih, alıntı, para birimi}`. Model sayı "hesaplamaz"; yalnızca fiyatın geçtiği metni alıntılar ve alıntı, verilen sonuç metninde birebir geçmek zorundadır.
4. **Doğrulama (deterministik):** fiyat alıntının içinde geçmeli (regex), para birimi TL olmalı, ürün kimliğinin ayırt edici parçaları (ör. `3080` + `ti`) alıntıda veya başlıkta olmalı, ikinci el/sıfır ayrımı yapılır. Kimlik belirsizse model "bu alıntı tam olarak <ürün> için mi?" sorusuna evet/hayır seçer; hayır ya da hata → gözlem atılır.
5. **Birleştirme:** IQR ile uç değer ayıklama, en az 3 bağımsız kaynak, medyan + çeyrekler. Tablo: `price_observations_web(product_id, kind=used|new, price, url, quoted_text, observed_at, fetched_at)`.
6. **Sınırlar:** Yalnızca arama API'si sonuçları; ilan siteleri (sahibinden, letgo) taranmaz ve kaynak olarak kullanılmaz (PLAN §0). Kaynak URL'si olmayan rakam gösterilmez.

### 2.4 Model istemcisi ve kullanım

- Tek istemci (`llm.py`), OpenAI uyumlu `chat/completions`: `KELEPEYE_LLM_BASE_URL`, `KELEPEYE_LLM_API_KEY`, `KELEPEYE_LLM_MODEL` (DeepSeek v4.1 flash). Model değiştirmek yalnızca ortam değişkeni işidir.
- JSON çıktı: şema istemde tarif edilir, yanıttan nesne kesilip doğrulanır, bozuk yanıtta bir kez yeniden denenir (complaintr `json-output` benzeri); olmazsa kural/şablon.
- Her çağrı: zaman aşımı, ağ hatasında tek yeniden deneme, **fail-open**.
- `core_usage` tablosu: adım, model, girdi/çıktı token, maliyet, süre, sonuç (ok/fallback). Kişisel veri ve ilan metni loglanmaz.
- Analiz izi (`meta.trace`): hangi adım hangi kaynağı kullandı, model çağrıldı mı, ne kadar sürdü.

### 2.5 Katalog genişlemesi

| Kategori | Kimlik | Yeni alanlar |
|---|---|---|
| GPU / CPU | model (mevcut) + eksikler (ör. Ryzen 3000 serisi) | masaüstü/mobil ayrımı |
| RAM | nesil (DDR3/4/5), kapasite, kit (2×16), hız | |
| SSD | arayüz (NVMe/SATA), kapasite, marka sınıfı | |
| Hazır sistem | parça listesi (katalog kimlikleri) | PSU/anakart/kasa sınıfları |
| Laptop | marka + seri + yıl → mobil CPU/GPU | mobil GPU güç sınıfı |
| Telefon | model + depolama | (mevcut 32 model) |
| Konsol | model + sürüm (diskli/dijital) + depolama | nesil, kol sayısı |
| Oyun kolu | model (DualSense, Xbox, Pro Controller…) + sürüm | analog kayması riski |

Ayrıca kelime ayırıcı hatası düzeltilir ("X570" → `x`,`570` yüzünden "3080" kayboluyordu).

### 2.6 Forum bilgisi (iş birliği yapılan forumlar, ileride)

Hedef: bir laptop, ekran kartı, telefon, konsol veya oyun kolu için forumlardaki kullanıcı deneyimlerini, incelemeleri ve kronik sorunları ilan analizine **kaynaklı** olarak eklemek. Forum içeriği yalnızca **yazılı anlaşma** ile kullanılır (PLAN §0, `ingestion/permissions/<kaynak>.md`); izin kapısı, içe aktarma ve BM25 araması bugün hazır.

1. **Erişim:** Tercihen forumun verdiği döküm veya API; tarama ancak izin kapsamındaysa ve siteye yük bindirmeyecek hızda. Her kaynak için saklama süresi, gösterim biçimi ve atıf koşulu izin belgesinde yazılı; forum isterse içerik silinir.
2. **Ürüne bağlama:** Her mesaj parçası katalog kimliklerine bağlanır (takma ad eşleşmesi). Belirsiz durumda model, katalog adayları arasından seçim yapar ya da "hiçbiri" der (RTX 3060 ile 3060 Ti, laptop ile masaüstü sürümü karışmasın).
3. **Sınıflandırma:** Model mesaj türünü sabit seçeneklerden seçer (kronik sorun · kullanıcı deneyimi/inceleme · ikinci el uyarısı · performans/sıcaklık · alakasız) ve sabit memnuniyet seviyelerinden birini verir. Bu iş içe aktarma sırasında, toplu ve bir kez yapılır; ilan analizinde tekrar çağrı yok.
4. **Bilinen sorun kartları:** Aynı soruna değinen mesajlar deterministik olarak gruplanır ve **sayılır** ("12 farklı mesajda menteşe kırılması"); sayıyı model değil sayım üretir. Her kart en az bir kaynak bağlantısı taşır.
5. **Anlatım:** Model yalnızca seçilmiş, kaynaklı mesaj parçalarından kısa bir inceleme özeti yazar; denetim adımı her iddianın bir kaynağa dayandığını kontrol eder, dayanmayan cümle atılır.
6. **Panelde:** "Forumlarda bu ürün" kartı: bilinen sorunlar, kısa deneyim özeti, forum adı ve konu bağlantıları (foruma trafik). Teslim kontrol listesine ürüne özgü maddeler eklenir (ör. oyun kolunda analog kayması testi).

Kategoriye göre öne çıkan konular: laptop (menteşe, ısınma, batarya), ekran kartı (fan, bellek sıcaklığı, coil whine), telefon (pil, ekran, anakart arızası), konsol (fan gürültüsü, disk sürücüsü, ban), oyun kolu (analog kayması/drift, tetik, pil).

### 2.7 API ve sözleşme

- Core (iç): `POST /v1/analyze`, `POST /v1/prices/refresh` (yönetici), `GET /health`.
- Backend (dış): değişmez; `/v1/analyze` Core'a iletir, `/v1/sources` kaynak kapatma.
- `shared/schemas/analysis.schema.json` yeni sürüm: `listing_type`, `identity` (ürün/parçalar + güven), `pricing.sources[]` (tür, nokta sayısı, tarih aralığı, kaynak URL'leri), `valuation.parts[]` (sistem için), `meta.trace`, `meta.degraded[]`. Değişiklik `docs/CHANGELOG-schemas.md`'ye yazılır.

## 3. Klasörler ve sahiplik

| Klasör | İçerik | Sahibi |
|---|---|---|
| `core/` (yeni) | Servis, akış, model istemcisi, fiyat zekâsı, kullanım | **Core Agent** (yeni rol) |
| `decision-engine/` | Deterministik kütüphane: kurallar, değerleme, darboğaz, katalog | Karar Modeli Agent |
| `backend/` | Geçit: kimlik, hız sınırı, emsal havuzu, Core'a iletme | API Agent |
| `extension/`, `site/` | Değişmez; yalnızca yeni şema alanlarını gösterir | Ana oturum |

## 4. Kilometre taşları

| # | Hedef | Bitti sayılır |
|---|---|---|
| M0 ✅ | **İskelet:** `core/` servisi, Docker, iç anahtar, model istemcisi (fail-open, JSON doğrulama), kullanım tablosu, backend → Core iletimi | Mevcut tüm testler Core üzerinden geçer; model kapalıyken de doğru sonuç — **2026-12-14:** 20 Core testi + 5 yönlendirme testi; eklentinin uçtan uca, demo ve sistem testleri gerçek Core + backend ile geçti |
| M1 | **Ekran kartı uçtan uca:** ilan türü kapısı, seçenekli aday seçimi, emsal → web gözlemi → amortisman, anlatım, çıktı denetimi | 30 gerçek GPU ilanlık değerlendirme setinde kimlik ≥%95, kaynaksız rakam 0 |
| M2 | CPU, RAM, SSD | Katalog + uyum kuralları + set |
| M3 | Hazır sistem (parça toplamı) | Parça bulma oranı, "parça parça alsan" farkı |
| M4 | Laptop (model → mobil parça sınıfı) | |
| M5 | Telefon, konsol, oyun kolu | IMEI/iCloud/ban kuralları + set |
| M5b | Forum bilgisi: ilk anlaşmalı forumla uçtan uca (ürüne bağlama, sınıflandırma, bilinen sorun kartları, kaynaklı özet) | İlk forum izni gelince; her kartın kaynağı, sayımlar deterministik |
| M6 | Sohbet yüzeyi (kapsam koruması + güvenlik filtresi, aynı tek modelle seçenekli sınıflandırma) | |

Her kilometre taşında: değerlendirme seti (elle etiketli), model açık/kapalı karşılaştırması (yalnızca kurallar vs kurallar + model), ilan başı maliyet ve gecikme ölçümü.

## 5. Maliyet ve performans hedefleri (ölçülecek)

- İlan başına en fazla iki model çağrısı; kural hızlı yolu tutarsa çıkarım çağrısı atlanır.
- Anlatım: ilan başı ~3k girdi + ~0,5k çıktı token; çıkarım çağrısı ~2k girdi + ~0,2k çıktı.
- Web araması: yalnızca taze verisi olmayan ürünlerde; ürün başına haftada en fazla bir kez.
- Hedef gecikme: önbellekli ürün < 2 sn, ilk web aramalı ürün < 10 sn (panel bu sürede yükleniyor gösterir).

## 6. Açık konular

- **Ücretsiz uç noktanın koşulları:** opencode'un ücretsiz sunduğu DeepSeek v4.1 flash uç noktasının ticari/sunucu tarafı kullanıma izin verip vermediği, hız sınırları ve gönderilen verinin saklanıp eğitimde kullanılıp kullanılmadığı yayından önce netleştirilmeli; veri yurt dışına çıkıyorsa KVKK değerlendirmesi. Uygun değilse aynı model ücretli bir uç noktadan kullanılır (yalnızca ortam değişkeni).
- **Web araması:** Model kendi başına web'e erişmiyor; arama API'si seçimi (maliyet, Türkçe sonuç kalitesi, kullanım koşulları) M1'de ölçülerek yapılacak.
- Sistem indirim katsayısı ve PSU/anakart/kasa sınıf fiyatları: başlangıç değerleri elle, sonra emsallerden.
- Cümle seçici ve durum seviyesi: M1 değerlendirmesinde açık/kapalı karşılaştırılıp karar verilecek.
- Sunucu seçimi (ayrı VPS): sağlayıcı ve bölge.
