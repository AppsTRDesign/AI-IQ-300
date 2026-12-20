// Word and PowerPoint files as pages, drawn by the app's own viewers (DocPreview.jsx) in a hidden browser and printed to
// PDF by backend/app/mcp_office.py: the file cards and pages of MCP programs show the pages themselves.
import { createRoot } from "react-dom/client";
import { flushSync } from "react-dom";
import { renderAsync } from "docx-preview";
import "./index.css";
import { Slide } from "./components/DocPreview";

const root = document.getElementById("root");
const settle = async () => {
  await document.fonts.ready;
  await Promise.all([...document.images].map((i) => i.decode().catch(() => {})));
};

window.renderWord = async (b64) => {
  const buf = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
  await renderAsync(buf, root, null, { className: "docx", inWrapper: false, breakPages: true, ignoreLastRenderedPageBreak: true, useBase64URL: true });
  const s = document.querySelector("section.docx"), c = s && getComputedStyle(s);
  const box = s ? { width: s.style.width || c.width, height: s.style.minHeight || c.minHeight, top: c.paddingTop, right: c.paddingRight, bottom: c.paddingBottom, left: c.paddingLeft } : null;
  const text = (q) => (document.querySelector(`section.docx ${q}`)?.textContent || "").trim().slice(0, 200);
  const out = { box, header: text("header"), footer: text("footer") };
  // the printer makes the pages: the margins belong to them, not to one endless section
  const css = document.createElement("style");
  css.textContent = `html,body{background:#fff!important;height:auto!important;overflow:visible!important}section.docx{display:block!important;width:auto!important;min-height:0!important;padding:0!important;margin:0!important;box-shadow:none!important;break-after:page}
    section.docx:last-of-type{break-after:auto}section.docx>header,section.docx>footer{display:none!important}*{hyphens:manual!important}tr,img,h1,h2,h3{break-inside:avoid}h1,h2,h3,h4{break-after:avoid}`;
  document.head.append(css);
  // Word fills the space between two paragraphs of the same shading; a browser leaves a white line there
  const bg = (p) => getComputedStyle(p).backgroundColor, clear = "rgba(0, 0, 0, 0)";
  for (const p of document.querySelectorAll("section.docx p")) {
    const n = p.nextElementSibling;
    if (n?.tagName !== "P" || bg(p) === clear || bg(p) !== bg(n)) continue;
    const gap = Math.max(parseFloat(getComputedStyle(p).marginBottom) || 0, parseFloat(getComputedStyle(n).marginTop) || 0);
    p.style.marginBottom = n.style.marginTop = "0";
    p.style.paddingBottom = `${(parseFloat(getComputedStyle(p).paddingBottom) || 0) + gap}px`;
  }
  await settle();
  return out;
};

window.renderSlides = async (d) => {
  const w = 1280, h = Math.round(w / (d.ratio || 16 / 9));
  const css = document.createElement("style");
  css.textContent = `html,body{margin:0;background:#fff!important;height:auto!important;overflow:visible!important}.pp{width:${w}px;height:${h}px;overflow:hidden;break-after:page}.pp:last-child{break-after:auto}.pp>div{border-radius:0!important;box-shadow:none!important}`;
  document.head.append(css);
  flushSync(() => createRoot(root).render(<>{d.slides.map((s, i) => <div key={i} className="pp"><Slide s={s} ratio={d.ratio} widthPt={d.width_pt} /></div>)}</>));
  await settle();
  return { width: `${w}px`, height: `${h}px` };
};
window.renderReady = true;
