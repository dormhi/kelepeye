"""İlan metni risk/fırsat kuralları.

Kalıplar `text.fold()` uygulanmış (küçük harf, Türkçe karakter -> ASCII) metin üzerinde çalışır.
`fold` uzunluğu koruduğu için eşleşme indeksleri orijinal metinde birebir alıntı çıkarmak için kullanılır.
`impact` = fiyata yüzde etkisi (negatif = düşürür).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

from .models import Finding, Listing
from .text import fold, sentence_around

ALL = {"gpu", "cpu", "laptop", "desktop", "phone", "other"}
PC = {"gpu", "cpu", "laptop", "desktop"}


@dataclass
class Rule:
    id: str
    categories: set[str]
    pattern: str
    kind: str
    severity: str
    title: str
    explanation: str
    impact: float = 0.0  # yüzde
    unless: str | None = None  # bu kalıp da eşleşirse kural tetiklenmez
    dynamic: Callable[[re.Match], tuple[str, str, str, float] | None] | None = None


def _battery(m: re.Match):
    pct = int(m.group("pct"))
    if pct > 100:
        return None
    if pct < 80:
        return ("value_reducer", "high", f"Pil sağlığı %{pct}: değişim gerekecek",
                -12.0)
    if pct < 86:
        return ("value_reducer", "medium", f"Pil sağlığı %{pct}: yakında değişim gerekebilir", -6.0)
    if pct >= 92:
        return ("positive", "low", f"Pil sağlığı %{pct}: iyi durumda", 0.0)
    return None


RULES: list[Rule] = [
    # ---------- Ağır / dolandırıcılık ----------
    Rule("scam_deposit", ALL, r"\b(kapora|on odeme|onceden odeme|depozito)\w*",
         "risk", "critical", "Kapora / ön ödeme talebi",
         "İkinci el elektronikte ürünü görmeden kapora istemek en yaygın dolandırıcılık kalıbıdır. Elden teslim veya platformun güvenli ödeme sistemi dışında ödeme yapma.",
         0, unless=r"kapora (istemiyorum|yok|almiyorum|alinmaz)"),
    Rule("counterfeit", ALL, r"\b(replika|cakma|muadil|klon|a\+? kalite|high copy|super copy)\b",
         "risk", "critical", "Orijinal olmayan ürün ifadesi",
         "İlan metni ürünün orijinal olmadığını ima ediyor. Replika/muadil ürünler orijinal fiyatından değerlendirilemez.", -60),
    Rule("as_is_broken", ALL, r"\b(arizali|sorunlu|parca olarak|parcalik|hurda|oldugu gibi|calismiyor)\b",
         "risk", "critical", "Arızalı / olduğu gibi satış",
         "Satıcı ürünün sorunlu olduğunu kabul ediyor. Ancak tamir maliyeti + risk payı düşülerek değerlendirilmeli; çoğu durumda alınmamalı.", -50,
         unless=r"(arizasiz|sorunsuz|hicbir sorunu yok|calismiyor degil)"),
    Rule("untested", ALL, r"(test edilmedi|test edemedim|test etmedim|denenmedi|deneyemedim|calisip calismadigini bilmiyorum|kontrol edilmedi)",
         "risk", "critical", "Ürün test edilmemiş",
         "Test edilmemiş ürün pratikte arızalı kabul edilmelidir; satıcı genellikle sorunu bildiği için bu ifadeyi kullanır.", -40),
    Rule("vague_minor_issue", ALL, r"\b(ufak|kucuk|minik|basit|onemsiz|cuzi)\s+(bir\s+)?(sorun|problem|ariza|kusur|hata|sikinti)\w*",
         "suspicious", "high", "Belirsiz 'ufak sorun' ifadesi",
         "Sorunun ne olduğu açıkça yazılmamış. 'Ufak sorun' ifadesi çoğunlukla pahalı bir arızayı gizler; satıcıdan sorunun tam tanımını ve videosunu iste.", -15),

    # ---------- GPU ----------
    Rule("mining_denied", {"gpu", "desktop"}, r"(mining|madencilik|maden|kazi)\w*\s*(de|da|te|ta)?\s*(kullanilmadi|kullanilmamistir|yapilmadi|yapilmamistir|gormedi|gormemistir|degildir|degil|yok|olmadi)",
         "suspicious", "medium", "'Mining yapılmadı' beyanı doğrulanamaz",
         "Mining beyanı satıcının sözünden ibarettir. Fan rulman sesi, termal pad izleri, BIOS sürümü ve bellek sıcaklıkları kontrol edilmeli; fatura tarihi ve ilk sahiplik sorulmalı.", -2),
    Rule("mining_used", {"gpu", "desktop"}, r"\b(mining|madencilik|rig|kazi)\w*",
         "risk", "high", "Mining geçmişi",
         "Mining'de kullanılan kartlar 7/24 yük altında çalışmıştır; fan, termal pad ve VRAM yıpranması yüksektir. Ciddi indirim olmadan alınmamalı.", -25,
         unless=r"(mining|madencilik|maden|kazi)\w*\s*(de|da|te|ta)?\s*(kullanilmadi|kullanilmamistir|yapilmadi|yapilmamistir|gormedi|gormemistir|degildir|degil|yok|olmadi)"),
    Rule("bios_mod", {"gpu"}, r"(bios|vbios)\w*\s*(mod|degis|flash|yazil|atil|guncellenmedi degil)\w*",
         "risk", "medium", "BIOS değiştirilmiş",
         "Kartın BIOS'u değiştirilmiş; bu genellikle mining veya hız aşırtma göstergesidir. Orijinal BIOS'a dönüldüğü kanıtlanmalı.", -10),
    Rule("reball", ALL, r"(reball|firinla|firina ver|isi tabancas|chip(set)? degis|cip degis|gpu degis)\w*",
         "risk", "critical", "Çip seviyesinde tamir (reball/fırınlama)",
         "Reball/fırınlama geçici bir çözümdür; arıza kısa sürede geri dönebilir. Alınmamalı.", -50),
    Rule("artifact", {"gpu", "laptop", "desktop"}, r"(artifact|ekranda cizgi|renkli cizgi|goruntu bozul|ekran karar|sinyal gidip|siyah ekran)\w*",
         "risk", "critical", "Görüntü bozulması belirtisi",
         "Artifact/görüntü bozulması genellikle GPU çipi veya VRAM arızasıdır; tamiri pahalı ve kalıcı değildir.", -60),
    Rule("fan_issue", PC, r"(fan|fanlar|fani)\w*\s*(ses|tikirti|sorun|degis|calismi|bozuk|takil)\w*",
         "risk", "medium", "Fan sorunu / değişimi",
         "Fan sorunu yoğun kullanım göstergesi olabilir. Fan değişim maliyeti fiyattan düşülmeli; muadil fan kullanılıp kullanılmadığı sorulmalı.", -5),
    Rule("repasted", PC, r"(termal|macun|pad)\w*\s*(degis|yenilen|yapildi|surul)\w*",
         "technical", "low", "Termal bakım yapılmış",
         "Bakım olumlu olabilir ancak cihaz açılmış demektir; garanti etiketi ve kim tarafından yapıldığı sorulmalı.", 0),
    Rule("overclock", {"gpu", "cpu", "desktop"}, r"\b(overclock|oc yapildi|oc ile|hiz asirt)\w*",
         "risk", "low", "Hız aşırtma ile kullanılmış",
         "Uzun süreli hız aşırtma ve yüksek voltaj ömrü kısaltabilir.", -3),
    Rule("power_connector", {"gpu"}, r"(konnektor|soket|kablo)\w*\s*(erime|eridi|yanma|yandi|kararma)\w*",
         "risk", "critical", "Güç konnektörü hasarı",
         "Güç konnektöründe erime/yanma kartın PCB'sine zarar vermiş olabilir.", -50),

    # ---------- CPU ----------
    Rule("bent_pins", {"cpu", "desktop"}, r"(pin\w*\s*(egik|egil|kirik|duzelt|eksik)|bent pin|bacak\w*\s*(egik|kirik|duzelt))",
         "risk", "critical", "Eğik/kırık pin",
         "Düzeltilmiş pinler bile kararsızlığa yol açabilir; bellek kanalı veya PCIe hattı çalışmayabilir.", -40),
    Rule("delid", {"cpu"}, r"\bdelid\w*", "risk", "medium", "Delid yapılmış",
         "İşlemci kapağı açılmış; garanti yok ve sıvı metal/yeniden yapıştırma riski var.", -10),

    # ---------- Laptop ----------
    Rule("hinge", {"laptop"}, r"(mentese|mentes)\w*\s*(kirik|sorun|gevsek|catlak|kopuk)\w*",
         "risk", "medium", "Menteşe sorunu", "Menteşe sorunu kasa ve ekran kablosuna zarar verebilir.", -8),
    Rule("swollen_battery", {"laptop", "phone"}, r"(batarya|pil)\w*\s*(sisti|sismis|sisme|kabarmis)",
         "risk", "critical", "Şişmiş batarya", "Şişmiş batarya yangın riski taşır ve hemen değiştirilmelidir.", -15),
    Rule("weak_battery", {"laptop"}, r"(batarya|pil)\w*\s*(tutmuyor|omru az|cabuk bit|zayif|bitik)",
         "value_reducer", "medium", "Zayıf batarya", "Batarya değişim maliyeti fiyattan düşülmeli.", -7),
    Rule("dead_pixel", {"laptop", "phone", "desktop"}, r"(olu|yanik|parlak) piksel",
         "value_reducer", "medium", "Ölü/yanık piksel", "Ekran kusuru kalıcıdır; panel değişimi pahalıdır.", -10),
    Rule("keyboard", {"laptop"}, r"(klavye|tus)\w*\s*(calismiyor|basmiyor|bozuk|eksik|kirik)",
         "value_reducer", "medium", "Klavye kusuru", "Klavye değişimi bazı modellerde üst kasa değişimi gerektirir.", -6),

    # ---------- Telefon ----------
    Rule("imei_unregistered", {"phone"}, r"(yurt ?disi|yurtdisi|kayitsiz|kayit\w*\s*(yok|yapilmadi|disi|olmayan)|imei\w*\s*(kayit\w*\s*(yok|degil)|kayitsiz)|pasaport ile)",
         "risk", "high", "IMEI kaydı / yurt dışı cihaz",
         "Kayıtsız veya pasaportla kaydedilmiş cihazlar Türkiye'de süre dolunca hatta kapanır; kayıt ücreti yüksektir. e-Devlet IMEI sorgusu yapılmalı.", -35),
    Rule("activation_lock", {"phone", "laptop"}, r"(icloud|hesap\w*\s*kilit|frp|google hesab\w*\s*kilit|aktivasyon kilid|mdm|kurumsal kilit)",
         "risk", "critical", "Hesap/aktivasyon kilidi riski",
         "iCloud/FRP/MDM kilitli cihazlar kullanılamaz ve çoğunlukla çalıntı/kayıp cihazlardır.", -80,
         unless=r"(icloud|hesap)\w*\s*(cikis yapildi|kapali|temiz|acik degil|kilidi yok|sorunu yok)"),
    Rule("nongenuine_part", {"phone"}, r"((ekran|cam|batarya|pil|kamera|kapak)\w*\s*(degis|yenilen)\w*|orijinal olmayan|bilinmeyen parca)",
         "value_reducer", "medium", "Parça değişimi",
         "Değişen parça orijinal değilse (iPhone'da 'Bilinmeyen Parça' uyarısı) True Tone, Face ID, pil sağlığı gösterimi etkilenebilir ve ikinci el değeri düşer.", -10),
    Rule("biometric_broken", {"phone"}, r"(face ?id|touch ?id|true ?tone|parmak izi)\w*\s*(calismiyor|yok|arizali|gitti|bozuk|devre disi)",
         "risk", "high", "Biyometrik/ekran özelliği çalışmıyor",
         "Face ID/Touch ID arızası genellikle anakart seviyesindedir ve tamiri pratik olarak yoktur.", -25),
    Rule("battery_health", {"phone"}, r"(pil|batarya)\s*(sagligi|sagli|durumu|kondisyon)\w*\s*:?\s*%?\s*(?P<pct>\d{2,3})",
         "value_reducer", "medium", "Pil sağlığı", "", 0, dynamic=_battery),
    Rule("cracked", {"phone", "laptop"}, r"\b(kirik|catlak|kirilmis|catlamis)\b",
         "value_reducer", "high", "Kırık/çatlak", "Kırık cam/ekran hem değer düşürür hem içeriye nem/toz girişine yol açar.", -20,
         unless=r"(kirik|catlak|kirilmis|catlamis)\w*\s*(yok|yoktur|degil)|(kiriksiz|catlaksiz)"),
    Rule("scratches", {"phone", "laptop"}, r"\b(cizik|cizikler|darbe|ezik)\w*",
         "value_reducer", "low", "Kozmetik kusur", "Kozmetik kusurlar fiyatı az da olsa düşürür; fotoğraflarla doğrulanmalı.", -4,
         unless=r"(cizik|darbe|ezik)\w*\s*(yok|yoktur|bulunmamakta)|(ciziksiz|darbesiz)"),

    # ---------- Belge / kutu / garanti ----------
    Rule("no_invoice", ALL, r"(fatura\w*\s*(yok|yoktur|bulunmamakta|kayip)|faturasiz)",
         "value_reducer", "medium", "Fatura yok",
         "Faturasız ürünün garanti hakkı kullanılamaz ve menşei (çalıntı riski) doğrulanamaz.", -6),
    Rule("no_box", ALL, r"(kutu\w*\s*(yok|yoktur|bulunmamakta|atildi)|kutusuz)",
         "value_reducer", "low", "Kutu yok", "Kutusuz ürün tekrar satışta daha düşük fiyat alır.", -3),
    Rule("warranty_active", ALL, r"garanti\w*\s*(devam|var|mevcut|suruyor|bitis|\d{1,2}\s*(ay|yil)|20\d\d)",
         "positive", "medium", "Garanti devam ediyor",
         "Garanti süresi değer artırır; garanti belgesi/fatura ve seri numarası üzerinden sorgulanmalı.", 0,
         unless=r"garanti\w*\s*(yok|bitti|bitmis|disi|kalmadi)"),
    Rule("warranty_none", ALL, r"garanti\w*\s*(yok|yoktur|bitti|bitmis|disi|kalmadi)",
         "value_reducer", "low", "Garanti yok", "Garanti dışı ürünlerde arıza maliyeti tamamen alıcıdadır.", -3),
    Rule("unopened", ALL, r"(kutusu acilmamis|acilmamis|jelatin\w*\s*(uzerinde|acilmadi)|hic kullanilmadi|sifir ayarinda)",
         "positive", "low", "Az kullanılmış / açılmamış beyanı",
         "Olumlu bir beyan ama doğrulanmalı: kutu bantları, aktivasyon tarihi, seri no sorgusu.", 0),
    Rule("never_repaired", ALL, r"(tamir|servis)\w*\s*(gormedi|gormemistir|gormemis)|acilmadi|acilmamistir",
         "positive", "info", "Tamir görmedi beyanı", "Beyan doğrulanamaz; garanti etiketi/vida izleri kontrol edilmeli.", 0),
    Rule("repaired", ALL, r"(tamir|onarim|servis|tamirat)\w*\s*(gordu|edildi|yapildi|gormus|oldu)",
         "risk", "high", "Tamir görmüş",
         "Tamir geçmişi olan cihazda ne tamir edildiği, nerede ve hangi parçayla yapıldığı (fatura/servis formu) öğrenilmeli.", -15),

    # ---------- Satış dinamiği ----------
    Rule("urgent", ALL, r"\b(acil|acilen|nakit ihtiyac|ihtiyactan|cok acil)\w*",
         "negotiation", "info", "Acil satış — pazarlık payı",
         "Satıcı acil satıyor; makul bir teklife açık olma ihtimali yüksek.", 0),
    Rule("no_bargain", ALL, r"(pazarlik\w*\s*(yok|yapilmaz|yapmiyorum|payi yok)|son fiyat|sabit fiyat|indirim yok)",
         "negotiation", "info", "Pazarlığa kapalı",
         "Satıcı pazarlık istemiyor. Fiyat adil değerin üzerindeyse ısrar etmek yerine vazgeçmek daha mantıklı.", 0),
    Rule("shipping_only", ALL, r"(sadece|yalnizca) (kargo|kargoyla|kargo ile)|elden teslim (yok|yapmiyorum|edemem)",
         "suspicious", "medium", "Sadece kargo ile satış",
         "Elden test imkânı olmadan satış riskli. Platformun güvenli ödeme/kargo sistemi dışında ödeme yapma.", 0),
    Rule("swap", ALL, r"\btakas\w*", "negotiation", "info", "Takas seçeneği",
         "Satıcı takasa açık; nakit teklifte ek indirim istenebilir.", 0),
]

_COMPILED = [(r, re.compile(r.pattern), re.compile(r.unless) if r.unless else None) for r in RULES]


def run_rules(listing: Listing) -> list[Finding]:
    original = listing.full_text
    folded = fold(original)
    out: list[Finding] = []
    for rule, rx, unless in _COMPILED:
        if listing.category not in rule.categories:
            continue
        m = rx.search(folded)
        if not m:
            continue
        if unless and unless.search(folded):
            continue
        kind, sev, title, impact = rule.kind, rule.severity, rule.title, rule.impact
        expl = rule.explanation
        if rule.dynamic:
            res = rule.dynamic(m)
            if res is None:
                continue
            kind, sev, title, impact = res
            expl = expl or "Pil sağlığı doğrudan ikinci el değerini belirler; Ayarlar ekranının fotoğrafı istenmeli."
        out.append(Finding(
            kind=kind, severity=sev, title=title,
            quote=sentence_around(original, m.start(), m.end()),
            explanation=expl,
            price_impact=impact,  # yüzde; pricing katmanı TL'ye çevirir
            rule_id=rule.id,
        ))
    return out
