// KelepEye panel çizimi: hem tanıtım sayfasındaki önizleme hem /demo kullanır.
// Veriler karar motorunun ürettiği anlık görüntüden (demo/data.js) gelir; burada sayı üretilmez.
// Tüm metin textContent ile yazılır.
(function () {
  var VERDICT = {
    buy: ["AL", "Fiyat ve durum makul."],
    negotiate: ["PAZARLIK YAP", "Teklif fiyatıyla başla, vazgeçme fiyatını aşma."],
    avoid: ["ALMA", "Riskler veya fiyat bu ilanı önermeye engel."],
    insufficient_data: ["VERİ YETERSİZ", "Bu ürün için yeterli piyasa verisi yok."],
  };
  var KIND = { positive: "olumlu", risk: "risk", suspicious: "şüpheli", value_reducer: "değer düşürür", technical: "teknik", negotiation: "pazarlık" };
  var CATEGORY = { gpu: "Ekran kartı", cpu: "İşlemci", laptop: "Laptop", desktop: "Masaüstü", phone: "Telefon", other: "Diğer" };

  function tl(x) { return x == null ? "—" : Math.round(x).toLocaleString("tr-TR") + " TL"; }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  function verdict(a) {
    var v = el("div", "verdict " + a.verdict);
    v.append(el("div", "v-label", VERDICT[a.verdict][0]));
    v.append(el("div", "v-sub", (a.product ? a.product.display_name + " · " : "") + "Güven %" + Math.round(a.confidence * 100)));
    return v;
  }

  function prices(p) {
    var g = el("div", "prices");
    [["Teklif et", p.offer_price, true], ["Olması gereken", p.fair_price, true], ["Bunun üstünde alma", p.walk_away_price, false]]
      .forEach(function (c) {
        var d = el("div", c[2] ? "hl" : "");
        d.append(el("span", null, c[0]), el("b", null, tl(c[1])));
        g.append(d);
      });
    return g;
  }

  function finding(f) {
    var li = el("li", "finding");
    var head = el("div", "f-head");
    var title = el("span", "f-title", f.title + " ");
    title.append(el("span", "tag " + f.kind, KIND[f.kind] || f.kind));
    head.append(title);
    if (f.price_impact && f.price_impact < 0) head.append(el("span", "f-impact", "−" + tl(-f.price_impact)));
    li.append(head);
    if (f.quote) li.append(el("blockquote", "quote", "“" + f.quote + "”"));
    if (f.explanation) li.append(el("div", "f-exp", f.explanation));
    return li;
  }

  window.KE = { VERDICT: VERDICT, KIND: KIND, CATEGORY: CATEGORY, tl: tl, el: el, verdict: verdict, prices: prices, finding: finding };
})();
