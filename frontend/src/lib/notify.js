// Web Push for this browser. The page shows no notification of its own: the server sends them, through the channels that
// are switched on in Settings > Notifications and nothing else (backend/app/notifier.py). Browsers allow them only on https or localhost (a LAN http address cannot show them - the tunnel can), and phones
// only through a service worker (public/sw.js).
import { api as http } from "./api";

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
  navigator.serviceWorker.register("/sw.js").then((r) => { reg = r; return checkPush(); }).catch(() => {});
}

// Web Push: this device gets automation messages from the app's server even when no app tab is open
// (backend/app/notifier.py). Needs https or localhost, like the notifications themselves.
const PUSH_FLAG = "aiiq_push_on";
// The bell switched on in a new chat that has no id yet: applied when the chat is created (store.ensureSession).
export const pendingBell = { on: false };
export const pushOn = () => { try { return localStorage.getItem(PUSH_FLAG) === "1"; } catch { return false; } };

// What the device list calls this browser: "Chrome · Windows"
function deviceName() {
  const ua = navigator.userAgent || "";
  const find = (list) => (list.find(([re]) => re.test(ua)) || [])[1];
  const app = find([[/Edg\//, "Edge"], [/OPR\//, "Opera"], [/Firefox\//, "Firefox"], [/SamsungBrowser/, "Samsung Internet"], [/Chrome\//, "Chrome"], [/Safari\//, "Safari"]]);
  const os = find([[/Android/, "Android"], [/iPhone|iPad/, "iOS"], [/Windows/, "Windows"], [/Mac OS/, "macOS"], [/Linux/, "Linux"]]);
  return [app, os].filter(Boolean).join(" · ") || navigator.platform || "";
}

// Is push really on here? The remembered switch alone is not enough: the permission can be taken back in the browser,
// the subscription can end, or this device can be removed on another one. A switch left on that way also silenced the
// page's own notifications. Returns this device's id in the server's list ("" = off).
export async function checkPush() {
  if (!pushOn() || !("serviceWorker" in navigator)) return "";
  try {
    const r = reg || await navigator.serviceWorker.ready;
    const sub = await r.pushManager.getSubscription();
    if (notifyState() === "on" && !sub) { // the browser renewed it: subscribe again, the user had it on
      await enablePush(http);
      return await checkPush();
    }
    const { id, expired } = sub && notifyState() === "on" ? await http.post("/api/notify/push/known", { endpoint: sub.endpoint }) : { id: "" };
    if (!id && expired) { // the browser's push service ended it, the user did not: a new one takes its place
      await sub.unsubscribe().catch(() => {});
      await enablePush(http);
      return await checkPush();
    }
    if (!id) { await sub?.unsubscribe().catch(() => {}); localStorage.removeItem(PUSH_FLAG); }
    return id;
  } catch { return "?"; } // the app does not answer: nothing is decided
}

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
  const res = await api.post("/api/notify/push/subscribe", { subscription: sub.toJSON(), label: label || deviceName() });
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
