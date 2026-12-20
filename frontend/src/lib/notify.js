// System notifications for a phone or a background tab: a task finished, an approval is waiting.
// Browsers allow them only on https or localhost (a LAN http address cannot show them - the tunnel can), and phones
// only through a service worker (public/sw.js).
export const notifyState = () => {
  if (typeof Notification === "undefined" || !("serviceWorker" in navigator)) return "unsupported";
  if (!window.isSecureContext) return "insecure";
  return Notification.permission === "granted" ? "on" : Notification.permission === "denied" ? "denied" : "ask";
};

export async function requestNotify() {
  try { await Notification.requestPermission(); } catch { /* old Safari */ }
  return notifyState();
}

let reg = null;
export function registerWorker() {
  if (!("serviceWorker" in navigator) || !window.isSecureContext) return;
  navigator.serviceWorker.addEventListener("message", (e) => {
    if (e.data?.type === "aiiq-open") window.dispatchEvent(new CustomEvent("aiiq-open", { detail: e.data.url }));
  });
  navigator.serviceWorker.register("/sw.js").then((r) => { reg = r; }).catch(() => {});
}

// Web Push: this device gets automation messages from the app's server even when no app tab is open
// (backend/app/notifier.py). Needs https or localhost, like the notifications themselves.
const PUSH_FLAG = "aiiq_push_on";
// Chats whose bell is on (right panel): the server notifies their finished turns, so the page does not add its own.
export const bells = new Set();
// The bell switched on in a new chat that has no id yet: applied when the chat is created (store.ensureSession).
export const pendingBell = { on: false };
export const pushOn = () => { try { return localStorage.getItem(PUSH_FLAG) === "1"; } catch { return false; } };

function keyBytes(b64) {
  const pad = "=".repeat((4 - (b64.length % 4)) % 4);
  const raw = atob((b64 + pad).replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(raw, (c) => c.charCodeAt(0));
}

export async function enablePush(api, label) {
  if (notifyState() === "ask") await requestNotify();
  if (notifyState() !== "on") throw new Error(notifyState());
  if (!("PushManager" in window)) throw new Error("unsupported");
  const r = reg || await navigator.serviceWorker.ready;
  const { key } = await api.get("/api/notify/push/key");
  let sub = await r.pushManager.getSubscription();
  if (!sub) sub = await r.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keyBytes(key) });
  const res = await api.post("/api/notify/push/subscribe", { subscription: sub.toJSON(), label: label || navigator.platform || "" });
  try { localStorage.setItem(PUSH_FLAG, "1"); } catch { /* private mode */ }
  return res;
}

export async function disablePush(api) {
  const r = reg || (("serviceWorker" in navigator) ? await navigator.serviceWorker.ready : null);
  const sub = r && r.pushManager ? await r.pushManager.getSubscription() : null;
  if (sub) {
    await api.post("/api/notify/push/unsubscribe", { endpoint: sub.endpoint }).catch(() => {});
    await sub.unsubscribe().catch(() => {});
  }
  try { localStorage.removeItem(PUSH_FLAG); } catch { /* private mode */ }
}

// Only when the page is not in front: the user already sees what happens on an open page.
export function systemNotify(title, body, tag, url = "/") {
  if (notifyState() !== "on" || !document.hidden) return;
  const opts = { body: (body || "").replace(/[#*_`>]/g, "").slice(0, 180), tag, icon: "/favicon.svg", badge: "/favicon.svg", data: { url } };
  (reg ? reg.showNotification(title, opts) : navigator.serviceWorker.ready.then((r) => r.showNotification(title, opts))).catch(() => {});
}
