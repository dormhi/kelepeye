// Demo modu uçtan uca testi: eklentiyi yükler, side panel'de "Örnek ilanlarla dene" akışını
// her senaryo için çalıştırır ve beklenen kararın/bulgunun çizildiğini doğrular.
// Gereksinim: demo backend'i çalışıyor olmalı (extension/demo/start-backend.sh).
import { createRequire } from "node:module";
const { chromium } = createRequire(import.meta.url)("playwright"); // global kurulum için NODE_PATH ile çalışır
import { mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const extPath = path.resolve(here, "..");
const shots = process.env.SHOT_DIR || tmpdir();
const demos = JSON.parse(readFileSync(path.join(extPath, "demo", "listings.json"), "utf8")).listings;

// Senaryo başına beklenen karar ve görünmesi gereken bulgu
const EXPECT = [
  { verdict: "PAZARLIK YAP", finding: "Fan" },
  { verdict: "AL", finding: "Garanti" },
  { verdict: "PAZARLIK YAP", finding: "Darboğaz" },
  { verdict: "ALMA", finding: "Kapora" },
  { verdict: "ALMA", finding: "pin" },
];

const fail = (m) => { console.error("FAIL:", m); process.exitCode = 1; };
if (demos.length !== EXPECT.length) fail(`demo sayısı ${demos.length}, beklenen ${EXPECT.length}`);

const ctx = await chromium.launchPersistentContext(mkdtempSync(path.join(tmpdir(), "ext-")), {
  // Eklentiler yalnızca yeni headless modda yüklenir; bu biçim farklı Playwright sürümlerinde çalışır.
  headless: false,
  args: ["--headless=new", `--disable-extensions-except=${extPath}`, `--load-extension=${extPath}`],
});
let [sw] = ctx.serviceWorkers();
if (!sw) sw = await ctx.waitForEvent("serviceworker");
const extId = sw.url().split("/")[2];
// Servis çalışanı açılırken ilk evaluate çağrısı nadiren düşebilir; kısa bir yeniden deneme.
async function swEval(fn) {
  for (let i = 0; ; i++) {
    try { return await sw.evaluate(fn); } catch (e) {
      if (i >= 4) throw e;
      await new Promise((r) => setTimeout(r, 300));
      sw = ctx.serviceWorkers()[0] || sw;
    }
  }
}

// Kullanıcının kendi sistemi farklı olsa da demo senaryosu kendi bağlamını kullanmalı; fiyat paylaşımı açık olsa da demo fiyatı gönderilmemeli.
await swEval(() => chrome.storage.sync.set({ settings: { backendUrl: "http://localhost:8787", apiKey: "", autoAnalyze: true, sharePrice: true,
  userContext: { use_case: "gaming", target_resolution: "4k", current_cpu: "Ryzen 7 7800X3D", current_gpu: "" } } }));

// Analiz istekleri servis çalışanından gider; gövdeleri orada kaydedilir.
await swEval(() => {
  const orig = globalThis.fetch;
  globalThis.__sent = [];
  globalThis.fetch = (url, opts) => {
    if (String(url).endsWith("/v1/analyze")) globalThis.__sent.push(JSON.parse(opts.body));
    return orig(url, opts);
  };
});
const panel = await ctx.newPage();
await panel.setViewportSize({ width: 400, height: 1600 });
await panel.goto(`chrome-extension://${extId}/sidepanel/sidepanel.html`);
await panel.waitForSelector("#view-empty:not([hidden])");
if (await panel.isVisible("#demo-banner")) fail("demo modu dışında DEMO etiketi görünüyor");

for (let i = 0; i < demos.length; i++) {
  await panel.click(i === 0 ? "#btn-demo" : "#btn-demo-other");
  await panel.waitForSelector("#view-demo:not([hidden])");
  if (await panel.$eval("#demo-list", (e) => e.children.length) !== demos.length) fail("demo listesi eksik");
  await panel.click(`#demo-list button[data-index="${i}"]`);
  await panel.waitForSelector("#view-result:not([hidden]), #view-error:not([hidden])", { timeout: 30000 });
  const err = await panel.$eval("#view-error", (e) => (e.hidden ? null : e.textContent));
  if (err) { fail(`${demos[i].demo_title}: panel hatası: ${err}`); continue; }
  const title = await panel.$eval("#l-title", (e) => e.textContent);
  const verdict = await panel.$eval("#verdict .label", (e) => e.textContent);
  const findings = await panel.$$eval("#findings li .ft", (els) => els.map((e) => e.textContent));
  const banner = await panel.isVisible("#demo-banner");
  console.log(`${demos[i].demo_title}: ${verdict} | ${findings.join(" · ")}`);
  if (title !== demos[i].listing.title) fail(`${demos[i].demo_title}: başlık ${title}`);
  if (!banner) fail(`${demos[i].demo_title}: DEMO etiketi görünmüyor`);
  if (verdict !== EXPECT[i].verdict) fail(`${demos[i].demo_title}: karar ${verdict}, beklenen ${EXPECT[i].verdict}`);
  if (!findings.some((f) => f.toLowerCase().includes(EXPECT[i].finding.toLowerCase()))) fail(`${demos[i].demo_title}: '${EXPECT[i].finding}' bulgusu yok`);
  await panel.screenshot({ path: path.join(shots, `demo-${i + 1}.png`), fullPage: true });
}

const sent = await sw.evaluate(() => globalThis.__sent);
if (sent.length !== demos.length) fail(`analiz isteği sayısı ${sent.length}`);
if (sent.some((b) => b.share_price)) fail("demo ilanı emsal havuzuna gönderildi");
const bn = sent.find((b) => b.listing.listing_id === "demo-003");
if (!bn || bn.listing.user_context.current_cpu !== "Ryzen 5 2600") fail("darboğaz senaryosu kendi bağlamını kullanmadı");

await panel.click("#btn-demo-exit");
await panel.waitForSelector("#view-empty:not([hidden])");
if (await panel.isVisible("#demo-banner")) fail("demodan çıkınca DEMO etiketi hâlâ görünüyor");

await ctx.close();
console.log(process.exitCode ? "DEMO E2E BAŞARISIZ" : "DEMO E2E OK");
