// Servis çalışanı: sekme başına ilan verisini tutar, backend'e analiz isteği gönderir.

const DEFAULTS = {
  backendUrl: "http://localhost:8787",
  apiKey: "",
  sharePrice: false,
  autoAnalyze: true,
  userContext: { use_case: "gaming", target_resolution: "1080p", current_cpu: "", current_gpu: "" },
};

export async function getSettings() {
  const s = await chrome.storage.sync.get("settings");
  return { ...DEFAULTS, ...(s.settings || {}), userContext: { ...DEFAULTS.userContext, ...((s.settings || {}).userContext || {}) } };
}

chrome.runtime.onInstalled.addListener(() => {
  chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true }).catch(() => {});
});

const key = (tabId) => `tab:${tabId}`;

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  (async () => {
    if (msg.type === "listing" && sender.tab) {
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
  if (st.analysis && !force) return { analysis: st.analysis };

  const settings = await getSettings();
  const listing = { ...st.listing, user_context: cleanUserContext(settings.userContext) };
  if (!listing.user_context) delete listing.user_context;
  try {
    const res = await fetch(settings.backendUrl.replace(/\/$/, "") + "/v1/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json", ...(settings.apiKey ? { "X-API-Key": settings.apiKey } : {}) },
      body: JSON.stringify({ listing, share_price: !!settings.sharePrice, use_cache: !force }),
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
