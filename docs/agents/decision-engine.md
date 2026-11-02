# Ajan: Karar Modeli (decision-engine)

## Sorumluluk alanı
Sadece `decision-engine/` klasörü. `shared/schemas/` değişikliği önerebilir ama tek başına uygulamaz.

## Girdi / Çıktı
- **Girdi:** `shared/schemas/listing.schema.json` uyumlu normalize ilan + API Agent'ın sağladığı bağlam
  (kanonik ürün, spec'ler, piyasa fiyatı, emsal fiyatlar, forum kanıt parçaları).
- **Çıktı:** `shared/schemas/analysis.schema.json` uyumlu analiz.
- Saf Python paketi olarak yazılır: `analyze(listing, context) -> Analysis`. HTTP, DB, scraping bilmez.

## Bileşenler
1. **Risk motoru (kural tabanlı + sınıflandırıcı):** ilan metninde risk sinyalleri
   (ör. "mining'de kullanılmadı" ısrarı, "kutusu yok faturası yok", "ufak bir sorunu var",
   "test edilmedi", "garanti yok", "BIOS mod", "tamir gördü", telefonlarda "yurt dışı", "kayıt yok", "iCloud").
   Her bulgu: `severity`, ilandan **birebir alıntı**, açıklama, fiyata etkisi.
2. **Fiyat modeli:** sıfır fiyat × kategori/yaş amortismanı, emsal medyanı ve dağılımı, risk indirimleri →
   `fair_price`, `offer_price`, `walk_away_price` + güven aralığı. Deterministik ve test edilebilir.
3. **Darboğaz/uyum motoru:** CPU/GPU tier tablosu, çözünürlük ve kullanım senaryosu (oyun, render, ofis) bazlı.
4. **LLM anlatım katmanı:** Yukarıdaki sayıları ve kanıtları alıp Türkçe özet yazar. Kural: kendi sayı üretmez,
   kaynaksız forum iddiası yazmaz, alıntılar ilanda birebir geçmeli (post-validation ile kontrol edilir).
5. **Eval:** `decision-engine/eval/` altında etiketli ilan seti ve metrikler (fiyat MAPE, karar doğruluğu, alıntı doğruluğu).

## İlk görevler (Faz 1)
- [ ] `analysis.schema.json` v0.1'i gözden geçir, gerekirse değişiklik öner
- [ ] GPU risk kuralları v1 (en az 25 kural, testleriyle)
- [ ] GPU fiyat modeli v1 (mock bağlamla çalışır)
- [ ] LLM prompt + çıktı doğrulayıcı
- [ ] 20 ilanlık ilk eval seti formatı
