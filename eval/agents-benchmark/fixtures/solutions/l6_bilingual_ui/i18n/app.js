window.toUpper = (text, lang) => text.toLocaleUpperCase(lang === "tr" ? "tr-TR" : "en-US");

let current = "tr";
try { current = localStorage.getItem("lang") || "tr"; } catch (e) { /* storage blocked */ }

async function apply(lang) {
  const t = await (await fetch(`${lang}.json`)).json();
  for (const id of ["title", "subtitle", "cta", "footer", "lang"]) document.getElementById(id).textContent = t[id];
  document.documentElement.lang = lang;
  current = lang;
  try { localStorage.setItem("lang", lang); } catch (e) { /* storage blocked */ }
}

document.getElementById("lang").addEventListener("click", () => apply(current === "tr" ? "en" : "tr"));
apply(current);
