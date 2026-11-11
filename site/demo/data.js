// Otomatik üretildi: site/tools/build_demo_data.py — elle düzenlemeyin.
window.KELEPEYE_DEMO = {
 "engine_version": "0.1.0",
 "scenarios": [
  {
   "title": "Riskli ekran kartı",
   "hint": "Fan sesi, fatura yok, 'ufak sorun' ifadesi",
   "listing": {
    "source": "sahibinden",
    "listing_id": "demo-001",
    "url": "https://kelepeye.com/demo/001",
    "title": "MSI RTX 3080 Ventus 3X 10GB OC",
    "price": 15500.0,
    "currency": "TRY",
    "category": "gpu",
    "description": "Kart 2 yıldır oyunda kullanıldı. Mining yapılmadı.\nFaturası yok, kutusu mevcut.\nUfak bir fan sesi sorunu var, onun dışında sorunsuz.\nAcil satılık.",
    "attributes": {
     "Marka": "MSI",
     "Bellek Kapasitesi": "10 GB",
     "Durumu": "İkinci El"
    },
    "city": "İstanbul",
    "seller_type": "individual",
    "image_count": 4
   },
   "analysis": {
    "product": {
     "canonical_id": "gpu/nvidia/rtx-3080-10gb",
     "display_name": "GeForce RTX 3080 10GB",
     "match_confidence": 0.67
    },
    "verdict": "negotiate",
    "confidence": 0.62,
    "pricing": {
     "listed_price": 15500.0,
     "new_market_price": 24000.0,
     "used_comparables": {
      "count": 0
     },
     "fair_price": 13800.0,
     "offer_price": 12700.0,
     "walk_away_price": 14500.0,
     "basis": "güncel sıfır fiyat (örnek veri) üzerinden 2 yıllık kullanım amortismanı; ilandaki risklerden toplam %13 indirim"
    },
    "findings": [
     {
      "kind": "suspicious",
      "severity": "medium",
      "title": "'Mining yapılmadı' beyanı doğrulanamaz",
      "quote": "Mining yapılmadı.",
      "explanation": "Mining beyanı satıcının sözünden ibarettir. Fan rulman sesi, termal pad izleri, BIOS sürümü ve bellek sıcaklıkları kontrol edilmeli; fatura tarihi ve ilk sahiplik sorulmalı.",
      "price_impact": -300.0,
      "evidence": [],
      "rule_id": "mining_denied"
     },
     {
      "kind": "risk",
      "severity": "medium",
      "title": "Fan sorunu / değişimi",
      "quote": "Ufak bir fan sesi sorunu var, onun dışında sorunsuz.",
      "explanation": "Fan sorunu yoğun kullanım göstergesi olabilir. Fan değişim maliyeti fiyattan düşülmeli; muadil fan kullanılıp kullanılmadığı sorulmalı.",
      "price_impact": -800.0,
      "evidence": [],
      "rule_id": "fan_issue"
     },
     {
      "kind": "value_reducer",
      "severity": "medium",
      "title": "Fatura yok",
      "quote": "Faturası yok, kutusu mevcut.",
      "explanation": "Faturasız ürünün garanti hakkı kullanılamaz ve menşei (çalıntı riski) doğrulanamaz.",
      "price_impact": -950.0,
      "evidence": [],
      "rule_id": "no_invoice"
     },
     {
      "kind": "technical",
      "severity": "low",
      "title": "Güçlü PSU gerekir",
      "explanation": "GeForce RTX 3080 10GB ~320W çekiyor; en az 650W kaliteli (80+ Gold) bir güç kaynağı önerilir.",
      "evidence": [],
      "rule_id": "psu_requirement"
     },
     {
      "kind": "negotiation",
      "severity": "info",
      "title": "Acil satış — pazarlık payı",
      "quote": "Acil satılık.",
      "explanation": "Satıcı acil satıyor; makul bir teklife açık olma ihtimali yüksek.",
      "price_impact": 0.0,
      "evidence": [],
      "rule_id": "urgent"
     },
     {
      "kind": "technical",
      "severity": "info",
      "title": "GeForce RTX 3080 10GB: bilinen nokta",
      "explanation": "Mining'de en çok kullanılan kartlardan; GDDR6X bellek sıcaklığı ve fan durumu kontrol edilmeli.",
      "evidence": [],
      "rule_id": "catalog_note"
     }
    ],
    "questions_for_seller": [
     "Kartın faturası ve ilk alım tarihi nedir? İlk sahibi misiniz?",
     "Mining'de veya 7/24 render/AI işinde kullanıldı mı?",
     "Hiç tamir gördü mü, fan veya termal pad değişti mi?",
     "Oyun altında sıcaklık (GPU + hotspot + bellek) değerlerini gösteren bir ekran görüntüsü atabilir misiniz?"
    ],
    "inspection_checklist": [
     "Kartı kendi gözünle bir sistemde 15-20 dk stres testinde (ör. FurMark/3DMark) çalıştır; artifact ve sıcaklığı izle.",
     "GPU-Z ile model, BIOS sürümü ve bellek tipini doğrula.",
     "Güç konnektörlerinde erime/kararma, PCB'de bükülme ve vida izlerine bak.",
     "Fanları tek tek dinle; rulman sesi veya tıkırtı olmamalı."
    ],
    "summary": "Karar: PAZARLIK YAP — GeForce RTX 3080 10GB. İlan fiyatı 15.500 TL, bence olması gereken fiyat 13.800 TL (güncel sıfır fiyat (örnek veri) üzerinden 2 yıllık kullanım amortismanı; ilandaki risklerden toplam %13 indirim). 12.700 TL teklif et. 14.500 TL üzerini kabul etmezse alma. Gözümden düşüren noktalar: \"Mining yapılmadı.\" → 'mining yapılmadı' beyanı doğrulanamaz; \"Ufak bir fan sesi sorunu var, onun dışında sorunsuz.\" → fan sorunu / değişimi; \"Faturası yok, kutusu mevcut.\" → fatura yok.",
    "meta": {
     "engine_version": "0.1.0",
     "narrator": "template"
    }
   }
  },
  {
   "title": "Temiz, garantili kart",
   "hint": "Faturalı, kutulu, garantisi devam ediyor",
   "listing": {
    "source": "sahibinden",
    "listing_id": "demo-002",
    "url": "https://kelepeye.com/demo/002",
    "title": "Asus Dual RTX 4070 Super 12GB",
    "price": 21500.0,
    "currency": "TRY",
    "category": "gpu",
    "description": "8 ay önce aldım, monitör değiştirince üst modele geçtim.\nFaturası ve kutusu mevcut, garantisi 2027'ye kadar devam ediyor.\nHiçbir sorunu yok, sadece oyunda kullanıldı.",
    "attributes": {
     "Marka": "Asus",
     "Bellek Kapasitesi": "12 GB",
     "Durumu": "İkinci El"
    },
    "city": "Ankara",
    "seller_type": "individual",
    "image_count": 6
   },
   "analysis": {
    "product": {
     "canonical_id": "gpu/nvidia/rtx-4070-super",
     "display_name": "GeForce RTX 4070 Super",
     "match_confidence": 0.89
    },
    "verdict": "buy",
    "confidence": 0.67,
    "pricing": {
     "listed_price": 21500.0,
     "new_market_price": 30000.0,
     "used_comparables": {
      "count": 0
     },
     "fair_price": 25600.0,
     "offer_price": 19800.0,
     "walk_away_price": 26900.0,
     "basis": "güncel sıfır fiyat (örnek veri) üzerinden 8 aylık kullanım amortismanı"
    },
    "findings": [
     {
      "kind": "positive",
      "severity": "medium",
      "title": "Garanti devam ediyor",
      "quote": "Faturası ve kutusu mevcut, garantisi 2027'ye kadar devam ediyor.",
      "explanation": "Garanti süresi değer artırır; garanti belgesi/fatura ve seri numarası üzerinden sorgulanmalı.",
      "price_impact": 0.0,
      "evidence": [],
      "rule_id": "warranty_active"
     },
     {
      "kind": "positive",
      "severity": "medium",
      "title": "Fiyat piyasanın altında",
      "explanation": "İlan fiyatı adil değerin %84'i seviyesinde.",
      "evidence": [],
      "rule_id": "price_good"
     }
    ],
    "questions_for_seller": [
     "Kartın faturası ve ilk alım tarihi nedir? İlk sahibi misiniz?",
     "Mining'de veya 7/24 render/AI işinde kullanıldı mı?",
     "Hiç tamir gördü mü, fan veya termal pad değişti mi?",
     "Oyun altında sıcaklık (GPU + hotspot + bellek) değerlerini gösteren bir ekran görüntüsü atabilir misiniz?"
    ],
    "inspection_checklist": [
     "Kartı kendi gözünle bir sistemde 15-20 dk stres testinde (ör. FurMark/3DMark) çalıştır; artifact ve sıcaklığı izle.",
     "GPU-Z ile model, BIOS sürümü ve bellek tipini doğrula.",
     "Güç konnektörlerinde erime/kararma, PCB'de bükülme ve vida izlerine bak.",
     "Fanları tek tek dinle; rulman sesi veya tıkırtı olmamalı."
    ],
    "summary": "Karar: AL — GeForce RTX 4070 Super. İlan fiyatı 21.500 TL, bence olması gereken fiyat 25.600 TL (güncel sıfır fiyat (örnek veri) üzerinden 8 aylık kullanım amortismanı). Fiyat makul. Yine de 19.800 TL teklif ederek başla; satıcı direnirse ilan fiyatından alınabilir. Olumlu: garanti devam ediyor, fiyat piyasanın altında.",
    "meta": {
     "engine_version": "0.1.0",
     "narrator": "template"
    }
   }
  },
  {
   "title": "Sisteme göre darboğaz",
   "hint": "Güçlü kart + eski işlemci + 1080p",
   "listing": {
    "source": "letgo",
    "listing_id": "demo-003",
    "url": "https://kelepeye.com/demo/003",
    "title": "Gigabyte RTX 4080 Super Gaming OC 16GB",
    "price": 38000.0,
    "currency": "TRY",
    "category": "gpu",
    "description": "1 yıl önce aldım, temiz kullanıldı. Faturalı ve kutulu, garantisi devam ediyor.",
    "attributes": {},
    "city": "İzmir",
    "seller_type": "individual",
    "image_count": 5,
    "user_context": {
     "use_case": "gaming",
     "target_resolution": "1080p",
     "current_cpu": "Ryzen 5 2600"
    }
   },
   "analysis": {
    "product": {
     "canonical_id": "gpu/nvidia/rtx-4080-super",
     "display_name": "GeForce RTX 4080 Super",
     "match_confidence": 0.89
    },
    "verdict": "negotiate",
    "confidence": 0.67,
    "pricing": {
     "listed_price": 38000.0,
     "new_market_price": 52000.0,
     "used_comparables": {
      "count": 0
     },
     "fair_price": 40600.0,
     "offer_price": 35000.0,
     "walk_away_price": 42600.0,
     "basis": "güncel sıfır fiyat (örnek veri) üzerinden 1 yıllık kullanım amortismanı"
    },
    "findings": [
     {
      "kind": "technical",
      "severity": "high",
      "title": "Darboğaz",
      "explanation": "Ryzen 5 2600 ile GeForce RTX 4080 Super 1080p çözünürlükte ciddi darboğaz yapar (%56+ kayıp). Önce işlemci yükseltmesi düşünülmeli. Daha yüksek çözünürlükte (1440p/4K) darboğaz azalır.",
      "evidence": [],
      "rule_id": "bottleneck"
     },
     {
      "kind": "positive",
      "severity": "medium",
      "title": "Garanti devam ediyor",
      "quote": "Faturalı ve kutulu, garantisi devam ediyor.",
      "explanation": "Garanti süresi değer artırır; garanti belgesi/fatura ve seri numarası üzerinden sorgulanmalı.",
      "price_impact": 0.0,
      "evidence": [],
      "rule_id": "warranty_active"
     },
     {
      "kind": "positive",
      "severity": "medium",
      "title": "Fiyat piyasanın altında",
      "explanation": "İlan fiyatı adil değerin %94'i seviyesinde.",
      "evidence": [],
      "rule_id": "price_good"
     },
     {
      "kind": "technical",
      "severity": "low",
      "title": "Güçlü PSU gerekir",
      "explanation": "GeForce RTX 4080 Super ~320W çekiyor; en az 650W kaliteli (80+ Gold) bir güç kaynağı önerilir.",
      "evidence": [],
      "rule_id": "psu_requirement"
     }
    ],
    "bottleneck": {
     "paired_with": "Ryzen 5 2600",
     "resolution": "1080p",
     "assessment": "severe",
     "explanation": "Ryzen 5 2600 ile GeForce RTX 4080 Super 1080p çözünürlükte ciddi darboğaz yapar (%56+ kayıp). Önce işlemci yükseltmesi düşünülmeli. Daha yüksek çözünürlükte (1440p/4K) darboğaz azalır."
    },
    "questions_for_seller": [
     "Kartın faturası ve ilk alım tarihi nedir? İlk sahibi misiniz?",
     "Mining'de veya 7/24 render/AI işinde kullanıldı mı?",
     "Hiç tamir gördü mü, fan veya termal pad değişti mi?",
     "Oyun altında sıcaklık (GPU + hotspot + bellek) değerlerini gösteren bir ekran görüntüsü atabilir misiniz?"
    ],
    "inspection_checklist": [
     "Kartı kendi gözünle bir sistemde 15-20 dk stres testinde (ör. FurMark/3DMark) çalıştır; artifact ve sıcaklığı izle.",
     "GPU-Z ile model, BIOS sürümü ve bellek tipini doğrula.",
     "Güç konnektörlerinde erime/kararma, PCB'de bükülme ve vida izlerine bak.",
     "Fanları tek tek dinle; rulman sesi veya tıkırtı olmamalı."
    ],
    "summary": "Karar: PAZARLIK YAP — GeForce RTX 4080 Super. İlan fiyatı 38.000 TL, bence olması gereken fiyat 40.600 TL (güncel sıfır fiyat (örnek veri) üzerinden 1 yıllık kullanım amortismanı). 35.000 TL teklif et. 42.600 TL üzerini kabul etmezse alma. Olumlu: garanti devam ediyor, fiyat piyasanın altında. Ryzen 5 2600 ile GeForce RTX 4080 Super 1080p çözünürlükte ciddi darboğaz yapar (%56+ kayıp). Önce işlemci yükseltmesi düşünülmeli. Daha yüksek çözünürlükte (1440p/4K) darboğaz azalır.",
    "meta": {
     "engine_version": "0.1.0",
     "narrator": "template"
    }
   },
   "analysis_product_only": {
    "product": {
     "canonical_id": "gpu/nvidia/rtx-4080-super",
     "display_name": "GeForce RTX 4080 Super",
     "match_confidence": 0.89
    },
    "verdict": "buy",
    "confidence": 0.67,
    "pricing": {
     "listed_price": 38000.0,
     "new_market_price": 52000.0,
     "used_comparables": {
      "count": 0
     },
     "fair_price": 40600.0,
     "offer_price": 35000.0,
     "walk_away_price": 42600.0,
     "basis": "güncel sıfır fiyat (örnek veri) üzerinden 1 yıllık kullanım amortismanı"
    },
    "findings": [
     {
      "kind": "positive",
      "severity": "medium",
      "title": "Garanti devam ediyor",
      "quote": "Faturalı ve kutulu, garantisi devam ediyor.",
      "explanation": "Garanti süresi değer artırır; garanti belgesi/fatura ve seri numarası üzerinden sorgulanmalı.",
      "price_impact": 0.0,
      "evidence": [],
      "rule_id": "warranty_active"
     },
     {
      "kind": "positive",
      "severity": "medium",
      "title": "Fiyat piyasanın altında",
      "explanation": "İlan fiyatı adil değerin %94'i seviyesinde.",
      "evidence": [],
      "rule_id": "price_good"
     },
     {
      "kind": "technical",
      "severity": "low",
      "title": "Güçlü PSU gerekir",
      "explanation": "GeForce RTX 4080 Super ~320W çekiyor; en az 650W kaliteli (80+ Gold) bir güç kaynağı önerilir.",
      "evidence": [],
      "rule_id": "psu_requirement"
     }
    ],
    "questions_for_seller": [
     "Kartın faturası ve ilk alım tarihi nedir? İlk sahibi misiniz?",
     "Mining'de veya 7/24 render/AI işinde kullanıldı mı?",
     "Hiç tamir gördü mü, fan veya termal pad değişti mi?",
     "Oyun altında sıcaklık (GPU + hotspot + bellek) değerlerini gösteren bir ekran görüntüsü atabilir misiniz?"
    ],
    "inspection_checklist": [
     "Kartı kendi gözünle bir sistemde 15-20 dk stres testinde (ör. FurMark/3DMark) çalıştır; artifact ve sıcaklığı izle.",
     "GPU-Z ile model, BIOS sürümü ve bellek tipini doğrula.",
     "Güç konnektörlerinde erime/kararma, PCB'de bükülme ve vida izlerine bak.",
     "Fanları tek tek dinle; rulman sesi veya tıkırtı olmamalı."
    ],
    "summary": "Karar: AL — GeForce RTX 4080 Super. İlan fiyatı 38.000 TL, bence olması gereken fiyat 40.600 TL (güncel sıfır fiyat (örnek veri) üzerinden 1 yıllık kullanım amortismanı). Fiyat makul. Yine de 35.000 TL teklif ederek başla; satıcı direnirse ilan fiyatından alınabilir. Olumlu: garanti devam ediyor, fiyat piyasanın altında.",
    "meta": {
     "engine_version": "0.1.0",
     "narrator": "template"
    }
   }
  },
  {
   "title": "Dolandırıcılık şüphesi",
   "hint": "Kapora talebi + kayıtsız yurt dışı cihaz",
   "listing": {
    "source": "letgo",
    "listing_id": "demo-004",
    "url": "https://kelepeye.com/demo/004",
    "title": "iPhone 16 Pro 256GB",
    "price": 36000.0,
    "currency": "TRY",
    "category": "phone",
    "description": "Yurt dışından geldi, kayıt yapılmadı.\nŞehir dışındayım, kargo ile gönderirim. Ayırmak için kapora gerekli.",
    "attributes": {},
    "city": "Bursa",
    "seller_type": "individual",
    "image_count": 1
   },
   "analysis": {
    "product": {
     "canonical_id": "phone/apple/iphone-16-pro",
     "display_name": "iPhone 16 Pro",
     "match_confidence": 1.0
    },
    "verdict": "avoid",
    "confidence": 0.8,
    "pricing": {
     "listed_price": 36000.0,
     "new_market_price": 85000.0,
     "used_comparables": {
      "count": 0
     },
     "fair_price": 31800.0,
     "offer_price": 29300.0,
     "walk_away_price": 33400.0,
     "basis": "güncel sıfır fiyat (örnek veri) üzerinden 2 yıllık kullanım amortismanı (tahmini); ilandaki risklerden toplam %35 indirim"
    },
    "findings": [
     {
      "kind": "risk",
      "severity": "critical",
      "title": "Kapora / ön ödeme talebi",
      "quote": "Ayırmak için kapora gerekli.",
      "explanation": "İkinci el elektronikte ürünü görmeden kapora istemek en yaygın dolandırıcılık kalıbıdır. Elden teslim veya platformun güvenli ödeme sistemi dışında ödeme yapma.",
      "price_impact": 0.0,
      "evidence": [],
      "rule_id": "scam_deposit"
     },
     {
      "kind": "risk",
      "severity": "high",
      "title": "IMEI kaydı / yurt dışı cihaz",
      "quote": "Yurt dışından geldi, kayıt yapılmadı.",
      "explanation": "Kayıtsız veya pasaportla kaydedilmiş cihazlar Türkiye'de süre dolunca hatta kapanır; kayıt ücreti yüksektir. e-Devlet IMEI sorgusu yapılmalı.",
      "price_impact": -17100.0,
      "evidence": [],
      "rule_id": "imei_unregistered"
     }
    ],
    "questions_for_seller": [
     "e-Devlet'ten IMEI kayıt durumu temiz mi? Cihaz Türkiye'den mi alındı?",
     "Pil sağlığı yüzde kaç? Ayarlar ekranının fotoğrafını atabilir misiniz?",
     "Hiç parça değişimi yapıldı mı (ekran, pil, kamera)? 'Bilinmeyen parça' uyarısı var mı?",
     "iCloud/Google hesabından çıkış yapıldı mı?"
    ],
    "inspection_checklist": [
     "*#06# ile IMEI'yi kutu ve faturayla karşılaştır; e-Devlet'ten sorgula.",
     "Ayarlar > Genel > Hakkında'da parça geçmişini kontrol et (iPhone).",
     "Face ID/Touch ID, kameralar, hoparlör, mikrofon ve şarjı test et.",
     "Hesaplardan çıkış yapılıp sıfırlandığını gör."
    ],
    "summary": "Karar: ALMA — iPhone 16 Pro. İlan fiyatı 36.000 TL, bence olması gereken fiyat 31.800 TL (güncel sıfır fiyat (örnek veri) üzerinden 2 yıllık kullanım amortismanı (tahmini); ilandaki risklerden toplam %35 indirim). Bu ilanı önermiyorum. Yine de değerlendireceksen en fazla 33.400 TL öde. Gözümden düşüren noktalar: \"Ayırmak için kapora gerekli.\" → kapora / ön ödeme talebi; \"Yurt dışından geldi, kayıt yapılmadı.\" → imei kaydı / yurt dışı cihaz.",
    "meta": {
     "engine_version": "0.1.0",
     "narrator": "template"
    }
   }
  },
  {
   "title": "Pinleri düzeltilmiş işlemci",
   "hint": "Eğik pin geçmişi, test edilmemiş",
   "listing": {
    "source": "sahibinden",
    "listing_id": "demo-005",
    "url": "https://kelepeye.com/demo/005",
    "title": "AMD Ryzen 7 5800X3D",
    "price": 9000.0,
    "currency": "TRY",
    "category": "cpu",
    "description": "Montajda birkaç pin eğildi, düzelttim.\nYeni anakart almadığım için test edemedim. Kutusuz.",
    "attributes": {},
    "city": "Eskişehir",
    "seller_type": "individual",
    "image_count": 2
   },
   "analysis": {
    "product": {
     "canonical_id": "cpu/amd/ryzen-7-5800x3d",
     "display_name": "Ryzen 7 5800X3D",
     "match_confidence": 1.0
    },
    "verdict": "avoid",
    "confidence": 0.8,
    "pricing": {
     "listed_price": 9000.0,
     "new_market_price": 14000.0,
     "used_comparables": {
      "count": 0
     },
     "fair_price": 2700.0,
     "offer_price": 2450.0,
     "walk_away_price": 2800.0,
     "basis": "güncel sıfır fiyat (örnek veri) üzerinden 2.5 yıllık kullanım amortismanı (tahmini); ilandaki risklerden toplam %70 indirim"
    },
    "findings": [
     {
      "kind": "risk",
      "severity": "critical",
      "title": "Ürün test edilmemiş",
      "quote": "Yeni anakart almadığım için test edemedim.",
      "explanation": "Test edilmemiş ürün pratikte arızalı kabul edilmelidir; satıcı genellikle sorunu bildiği için bu ifadeyi kullanır.",
      "price_impact": -3550.0,
      "evidence": [],
      "rule_id": "untested"
     },
     {
      "kind": "risk",
      "severity": "critical",
      "title": "Eğik/kırık pin",
      "quote": "Montajda birkaç pin eğildi, düzelttim.",
      "explanation": "Düzeltilmiş pinler bile kararsızlığa yol açabilir; bellek kanalı veya PCIe hattı çalışmayabilir.",
      "price_impact": -3550.0,
      "evidence": [],
      "rule_id": "bent_pins"
     },
     {
      "kind": "value_reducer",
      "severity": "medium",
      "title": "Fiyat piyasanın üstünde",
      "explanation": "İlan fiyatı adil değerin %333'i seviyesinde; bu fiyattan almak için bir gerekçe (garanti, ek parça) olmalı.",
      "evidence": [],
      "rule_id": "price_high"
     },
     {
      "kind": "value_reducer",
      "severity": "low",
      "title": "Kutu yok",
      "quote": "Kutusuz.",
      "explanation": "Kutusuz ürün tekrar satışta daha düşük fiyat alır.",
      "price_impact": -250.0,
      "evidence": [],
      "rule_id": "no_box"
     }
    ],
    "questions_for_seller": [
     "İşlemci hangi anakartta, hangi soğutucuyla kullanıldı? Hız aşırtma yapıldı mı?",
     "Pinler/kontakt yüzeyi sağlam mı? Yakın plan fotoğraf atabilir misiniz?",
     "Fatura ve kutusu var mı?"
    ],
    "inspection_checklist": [
     "Pinleri/kontaktları büyüteçle kontrol et.",
     "Bir sistemde açılıp stres testinde stabil kaldığını gör."
    ],
    "summary": "Karar: ALMA — Ryzen 7 5800X3D. İlan fiyatı 9.000 TL, bence olması gereken fiyat 2.700 TL (güncel sıfır fiyat (örnek veri) üzerinden 2.5 yıllık kullanım amortismanı (tahmini); ilandaki risklerden toplam %70 indirim). Bu ilanı önermiyorum. Yine de değerlendireceksen en fazla 2.800 TL öde. Gözümden düşüren noktalar: \"Yeni anakart almadığım için test edemedim.\" → ürün test edilmemiş; \"Montajda birkaç pin eğildi, düzelttim.\" → eğik/kırık pin; Fiyat piyasanın üstünde.",
    "meta": {
     "engine_version": "0.1.0",
     "narrator": "template"
    }
   }
  }
 ]
};
