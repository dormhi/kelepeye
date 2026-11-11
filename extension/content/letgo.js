// letgo.com ilan sayfası ayrıştırıcısı. Önce JSON-LD, sonra Open Graph meta etiketleri kullanılır.
// letgo tek sayfa uygulaması olduğu için URL değişimlerinde yeniden ayrıştırılır.
(function () {
  const NS = window.__ikinciel;

  function parse() {
    const ld = NS.jsonLdProduct();
    const ogType = NS.meta("og:type") || "";
    if (!ld && !/product/i.test(ogType)) return null;

    const title = (ld && ld.name) || NS.meta("og:title") || NS.text(NS.q(["h1"]));
    let priceInfo = null;
    if (ld && ld.offers) {
      const o = [].concat(ld.offers)[0];
      priceInfo = NS.parsePrice(String(o.price));
      if (priceInfo && o.priceCurrency) priceInfo.currency = o.priceCurrency === "TRY" ? "TRY" : o.priceCurrency;
    }
    if (!priceInfo) priceInfo = NS.parsePrice(NS.meta("product:price:amount") || NS.text(NS.q(["[data-aut-id='itemPrice']", "[class*='price']"])));
    if (!title || !priceInfo) return null;

    const description = (ld && ld.description) || NS.text(NS.q(["[data-aut-id='itemDescriptionContent']", "[class*='description']"])) || NS.meta("og:description") || "";

    const attributes = {};
    document.querySelectorAll("[data-aut-id='itemParams'] li, [data-aut-id^='itemAttribute']").forEach((li) => {
      const spans = li.querySelectorAll("span");
      if (spans.length >= 2) attributes[NS.text(spans[0])] = NS.text(spans[1]);
    });

    const breadcrumb = Array.from(document.querySelectorAll("[data-aut-id='breadcrumb'] a, nav[aria-label*='breadcrumb' i] a")).map(NS.text).join(" > ");
    const idMatch = location.pathname.match(/(?:iid-|-)(\d{6,})/);
    const city = NS.text(NS.q(["[data-aut-id='itemLocation']"])) || null;

    return {
      source: "letgo",
      listing_id: (ld && (ld.sku || ld.productID)) || (idMatch && idMatch[1]) || location.pathname,
      url: location.origin + location.pathname,
      title,
      price: priceInfo.price,
      currency: ["TRY", "USD", "EUR"].includes(priceInfo.currency) ? priceInfo.currency : "TRY",
      category: NS.detectCategory(breadcrumb, title, attributes),
      description,
      attributes,
      city,
      posted_at: null,
      seller_type: "individual",
      store_name: null,
      image_count: document.querySelectorAll("[data-aut-id='defaultImg'], [class*='gallery'] img").length || null,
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
