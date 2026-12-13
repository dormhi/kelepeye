# Değişiklik günlüğü

KelepEye'da neyin, ne zaman değiştiği. Bu dosya sitedeki [değişiklik günlüğü](https://kelepeye.dormhi.com/changelog/) sayfasının kaynağıdır; site her yayınlandığında sayfa buradan yeniden üretilir.

Yazım kuralları: her tarih `## YYYY-MM-DD` başlığıyla, altında `### Bölüm` başlıkları ve `- **Başlık:** açıklama` maddeleri. Herkese açık bir sayfa olduğu için iç notlar, kişi adları, başvuru durumları ve güvenlik ayrıntıları yazılmaz.

## 2026-12-14

### Çekirdek

- **KelepEye Core ilk sürümü:** Bütün yapay zekâ işlerini yöneten çekirdek servis yazıldı ve analizler artık onun üzerinden geçiyor. Çekirdek tek bir dil modeliyle çalışacak şekilde tasarlandı; model yalnızca hazır sonucu anlatıyor, yanıtı önce şemaya göre doğrulanıyor, sonra uydurma fiyat ve uydurma alıntıya karşı denetleniyor. Model kapalıysa, yanıt vermezse ya da denetimden geçmezse analiz durmuyor, şablon özetle devam ediyor ve bu durum sonuçta işaretleniyor.
- **Dayanıklılık:** Sunucu çekirdeğe ulaşamazsa analizi kendi içinde, modelsiz olarak yapıyor; kullanıcı her durumda bir sonuç görüyor.
- **Gizlilik:** Model çağrılarının kaydında yalnızca adım, süre ve kullanım miktarı tutuluyor; ilan metni ve kişisel veri tutulmuyor. Çekirdek dışarıya kapalı, yalnızca KelepEye sunucusu erişebiliyor.

### Proje

- **İngilizce README:** Projenin tanıtım ve kurulum belgesi İngilizceye çevrildi (`README.en.md`); iki sürümün başında diğer dile geçiş bağlantısı var. Her iki belgeye de KelepEye'ın veri erişim ilkelerini özetleyen kısa bir bölüm ve değişiklik günlüğü bağlantısı eklendi.

## 2026-11-11

### Eklenti

- **Gerçek ilan sayfalarıyla doğrulandı:** Ayrıştırıcılar sahibinden ve letgo'daki gerçek ekran kartı, laptop ve hazır sistem ilanlarında denendi ve yenilendi. Kategori artık sayfanın yapısal verisindeki sayfa yolundan okunuyor; önceki sürüm sitenin menüsünü de okuduğu için bir ilanı yanlış kategoriye koyabiliyordu. Özellik tablosu (işlemci, RAM, bellek gibi), şehir ve ilan tarihi artık doğru okunuyor.
- **letgo'nun yeni sayfa yapısı:** letgo sayfa yapısını değiştirdiği için eski okuma yöntemi çalışmıyordu; ayrıştırıcı yeni yapıya göre yeniden yazıldı. letgo sayfasında satıcının adı yapısal veride de yer aldığı için bu alan bilerek okunmuyor.
- **Satıcı türü:** sahibinden'de "Kimden" alanına göre mağaza ya da bireysel satıcı ayrılıyor; mağaza adı (ticari unvan) yalnızca mağaza ilanlarında okunuyor, bireysel satıcının kutusuna hiç dokunulmuyor.
- **"Senin sistemin" satırı:** Panel, darboğaz değerlendirmesinin neye göre yapıldığını gösteriyor: ekran kartı ilanında senin işlemcin, işlemci ilanında senin ekran kartın. "Sistemime göre değerlendir" kapatılınca ilan yalnızca ürün olarak değerlendiriliyor ve sunucuya hiçbir sistem bilgisi gönderilmiyor. Sistemini girmediysen panel bunu söylüyor ve ayarlara götürüyor.
- **Site bazında kapatma:** Ayarlar'da sahibinden ve letgo için ayrı ayrı açma/kapama. Kapalı bir sitede ilan sayfası hiç okunmuyor. Bir site itiraz ederse KelepEye o sitede eklenti güncellemesi beklenmeden geçici olarak kapatılabiliyor.
- **Erişim anahtarı netleştirildi:** Ayarlardaki alanın adı "KelepEye erişim anahtarı" oldu. Yapay zekâ sağlayıcılarının anahtarları eklentiye hiçbir zaman girilmez; yalnızca KelepEye sunucusunda tutulur.
- **Düzeltme:** Paneldeki DEMO etiketi demo modu dışında da görünüyordu.

### Site

- **Demoda sistem seçimi:** Uygulamalı demoda ekran kartı ilanları için 9 işlemci, işlemci ilanı için 5 ekran kartı ve 3 çözünürlük seçilebiliyor. Aynı ilan senin sistemine göre farklı sonuç verebiliyor: RTX 4080 Super ilanı Ryzen 5 2600 ile "pazarlık yap", Ryzen 7 7800X3D ile ya da yalnızca ürün olarak "al" çıkıyor. Bütün kombinasyonlar karar motorundan önceden hesaplanıyor.
- **Değişiklik günlüğü:** Bu sayfa eklendi. Projenin kaynağındaki günlükle eşlenik; site her yayınlandığında güncelleniyor.
- **Geliştirici bağlantıları:** Sayfanın altına geliştiricinin web sitesi, LinkedIn ve GitHub bağlantıları eklendi.
- **Önbellek:** Site dosyalarına sürüm etiketi eklendi; ziyaretçi yeni sayfayı eski verilerle karıştırmıyor.

### Yaklaşım

- **Veri erişim ilkeleri:** İlan siteleri için KelepEye yalnızca kullanıcının kendi açtığı ilan sayfasını, kendi tarayıcısında okur; arka planda başka sayfa açmaz, site taramaz. İlan metni sunucuda kalıcı saklanmaz; emsal fiyat havuzu yalnızca kullanıcı onayıyla ve en az veriyle tutulur. Forum içerikleri yalnızca forum sahiplerinin izniyle kullanılır.
- **Çekirdek planı (KelepEye Core):** Bütün yapay zekâ işlerini yöneten tek bir motor planlandı. Tek bir hafif dil modeli ilan türünü ve ürünü yalnızca kodun verdiği seçenekler arasından seçer; fiyat, risk ve darboğaz kurallı motorda hesaplanır; model sonucu yalnızca anlatır ve her çıktı denetlenir. Kapsam: ekran kartı, işlemci, RAM, SSD, hazır sistem (parça toplamıyla değerleme), laptop, telefon ve oyun konsolu. Web'den toplanan fiyatlar yalnızca kaynağı ve tarihiyle kullanılacak.
- **Tek model:** Bütün yapay zekâ işleri için hafif ve ekonomik tek bir dil modeli (DeepSeek v4.1 flash) seçildi; model anahtarı yalnızca sunucuda. Model yoksa ya da denetimden geçmeyen bir şey yazarsa KelepEye şablon özete döner.
- **Forum iş birlikleri:** Anlaşma yapılan forumlardaki deneyim ve incelemelerin, kaynağına bağlantı verilerek "bilinen sorunlar" kartlarına dönüşmesi planlandı (laptop, ekran kartı, telefon, konsol, oyun kolu).

## 2026-11-10

### Site

- **kelepeye.dormhi.com yayında:** Tanıtım sayfası ve uygulamalı demo yayına alındı. Demo, kurgusal bir ilan sitesi ("örnekpazar") üzerinde beş senaryo gösteriyor: riskli ekran kartı, temiz kart, darboğaz, dolandırıcılık şüphesi ve pinleri düzeltilmiş işlemci. Paneldeki bir bulguya tıklayınca ilandaki ilgili cümle vurgulanıyor.
- **Gizlilik:** Site çerez, ziyaretçi analizi veya form kullanmıyor; dış kaynaktan font ya da betik yüklemiyor.

### Eklenti

- **Demo modu:** Panelde "Örnek ilanlarla dene" düğmesi; kurgusal ilanlar örnek fiyat verisiyle analiz ediliyor ve her zaman DEMO olarak etiketleniyor. Demo ilanlarının fiyatı emsal havuzuna hiçbir zaman eklenmiyor.

### Proje

- **Lisans:** Kod AGPL-3.0 lisansıyla açık kaynak olacak. "KelepEye" adı ve logosu lisansa dahil değil.
- **Gelir modeli ilkeleri:** İleride olabilecek reklamlar ayrı ve etiketli duracak, karar motoruna hiçbir şekilde girdi olmayacak, ilan sitelerinin sayfalarına eklenmeyecek ve kullanıcıyı izlemeyecek.

## 2026-11-02

### İlk sürüm

- **Chrome eklentisi:** sahibinden ve letgo ilan sayfalarını okuyan ve sonucu yan panelde gösteren eklenti. Açıklamadaki telefon numarası ve e-posta adresleri gizleniyor; satıcının adı, telefonu ve profili okunmuyor.
- **Karar motoru:** İlandaki riskler (fan sorunu, faturasızlık, kapora talebi, test edilmemiş ürün gibi) ilanın kendi cümlesiyle gösteriliyor. Adil fiyat, teklif fiyatı ve "bunun üstünde alma" fiyatı kurallı bir motorla hesaplanıyor; yapay zekâ yalnızca özet yazıyor ve motorun üretmediği bir rakam yazarsa özet atılıyor. Kullanıcının sistemine göre darboğaz analizi.
- **Sunucu:** Analiz uç noktası, önbellek, kullanıcı onaylı anonim emsal fiyat havuzu, mağaza satıcıları için puan bilgisi.
- **İzinli veri toplama altyapısı:** Forum içerikleri için içe aktarma ve arama altyapısı; yazılı izin belgesi olmadan çalışmıyor.
- **Donanım kataloğu:** 63 ekran kartı, 44 işlemci ve 32 telefon modeli.
- **Ad:** Ürünün adı KelepEye oldu: "Kelepir mi, kazık mı? KelepEye'a sor."
