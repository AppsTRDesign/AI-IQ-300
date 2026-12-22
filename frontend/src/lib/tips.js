// One look for every hint of the app: each `title` is shown as a themed tooltip instead of the browser's own box, also
// on icons (a browser never shows the title of an <svg>). "Heading\nExplanation" gets a bold first line.
// The attribute is taken off while the tooltip is open, so the browser's box does not appear as well, and put back.
const DELAY = 380, AGAIN = 60, GAP = 8, EDGE = 8;

let box = null, el = null, text = "", timer = 0, watch = null, closedAt = 0, named = false;

function build() {
  box = document.createElement("div");
  box.className = "app-tip";
  box.setAttribute("role", "tooltip");
  if ("popover" in box) box.popover = "manual"; // the top layer: above dialogs and menus
  document.body.appendChild(box);
}

function fill() {
  let [head, ...rest] = text.split("\n");
  let more = rest.join("\n").trim();
  if (more && head.length > 60) [head, more] = [text, ""]; // a paragraph is no heading
  box.replaceChildren();
  const line = (cls, value) => {
    const d = document.createElement("div");
    d.className = cls;
    d.dir = "auto";
    d.textContent = value; // never HTML: a title can hold a file name or a web page's text
    box.appendChild(d);
  };
  line(more ? "app-tip-head" : "app-tip-text", head);
  if (more) line("app-tip-text", more);
}

function place() {
  const r = el.getBoundingClientRect(), w = box.offsetWidth, h = box.offsetHeight;
  const above = r.top - h - GAP >= EDGE;
  let top = above ? r.top - h - GAP : Math.min(r.bottom + GAP, innerHeight - h - EDGE);
  let left = r.left + r.width / 2 - w / 2;
  const right = left > innerWidth / 2;
  if (r.width < 60 && (r.right <= 60 || r.left >= innerWidth - 60) && r.width + w + 2 * GAP < innerWidth) {
    left = right ? r.left - w - GAP : r.right + GAP; // a rail of icons at the edge: beside it, not over its neighbour
    top = Math.max(EDGE, Math.min(r.top + r.height / 2 - h / 2, innerHeight - h - EDGE));
  }
  left = Math.max(EDGE, Math.min(left, innerWidth - w - EDGE));
  box.style.top = `${Math.round(top)}px`;
  box.style.left = `${Math.round(left)}px`;
}

function open() {
  if (!el?.isConnected || !text) return close();
  if (!box?.isConnected) build();
  fill();
  if (box.showPopover && !box.matches(":popover-open")) box.showPopover();
  place();
  box.dataset.open = "1";
}

// The title goes away for the time the pointer is on the element; React may write a new one meanwhile ("Copied").
function take(target) {
  el = target;
  text = target.getAttribute("title").trim();
  target.removeAttribute("title");
  if (!target.hasAttribute("aria-label") && !target.textContent.trim()) {
    target.setAttribute("aria-label", text.replace("\n", ": "));
    named = true;
  }
  watch = new MutationObserver(() => {
    const now = el?.getAttribute("title");
    if (!now) return;
    text = now.trim();
    el.removeAttribute("title");
    if (box?.dataset.open) open();
  });
  watch.observe(target, { attributes: true, attributeFilter: ["title"] });
}

function close() {
  clearTimeout(timer);
  if (box?.dataset.open) {
    delete box.dataset.open;
    closedAt = Date.now();
    if (box.hidePopover && box.matches(":popover-open")) box.hidePopover();
  }
  watch?.disconnect();
  watch = null;
  if (el) {
    if (!el.hasAttribute("title")) el.setAttribute("title", text);
    if (named) el.removeAttribute("aria-label");
  }
  el = null;
  named = false;
}

function enter(target, wait) {
  const next = target.closest("[title]");
  if (el?.contains(target) && (!next || next.contains(el))) return; // still inside the same element
  close();
  if (!next?.getAttribute("title")?.trim() || next.tagName === "IFRAME") return;
  take(next);
  timer = setTimeout(open, wait ?? (Date.now() - closedAt < 400 ? AGAIN : DELAY));
}

export function installTips() {
  document.addEventListener("pointerover", (e) => { if (e.pointerType !== "touch" && e.target instanceof Element) enter(e.target); });
  document.addEventListener("pointerout", (e) => { if (!e.relatedTarget) close(); });
  document.addEventListener("focusin", (e) => { if (e.target.matches?.(":focus-visible[title]")) enter(e.target); });
  document.addEventListener("focusout", close);
  for (const type of ["pointerdown", "wheel", "scroll", "resize", "blur"]) addEventListener(type, close, { capture: true, passive: true });
  addEventListener("keydown", (e) => { if (e.key === "Escape" || e.key.length === 1) close(); }, true);
  setInterval(() => { if (el && !el.isConnected) close(); }, 500); // its element was removed under the pointer
}
