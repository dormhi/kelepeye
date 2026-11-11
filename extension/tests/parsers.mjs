// Ayrıştırıcı testi: 2026-11 gerçek sahibinden/letgo sayfa YAPISINI taklit eden kurgusal sayfalar.
// Eklenti gerçek tarayıcıda yüklenir; içerik betiklerinin okuduğu ilan, beklenen alanlarla karşılaştırılır.
// Backend gerekmez (uzak kaynak listesine ulaşılamazsa kaynaklar açık sayılır).
// Ayrıca eski sahibinden yapısı (fixtures/sahibinden_gpu.html) yedek seçicilerle okunmaya devam etmeli.
import { createRequire } from "node:module";
const { chromium } = createRequire(import.meta.url)("playwright"); // global kurulum için NODE_PATH ile çalışır
import { readFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const extPath = path.resolve(here, "..");
const fx = (n) => readFileSync(path.join(here, "fixtures", n), "utf8");
const fail = (m) => { console.error("FAIL:", m); process.exitCode = 1; };

const CASES = [
  {
    name: "sahibinden 2026 (mağaza, laptop, menü tuzağı)",
    url: "https://www.sahibinden.com/ilan/ikinci-el-ve-sifir-alisveris-bilgisayar-dizustu-notebook-asus-tuf-1300000001/detay",
    html: fx("sahibinden_laptop_2026.html"),
    expect: { source: "sahibinden", listing_id: "1300000001", price: 42500, currency: "TRY", category: "laptop", city: "Ankara",
      posted_at: "2026-11-09", seller_type: "store", store_name: "ÖRNEK BİLİŞİM", image_count: 4 },
    attrs: { "İşlemci": "Intel Core i7 (12.Nesil)", "RAM": "16 GB", "Kimden": "Mağazadan" },
    descHas: ["termal macunu yenilendi", "[telefon gizlendi]", "[e-posta gizlendi]"],
    mustNotContain: ["0532", "ornek@example.com", "ORNEK SATICI ADI"],
  },
  {
    name: "letgo 2026 (laptop, satıcı adı JSON-LD'de)",
    url: "https://www.letgo.com/item/lenovo-legion-5-rtx-3070-iid-1700000001",
    html: fx("letgo_laptop_2026.html"),
    expect: { source: "letgo", listing_id: "1700000001", price: 31000, currency: "TRY", category: "laptop", city: "İzmir",
      posted_at: "2026-11-07", seller_type: "unknown", store_name: null, image_count: 3 },
    attrs: { "Ram (Sistem Belleği)": "16 GB", "Ekran Kartı Modeli": "RTX 3070" },
    descHas: ["Pil biraz zayıfladı", "[telefon gizlendi]"],
    descLacks: ["Kırpılmış kısa açıklama"], // sayfadaki eksiksiz açıklama tercih edilmeli
    mustNotContain: ["0555", "ORNEK KISI ADI", "profil"],
  },
  {
    name: "sahibinden eski yapı (yedek seçiciler)",
    url: "https://www.sahibinden.com/ilan/bilgisayar-ekran-karti-msi-rtx-3080-1234567890/detay",
    html: fx("sahibinden_gpu.html"),
    expect: { source: "sahibinden", listing_id: "1234567890", price: 14500, category: "gpu", city: "İstanbul" },
    attrs: { "Marka": "MSI" },
    descHas: ["Mining yapılmadı"],
    mustNotContain: ["0532", "ahmet@", "Ahmet Y."],
  },
];

const ctx = await chromium.launchPersistentContext(mkdtempSync(path.join(tmpdir(), "ext-")), {
  // Eklentiler yalnızca yeni headless modda yüklenir; bu biçim farklı Playwright sürümlerinde çalışır.
  headless: false,
  args: ["--headless=new", `--disable-extensions-except=${extPath}`, `--load-extension=${extPath}`],
});
let [sw] = ctx.serviceWorkers();
if (!sw) sw = await ctx.waitForEvent("serviceworker");
async function swEval(fn, arg) {
  for (let i = 0; ; i++) {
    try { return await sw.evaluate(fn, arg); } catch (e) {
      if (i >= 4) throw e;
      await new Promise((r) => setTimeout(r, 300));
      sw = ctx.serviceWorkers()[0] || sw;
    }
  }
}
// Uzak kaynak listesi için ulaşılamayan bir adres: kaynaklar açık sayılır
await swEval(() => chrome.storage.sync.set({ settings: { backendUrl: "http://127.0.0.1:9", apiKey: "", autoAnalyze: false, sharePrice: false, userContext: {} } }));

for (const c of CASES) {
  const host = new URL(c.url).origin;
  await ctx.route(`${host}/**`, (r) => r.fulfill({ status: 200, contentType: "text/html; charset=utf-8", body: c.html }));
  const page = await ctx.newPage();
  await page.goto(c.url);
  let L = null;
  for (let i = 0; i < 40 && !L; i++) {
    await page.waitForTimeout(150);
    L = await swEval(async (u) => {
      const [tab] = await chrome.tabs.query({ url: u });
      if (!tab) return null;
      const st = (await chrome.storage.session.get(`tab:${tab.id}`))[`tab:${tab.id}`];
      return st ? st.listing : null;
    }, c.url);
  }
  await ctx.unroute(`${host}/**`);
  if (!L) { fail(`${c.name}: ilan okunmadı`); continue; }
  const errs = [];
  for (const [k, v] of Object.entries(c.expect)) if (L[k] !== v) errs.push(`${k}=${JSON.stringify(L[k])} (beklenen ${JSON.stringify(v)})`);
  for (const [k, v] of Object.entries(c.attrs || {})) if (L.attributes[k] !== v) errs.push(`özellik ${k}=${JSON.stringify(L.attributes[k])}`);
  for (const s of c.descHas || []) if (!L.description.includes(s)) errs.push(`açıklamada yok: ${s}`);
  for (const s of c.descLacks || []) if (L.description.includes(s)) errs.push(`açıklamada olmamalı: ${s}`);
  const json = JSON.stringify(L);
  for (const s of c.mustNotContain) if (json.includes(s)) errs.push(`kişisel/satıcı verisi sızdı: ${s}`);
  if (errs.length) fail(`${c.name}: ${errs.join("; ")}`);
  else console.log(`ok: ${c.name} → ${L.category}, ${L.price} ${L.currency}, ${L.city}, ${Object.keys(L.attributes).length} özellik`);
  await page.close();
}

await ctx.close();
console.log(process.exitCode ? "AYRIŞTIRICI TESTİ BAŞARISIZ" : "AYRIŞTIRICI TESTİ OK");
