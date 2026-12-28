// Small page behaviour for the kit's markup: phone menu, side bar drawer, form checks in words, a toast with Undo, theme switch.
// Markup it reads: button.menu-btn + nav (website), button.menu + aside.side (panel), form[data-check], [data-theme-switch].
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];

  // phone menu (website) and side bar (panel)
  for (const [btn, box] of [[".menu-btn", ".top nav"], [".head .menu", ".side"]]) {
    const b = $(btn), n = $(box);
    if (!b || !n) continue;
    b.setAttribute("aria-expanded", "false");
    b.addEventListener("click", () => b.setAttribute("aria-expanded", String(n.classList.toggle("open"))));
    document.addEventListener("keydown", e => { if (e.key === "Escape" && n.classList.contains("open")) { n.classList.remove("open"); b.setAttribute("aria-expanded", "false"); b.focus(); } });
    n.addEventListener("click", e => { if (e.target.closest("a")) n.classList.remove("open"); });
  }
  // the link of this page
  const here = location.pathname.split("/").pop() || "index.html";
  $$(".top nav a, .side nav a").forEach(a => { if ((a.getAttribute("href") || "").split("#")[0] === here) a.setAttribute("aria-current", "page"); });

  // forms: the browser's own checks, said in words under the field; what was typed stays
  const say = (f, msg) => {
    let e = (f.closest(".field") || f.parentElement).querySelector(".err");
    if (!msg) { f.removeAttribute("aria-invalid"); e?.remove(); return; }
    if (!e) { e = document.createElement("p"); e.className = "err"; e.id = (f.id || f.name) + "-err"; (f.closest('.pw') || f).after(e); }
    e.textContent = msg; f.setAttribute("aria-invalid", "true"); f.setAttribute("aria-describedby", e.id);
  };
  $$("form[data-check]").forEach(form => {
    form.noValidate = true;
    form.addEventListener("input", e => e.target.matches("input,select,textarea") && e.target.checkValidity() && say(e.target, ""));
    form.addEventListener("submit", e => {
      const bad = $$("input,select,textarea", form).filter(f => !f.checkValidity());
      bad.forEach(f => say(f, f.dataset.msg || f.validationMessage));
      if (bad.length) { e.preventDefault(); bad[0].focus(); return; }
      const btn = $("button[type=submit],.btn[type=submit]", form);
      if (!form.getAttribute("action")) {  // a static page: nothing to send to, so say it was taken and empty the form
        e.preventDefault(); toast(form.dataset.done || (document.documentElement.lang === "tr" ? "Gönderildi" : "Sent")); form.reset(); return;
      }
      if (btn) btn.setAttribute("aria-busy", "true");
    });
  });

  // sign-in pages: show the password, send again after a while
  $$("[data-show-pw]").forEach(b => b.addEventListener("click", () => { const i = $("input", b.parentElement), on = i.type === "password"; i.type = on ? "text" : "password"; b.setAttribute("aria-pressed", String(on)); }));
  $$("[data-again]").forEach(b => { const text = b.textContent; let n = +b.dataset.again; b.disabled = true; const t = setInterval(() => { b.textContent = `${text} (${--n})`; if (n < 1) { clearInterval(t); b.textContent = text; b.disabled = false; } }, 1000); });

  // monthly / yearly switch of a price list
  $$("[data-price-switch]").forEach(s => s.addEventListener("change", e => $$("[data-month]").forEach(b => { b.textContent = b.dataset[e.target.value] || b.textContent; })));

  // toast("Saved", {undo: () => ...})
  window.toast = (text, { undo, ms = 4000 } = {}) => {
    $(".toast")?.remove();
    const t = document.createElement("div");
    t.className = "toast"; t.setAttribute("role", "status"); t.textContent = text;
    if (undo) { const u = document.createElement("button"); u.textContent = document.documentElement.lang === "tr" ? "Geri al" : "Undo"; u.onclick = () => { undo(); t.remove(); }; t.append(u); }
    document.body.append(t); setTimeout(() => t.remove(), ms);
  };

  // theme: light / dark / the system's, kept in this browser
  const root = document.documentElement, saved = localStorage.getItem("theme");
  if (saved) root.dataset.theme = saved;
  $$("[data-theme-switch]").forEach(b => b.addEventListener("click", () => {
    const next = (root.dataset.theme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light")) === "dark" ? "light" : "dark";
    root.dataset.theme = next; localStorage.setItem("theme", next);
  }));
})();
