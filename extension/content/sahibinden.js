// sahibinden.com ilan detay sayfası ayrıştırıcısı.
// Yalnızca ilan içeriğini okur; satıcının adı, telefonu, profil bağlantısı OKUNMAZ.
// Yapı 2026-11 gerçek ilan sayfalarında doğrulandı (ekran kartı, laptop, masaüstü):
//   başlık h1 · özellikler dl.classifiedInfoList > div > dt/dd · konum p.classifiedLocation a
//   fiyat ve sayfa yolu JSON-LD (Product.offers, BreadcrumbList) · açıklama #classifiedDescription
// Eski yapı seçicileri yedek olarak durur.
(function () {
  const NS = window.__ikinciel;

  function readAttributes() {
    const attributes = {};
    const put = (k, v) => { if (k && v && !/telefon|cep|e-?posta/i.test(k)) attributes[k] = v; };
    document.querySelectorAll("dl.classifiedInfoList dt").forEach((dt) => {
      const dd = dt.nextElementSibling;
      if (dd && dd.tagName === "DD") put(NS.text(dt), NS.text(dd));
    });
    if (!Object.keys(attributes).length) { // eski yapı: li > strong + span
      document.querySelectorAll(".classifiedInfoList li").forEach((li) => put(NS.text(li.querySelector("strong")), NS.text(li.querySelector("span"))));
    }
    return attributes;
  }

  function parse() {
    const title = NS.text(NS.q([".classifiedDetailTitle h1", "h1.classifiedDetailTitle", "h1"]));
    if (!title) return null;

    const attributes = readAttributes();
    const urlId = (location.pathname.match(/-(\d{6,})\/detay/) || location.pathname.match(/(\d{6,})/) || [])[1];
    const listingId = attributes["İlan No"] || urlId || location.pathname;

    // Fiyat: önce JSON-LD (temiz sayı), sonra sayfadaki fiyat alanı
    const ld = NS.jsonLdProduct();
    const offer = ld && ld.offers ? [].concat(ld.offers)[0] : null;
    let priceInfo = offer && offer.price != null ? NS.parsePrice(String(offer.price)) : null;
    if (priceInfo && offer.priceCurrency && /^(TRY|USD|EUR)$/.test(offer.priceCurrency)) priceInfo.currency = offer.priceCurrency;
    if (!priceInfo) priceInfo = NS.parsePrice(NS.text(NS.q([".classifiedPrice", ".classifiedInfo h3", ".classified-price-wrapper", ".classifiedInfo .price"])));
    if (!priceInfo) return null;

    const description =
      (NS.q(["#classifiedDescription", ".classifiedDescription"]) || {}).innerText ||
      (ld && ld.description) || "";

    // Kategori: JSON-LD sayfa yolu. Sayfadaki menü tüm kategorileri içerdiği için kullanılmaz;
    // sayfa yolu yoksa kategori başlık ve özelliklerden tahmin edilir.
    const breadcrumb = NS.jsonLdBreadcrumb().join(" > ");

    const locLinks = Array.from(document.querySelectorAll("p.classifiedLocation a, .classifiedInfo h2 a")).map(NS.text).filter(Boolean);

    // Satıcı türü "Kimden" alanından. Mağaza adı (ticari unvan) yalnızca mağaza ilanında okunur;
    // bireysel satıcının kutusuna dokunulmaz.
    const from = NS.fold(attributes["Kimden"] || "");
    const isStore = /magaza|galeri|bayi|kurumsal|firma/.test(from);
    // Boş kalıp öğeler (ör. p.store-name) atlanır; ilk dolu aday alınır.
    const storeName = isStore
      ? [".store-card", ".storeBox", ".storeInfo", ".classifiedOtherBoxes .storeBox .store-name", "[class*='storeName']"]
          .map((sel) => NS.text(document.querySelector(sel))).find(Boolean) || ""
      : "";

    const imageCount = document.querySelectorAll(".classifiedDetailThumbList li").length ||
      document.querySelectorAll(".classifiedDetailMainPhoto img, .swiper-slide img").length;

    return {
      source: "sahibinden",
      listing_id: String(listingId).trim(),
      url: location.origin + location.pathname,
      title,
      price: priceInfo.price,
      currency: priceInfo.currency,
      category: NS.detectCategory(breadcrumb, title, attributes),
      description: description.trim(),
      attributes,
      city: locLinks[0] || null,
      posted_at: NS.parseTrDate(attributes["İlan Tarihi"]),
      seller_type: isStore ? "store" : from === "sahibinden" ? "individual" : "unknown",
      store_name: storeName || null,
      image_count: imageCount || null,
    };
  }

  NS.parsers = NS.parsers || {};
  NS.parsers.sahibinden = parse;
  NS.run("sahibinden", parse);
})();
