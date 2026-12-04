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
  navigator.serviceWorker.register("/sw.js").then((r) => { reg = r; }).catch(() => {});
}

// Only when the page is not in front: the user already sees what happens on an open page.
export function systemNotify(title, body, tag) {
  if (notifyState() !== "on" || !document.hidden) return;
  const opts = { body: (body || "").replace(/[#*_`>]/g, "").slice(0, 180), tag, icon: "/favicon.svg", badge: "/favicon.svg" };
  (reg ? reg.showNotification(title, opts) : navigator.serviceWorker.ready.then((r) => r.showNotification(title, opts))).catch(() => {});
}
