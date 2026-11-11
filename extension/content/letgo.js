// letgo.com ilan sayfası ayrıştırıcısı.
// Yapı 2026-11 gerçek ilan sayfalarında doğrulandı (laptop, bireysel ve mağaza ilanı):
//   başlık h1.listing-name · özellikler .listing-feature-list-item > .feature-name/.feature-value
//   açıklama .listing-description · konum ve tarih .summary-lower ("Konak, İzmir" · "13 Eki 2026")
//   fiyat, sayfa yolu, özellikler ve fotoğraflar ayrıca JSON-LD'de (Product, BreadcrumbList)
// Satıcı: letgo'da güvenilir bir mağaza işareti yok ("Plus Satıcı" ücretli üyelik, bireysellerde de var).
// JSON-LD'deki offers.seller satıcının adını içerdiği için OKUNMAZ; satıcı bölümüne dokunulmaz.
// letgo tek sayfa uygulaması olduğu için URL değişimlerinde yeniden ayrıştırılır.
(function () {
  const NS = window.__ikinciel;

  function readAttributes(ld) {
    const attributes = {};
    const put = (k, v) => { if (k && v && !/telefon|cep|e-?posta/i.test(k)) attributes[k] = v; };
    document.querySelectorAll(".listing-feature-list-item").forEach((li) =>
      put(NS.text(li.querySelector(".feature-name")), NS.text(li.querySelector(".feature-value"))));
    if (!Object.keys(attributes).length && ld && Array.isArray(ld.additionalProperty)) {
      ld.additionalProperty.forEach((p) => put(String(p.name || "").trim(), String(p.value || "").trim()));
    }
    return attributes;
  }

  function parse() {
    const ld = NS.jsonLdProduct();
    const ogType = NS.meta("og:type") || "";
    if (!ld && !/product/i.test(ogType)) return null;

    const title = NS.text(NS.q(["h1.listing-name", "h1"])) || (ld && ld.name) || NS.meta("og:title");
    let priceInfo = null;
    if (ld && ld.offers) {
      const o = [].concat(ld.offers)[0];
      if (o && o.price != null) priceInfo = NS.parsePrice(String(o.price));
      if (priceInfo && o.priceCurrency) priceInfo.currency = o.priceCurrency;
    }
    if (!priceInfo) priceInfo = NS.parsePrice(NS.meta("product:price:amount") || NS.text(NS.q([".summary-upper-price", "[class*='price']"])));
    if (!title || !priceInfo) return null;

    // Sayfadaki açıklama JSON-LD'dekinden eksiksiz; yoksa JSON-LD, sonra Open Graph
    const descEl = NS.q([".listing-description .whitespace-pre-wrap", ".listing-description"]);
    const description = (descEl && descEl.innerText.trim()) || (ld && ld.description) || NS.meta("og:description") || "";

    const attributes = readAttributes(ld);

    // Kategori: JSON-LD sayfa yolu, yoksa Product.category ("Elektronik > Bilgisayar > Dizüstü Bilgisayar")
    const breadcrumb = NS.jsonLdBreadcrumb().join(" > ") || (ld && typeof ld.category === "string" ? ld.category : "");

    // Konum "İlçe, İl" biçiminde; il son parça
    const lower = document.querySelector(".summary-lower");
    const loc = lower ? NS.text(lower.querySelector("p")) : "";
    const city = loc ? loc.split(",").pop().trim() || null : null;
    const posted = lower ? NS.parseTrDate(NS.text(lower.querySelector(".date"))) : null;

    const idMatch = location.pathname.match(/iid-(\d{6,})/) || location.pathname.match(/(\d{6,})/);
    const images = ld && ld.image ? [].concat(ld.image).length : 0;

    return {
      source: "letgo",
      listing_id: String(attributes["İlan No"] || (ld && (ld.sku || ld.productID)) || (idMatch && idMatch[1]) || location.pathname).trim(),
      url: location.origin + location.pathname,
      title,
      price: priceInfo.price,
      currency: ["TRY", "USD", "EUR"].includes(priceInfo.currency) ? priceInfo.currency : "TRY",
      category: NS.detectCategory(breadcrumb, title, attributes),
      description,
      attributes,
      city,
      posted_at: posted,
      seller_type: "unknown",
      store_name: null,
      image_count: images || document.querySelectorAll("[data-aut-id='defaultImg'], [class*='gallery'] img").length || null,
    };
  }

  NS.parsers = NS.parsers || {};
  NS.parsers.letgo = parse;

  let lastUrl = "";
  const tick = () => {
    if (location.href === lastUrl) return;
    lastUrl = location.href;
    // SPA içerik yüklemesi için kısa bekleme
    setTimeout(() => NS.run("letgo", parse), 1200);
  };
  tick();
  new MutationObserver(tick).observe(document.documentElement, { childList: true, subtree: true });
})();
