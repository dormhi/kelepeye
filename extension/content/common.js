// Ortak yardımcılar: fiyat ayrıştırma, kategori tespiti, kişisel veri temizliği, arka plana gönderim.
(function () {
  const NS = (window.__ikinciel = window.__ikinciel || {});

  NS.text = (el) => (el ? el.textContent.replace(/\s+/g, " ").trim() : "");
  NS.q = (sel, root = document) => {
    for (const s of [].concat(sel)) {
      const el = root.querySelector(s);
      if (el) return el;
    }
    return null;
  };

  // "14.500 TL" -> {price: 14500, currency: "TRY"}
  NS.parsePrice = (raw) => {
    if (raw == null) return null;
    const s = String(raw);
    let currency = "TRY";
    if (/\$|usd/i.test(s)) currency = "USD";
    else if (/€|eur/i.test(s)) currency = "EUR";
    const m = s.replace(/\s/g, "").match(/\d[\d.,]*/);
    if (!m) return null;
    let n = m[0];
    // Türkçe biçim: binlik ".", ondalık ","
    if (/,\d{1,2}$/.test(n)) n = n.replace(/\./g, "").replace(",", ".");
    else n = n.replace(/[.,](?=\d{3}(\D|$))/g, "").replace(",", ".");
    const price = parseFloat(n);
    return Number.isFinite(price) ? { price, currency } : null;
  };

  const fold = (s) =>
    (s || "")
      .replace(/İ/g, "i").replace(/I/g, "i").replace(/ı/g, "i")
      .toLowerCase()
      .replace(/ç/g, "c").replace(/ğ/g, "g").replace(/ö/g, "o").replace(/ş/g, "s").replace(/ü/g, "u");
  NS.fold = fold;

  // Breadcrumb önceliklidir; yoksa başlık/özelliklerden tahmin edilir.
  NS.detectCategory = (breadcrumb, title, attrs) => {
    const b = fold(breadcrumb);
    if (/ekran kart/.test(b)) return "gpu";
    if (/islemci/.test(b)) return "cpu";
    if (/dizustu|notebook|laptop/.test(b)) return "laptop";
    if (/cep telefon|akilli telefon|telefon/.test(b)) return "phone";
    if (/masaustu|oyun bilgisayar|bilgisayar toplama/.test(b)) return "desktop";
    const t = fold(title + " " + Object.values(attrs || {}).join(" "));
    if (/\b(laptop|notebook|dizustu|macbook|thinkpad|zenbook|vivobook|ideapad|omen|legion|rog strix g|tuf gaming f|nitro 5|predator)\b/.test(t)) return "laptop";
    if (/\b(iphone|galaxy [sazm]\d|redmi|xiaomi|poco|oppo|realme|pixel \d|telefon)\b/.test(t)) return "phone";
    if (/\b(oyun bilgisayari|masaustu|sistem|kasa|full set|pc toplama)\b/.test(t)) return "desktop";
    if (/\b(rtx|gtx|radeon|rx ?\d{3,4}|arc [ab]\d{3}|ekran karti)\b/.test(t)) return "gpu";
    if (/\b(ryzen|core i[3579]|i[3579][ -]\d{4,5}|islemci|core ultra)\b/.test(t)) return "cpu";
    return "other";
  };

  // KVKK: açıklamadaki telefon numarası ve e-posta adreslerini gizle.
  NS.scrubPersonal = (s) =>
    (s || "")
      .replace(/[\w.+-]+@[\w-]+\.[\w.]+/g, "[e-posta gizlendi]")
      .replace(/(\+?90[\s-]?)?\(?0?5\d{2}\)?[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}/g, "[telefon gizlendi]");

  NS.send = (listing) => {
    if (!listing || !listing.title || listing.price == null) return;
    listing.description = NS.scrubPersonal(listing.description).slice(0, 8000);
    listing.title = listing.title.slice(0, 300);
    if (typeof chrome !== "undefined" && chrome.runtime && chrome.runtime.id) {
      chrome.runtime.sendMessage({ type: "listing", listing }).catch(() => {});
    }
    NS.lastListing = listing;
  };

  // Kaynak kapalıysa (kullanıcı ayarı veya uzaktan kapatma) sayfa hiç ayrıştırılmaz.
  NS.run = (source, parse) => {
    if (typeof chrome === "undefined" || !chrome.runtime || !chrome.runtime.id) return;
    chrome.runtime.sendMessage({ type: "source-enabled", source })
      .then((ok) => { if (ok) NS.send(parse()); })
      .catch(() => {});
  };

  NS.jsonLdProduct = () => {
    for (const s of document.querySelectorAll('script[type="application/ld+json"]')) {
      try {
        const data = JSON.parse(s.textContent);
        const items = [].concat(data["@graph"] || data);
        const p = items.find((x) => x && /Product|Offer|Vehicle|IndividualProduct/.test([].concat(x["@type"]).join(",")));
        if (p) return p;
      } catch (_) { /* yok say */ }
    }
    return null;
  };

  // JSON-LD BreadcrumbList -> ["İkinci El ve Sıfır Alışveriş", "Bilgisayar", ...]
  NS.jsonLdBreadcrumb = () => {
    for (const s of document.querySelectorAll('script[type="application/ld+json"]')) {
      try {
        const data = JSON.parse(s.textContent);
        const bc = [].concat(data["@graph"] || data).find((x) => x && [].concat(x["@type"]).includes("BreadcrumbList"));
        if (bc && Array.isArray(bc.itemListElement)) {
          return bc.itemListElement
            .slice().sort((a, b) => (a.position || 0) - (b.position || 0))
            .map((i) => (i.name || (i.item && i.item.name) || "").trim()).filter(Boolean);
        }
      } catch (_) { /* yok say */ }
    }
    return [];
  };

  // "08 Kasım 2026" -> "2026-11-08"
  const AYLAR = { ocak: 1, subat: 2, mart: 3, nisan: 4, mayis: 5, haziran: 6, temmuz: 7, agustos: 8, eylul: 9, ekim: 10, kasim: 11, aralik: 12 };
  // Kısaltmalar da kabul edilir ("13 Eki 2026", "4 Kas 2026"): ayın ilk üç harfi yeter.
  const AY_KISA = Object.fromEntries(Object.entries(AYLAR).map(([k, v]) => [k.slice(0, 3), v]));
  NS.parseTrDate = (s) => {
    const m = fold(s).match(/(\d{1,2})\s+([a-z]+)\.?\s+(\d{4})/);
    const ay = m && (AYLAR[m[2]] || AY_KISA[m[2].slice(0, 3)]);
    if (!ay) return null;
    return `${m[3]}-${String(ay).padStart(2, "0")}-${m[1].padStart(2, "0")}`;
  };

  NS.meta = (name) => {
    const el = document.querySelector(`meta[property="${name}"], meta[name="${name}"], meta[itemprop="${name}"]`);
    return el ? el.getAttribute("content") : null;
  };
})();
