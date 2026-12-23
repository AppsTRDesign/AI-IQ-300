// Copies a text; true when it is on the clipboard. A page opened over http on the local network (the phone) has no
// navigator.clipboard: there the old way, a hidden field and the browser's own copy command.
export async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch { /* the old way below */ }
  const el = document.createElement("textarea");
  const had = document.activeElement;
  el.value = text;
  el.readOnly = true;
  el.style.cssText = "position:fixed;top:0;left:0;opacity:0;font-size:16px";
  (had?.closest?.("dialog, [role=dialog]") || document.body).append(el); // a dialog keeps the focus inside itself
  el.select();
  el.setSelectionRange(0, text.length);
  let ok = false;
  try { ok = document.execCommand("copy"); } catch { /* not allowed */ }
  el.remove();
  had?.focus?.();
  return ok;
}
