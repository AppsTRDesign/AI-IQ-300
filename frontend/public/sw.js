// AI IQ 300 service worker: only for notifications (a task finished, an approval waits, an automation's message
// arrives by Web Push while no app tab is open). It caches nothing, so an update of the app is never hidden behind
// an old copy.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("push", (e) => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch { d = { title: "AI IQ 300", body: e.data ? e.data.text() : "" }; }
  e.waitUntil(self.registration.showNotification(d.title || "AI IQ 300", {
    body: d.body || "", tag: d.tag || "aiiq", icon: "/favicon.svg", badge: "/favicon.svg", data: { url: d.url || "/" },
  }));
});
self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  const url = (e.notification.data && e.notification.data.url) || "/";
  e.waitUntil(self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((list) => {
    const open = list.find((c) => c.focused) || list.find((c) => c.visibilityState === "visible") || list.find((c) => "focus" in c);
    if (!open) return self.clients.openWindow(url);
    open.postMessage({ type: "aiiq-open", url }); // the open page goes to the chat itself, without loading again
    return open.focus();
  }));
});
