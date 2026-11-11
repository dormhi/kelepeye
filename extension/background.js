// Servis çalışanı: sekme başına ilan verisini tutar, backend'e analiz isteği gönderir.

const DEFAULTS = {
  backendUrl: "http://localhost:8787",
  apiKey: "",
  sharePrice: false,
  autoAnalyze: true,
  sources: { sahibinden: true, letgo: true }, // kullanıcı bu sitelerde KelepEye'ı kapatabilir
  userContext: { use_case: "gaming", target_resolution: "1080p", current_cpu: "", current_gpu: "" },
};

export async function getSettings() {
  const s = await chrome.storage.sync.get("settings");
  const cur = s.settings || {};
  return { ...DEFAULTS, ...cur, userContext: { ...DEFAULTS.userContext, ...(cur.userContext || {}) },
    sources: { ...DEFAULTS.sources, ...(cur.sources || {}) } };
}

// ---- Kaynak kapatma (PLAN §0 kural 7)
// Backend GET /v1/sources -> {"disabled": ["letgo", ...]} ile bir site uzaktan kapatılabilir.
// Uç nokta yoksa veya ulaşılamazsa son bilinen liste kullanılır (ilk kurulumda boş).
const REMOTE_TTL_MS = 6 * 60 * 60 * 1000;

export async function remoteDisabled(force = false) {
  const { remoteSources } = await chrome.storage.local.get("remoteSources");
  if (!force && remoteSources && Date.now() - remoteSources.at < REMOTE_TTL_MS) return remoteSources.disabled;
  const settings = await getSettings();
  try {
    const res = await fetch(settings.backendUrl.replace(/\/$/, "") + "/v1/sources", {
      headers: settings.apiKey ? { "X-API-Key": settings.apiKey } : {},
    });
    if (res.ok) {
      const body = await res.json();
      const disabled = Array.isArray(body.disabled) ? body.disabled.filter((x) => typeof x === "string") : [];
      await chrome.storage.local.set({ remoteSources: { disabled, at: Date.now() } });
      return disabled;
    }
    if (res.status === 404) { // uç nokta henüz yok: hiçbir kaynak uzaktan kapalı değil
      await chrome.storage.local.set({ remoteSources: { disabled: [], at: Date.now() } });
      return [];
    }
  } catch (_) { /* ağ hatası: son bilinen liste */ }
  return remoteSources ? remoteSources.disabled : [];
}

export async function sourceEnabled(source) {
  const settings = await getSettings();
  if (settings.sources[source] === false) return false;
  return !(await remoteDisabled()).includes(source);
}

chrome.runtime.onInstalled.addListener(() => {
  chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true }).catch(() => {});
});

export const DEMO = "demo";
const key = (tabId) => `tab:${tabId}`;

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  (async () => {
    if (msg.type === "source-enabled") {
      sendResponse(await sourceEnabled(msg.source));
    } else if (msg.type === "get-source-status") {
      const [settings, disabled] = await Promise.all([getSettings(), remoteDisabled(!!msg.refresh)]);
      sendResponse({ user: settings.sources, remoteDisabled: disabled });
    } else if (msg.type === "listing" && sender.tab) {
      if (!(await sourceEnabled(msg.listing && msg.listing.source))) return sendResponse({ ok: false, disabled: true });
      await chrome.storage.session.set({ [key(sender.tab.id)]: { listing: msg.listing, analysis: null, at: Date.now() } });
      chrome.action.setBadgeText({ tabId: sender.tab.id, text: "•" });
      chrome.action.setBadgeBackgroundColor({ tabId: sender.tab.id, color: "#34d399" });
      chrome.runtime.sendMessage({ type: "listing-updated", tabId: sender.tab.id }).catch(() => {});
      sendResponse({ ok: true });
    } else if (msg.type === "get-state") {
      const st = await chrome.storage.session.get(key(msg.tabId));
      sendResponse(st[key(msg.tabId)] || null);
    } else if (msg.type === "analyze") {
      sendResponse(await analyze(msg.tabId, msg.force));
    } else if (msg.type === "set-demo") {
      // Demo modu: kurgusal ilan sabit "demo" anahtarında tutulur; gerçek sekmelerle karışmaz.
      await chrome.storage.session.set({ [key(DEMO)]: { listing: msg.listing, analysis: null, demo: true, at: Date.now() } });
      sendResponse({ ok: true });
    } else if (msg.type === "set-use-system") {
      // Bu sekmedeki ilan: kullanıcının sistemine göre mi, yalnızca ürün olarak mı değerlendirilsin
      const k = key(msg.tabId);
      const st = (await chrome.storage.session.get(k))[k];
      if (st) await chrome.storage.session.set({ [k]: { ...st, useSystem: !!msg.value, analysis: null } });
      sendResponse({ ok: !!st });
    } else if (msg.type === "get-settings") {
      sendResponse(await getSettings());
    }
  })();
  return true; // async yanıt
});

chrome.tabs.onRemoved.addListener((tabId) => chrome.storage.session.remove(key(tabId)));

function cleanUserContext(uc) {
  const out = {};
  for (const [k, v] of Object.entries(uc || {})) if (v) out[k] = v;
  return Object.keys(out).length ? out : undefined;
}

async function analyze(tabId, force) {
  const st = (await chrome.storage.session.get(key(tabId)))[key(tabId)];
  if (!st || !st.listing) return { error: "Bu sekmede analiz edilecek ilan bulunamadı." };
  if (!st.demo && !(await sourceEnabled(st.listing.source))) return { error: "KelepEye bu sitede kapalı (Ayarlar → Siteler)." };
  if (st.analysis && !force) return { analysis: st.analysis };

  const settings = await getSettings();
  // Kullanıcı bağlamı: demo ilanı kendi bağlamını taşıyabilir; değilse ayarlardaki sistem.
  // "Yalnızca ürün" seçildiyse (useSystem === false) hiçbir kullanıcı bilgisi gönderilmez.
  const ctx = st.demo ? st.listing.user_context : cleanUserContext(settings.userContext);
  const listing = { ...st.listing, user_context: st.useSystem === false ? undefined : ctx };
  if (!listing.user_context) delete listing.user_context;
  try {
    const res = await fetch(settings.backendUrl.replace(/\/$/, "") + "/v1/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json", ...(settings.apiKey ? { "X-API-Key": settings.apiKey } : {}) },
      // Demo ilanlarının fiyatı emsal havuzuna asla eklenmez.
      body: JSON.stringify({ listing, share_price: !st.demo && !!settings.sharePrice, use_cache: !force }),
    });
    if (!res.ok) {
      const body = await res.text();
      return { error: `Sunucu hatası (${res.status}): ${body.slice(0, 300)}` };
    }
    const analysis = await res.json();
    await chrome.storage.session.set({ [key(tabId)]: { ...st, analysis } });
    return { analysis };
  } catch (e) {
    return { error: `Sunucuya ulaşılamadı (${settings.backendUrl}). Backend çalışıyor mu?` };
  }
}
