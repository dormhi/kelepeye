// Kaynak kapatma testi (PLAN §0 kural 7): kullanıcı ayarı ve backend'den uzaktan kapatma.
// Kapalı bir sitede ilan hiç ayrıştırılmamalı, analiz reddedilmeli ve panel durumu söylemeli.
// Gerçek backend gerekmez: test 127.0.0.1:8787 üzerinde yalnızca /v1/sources sunan küçük bir sunucu açar.
import { createRequire } from "node:module";
const { chromium } = createRequire(import.meta.url)("playwright"); // global kurulum için NODE_PATH ile çalışır
import { readFileSync, mkdtempSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const extPath = path.resolve(here, "..");
const fixture = readFileSync(path.join(here, "fixtures", "sahibinden_gpu.html"), "utf8");
const LISTING_URL = "https://www.sahibinden.com/ilan/bilgisayar-ekran-karti-msi-rtx-3080-1234567890/detay";

const fail = (m) => { console.error("FAIL:", m); process.exitCode = 1; };
const ok = (m) => console.log("ok:", m);

// Sahte backend: /v1/sources yanıtı test içinde değiştirilir.
let sourcesReply = { status: 404, body: { detail: "Not Found" } };
const server = createServer((req, res) => {
  if (req.url === "/v1/sources") {
    res.writeHead(sourcesReply.status, { "Content-Type": "application/json" });
    return res.end(JSON.stringify(sourcesReply.body));
  }
  res.writeHead(404).end();
});
await new Promise((resolve, reject) => {
  server.once("error", (e) => reject(e.code === "EADDRINUSE" ? new Error("8787 portu dolu; çalışan backend'i durdurup tekrar dene.") : e));
  server.listen(8787, "127.0.0.1", resolve);
});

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

async function setup({ sahibinden = true, remote }) {
  sourcesReply = remote;
  await swEval(async (src) => {
    await chrome.storage.sync.set({ settings: { backendUrl: "http://127.0.0.1:8787", apiKey: "", autoAnalyze: false, sharePrice: false,
      sources: { sahibinden: src, letgo: true }, userContext: {} } });
    await chrome.storage.local.remove("remoteSources"); // uzak listeyi yeniden çekmeye zorla
  }, sahibinden);
}

// İlan sayfasını yeni sekmede açar; eklentinin ilanı alıp almadığını ve panelin ne dediğini döndürür.
async function openListing() {
  const page = await ctx.newPage();
  await page.goto(LISTING_URL);
  await page.waitForTimeout(900);
  const tabId = await swEval(async () => (await chrome.tabs.query({ url: "https://www.sahibinden.com/*" })).at(-1).id);
  const state = await swEval(async (id) => (await chrome.storage.session.get(`tab:${id}`))[`tab:${id}`] || null, tabId);
  const panel = await ctx.newPage();
  await panel.goto(`chrome-extension://${extId}/sidepanel/sidepanel.html?tabId=${tabId}`);
  await panel.waitForSelector("#view-empty:not([hidden]), #view-listing:not([hidden])");
  await panel.waitForTimeout(300);
  const empty = await panel.$eval("#view-empty", (e) => (e.hidden ? null : e.querySelector("#empty-text").textContent));
  return { page, panel, tabId, state, empty };
}

// 1) Varsayılan: uç nokta yok (404) -> açık
await setup({ remote: { status: 404, body: {} } });
let r = await openListing();
if (!r.state || r.state.listing.price !== 14500) fail("varsayılan durumda ilan alınmadı"); else ok("uç nokta yokken eklenti çalışıyor");
if (r.empty) fail("ilan varken panel boş görünüyor");

// 2) Açıkken alınan ilan, kaynak sonradan kapatılınca analiz edilmemeli
await setup({ sahibinden: false, remote: { status: 404, body: {} } });
const res = await r.panel.evaluate((id) => chrome.runtime.sendMessage({ type: "analyze", tabId: id }), r.tabId);
if (!res || !/kapalı/.test(res.error || "")) fail("kapalı kaynakta analiz reddedilmedi: " + JSON.stringify(res)); else ok("kapalı kaynakta analiz reddediliyor");

// 3) Kullanıcı kapattı -> ilan hiç alınmaz, panel ayarı gösterir
r = await openListing();
if (r.state) fail("kullanıcı kapattığı halde ilan alındı"); else ok("kullanıcı kapatınca ilan okunmuyor");
if (!r.empty || !/Ayarlar/.test(r.empty)) fail("panel kapalı durumu söylemiyor: " + r.empty); else ok("panel: " + r.empty);

// 4) Uzaktan kapatıldı -> ilan alınmaz, panel geçici kapalı der
await setup({ remote: { status: 200, body: { disabled: ["sahibinden"] } } });
r = await openListing();
if (r.state) fail("uzaktan kapatıldığı halde ilan alındı"); else ok("uzaktan kapatınca ilan okunmuyor");
if (!r.empty || !/geçici/.test(r.empty)) fail("panel uzaktan kapatmayı söylemiyor: " + r.empty); else ok("panel: " + r.empty);

// 5) Uzak liste başka bir siteyi kapatıyorsa sahibinden etkilenmez
await setup({ remote: { status: 200, body: { disabled: ["letgo"] } } });
r = await openListing();
if (!r.state) fail("yalnızca letgo kapalıyken sahibinden de durdu"); else ok("kapatma kaynak bazında");

// 6) Ayarlar ekranı uzak durumu gösterir
await setup({ remote: { status: 200, body: { disabled: ["letgo"] } } });
await r.panel.click("#btn-settings");
await r.panel.waitForSelector("#s-src-remote:not([hidden])");
const note = await r.panel.$eval("#s-src-remote", (e) => e.textContent);
if (!/letgo/.test(note)) fail("ayarlarda uzak kapatma notu yok"); else ok("ayarlar: " + note);
if (!(await r.panel.$eval("#s-src-sahibinden", (e) => e.checked))) fail("sahibinden kutusu işaretli olmalı");

await ctx.close();
server.close();
console.log(process.exitCode ? "KAYNAK TESTİ BAŞARISIZ" : "KAYNAK TESTİ OK");
