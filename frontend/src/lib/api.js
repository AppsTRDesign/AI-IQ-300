// Thin REST client. All execution state lives in the backend.
// Backend errors carry {code, message}; the code is translated (err_<code>) when a translation exists.
import { moving } from "./appMove";

let translate = null;
export const setErrorTranslator = (fn) => { translate = fn; };

async function req(method, url, body, isForm) {
  // The tab's own language: side calls (workflow drafts, templates) answer in it, not in whatever language another
  // open tab last saved to the shared settings (2026-12-16: an English draft came out in Turkish).
  const lang = document.documentElement.lang || "";
  while (moving()) await moving(); // the app is moving to the background: sent as soon as it answers
  let res;
  try {
    res = await fetch(url, {
      method,
      headers: { ...(body && !isForm ? { "Content-Type": "application/json" } : {}), ...(lang ? { "X-AIIQ-Lang": lang } : {}) },
      body: body ? (isForm ? body : JSON.stringify(body)) : undefined,
    });
  } catch (e) {
    // The browser could not reach the app at all (closed, restarting): its own English "Failed to fetch" was shown
    // as the toast (user 2026-12-22). Said in the app's language; the browser's words stay as detail.
    const err = new Error((translate && translate("app_down")) || e.message);
    err.code = "app_down"; err.detail = e.message; err.write = method !== "GET";
    throw err;
  }
  if (!res.ok) {
    let detail = res.statusText, code = null, data = null;
    try {
      const d = (await res.json()).detail;
      if (d && typeof d === "object" && !Array.isArray(d)) { code = d.code; data = d; detail = d.message || detail; }
      else if (Array.isArray(d)) detail = d.map((x) => x.msg).join("; ");
      else if (d) detail = d;
    } catch {}
    const translated = code && translate ? translate(code) : null;
    const err = new Error(translated || detail);
    err.code = code; err.status = res.status; err.detail = detail; err.data = data; err.write = method !== "GET";
    throw err;
  }
  return res.json();
}

export const api = {
  get: (u) => req("GET", u),
  post: (u, b) => req("POST", u, b || {}),
  put: (u, b) => req("PUT", u, b),
  patch: (u, b) => req("PATCH", u, b),
  del: (u) => req("DELETE", u),
  upload: (u, file) => { const f = new FormData(); f.append("file", file); return req("POST", u, f, true); },
};
