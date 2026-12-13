**Türkçe** · [English](README.en.md)

# KelepEye

> **Kelepir mi, kazık mı? KelepEye'a sor.**

Sahibinden ve Letgo'daki ikinci el bilgisayar/elektronik ilanlarını (ekran kartı, işlemci, laptop, masaüstü, telefon) analiz eden,
yapay zeka destekli Chrome eklentisi. İlanı, sıfır piyasa fiyatını, ikinci el emsalleri, forum bilgisini ve mağaza yorumlarını
birleştirip **AL / PAZARLIK YAP / ALMA** kararı, *olması gereken fiyat*, *teklif fiyatı*, *vazgeçme fiyatı* ve gerekçeli bir özet üretir.

| Klasör | İçerik |
|---|---|
| `extension/` | Chrome MV3 eklentisi (sahibinden/letgo ayrıştırıcıları + side panel) |
| `backend/` | FastAPI: analiz uç noktası, emsal/sıfır fiyat, forum araması, Google Places |
| `decision-engine/` | Karar motoru (`karar` paketi): risk kuralları, fiyat modeli, darboğaz, anlatım denetimi |
| `core/` | KelepEye Core: tek yapay zekâ motoru (iç servis; model istemcisi, akış, kullanım kaydı) — bkz. `core/README.md` |
| `ingestion/` | İzinli forum kaynaklarından veri toplama, döküm ve fiyat içe aktarma |
| `shared/` | Modüller arası JSON şemaları ve veritabanı şeması |
| `docs/` | Plan ve ajan görev tanımları |
| `site/` | Tanıtım sayfası ve uygulamalı demo (kelepeye.dormhi.com) |

## Nasıl çalışır

1. Eklenti, açık ilan sayfasından başlık, fiyat, açıklama ve özellikleri okur. Satıcı adı/telefonu okunmaz; açıklamadaki telefon/e-posta gizlenir.
2. Backend ürünü kanonik kataloğa eşler (`RTX3060Ti` → `gpu/nvidia/rtx-3060-ti`), sıfır fiyatı, son 60 günün emsallerini, forum kanıtlarını ve mağaza yorumlarını toplar.
3. Karar motoru deterministik olarak riskleri (ilandan birebir alıntıyla), adil/teklif/vazgeçme fiyatlarını ve darboğazı hesaplar.
4. Claude bu sonuçları Türkçe ana yoruma çevirir. Çıktı doğrulanır: uydurma alıntı, kaynaksız forum iddiası veya motorun üretmediği bir TL tutarı varsa ilgili kısım atılır ya da şablon özete düşülür.

## Veri erişim ilkeleri

- KelepEye **yalnızca kullanıcının açtığı ilan sayfasını**, kullanıcının kendi tarayıcısında okur. Arka planda başka sayfa açmaz, ilan sitelerini taramaz.
- İlan metni sunucuda kalıcı saklanmaz. Emsal fiyat havuzu kullanıcı onaylıdır ve en az veriyi tutar (ürün, fiyat, tarih, şehir).
- Forum içerikleri yalnızca forum sahiplerinin yazılı izniyle kullanılır.
- Ayrıntı: [`docs/PLAN.md`](docs/PLAN.md) §0.

## Kurulum (yerel)

```bash
pip install -e decision-engine -e backend -e ingestion pytest
```

```bash
cd backend && API_KEYS=dev ADMIN_KEY=degistir ANTHROPIC_API_KEY=... uvicorn api.main:app --port 8787
```

Eklenti: `chrome://extensions` → Geliştirici modu → **Paketlenmemiş öğe yükle** → `extension/` klasörü.
Side panel'deki ⚙ Ayarlar'dan API anahtarını (`dev`) ve kendi sistemini (darboğaz analizi için) gir.

### Demo modu

Gerçek ilan sayfası ve piyasa verisi olmadan ürünü göstermek için:

```bash
extension/demo/start-backend.sh
```

Bu komut backend'i ayrı bir demo veritabanıyla (`data/demo.db`) başlatır ve `extension/demo/market-prices.json` içindeki örnek sıfır fiyatları yükler.
Ardından eklenti panelinde **Örnek ilanlarla dene** düğmesine basılır. Beş kurgusal senaryo vardır: riskli kart, temiz kart, darboğaz, dolandırıcılık şüphesi, pinleri düzeltilmiş işlemci.
Demo ilanları ve fiyatları kurgusaldır, panelde **DEMO** etiketiyle gösterilir ve emsal havuzuna hiçbir zaman eklenmez.

Demo testi (demo backend'i çalışırken):

```bash
NODE_PATH=$(npm root -g) node extension/tests/demo.mjs
```

Sistem testi (backend çalışırken; aynı ilanı sistemle ve yalnızca ürün olarak değerlendirir):

```bash
NODE_PATH=$(npm root -g) node extension/tests/system.mjs
```

Ayrıştırıcı testi (backend gerekmez; gerçek 2026 sayfa yapısını taklit eden kurgusal sayfalar):

```bash
NODE_PATH=$(npm root -g) node extension/tests/parsers.mjs
```

Kaynak kapatma testi (backend gerekmez, 8787 portu boş olmalı):

```bash
NODE_PATH=$(npm root -g) node extension/tests/sources.mjs
```

### Ortam değişkenleri

| Değişken | Açıklama |
|---|---|
| `ANTHROPIC_API_KEY` | Claude anlatım katmanı. Yoksa şablon özet kullanılır. |
| `KARAR_MODEL` / `KARAR_EFFORT` | Varsayılan `claude-opus-5-5` / `medium` |
| `KARAR_LLM=off` | LLM'i tamamen kapatır |
| `API_KEYS` | Virgülle ayrılmış eklenti anahtarları (boşsa auth kapalı — sadece yerel) |
| `ADMIN_KEY` | `/v1/admin/*` uç noktaları |
| `GOOGLE_PLACES_API_KEY` | Mağaza satıcıları için Google puan/yorumları |
| `DB_PATH` | SQLite dosyası (varsayılan `data/app.db`) |
| `KELEPEYE_CORE_URL` / `KELEPEYE_CORE_KEY` | Analizi KelepEye Core'da çalıştırır (iç adres ve anahtar). Boşsa motor backend içinde çalışır |

> Yapay zekâ işleri KelepEye Core'a taşındı (M0): tek model (DeepSeek v4.1 flash, OpenAI uyumlu uç nokta), varsayılan şablon özet; bkz. `core/README.md` ve `docs/CORE.md`. `ANTHROPIC_API_KEY` / `KARAR_MODEL` yalnızca Core kullanılmadığında çalışan eski yerel yola aittir. Model anahtarları yalnızca sunucuda tutulur, eklentiye hiçbir zaman girmez.

### Veri besleme

```bash
python -m ingest status
```

```bash
python -m ingest market-prices fiyatlar.csv
```

```bash
python -m ingest import-dump donanimarsivi dokum.jsonl
```

```bash
python -m ingest crawl donanimarsivi
```

Forum kaynakları `ingestion/sources.json` içinde izin kapısıyla korunur: `permission.granted=true` ve
`ingestion/permissions/<kaynak>.md` olmadan `crawl` / `import-dump` çalışmaz. Detay: `python -m ingest --help`.

## Test

```bash
KARAR_LLM=off pytest -q decision-engine/tests backend/tests ingestion/tests
```

Uçtan uca (backend 8787'de çalışırken, Playwright gerekli):

```bash
NODE_PATH=$(npm root -g) node extension/tests/e2e.mjs
```

Plan ve ilerleme: [docs/PLAN.md](docs/PLAN.md) · Değişiklik günlüğü: [CHANGELOG.md](CHANGELOG.md), sitede [kelepeye.dormhi.com/changelog](https://kelepeye.dormhi.com/changelog/)

## Lisans

[AGPL-3.0](LICENSE). "KelepEye" adı ve logosu lisansa dahil değildir; çatallanan sürümler bu adı kullanamaz.
