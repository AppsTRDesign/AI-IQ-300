import { useEffect, useRef, useState } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { useT } from "../lib/store";

// Long lists are drawn a page at a time: only the rows of that page exist in the browser.
// <Paged items={list} size={10}>{(item, index) => <Row key=... />}</Paged>
//   reset: a value (the folder, the filter); when it changes the first page is shown
//   at: the row that has to be in sight (the open chat); the page follows it when it changes
//   sm: a narrow column (only ‹ 2 / 7 ›) · cols: rows of a table with so many columns
const around = (p, n) => {
  const near = new Set([0, n - 1, p - 1, p, p + 1].filter((x) => x >= 0 && x < n)), out = [];
  if (p < 3) [1, 2, 3].forEach((x) => x < n && near.add(x));
  if (p > n - 4) [n - 2, n - 3, n - 4].forEach((x) => x >= 0 && near.add(x));
  [...near].sort((a, b) => a - b).forEach((x, i, l) => { if (i && x - l[i - 1] > 1) out.push(-x); out.push(x); });
  return out;
};

export function Pager({ page, pages, total, size, onPage, sm, className = "" }) {
  const t = useT();
  const go = (e, p) => { e.preventDefault(); e.stopPropagation(); onPage(Math.max(0, Math.min(pages - 1, p))); };
  const step = (dir, Icon) => (
    <button type="button" disabled={dir < 0 ? page === 0 : page === pages - 1} onClick={(e) => go(e, page + dir)} title={t(dir < 0 ? "page_prev" : "page_next")} aria-label={t(dir < 0 ? "page_prev" : "page_next")}
      className="grid h-7 w-7 shrink-0 place-items-center rounded-lg text-muted hover:bg-hover hover:text-fg disabled:pointer-events-none disabled:opacity-35"><Icon size={15} className="rtl:rotate-180" /></button>
  );
  return (
    <nav aria-label={t("page_nav")} className={`col-span-full flex items-center gap-1 tabular-nums ${sm ? "justify-center py-1" : "justify-between px-4 py-2.5 @md:px-5"} ${className}`}>
      {!sm && <span className="text-[12px] text-subtle">{t("page_range", { a: page * size + 1, b: Math.min(total, (page + 1) * size), n: total })}</span>}
      <span className="flex items-center gap-1">
        {step(-1, ChevronLeft)}
        {sm ? <span className="px-1 text-[11.5px] text-subtle">{page + 1} / {pages}</span>
          : around(page, pages).map((x) => (x < 0 ? <span key={x} className="w-4 text-center text-[12px] text-subtle">…</span>
            : <button key={x} type="button" onClick={(e) => go(e, x)} aria-current={x === page ? "page" : undefined}
              className={`h-7 min-w-7 rounded-lg px-1.5 text-[12.5px] ${x === page ? "bg-accent-soft font-semibold text-accent" : "text-muted hover:bg-hover hover:text-fg"}`}>{x + 1}</button>))}
        {step(1, ChevronRight)}
      </span>
    </nav>
  );
}

// The page of a list whose pager stands somewhere else (the foot of a panel): [rows, <Pager props> or null]
export function usePaged(items, size, at = -1, reset) {
  const pages = Math.max(1, Math.ceil(items.length / size));
  const [page, setPage] = useState(() => (at >= 0 ? Math.floor(at / size) : 0));
  const seen = at >= 0 ? items[at]?.id ?? at : null;
  const was = useRef(reset);
  useEffect(() => {
    const turned = was.current !== reset;
    was.current = reset;
    if (at >= 0) setPage(Math.floor(at / size)); else if (turned) setPage(0);
  }, [seen, reset]); // eslint-disable-line react-hooks/exhaustive-deps
  const p = Math.min(page, pages - 1);
  return [pages > 1 ? items.slice(p * size, (p + 1) * size) : items, pages > 1 ? { page: p, pages, total: items.length, size, onPage: setPage } : null];
}

export function Paged({ items, size = 10, sm, at = -1, reset, cols, className, children }) {
  const pages = Math.max(1, Math.ceil(items.length / size));
  const [page, setPage] = useState(() => (at >= 0 ? Math.floor(at / size) : 0));
  const seen = at >= 0 ? items[at]?.id ?? at : null;
  useEffect(() => { if (at >= 0) setPage(Math.floor(at / size)); }, [seen]); // eslint-disable-line react-hooks/exhaustive-deps
  const was = useRef(reset);
  useEffect(() => { if (was.current !== reset) { was.current = reset; setPage(0); } }, [reset]);
  const p = Math.min(page, pages - 1), from = p * size;
  const rows = pages > 1 ? items.slice(from, from + size).map((x, i) => children(x, from + i, items)) : items.map(children);
  const pager = pages > 1 && <Pager key="pager" page={p} pages={pages} total={items.length} size={size} onPage={setPage} sm={sm} className={className} />;
  return <>{rows}{pager && cols ? <tr key="pager"><td colSpan={cols}>{pager}</td></tr> : pager}</>;
}
