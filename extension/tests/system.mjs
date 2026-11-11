// "Senin sistemin" testi: aynı ilan kullanıcının sistemine göre ve yalnızca ürün olarak değerlendirilir.
// Sistemle: istekte kullanıcı bağlamı gider, darboğaz kartı görünür.
// Yalnızca ürün: istekte hiçbir kullanıcı bilgisi gitmez, darboğaz kartı/bulgusu olmaz.
// Gereksinim: backend http://localhost:8787 üzerinde çalışıyor olmalı (ör. extension/demo/start-backend.sh).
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
const fail = (m) => { console.error("FAIL:", m); process.exitCode = 1; };
const ok = (m) => console.log("ok:", m);

const ctx = await chromium.launchPersistentContext(mkdtempSync(path.join(tmpdir(), "ext-")), {
  // Eklentiler yalnızca yeni headless modda yüklenir; bu biçim farklı Playwright sürümlerinde çalışır.
  headless: false,
  args: ["--headless=new", `--disable-extensions-except=${extPath}`, `--load-extension=${extPath}`],
});
let [sw] = ctx.serviceWorkers();
if (!sw) sw = await ctx.waitForEvent("serviceworker");
const extId = sw.url().split("/")[2];
async function swEval(fn, arg) {
  for (let i = 0; ; i++) {
    try { return await sw.evaluate(fn, arg); } catch (e) {
      if (i >= 4) throw e;
      await new Promise((r) => setTimeout(r, 300));
      sw = ctx.serviceWorkers()[0] || sw;
    }
  }
}
await ctx.route("https://www.sahibinden.com/**", (r) => r.fulfill({ status: 200, contentType: "text/html; charset=utf-8", body: fixture }));
await swEval(() => {
  const orig = globalThis.fetch;
  globalThis.__sent = [];
  globalThis.fetch = (url, opts) => {
    if (String(url).endsWith("/v1/analyze")) globalThis.__sent.push(JSON.parse(opts.body));
    return orig(url, opts);
  };
});
const settings = (cpu) => swEval((c) => chrome.storage.sync.set({ settings: { backendUrl: "http://localhost:8787", apiKey: "dev", autoAnalyze: true,
  sharePrice: false, userContext: { use_case: "gaming", target_resolution: "1080p", current_cpu: c, current_gpu: "" } } }), cpu);
const lastSent = () => swEval(() => globalThis.__sent.at(-1));

async function open() {
  const page = await ctx.newPage();
  await page.goto("https://www.sahibinden.com/ilan/bilgisayar-ekran-karti-msi-rtx-3080-1234567890/detay");
  await page.waitForTimeout(900);
  const tabId = await swEval(async () => (await chrome.tabs.query({ url: "https://www.sahibinden.com/*" })).at(-1).id);
  const panel = await ctx.newPage();
  await panel.setViewportSize({ width: 400, height: 1400 });
  await panel.goto(`chrome-extension://${extId}/sidepanel/sidepanel.html?tabId=${tabId}`);
  return panel;
}
async function result(panel) {
  await panel.waitForSelector("#view-result:not([hidden]), #view-error:not([hidden])", { timeout: 60000 });
  const err = await panel.$eval("#view-error", (e) => (e.hidden ? null : e.textContent));
  if (err) fail("panel hatası: " + err);
  return {
    bottleneck: await panel.isVisible("#bottleneck-card"),
    findings: await panel.$$eval("#findings li .ft", (els) => els.map((e) => e.textContent)),
  };
}

// 1) Sistem girilmiş: sistemle değerlendirme
await settings("Ryzen 5 3600");
let panel = await open();
let r = await result(panel);
const row = await panel.$eval("#sys-row", (e) => e.textContent);
if (!/Ryzen 5 3600/.test(row)) fail("sistem satırı işlemciyi göstermiyor: " + row); else ok("satır: " + row.replace(/\s+/g, " ").trim());
if (!(await panel.$eval("#sys-toggle", (e) => e.checked))) fail("anahtar varsayılan açık olmalı");
let sent = await lastSent();
if (!sent.listing.user_context || sent.listing.user_context.current_cpu !== "Ryzen 5 3600") fail("istekte kullanıcı sistemi yok"); else ok("istekte kullanıcı sistemi var");
if (!r.bottleneck || !r.findings.some((f) => f.includes("Darboğaz"))) fail("sistemle darboğaz sonucu yok"); else ok("sistemle: darboğaz kartı ve bulgusu var");
await panel.screenshot({ path: path.join(shots, "system-on.png"), fullPage: true });

// 2) Anahtar kapatıldı: yalnızca ürün
const before = (await swEval(() => globalThis.__sent.length));
await panel.click("#sys-toggle");
for (let i = 0; i < 50 && (await swEval(() => globalThis.__sent.length)) <= before; i++) await panel.waitForTimeout(100);
if ((await swEval(() => globalThis.__sent.length)) <= before) fail("anahtar kapatılınca yeniden analiz yapılmadı");
r = await result(panel);
sent = await lastSent();
if (sent.listing.user_context) fail("yalnızca ürün modunda kullanıcı bilgisi gönderildi: " + JSON.stringify(sent.listing.user_context)); else ok("yalnızca ürün: istekte kullanıcı bilgisi yok");
if (r.bottleneck || r.findings.some((f) => f.includes("Darboğaz"))) fail("yalnızca ürün modunda darboğaz görünüyor"); else ok("yalnızca ürün: darboğaz yok");
if (await panel.$eval("#sys-toggle", (e) => e.checked)) fail("anahtar kapalı görünmeli");
await panel.screenshot({ path: path.join(shots, "system-off.png"), fullPage: true });

// 3) Sistem girilmemiş: satır yalnızca ürün olduğunu söyler
await settings("");
panel = await open();
r = await result(panel);
const row2 = await panel.$eval("#sys-row", (e) => e.textContent);
if (!/Yalnızca ürün/.test(row2) || !/Sistemimi gir/.test(row2)) fail("sistem yokken satır yanlış: " + row2); else ok("sistem yok: " + row2.replace(/\s+/g, " ").trim());
sent = await lastSent();
if (sent.listing.user_context && sent.listing.user_context.current_cpu) fail("sistem yokken işlemci gönderildi");
if (r.bottleneck) fail("sistem yokken darboğaz kartı görünüyor");

// 4) "Sistemimi gir" ayarları açar ve işlemci alanına odaklanır
await panel.click("#sys-row button.link");
await panel.waitForSelector("#view-settings:not([hidden])");
if (await panel.evaluate(() => document.activeElement && document.activeElement.id) !== "s-cpu") fail("işlemci alanına odaklanmadı"); else ok("Sistemimi gir → işlemci alanı");
const label = await panel.$eval("#view-settings", (e) => e.textContent);
if (!/KelepEye erişim anahtarı/.test(label) || /API anahtarı/.test(label)) fail("anahtar alanının adı güncellenmemiş"); else ok("ayarlarda 'KelepEye erişim anahtarı'");

await ctx.close();
console.log(process.exitCode ? "SİSTEM TESTİ BAŞARISIZ" : "SİSTEM TESTİ OK");
