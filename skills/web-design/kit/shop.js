// The shop sections: a cart kept in this browser, filters and sorting kept in the address, the monthly / yearly switch of a price list.
// Prices and the final sum belong to the server: send only product ids and amounts with the order and count again there.
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const KEY = "cart", lang = document.documentElement.lang || "en", currency = document.documentElement.dataset.currency || "";
  const money = n => currency ? new Intl.NumberFormat(lang, { style: "currency", currency }).format(n) : new Intl.NumberFormat(lang, { minimumFractionDigits: 2 }).format(n);
  const read = () => { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch { return []; } };
  const save = c => { localStorage.setItem(KEY, JSON.stringify(c)); draw(); };

  const draw = () => {
    const cart = read(), count = cart.reduce((n, x) => n + x.amount, 0), sum = cart.reduce((n, x) => n + x.amount * x.price, 0);
    $$("[data-cart-count]").forEach(o => { o.textContent = count || ""; });
    $$("[data-sum]").forEach(o => { o.textContent = money(sum); });
    $$("[data-lines]").forEach(ul => {
      const box = ul.closest("[data-t-remove]"), short = "short" in ul.dataset;
      ul.replaceChildren(...cart.map(x => {
        const li = document.createElement("li"), name = document.createElement("span"), price = document.createElement("b");
        name.textContent = x.name + (x.choice ? ` (${x.choice})` : "") + (short ? ` × ${x.amount}` : ""); price.textContent = money(x.amount * x.price);
        if (short) { li.append(name, price); return li; }
        const n = Object.assign(document.createElement("input"), { type: "number", min: 1, max: 99, value: x.amount, ariaLabel: `${box?.dataset.tAmount || ""} ${x.name}` });
        n.onchange = () => { const c = read(), l = c.find(y => y.key === x.key); if (l) l.amount = Math.min(99, Math.max(1, +n.value || 1)); save(c); };
        const rm = Object.assign(document.createElement("button"), { type: "button", className: "link-btn", textContent: box?.dataset.tRemove || "×" });
        rm.onclick = () => { const before = read(); save(before.filter(y => y.key !== x.key)); window.toast?.(x.name, { undo: () => save(before) }); };
        name.append(document.createElement("br"), rm); li.append(name, n, price); return li;
      }));
    });
    const page = $("#cart");
    if (page) { $(".cart", page).hidden = !count; $("[data-empty]", page).hidden = !!count; $(".cart", page).style.display = count ? "" : "none"; }
  };

  document.addEventListener("click", e => {
    const b = e.target.closest("[data-add]"), p = b?.closest("[data-id]");
    if (!p) return;
    const choice = $$("fieldset input:checked", p).map(i => i.value).join(", "), key = p.dataset.id + "|" + choice, cart = read();
    const line = cart.find(x => x.key === key), amount = +($("[data-amount]", p)?.value || 1);
    if (line) line.amount = Math.min(99, line.amount + amount); else cart.push({ key, id: p.dataset.id, name: p.dataset.name, price: +p.dataset.price, choice, amount });
    save(cart); window.toast?.(`${p.dataset.name} +${amount}`);
  });

  $$("[data-shop]").forEach(shop => {
    const box = $("[data-items]", shop), form = $("[data-filters]", shop), sort = $("[data-sort]", shop), items = $$("[data-id]", box);
    const q = new URLSearchParams(location.search);
    if (form) $$("input[type=checkbox]", form).forEach(i => { i.checked = q.getAll(i.name).includes(i.value); });
    if (sort && q.get("sort")) sort.value = q.get("sort");
    const run = () => {
      const want = {}, address = new URLSearchParams();
      if (form) new FormData(form).forEach((v, k) => { (want[k] ||= []).push(v); address.append(k, v); });
      if (sort?.value) address.set("sort", sort.value);
      let n = 0;
      items.forEach(i => { const ok = Object.entries(want).every(([k, v]) => v.includes(i.dataset[k])); i.hidden = !ok; i.style.display = ok ? "" : "none"; n += ok; });
      const by = sort?.value || "", f = by.replace("-", "");
      [...items].sort((a, b) => f ? (a.dataset[f] - b.dataset[f]) * (by[0] === "-" ? -1 : 1) : items.indexOf(a) - items.indexOf(b)).forEach(i => box.append(i));
      const c = $("[data-count]", shop), none = $("[data-empty]", shop);
      if (c) c.textContent = n; if (none) none.hidden = n > 0;
      history.replaceState(null, "", address.size ? "?" + address : location.pathname + location.hash);
    };
    form?.addEventListener("change", run); form?.addEventListener("reset", () => setTimeout(run)); sort?.addEventListener("change", run); run();
  });

  $("#checkout form")?.addEventListener("submit", e => { if (e.defaultPrevented && !$("[aria-invalid=true]", e.target)) save([]); });
  addEventListener("storage", e => e.key === KEY && draw());
  draw();
})();
