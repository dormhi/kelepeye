# KelepEye Core — çekirdek planı

> Durum: plan (2026-11-11) · Sahibi: ana oturum (koordinasyon) · İlgili: [`PLAN.md`](PLAN.md), [`agents/decision-engine.md`](agents/decision-engine.md), [`agents/api-agent.md`](agents/api-agent.md)

KelepEye Core, ürünün **tek yapay zekâ motorudur**: bütün model çağrıları, karar akışı, fiyat zekâsı, kullanım/maliyet takibi ve çıktı denetimi buradadır. complaintr'daki Core'un (`apps/core`) KelepEye karşılığıdır: yüzeyler (eklenti, site demosu, ileride sohbet) Core'u doğrudan değil backend üzerinden çağırır; Core dışarıya kapalıdır.

## 1. Kararlar

Kararlar kullanıcıyla konuşularak ve TypeSafe **Jev**'e (`typesafe/jev-1.13`, OpenRouter Decisions API) danışılarak alındı. Jev serbest metin üretmez; seçenekler arasında olasılık döndürür. Danışmanın toplam maliyeti ≈ 0,0001 $.

| Konu | Karar | Kaynak |
|---|---|---|
| Biçim | Ayrı, içeride çalışan **Python servisi** (`core/`); deterministik motor (`decision-engine/karar`) kütüphane olarak içinde kullanılır | Kullanıcı |
| Barındırma | **Ayrı bir sunucu** (complaintr'dan bağımsız); Docker imajı, dışa kapalı, yalnızca backend erişir | Kullanıcı |
| v1 kategorileri | GPU, CPU, RAM, SSD · hazır sistem · laptop · telefon · oyun konsolu | Kullanıcı |
| Etkileşim | v1 yalnızca ilan analizi; mimari sohbete hazır (yüzey, yetki, koruma), sohbet sonra | Kullanıcı |
| İlk uçtan uca dilim | **Ekran kartı**; iskelet burada oturur, diğer kategoriler aynı akışa eklenir | Kullanıcı |
| Akış sırası | **Önce Jev** (ilan türü, kategori, ürün adayı) → deterministik kurallar ve fiyat → anlatım → çıktı denetimi | Jev %83 |
| İlan türü kapısı | Fiyatlamadan önce ilan türü belirlenir; anlamsız türlerde (aranıyor, yalnızca takas…) fiyat verilmez | Jev %87 |
| Fiyat kaynakları | (1) kullanıcı onaylı **emsal havuzu**, (2) modelin **web araması** | Kullanıcı |
| Web fiyatı nasıl girer | Model yalnızca **kaynaklı gözlem** döndürür (URL, tarih, fiyat geçen birebir alıntı); sayıyı deterministik ayrıştırıcı çıkarır, uç değerleri ayıklar, birleştirir; gösterilen her fiyatın kaynağı vardır | Jev %100 |
| Web fiyatı riski | Ürün kimliği sabitlenmeden **yüksek–çok yüksek** (3,43/4) → web araması yalnızca katalogdaki sabit ürün kimliği için yapılır | Jev |
| Kaynak birleştirme | **Önce emsal havuzu**, yeterli taze nokta yoksa web gözlemleri, o da yoksa sıfır fiyattan amortisman; kullanılan kaynak ve nokta sayısı her zaman gösterilir | Jev %97 |
| Web araması ne zaman | **İkisi birden:** taze verisi olmayan ürün ilk analizde aranır ve 7 gün saklanır; en çok bakılan ürünler arka planda düzenli tazelenir | Kullanıcı (Jev %53/%47 kararsız) |
| Hazır sistem | **Parça toplamı:** CPU, GPU, RAM, depolama bulunur; anakart/PSU/kasa sınıfına göre tahmin; toplam × sistem indirimi; bilinmeyen parça satıcıya soru olur | Jev %96 |
| Laptop | **Model kataloğu**, model bilinmiyorsa mobil CPU/GPU sınıfından düşük güvenle | Kullanıcı (Jev %74 model, %26 model→parça) |
| Telefon / konsol | Kimlik = **model + depolama** (konsolda diskli/dijital sürüm); riskler kurallardan (IMEI kaydı, iCloud/FRP kilidi, pil sağlığı, banlı konsol) | Jev %91 |
| Risk tespiti | Regex kuralları (birebir alıntı) + **Jev cümle seçici** ikinci dedektör: seçenekler ilanın kendi cümleleri olduğu için alıntı her zaman birebir | Jev %63 (bayrak arkasında, değerlendirmeyle açılır) |
| Durum puanı | Jev ile durum seviyesi (yeni…arızalı) fiyat ayarına girdi olabilir | Jev %59 → bayrak arkasında, değerlendirme setiyle karar |
| Jev hata verirse | **Kurallarla devam:** güven düşürülür, `meta` içinde işaretlenir; analiz hiçbir zaman Jev yüzünden durmaz | Jev %83 |
| Anlatım modeli | DeepSeek / GLM "flash" sınıfı, OpenAI uyumlu uç nokta; varsayılan şablon özet | Kullanıcı (PLAN.md 2026-11-11) |

## 2. Mimari

```
Eklenti / site ──▶ Backend (FastAPI, herkese açık)          ──▶ KelepEye Core (iç ağ, Python)
                   kimlik, hız sınırı, kaynak kapatma,          ┌──────────────────────────────────────┐
                   emsal havuzuna yazma                         │ 0 Giriş: temizlik, sınırlar          │
                                                                │ 1 İlan türü kapısı      (kural→Jev)  │
                                                                │ 2 Kategori + ürün kimliği (katalog→Jev)│
                                                                │ 3 Kanıt: risk kuralları (+Jev cümle)  │
                                                                │ 4 Değerleme (deterministik)           │
                                                                │ 5 Uyum / darboğaz                     │
                                                                │ 6 Karar + güven                       │
                                                                │ 7 Anlatım (flash LLM / şablon)        │
                                                                │ 8 Çıktı denetimi                      │
                                                                └──────────────────────────────────────┘
                                                                   │ Fiyat zekâsı (arka plan + önbellek)
                                                                   │ Model kayıt defteri, kullanım/maliyet
```

- **Backend** ince bir geçit olur: kimlik, hız sınırı, kaynak kapatma (`/v1/sources`), emsal havuzuna yazma. Analizi Core'a iç anahtarla (`KELEPEYE_CORE_KEY`) iletir.
- **Core** model sağlayıcı anahtarlarını tutan **tek** yerdir (`OPENROUTER_API_KEY` vb.). Backend ve eklenti hiçbir model anahtarı görmez.
- **`decision-engine/karar`** deterministik kütüphane olarak kalır (kurallar, fiyat, darboğaz, katalog); Core onu çağırır. "LLM sayı üretmez" kuralı bu ayrımla korunur.

### 2.1 Akış adımları

| # | Adım | Ne yapar | Model | Hata olursa |
|---|---|---|---|---|
| 0 | Giriş | Kişisel veri temizliği sunucuda tekrar (telefon, e-posta), uzunluk sınırları, şema doğrulama | — | 422 |
| 1 | İlan türü | `satılık-çalışır`, `arızalı/parçalık`, `aranıyor`, `yalnızca takas`, `set/paket`, `alakasız`. Önce hızlı kurallar; belirsizse Jev `choice` | Jev | Kurallarla devam |
| 2 | Kimlik | Kategori: eklentinin JSON-LD sayfa yolu + başlık. Ürün: katalog takma adlarıyla adaylar; birden çok/belirsiz aday varsa Jev `choice` (seçenekler katalog ürünleri → uydurma ürün imkânsız). Sistem/laptop için parça listesi | Jev | En yüksek güvenli aday, düşük güven |
| 3 | Kanıt | Regex risk kuralları (birebir alıntı). Bayrakla: Jev cümle seçici (seçenekler ilan cümleleri), durum puanı (Jev `score`) | Jev | Yalnızca regex |
| 4 | Değerleme | Kaynak sırası: emsal havuzu → web gözlemleri → sıfır fiyattan amortisman. Sistem: parça toplamı × indirim. Laptop: model, yoksa mobil parça sınıfı. Telefon/konsol: model + depolama (+ sürüm). Risk indirimleri. Her rakamın kaynağı `pricing.sources` içinde | — | Veri yoksa `insufficient_data` |
| 5 | Uyum | Parçalarda kullanıcının sistemi (isteğe bağlı), sistem/laptopta iç eşleşme; RAM nesli (DDR4/DDR5) ve SSD arayüzü (NVMe/SATA) uyumu | — | Atla |
| 6 | Karar | Deterministik karar ve güven; Jev'in kullanılamadığı adımlar güveni düşürür | — | — |
| 7 | Anlatım | Sağlayıcı ayarla: `template` (varsayılan) · `openai_compat` (DeepSeek/GLM flash) · `anthropic` | Flash LLM | Şablon |
| 8 | Denetim | Motorun üretmediği TL tutarı, ilanda geçmeyen alıntı, kaynaksız forum/web iddiası, sızan iç düşünce (complaintr `leak-guard` benzeri) → ilgili kısım atılır / şablona düşülür | — | Şablon |

### 2.2 Fiyat zekâsı (web gözlemleri)

1. **Tetik:** Katalogdaki sabit bir ürün kimliği için taze (≤7 gün) gözlem yoksa ilk analizde; ayrıca en çok bakılan N ürün için arka plan işi.
2. **Toplama:** Flash model + web araması bir **JSON listesi** döndürür: `{url, tarih, alıntı, para birimi}`. Model sayı "hesaplamaz"; yalnızca fiyatın geçtiği metni alıntılar.
3. **Doğrulama (deterministik):** fiyat alıntının içinde geçmeli (regex), para birimi TL olmalı, ürün kimliğinin ayırt edici parçaları (ör. `3080` + `ti`) alıntıda veya başlıkta olmalı, ikinci el/sıfır ayrımı yapılır. Belirsiz kimlikte Jev `noul`: "Bu alıntı tam olarak <ürün> için mi?".
4. **Birleştirme:** IQR ile uç değer ayıklama, en az 3 bağımsız kaynak, medyan + çeyrekler. Tablo: `price_observations_web(product_id, kind=used|new, price, url, quoted_text, observed_at, fetched_at)`.
5. **Sınırlar:** Yalnızca arama sonuçları/arama API'si; ilan siteleri (sahibinden, letgo) taranmaz ve kaynak olarak kullanılmaz (PLAN §0). Kaynak URL'si olmayan rakam gösterilmez.

### 2.3 Model kayıt defteri ve kullanım

- `models.py`: rol → model eşlemesi ortam değişkenlerinden: `KELEPEYE_DECISIONS_MODEL` (Jev), `KELEPEYE_NARRATOR` + `KELEPEYE_LLM_MODEL` + `KELEPEYE_LLM_BASE_URL`, `KELEPEYE_WEB_MODEL`.
- Her çağrı: zaman aşımı, tek yeniden deneme (yalnızca ağ hatasında), **fail-open**.
- `core_usage` tablosu: adım, model, girdi/çıktı token, maliyet, süre, sonuç (ok/fallback). Kişisel veri ve ilan metni loglanmaz.
- Analiz izi (`meta.trace`): hangi adım hangi kaynağı/modeli kullandı, ne kadar sürdü.

### 2.4 Katalog genişlemesi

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
2. **Ürüne bağlama:** Her mesaj parçası katalog kimliklerine bağlanır (takma ad eşleşmesi). Belirsiz durumda Jev `noul`: "Bu mesaj tam olarak <ürün> hakkında mı?" (ör. RTX 3060 ile 3060 Ti, laptop ile masaüstü sürümü karışmasın).
3. **Sınıflandırma (Jev):** mesaj türü `choice` (kronik sorun · kullanıcı deneyimi/inceleme · ikinci el uyarısı · performans/sıcaklık · alakasız) ve memnuniyet `score`. Seçenekler sabit olduğu için uydurma kategori çıkmaz.
4. **Bilinen sorun kartları:** Aynı soruna değinen mesajlar deterministik olarak gruplanır ve **sayılır** ("12 farklı mesajda menteşe kırılması"); sayıyı model değil sayım üretir. Her kart en az bir kaynak bağlantısı taşır.
5. **Anlatım:** Flash model yalnızca seçilmiş, kaynaklı mesaj parçalarından kısa bir inceleme özeti yazar; denetim adımı her iddianın bir kaynağa dayandığını kontrol eder, dayanmayan cümle atılır.
6. **Panelde:** "Forumlarda bu ürün" kartı: bilinen sorunlar, kısa deneyim özeti, forum adı ve konu bağlantıları (foruma trafik). Teslim kontrol listesine ürüne özgü maddeler eklenir (ör. oyun kolunda analog kayması testi).

Kategoriye göre öne çıkan konular: laptop (menteşe, ısınma, batarya), ekran kartı (fan, bellek sıcaklığı, coil whine), telefon (pil, ekran, anakart arızası), konsol (fan gürültüsü, disk sürücüsü, ban), **oyun kolu** (analog kayması/drift, tetik, pil).

### 2.5 API ve sözleşme

- Core (iç): `POST /v1/analyze`, `POST /v1/prices/refresh` (yönetici), `GET /health`.
- Backend (dış): değişmez; `/v1/analyze` Core'a iletir, `/v1/sources` kaynak kapatma.
- `shared/schemas/analysis.schema.json` yeni sürüm: `listing_type`, `identity` (ürün/parçalar + güven), `pricing.sources[]` (tür, nokta sayısı, tarih aralığı, kaynak URL'leri), `valuation.parts[]` (sistem için), `meta.trace`, `meta.degraded[]`. Değişiklik `docs/CHANGELOG-schemas.md`'ye yazılır.

## 3. Klasörler ve sahiplik

| Klasör | İçerik | Sahibi |
|---|---|---|
| `core/` (yeni) | Servis, akış, model kayıt defteri, Jev/LLM istemcileri, fiyat zekâsı, kullanım | **Core Agent** (yeni rol) |
| `decision-engine/` | Deterministik kütüphane: kurallar, değerleme, darboğaz, katalog | Karar Modeli Agent |
| `backend/` | Geçit: kimlik, hız sınırı, emsal havuzu, Core'a iletme | API Agent |
| `extension/`, `site/` | Değişmez; yalnızca yeni şema alanlarını gösterir | Ana oturum |

## 4. Kilometre taşları

| # | Hedef | Bitti sayılır |
|---|---|---|
| M0 | **İskelet:** `core/` servisi, Docker, iç anahtar, model kayıt defteri, Jev istemcisi (fail-open), kullanım tablosu, backend → Core iletimi | Mevcut tüm testler Core üzerinden geçer; Jev kapalıyken de aynı sonuç |
| M1 | **Ekran kartı uçtan uca:** ilan türü kapısı, Jev ile aday seçimi, emsal → web gözlemi → amortisman, anlatım sağlayıcısı, çıktı denetimi | 30 gerçek GPU ilanlık değerlendirme setinde kimlik ≥%95, kaynaksız rakam 0 |
| M2 | CPU, RAM, SSD | Katalog + uyum kuralları + set |
| M3 | Hazır sistem (parça toplamı) | Parça bulma oranı, "parça parça alsan" farkı |
| M4 | Laptop (model → mobil parça sınıfı) | |
| M5 | Telefon ve konsol | IMEI/iCloud/ban kuralları + set |
| M5b | Forum bilgisi: ilk anlaşmalı forumla uçtan uca (ürüne bağlama, sınıflandırma, bilinen sorun kartları, kaynaklı özet) | İlk forum izni gelince; her kartın kaynağı, sayımlar deterministik |
| M6 | Sohbet yüzeyi (kapsam koruması + güvenlik filtresi, complaintr gibi Jev ile) | |

Her kilometre taşında: değerlendirme seti (elle etiketli), Jev açık/kapalı karşılaştırması, ilan başı maliyet ve gecikme ölçümü.

## 5. Maliyet ve performans hedefleri (ölçülecek)

- Jev: çağrı başına ≈ 0,00006 $ (danışmada ölçüldü). Analiz başına 1–3 çağrı.
- Flash anlatım: ilan başı ~3k girdi + ~0,5k çıktı token.
- Web araması: yalnızca taze verisi olmayan ürünlerde; ürün başına haftada en fazla bir kez.
- Hedef gecikme: önbellekli ürün < 2 sn, ilk web aramalı ürün < 10 sn (panel bu sürede yükleniyor gösterir).

## 6. Açık konular

- Web araması için OpenRouter web eklentisi mi, ayrı arama API'si mi; maliyet ve kaynak kalitesi ilk M1 ölçümünde seçilecek.
- Sistem indirim katsayısı ve PSU/anakart/kasa sınıf fiyatları: başlangıç değerleri elle, sonra emsallerden.
- Jev cümle seçici ve durum puanı: M1 değerlendirmesinde açık/kapalı karşılaştırılıp karar verilecek.
- Sunucu seçimi (ayrı VPS): sağlayıcı ve bölge; veri yurt dışına çıkıyorsa KVKK değerlendirmesi (model sağlayıcılarıyla birlikte).
