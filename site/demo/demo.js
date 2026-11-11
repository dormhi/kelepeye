// KelepEye demo: kurgusal ilan sitesinde eklenti akışını canlandırır.
// Analiz sonuçları data.js içindeki karar motoru anlık görüntüsüdür; burada sayı üretilmez.
(function () {
  var KE = window.KE, DATA = window.KELEPEYE_DEMO;
  var $ = function (id) { return document.getElementById(id); };
  var el = KE.el;
  var current = 0, timer = null, useSystem = true;
  var mobile = matchMedia("(max-width: 900px)");

  var CITY_DISTRICT = { "İstanbul": "Kadıköy", "Ankara": "Çankaya", "İzmir": "Bornova", "Bursa": "Nilüfer", "Eskişehir": "Tepebaşı" };
  var USE = { gaming: "oyun", rendering: "render", ml: "yapay zekâ", office: "ofis" };

  // ---------- Senaryo seçici
  function renderChips() {
    var nav = $("scenarios");
    nav.replaceChildren();
    DATA.scenarios.forEach(function (s, i) {
      var b = el("button", "chip", null);
      b.type = "button";
      b.append(el("span", "chip-n", String(i + 1)), el("span", null, s.title));
      b.setAttribute("aria-pressed", String(i === current));
      b.onclick = function () { load(i, true); };
      nav.append(b);
    });
    var active = nav.children[current];
    if (active) nav.scrollLeft = active.offsetLeft - (nav.clientWidth - active.offsetWidth) / 2;
  }

  // ---------- Kurgusal ilan sayfası
  function gallerySvg(cat) {
    var shapes = {
      gpu: '<rect x="20" y="40" width="200" height="80" rx="10" fill="currentColor" opacity=".16"/><circle cx="78" cy="80" r="28" stroke="currentColor" stroke-width="5" opacity=".5" fill="none"/><circle cx="162" cy="80" r="28" stroke="currentColor" stroke-width="5" opacity=".5" fill="none"/><path d="M78 56v48M54 80h48M162 56v48M138 80h48" stroke="currentColor" stroke-width="3" opacity=".3"/><rect x="34" y="120" width="80" height="10" rx="3" fill="currentColor" opacity=".3"/>',
      cpu: '<rect x="70" y="30" width="100" height="100" rx="10" fill="currentColor" opacity=".16"/><rect x="92" y="52" width="56" height="56" rx="6" stroke="currentColor" stroke-width="5" opacity=".5" fill="none"/><path d="M70 50h-16M70 70h-16M70 90h-16M70 110h-16M170 50h16M170 70h16M170 90h16M170 110h16M90 30V14M110 30V14M130 30V14M150 30V14M90 130v16M110 130v16M130 130v16M150 130v16" stroke="currentColor" stroke-width="4" opacity=".4"/>',
      phone: '<rect x="82" y="14" width="76" height="132" rx="16" fill="currentColor" opacity=".16"/><rect x="82" y="14" width="76" height="132" rx="16" stroke="currentColor" stroke-width="5" opacity=".5" fill="none"/><rect x="104" y="22" width="32" height="8" rx="4" fill="currentColor" opacity=".4"/>',
    };
    return '<svg viewBox="0 0 240 160" fill="none" aria-hidden="true">' + (shapes[cat] || shapes.gpu) + "</svg>";
  }

  function renderListing(s) {
    var L = s.listing;
    $("address").textContent = "ornekpazar.demo/ilan/" + L.listing_id;
    var crumbs = $("crumbs");
    crumbs.replaceChildren();
    ["Ana sayfa", "Elektronik", KE.CATEGORY[L.category] || "Diğer"].forEach(function (c, i, arr) {
      crumbs.append(el("span", null, c));
      if (i < arr.length - 1) crumbs.append(el("i", null, "›"));
    });

    var g = $("gallery");
    g.innerHTML = gallerySvg(L.category); // sabit, güvenilir SVG (kullanıcı verisi içermez)
    g.append(el("span", "mk-photo-count", (L.image_count || 1) + " fotoğraf"));

    $("mk-title").textContent = L.title;
    $("mk-price").textContent = KE.tl(L.price);
    $("mk-loc").textContent = L.city + " / " + (CITY_DISTRICT[L.city] || "Merkez");

    var dl = $("mk-attrs");
    dl.replaceChildren();
    var attrs = Object.assign({ "İlan No": L.listing_id.toUpperCase(), "Kategori": KE.CATEGORY[L.category] }, L.attributes || {});
    Object.keys(attrs).forEach(function (k) { dl.append(el("dt", null, k), el("dd", null, attrs[k])); });

    renderDescription(L.description, []);
  }

  // Açıklamayı yazar; alıntılar birebir eşleşen yerlerde <mark> ile işaretlenir.
  function renderDescription(text, findings) {
    var box = $("mk-desc");
    box.replaceChildren();
    var hits = [];
    findings.forEach(function (f, i) {
      if (!f.quote) return;
      var at = text.indexOf(f.quote);
      if (at >= 0) hits.push({ start: at, end: at + f.quote.length, i: i, kind: f.kind });
    });
    hits.sort(function (a, b) { return a.start - b.start; });
    var pos = 0;
    hits.forEach(function (h) {
      if (h.start < pos) return; // çakışan alıntıyı atla
      appendText(box, text.slice(pos, h.start));
      var m = el("mark", "q q-" + h.kind);
      m.id = "q-" + h.i;
      appendText(m, text.slice(h.start, h.end));
      box.append(m);
      pos = h.end;
    });
    appendText(box, text.slice(pos));
  }
  function appendText(parent, t) {
    t.split("\n").forEach(function (line, i) {
      if (i) parent.append(document.createElement("br"));
      if (line) parent.append(document.createTextNode(line));
    });
  }

  // ---------- Panel
  function panelDetected(s) {
    var body = $("panel-body");
    body.replaceChildren();
    var card = el("div", "pn-card");
    var head = el("div", "pn-listing");
    var left = el("div");
    left.append(el("div", "pn-l-title", s.listing.title), el("div", "pn-l-meta", "örnekpazar · " + KE.CATEGORY[s.listing.category] + " · " + s.listing.city));
    head.append(left, el("div", "pn-l-price", KE.tl(s.listing.price)));
    card.append(el("div", "pn-step", "İlan algılandı"), head);
    var uc = s.listing.user_context;
    if (uc && uc.current_cpu) card.append(systemRow(s));
    var btn = el("button", "btn btn-primary pn-analyze", "Analiz et");
    btn.type = "button";
    btn.onclick = function () { runAnalysis(s); };
    card.append(btn, el("p", "pn-hint", "Gerçek eklentide bu adım istersen otomatik çalışır."));
    body.append(card);
  }

  // "Senin sistemin" satırı: anahtar kapalıyken ilan yalnızca ürün olarak değerlendirilir.
  function systemRow(s) {
    var uc = s.listing.user_context;
    var box = el("div", "pn-system" + (useSystem ? "" : " off"));
    var line = el("div");
    line.append(document.createTextNode("Senin sistemin (demo ayarı): "));
    line.append(el("b", null, uc.current_cpu + " · " + uc.target_resolution + " · " + (USE[uc.use_case] || uc.use_case)));
    var lab = el("label", "pn-toggle");
    var cb = el("input");
    cb.type = "checkbox";
    cb.checked = useSystem;
    cb.onchange = function () {
      useSystem = cb.checked;
      box.className = "pn-system" + (useSystem ? "" : " off");
      if ($("panel").classList.contains("has-result")) runAnalysis(s); // sonuç açıksa yeniden "analiz et"
    };
    lab.append(cb, document.createTextNode(" Sistemime göre değerlendir"));
    box.append(line, lab, el("div", "pn-system-note", "Kapatınca ilan yalnızca ürün olarak değerlendirilir; sistem bilgisi gönderilmez."));
    return box;
  }

  function analysisFor(s) {
    return !useSystem && s.analysis_product_only ? s.analysis_product_only : s.analysis;
  }

  var STEPS = ["Ürün kataloğda eşleştiriliyor", "Sıfır fiyat ve emsaller hesaplanıyor", "İlandaki risk cümleleri aranıyor", "Karar ve teklif fiyatı hazırlanıyor"];
  function runAnalysis(s) {
    var body = $("panel-body");
    body.replaceChildren();
    var card = el("div", "pn-card pn-loading");
    var list = el("ul", "pn-progress");
    STEPS.forEach(function (t) { list.append(el("li", null, t)); });
    card.append(el("div", "spinner"), list);
    body.append(card);
    var reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    var n = 0;
    clearInterval(timer);
    timer = setInterval(function () {
      if (n < STEPS.length) list.children[n].className = "done";
      n++;
      if (n > STEPS.length) { clearInterval(timer); renderResult(s); }
    }, reduce ? 60 : 320);
  }

  function section(title, child) {
    var c = el("section", "pn-card");
    c.append(el("h3", "pn-h", title), child);
    return c;
  }

  function priceBar(p) {
    var bar = el("div", "pbar");
    if (!p.fair_price) return bar;
    var pts = [p.offer_price, p.fair_price, p.walk_away_price, p.listed_price].filter(function (x) { return x != null; });
    var lo = Math.min.apply(null, pts) * 0.9, hi = Math.max.apply(null, pts) * 1.08;
    bar.append(el("div", "track"));
    [[p.offer_price, "teklif", ""], [p.fair_price, "adil", ""], [p.walk_away_price, "sınır", ""], [p.listed_price, "ilan", "listed"]].forEach(function (m) {
      if (m[0] == null) return;
      var d = el("div", "mark " + m[2], m[1]);
      d.style.left = ((m[0] - lo) / (hi - lo)) * 100 + "%";
      bar.append(d);
    });
    return bar;
  }

  function renderResult(s) {
    var a = analysisFor(s), p = a.pricing, body = $("panel-body");
    body.replaceChildren();
    $("panel").classList.add("has-result");

    if (s.listing.user_context && s.listing.user_context.current_cpu) {
      var sc = el("div", "pn-card");
      sc.append(systemRow(s));
      body.append(sc);
    }
    var top = el("div", "pn-card");
    top.append(KE.verdict(a), el("p", "pn-verdict-sub", KE.VERDICT[a.verdict][1]));
    body.append(top);

    var pc = el("div");
    var grid = KE.prices(p);
    pc.append(grid);
    var meta = el("div", "pn-pmeta");
    meta.append(el("span", null, "İlan: " + KE.tl(p.listed_price)), el("span", null, "Sıfır: " + KE.tl(p.new_market_price)));
    pc.append(meta, priceBar(p), el("p", "pn-basis", p.basis || ""));
    body.append(section("Fiyat", pc));

    body.append(section("Ana yorum", el("p", "pn-summary", a.summary)));
    if (a.bottleneck) body.append(section("Darboğaz / uyum", el("p", "pn-summary", a.bottleneck.explanation)));

    var ul = el("ul", "findings");
    a.findings.forEach(function (f, i) {
      var li = KE.finding(f);
      if (f.quote && s.listing.description.indexOf(f.quote) >= 0) {
        li.classList.add("linkable");
        li.tabIndex = 0;
        li.setAttribute("role", "button");
        li.setAttribute("aria-label", f.title + ": ilandaki cümleyi göster");
        var go = function () { focusQuote(i); };
        li.onclick = go;
        li.onkeydown = function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); } };
        li.append(el("div", "f-link", "İlanda göster ↗"));
      }
      ul.append(li);
    });
    body.append(section("Bulgular", ul));

    var q = el("ol", "pn-list");
    (a.questions_for_seller || []).forEach(function (t) { q.append(el("li", null, t)); });
    body.append(section("Satıcıya sor", q));
    var c = el("ul", "pn-list checklist");
    (a.inspection_checklist || []).forEach(function (t) { c.append(el("li", null, t)); });
    body.append(section("Teslimde kontrol et", c));

    body.append(el("p", "pn-meta", "Demo · kurgusal ilan · örnek fiyat verisi · özet: şablon · motor v" + (DATA.engine_version || "?")));
    var again = el("button", "btn pn-again", "Başka bir senaryo dene →");
    again.type = "button";
    again.onclick = function () { load((current + 1) % DATA.scenarios.length, true); };
    body.append(again);

    renderDescription(s.listing.description, a.findings);
    body.scrollTop = 0;
  }

  function focusQuote(i) {
    var m = $("q-" + i);
    if (!m) return;
    if (mobile.matches) setPanel(false);
    m.scrollIntoView({ behavior: "smooth", block: "center" });
    m.classList.remove("flash");
    void m.offsetWidth; // animasyonu yeniden başlat
    m.classList.add("flash");
  }

  // ---------- Mobil: panel alttan açılan sayfa
  function setPanel(open) {
    document.body.classList.toggle("panel-open", open);
    $("panel-open").setAttribute("aria-expanded", String(open));
  }
  $("panel-open").onclick = function () { setPanel(true); };
  $("panel-close").onclick = function () { setPanel(false); };

  function load(i, fromUser) {
    current = i;
    useSystem = true;
    clearInterval(timer);
    $("panel").classList.remove("has-result");
    renderChips();
    var s = DATA.scenarios[i];
    renderListing(s);
    panelDetected(s);
    if (fromUser) {
      history.replaceState(null, "", "#" + (i + 1));
      $("market").scrollTop = 0;
      window.scrollTo({ top: 0 });
    }
  }

  function fromHash() {
    var n = parseInt(location.hash.slice(1), 10);
    return n >= 1 && n <= DATA.scenarios.length ? n - 1 : 0;
  }
  window.addEventListener("hashchange", function () { if (fromHash() !== current) load(fromHash(), false); });
  mobile.addEventListener("change", function () { setPanel(!mobile.matches); });

  load(fromHash(), false);
  setPanel(!mobile.matches);
})();
