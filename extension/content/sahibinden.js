// sahibinden.com ilan detay sayfası ayrıştırıcısı.
// Yalnızca ilan içeriğini okur; satıcının adı, telefonu, profil bağlantısı OKUNMAZ.
(function () {
  const NS = window.__ikinciel;

  function parse() {
    const title = NS.text(NS.q([".classifiedDetailTitle h1", "h1.classifiedDetailTitle", "h1"]));
    if (!title) return null;

    // Özellik tablosu
    const attributes = {};
    document.querySelectorAll(".classifiedInfoList li").forEach((li) => {
      const k = NS.text(li.querySelector("strong"));
      const v = NS.text(li.querySelector("span"));
      if (k && v && !/telefon|cep|e-?posta/i.test(k)) attributes[k] = v;
    });

    const urlId = (location.pathname.match(/-(\d{6,})\/detay/) || location.pathname.match(/(\d{6,})/) || [])[1];
    const listingId = attributes["İlan No"] || urlId || location.pathname;

    let priceInfo = NS.parsePrice(NS.text(NS.q([".classifiedInfo h3", ".classified-price-wrapper", ".classifiedInfo .price"])));
    const ld = NS.jsonLdProduct();
    if (!priceInfo && ld && ld.offers) priceInfo = NS.parsePrice(String([].concat(ld.offers)[0].price));
    if (!priceInfo) return null;

    const description =
      (NS.q(["#classifiedDescription", ".classifiedDescription"]) || {}).innerText ||
      (ld && ld.description) || "";

    const breadcrumb = Array.from(document.querySelectorAll(".breadcrumbItem, [class*='breadcrumb'] a, .search-result-bc a"))
      .map(NS.text).join(" > ");

    const locLinks = Array.from(document.querySelectorAll(".classifiedInfo h2 a")).map(NS.text).filter(Boolean);

    // Mağaza tespiti: mağaza kutusu varsa mağaza adı (ticari unvan, kişisel veri değildir) alınır.
    const storeEl = NS.q([".classifiedOtherBoxes .storeBox .store-name", ".storeInfo .store-name", ".classifiedUserBox .store-name", "[class*='storeName']"]);
    const storeName = NS.text(storeEl);

    const imageCount = document.querySelectorAll(".classifiedDetailMainPhoto img, .classifiedDetailThumbList li, .swiper-slide img").length;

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
      posted_at: null,
      seller_type: storeName ? "store" : "individual",
      store_name: storeName || null,
      image_count: imageCount || null,
    };
  }

  NS.parsers = NS.parsers || {};
  NS.parsers.sahibinden = parse;
  NS.run("sahibinden", parse);
})();
