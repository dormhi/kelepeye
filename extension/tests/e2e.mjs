// Uçtan uca test: eklentiyi Chromium'a yükler, sahibinden fixture sayfasını açar,
// içerik betiğinin ilanı ayrıştırdığını, backend'den analiz geldiğini ve side panel'in çizdiğini doğrular.
// Gereksinim: backend http://localhost:8787 üzerinde çalışıyor olmalı.
import { createRequire } from "node:module";
const { chromium } = createRequire(import.meta.url)("playwright"); // global kurulum için NODE_PATH ile çalışır
import { readFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const extPath = path.resolve(here, "..");
const fixture = readFileSync(path.join(here, "fixtures", "sahibinden_gpu.html"), "utf8");
const shots = process.env.SHOT_DIR || tmpdir();

const ctx = await chromium.launchPersistentContext(mkdtempSync(path.join(tmpdir(), "ext-")), {
  // Eklentiler yalnızca yeni headless modda yüklenir; bu biçim farklı Playwright sürümlerinde çalışır.
  headless: false,
  args: ["--headless=new", `--disable-extensions-except=${extPath}`, `--load-extension=${extPath}`],
});
let [sw] = ctx.serviceWorkers();
if (!sw) sw = await ctx.waitForEvent("serviceworker");
const extId = sw.url().split("/")[2];

await ctx.route("https://www.sahibinden.com/**", (r) => r.fulfill({ status: 200, contentType: "text/html; charset=utf-8", body: fixture }));
const page = await ctx.newPage();
await page.goto("https://www.sahibinden.com/ilan/bilgisayar-ekran-karti-msi-rtx-3080-1234567890/detay");
await page.waitForTimeout(800);

const tabId = await sw.evaluate(async () => (await chrome.tabs.query({ url: "https://www.sahibinden.com/*" }))[0].id);
const state = await sw.evaluate(async (id) => (await chrome.storage.session.get(`tab:${id}`))[`tab:${id}`], tabId);
const L = state.listing;
const fail = (m) => { console.error("FAIL:", m); process.exitCode = 1; };
console.log("listing:", JSON.stringify(L, null, 1));
if (L.price !== 14500) fail("fiyat");
if (L.category !== "gpu") fail("kategori");
if (L.listing_id !== "1234567890") fail("ilan no");
if (L.city !== "İstanbul") fail("şehir");
if (/0532|ahmet@/.test(JSON.stringify(L))) fail("kişisel veri sızdı");
if (JSON.stringify(L).includes("Ahmet Y.")) fail("satıcı adı sızdı");

await sw.evaluate(() => chrome.storage.sync.set({ settings: { backendUrl: "http://localhost:8787", apiKey: "dev", autoAnalyze: true, sharePrice: false,
  userContext: { use_case: "gaming", target_resolution: "1080p", current_cpu: "Ryzen 5 3600", current_gpu: "" } } }));

const panel = await ctx.newPage();
await panel.setViewportSize({ width: 400, height: 1400 });
await panel.goto(`chrome-extension://${extId}/sidepanel/sidepanel.html?tabId=${tabId}`);
await panel.waitForSelector("#view-result:not([hidden]), #view-error:not([hidden])", { timeout: 60000 });
const err = await panel.$eval("#view-error", (e) => (e.hidden ? null : e.textContent));
if (err) fail("panel hatası: " + err);
const verdict = await panel.$eval("#verdict .label", (e) => e.textContent);
const findings = await panel.$$eval("#findings li .ft", (els) => els.map((e) => e.textContent));
console.log("verdict:", verdict);
console.log("findings:", findings);
console.log("summary:", await panel.$eval("#summary", (e) => e.textContent));
console.log("meta:", await panel.$eval("#result-meta", (e) => e.textContent));
if (!findings.some((f) => f.includes("Darboğaz"))) fail("darboğaz bulgusu yok");
await panel.screenshot({ path: path.join(shots, "sidepanel.png"), fullPage: true });
await ctx.close();
console.log(process.exitCode ? "E2E BAŞARISIZ" : "E2E OK");
