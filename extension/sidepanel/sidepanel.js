// Side panel: aktif sekmedeki ilanı gösterir, analiz ister ve sonucu çizer.
// Tüm dinamik içerik textContent ile yazılır (ilan metni güvenilmez veridir).

const $ = (id) => document.getElementById(id);
const VIEWS = ["view-empty", "view-listing", "view-loading", "view-error", "view-result", "view-settings", "view-demo"];
const DEMO = "demo";
const VERDICT = {
  buy: ["AL", "Fiyat ve durum makul."],
  negotiate: ["PAZARLIK YAP", "Teklif fiyatıyla başla, vazgeçme fiyatını aşma."],
  avoid: ["ALMA", "Riskler veya fiyat bu ilanı önermeye engel."],
  insufficient_data: ["VERİ YETERSİZ", "Bu ürün için yeterli piyasa verisi yok."],
};
const KIND = { positive: "olumlu", risk: "risk", suspicious: "şüpheli", value_reducer: "değer düşürür", technical: "teknik", negotiation: "pazarlık" };
const SOURCE = { donanimarsivi: "Donanım Arşivi", donanimhaber: "DonanımHaber", techolay: "Techolay", google: "Google" };

let tabId = null;
let settings = null;
let demoMode = false; // true iken sekme olayları paneli gerçek sekmeye geri çekmez

const tl = (x) => (x == null ? "—" : Math.round(x).toLocaleString("tr-TR") + " TL");
const el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
};
function show(...ids) {
  VIEWS.forEach((v) => ($(v).hidden = !ids.includes(v)));
  $("demo-banner").hidden = !(demoMode && !ids.includes("view-demo") && !ids.includes("view-settings"));
}
const send = (msg) => chrome.runtime.sendMessage(msg);

async function activeTabId() {
  // ?tabId= parametresi: panelin ayrı sekmede açıldığı geliştirme/test senaryosu için
  const forced = new URLSearchParams(location.search).get("tabId");
  if (forced) return forced === DEMO ? DEMO : Number(forced);
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  return tab ? tab.id : null;
}

async function refresh() {
  tabId = demoMode ? DEMO : await activeTabId();
  if (tabId === DEMO) demoMode = true;
  if (tabId == null) return showEmpty();
  const st = await send({ type: "get-state", tabId });
  if (!st || !st.listing) return showEmpty();
  renderListing(st.listing);
  renderSystemRow(st);
  if (st.analysis) {
    renderResult(st.analysis);
    show("view-listing", "view-result");
  } else if (settings.autoAnalyze) {
    runAnalyze(false);
  } else {
    show("view-listing");
  }
}

const EMPTY_TEXT = "Sahibinden veya Letgo'da bir bilgisayar/elektronik ilanı aç. İlan algılanınca burada analiz görünecek.";
// Boş görünüm: açık sekme kapatılmış bir sitedeyse bunu söyler.
async function showEmpty() {
  let text = EMPTY_TEXT;
  if (!demoMode && typeof tabId === "number") {
    try {
      const tab = await chrome.tabs.get(tabId);
      const host = new URL(tab.url || "about:blank").hostname;
      const source = /(^|\.)sahibinden\.com$/.test(host) ? "sahibinden" : /(^|\.)letgo\.com$/.test(host) ? "letgo" : null;
      if (source && !(await send({ type: "source-enabled", source }))) {
        const st = await send({ type: "get-source-status" });
        text = st && st.user && st.user[source] === false
          ? `KelepEye bu sitede kapalı. Açmak için ⚙ Ayarlar → Siteler.`
          : `KelepEye bu sitede şu an geçici olarak kapalı.`;
      }
    } catch (_) { /* sekme kapanmış olabilir */ }
  }
  $("empty-text").textContent = text;
  show("view-empty");
}

// ---- "Senin sistemin" satırı: darboğaz değerlendirmesinin neye göre yapıldığını gösterir.
const USE = { gaming: "oyun", rendering: "render", ml: "yapay zekâ", office: "ofis" };
function renderSystemRow(st) {
  const row = $("sys-row");
  const l = st.listing;
  const uc = (st.demo ? l.user_context : settings.userContext) || {};
  // İlanla ilgili parça: ekran kartı ilanında işlemcin, işlemci ilanında ekran kartın
  const part = l.category === "gpu" ? ["işlemcin", uc.current_cpu] : l.category === "cpu" ? ["ekran kartın", uc.current_gpu] : null;
  if (!part) { row.hidden = true; return; } // laptop/masaüstü kendi parçalarıyla, telefon darboğazsız
  row.hidden = false;
  row.replaceChildren();
  if (!part[1]) {
    row.className = "sys-row off";
    const line = el("div", "sys-line");
    line.append(el("span", "sys-text", `Yalnızca ürün olarak değerlendiriliyor. Darboğaz için mevcut ${part[0]} gerekli.`));
    const b = el("button", "link", "Sistemimi gir");
    b.onclick = () => { fillSettings(); show("view-settings"); $(l.category === "gpu" ? "s-cpu" : "s-gpu").focus(); };
    line.append(b);
    row.append(line);
    return;
  }
  const on = st.useSystem !== false;
  row.className = "sys-row" + (on ? "" : " off");
  const text = el("span", "sys-text");
  text.append(document.createTextNode(st.demo ? "Senin sistemin (demo ayarı): " : "Senin sistemin: "));
  text.append(el("b", null, [part[1], uc.target_resolution && uc.target_resolution !== "unknown" ? uc.target_resolution : null, USE[uc.use_case]].filter(Boolean).join(" · ")));
  const line = el("div", "sys-line");
  line.append(text);
  const lab = el("label", "check");
  const cb = el("input");
  cb.type = "checkbox";
  cb.id = "sys-toggle";
  cb.checked = on;
  cb.onchange = async () => {
    await send({ type: "set-use-system", tabId, value: cb.checked });
    const st2 = await send({ type: "get-state", tabId });
    renderSystemRow(st2);
    runAnalyze(false);
  };
  lab.append(cb, document.createTextNode(" Sistemime göre değerlendir (kapalıysa yalnızca ürün)"));
  row.append(line, lab);
}

function renderListing(l) {
  $("l-title").textContent = l.title;
  const cat = { gpu: "Ekran kartı", cpu: "İşlemci", laptop: "Laptop", desktop: "Masaüstü", phone: "Telefon", other: "Diğer" }[l.category];
  $("l-meta").textContent = [l.source === "sahibinden" ? "sahibinden" : "letgo", cat, l.city].filter(Boolean).join(" · ");
  $("l-price").textContent = tl(l.price);
}

async function runAnalyze(force) {
  show("view-listing", "view-loading");
  const res = await send({ type: "analyze", tabId, force });
  if (!res || res.error) {
    $("view-error").textContent = (res && res.error) || "Bilinmeyen hata";
    return show("view-listing", "view-error");
  }
  renderResult(res.analysis);
  show("view-listing", "view-result");
}

function renderResult(a) {
  // Karar
  const v = $("verdict");
  v.className = "verdict card " + a.verdict;
  v.replaceChildren(
    el("div", "label", VERDICT[a.verdict][0]),
    el("div", "product", a.product ? a.product.display_name : "Ürün kataloğda eşleşmedi"),
    el("div", "conf", `${VERDICT[a.verdict][1]} Güven: %${Math.round(a.confidence * 100)}`),
  );

  // Fiyat
  const p = a.pricing;
  const grid = $("price-grid");
  grid.replaceChildren();
  const cell = (label, val, hl) => {
    const d = el("div", hl ? "hl" : "");
    d.append(el("span", null, label), el("b", null, val));
    grid.append(d);
  };
  cell("İlan fiyatı", tl(p.listed_price));
  cell("Bence olması gereken", tl(p.fair_price), true);
  cell("Teklif et", tl(p.offer_price), true);
  cell("Bunun üstünde alma", tl(p.walk_away_price));
  cell("Sıfır fiyatı", tl(p.new_market_price));
  const c = p.used_comparables || {};
  cell(`İkinci el emsal (${c.count || 0})`, c.count ? `${tl(c.p25)} – ${tl(c.p75)}` : "—");
  $("price-basis").textContent = p.basis || "";
  renderBar(p);

  $("summary").textContent = a.summary;

  if (a.bottleneck) {
    $("bottleneck-card").hidden = false;
    $("bottleneck").textContent = a.bottleneck.explanation;
  } else $("bottleneck-card").hidden = true;

  // Bulgular
  const ul = $("findings");
  ul.replaceChildren();
  for (const f of a.findings) {
    const li = el("li", `sev-${f.severity} kind-${f.kind}`);
    const head = el("div", "ft");
    const left = el("span", null, f.title + " ");
    left.append(el("span", "tag", KIND[f.kind] || f.kind));
    head.append(left);
    if (f.price_impact && f.price_impact < 0) head.append(el("span", "impact", "−" + tl(-f.price_impact)));
    li.append(head);
    if (f.quote) li.append(el("blockquote", null, "“" + f.quote + "”"));
    li.append(el("div", "small", f.explanation));
    if (f.evidence && f.evidence.length) {
      const ev = el("div", "ev");
      for (const e of f.evidence) {
        if (!e.url || !/^https?:\/\//.test(e.url)) continue;
        const a2 = el("a", null, `${SOURCE[e.source] || e.source}: ${e.title || e.url}`);
        a2.href = e.url;
        a2.target = "_blank";
        a2.rel = "noopener noreferrer";
        ev.append(a2);
      }
      li.append(ev);
    }
    ul.append(li);
  }

  const fill = (id, items) => {
    const list = $(id);
    list.replaceChildren(...(items || []).map((t) => el("li", null, t)));
  };
  fill("questions", a.questions_for_seller);
  fill("checklist", a.inspection_checklist);

  const m = a.meta || {};
  $("result-meta").textContent = [
    m.narrator === "template" ? "Özet: şablon" : `Özet: ${m.narrator}`,
    m.cached ? "önbellekten" : null,
    m.llm_error ? `LLM kullanılamadı (${m.llm_error})` : null,
    m.engine_version ? `motor v${m.engine_version}` : null,
  ].filter(Boolean).join(" · ");
}

function renderBar(p) {
  const bar = $("price-bar");
  bar.replaceChildren();
  if (!p.fair_price) return;
  const pts = [p.offer_price, p.fair_price, p.walk_away_price, p.listed_price].filter((x) => x != null);
  const lo = Math.min(...pts) * 0.9, hi = Math.max(...pts) * 1.08;
  const pos = (x) => `${((x - lo) / (hi - lo)) * 100}%`;
  bar.append(el("div", "track"));
  for (const [x, label, cls] of [[p.offer_price, "teklif", ""], [p.fair_price, "adil", ""], [p.walk_away_price, "sınır", ""], [p.listed_price, "ilan", "listed"]]) {
    const m = el("div", "mark " + cls, label);
    m.style.left = pos(x);
    bar.append(m);
  }
}

// ---------------- Demo modu
let demoListings = null;
async function loadDemoListings() {
  if (!demoListings) {
    const res = await fetch(chrome.runtime.getURL("demo/listings.json"));
    demoListings = (await res.json()).listings;
  }
  return demoListings;
}

async function openDemoPicker() {
  const items = await loadDemoListings();
  const list = $("demo-list");
  list.replaceChildren(...items.map((d, i) => {
    const b = el("button");
    b.dataset.index = String(i);
    const sub = el("div", "d-sub small muted");
    sub.append(el("span", null, d.listing.title), el("span", null, tl(d.listing.price)));
    b.append(el("div", "d-title", d.demo_title), sub, el("div", "small muted", d.demo_hint));
    b.onclick = () => startDemo(i);
    const li = el("li");
    li.append(b);
    return li;
  }));
  show("view-demo");
}

async function startDemo(i) {
  const items = await loadDemoListings();
  await send({ type: "set-demo", listing: items[i].listing });
  demoMode = true;
  tabId = DEMO;
  renderListing(items[i].listing);
  renderSystemRow({ listing: items[i].listing, demo: true });
  runAnalyze(false);
}

function exitDemo() {
  demoMode = false;
  refresh();
}

// ---------------- Ayarlar
function fillSettings() {
  $("s-backend").value = settings.backendUrl;
  $("s-apikey").value = settings.apiKey;
  $("s-usecase").value = settings.userContext.use_case || "unknown";
  $("s-res").value = settings.userContext.target_resolution || "unknown";
  $("s-cpu").value = settings.userContext.current_cpu || "";
  $("s-gpu").value = settings.userContext.current_gpu || "";
  $("s-auto").checked = !!settings.autoAnalyze;
  $("s-src-sahibinden").checked = settings.sources.sahibinden !== false;
  $("s-src-letgo").checked = settings.sources.letgo !== false;
  showRemoteSources(false);
  $("s-share").checked = !!settings.sharePrice;
}

const SOURCE_NAME = { sahibinden: "sahibinden.com", letgo: "letgo" };
async function showRemoteSources(refresh) {
  const st = await send({ type: "get-source-status", refresh });
  const off = (st && st.remoteDisabled) || [];
  const p = $("s-src-remote");
  p.hidden = !off.length;
  p.textContent = off.length ? `KelepEye şu an ${off.map((s) => SOURCE_NAME[s] || s).join(", ")} için geçici olarak kapalı.` : "";
}

async function saveSettings() {
  const backendUrl = $("s-backend").value.trim() || "http://localhost:8787";
  // localhost dışındaki backend için izin iste
  if (!/^http:\/\/(localhost|127\.0\.0\.1):8787/.test(backendUrl)) {
    const origin = new URL(backendUrl).origin + "/*";
    const ok = await chrome.permissions.request({ origins: [origin] });
    if (!ok) {
      $("s-status").textContent = "Bu adrese erişim izni verilmedi.";
      return;
    }
  }
  settings = {
    backendUrl,
    apiKey: $("s-apikey").value.trim(),
    autoAnalyze: $("s-auto").checked,
    sharePrice: $("s-share").checked,
    sources: { sahibinden: $("s-src-sahibinden").checked, letgo: $("s-src-letgo").checked },
    userContext: {
      use_case: $("s-usecase").value,
      target_resolution: $("s-res").value,
      current_cpu: $("s-cpu").value.trim(),
      current_gpu: $("s-gpu").value.trim(),
    },
  };
  await chrome.storage.sync.set({ settings });
  await showRemoteSources(true); // backend adresi değişmiş olabilir
  $("s-status").textContent = "Kaydedildi. Site ayarları açık sekmeler yenilenince uygulanır.";
}

$("btn-settings").onclick = () => { fillSettings(); show("view-settings"); };
$("btn-close-settings").onclick = () => refresh();
$("btn-save").onclick = () => saveSettings();
$("btn-analyze").onclick = () => runAnalyze(false);
$("btn-reanalyze").onclick = () => runAnalyze(true);
$("btn-demo").onclick = () => openDemoPicker();
$("btn-demo-other").onclick = () => openDemoPicker();
$("btn-demo-close").onclick = () => refresh();
$("btn-demo-exit").onclick = () => exitDemo();

chrome.runtime.onMessage.addListener((msg) => {
  if (msg.type === "listing-updated" && msg.tabId === tabId) refresh();
});
chrome.tabs.onActivated.addListener(() => { if (!demoMode) refresh(); });
chrome.tabs.onUpdated.addListener((id, info) => { if (!demoMode && id === tabId && info.status === "complete") refresh(); });

(async () => {
  settings = await send({ type: "get-settings" });
  refresh();
})();
