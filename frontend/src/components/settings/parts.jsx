import { createContext, useContext, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { ChevronDown, Save, SlidersHorizontal, X } from "lucide-react";
import { useStore, useT } from "../../lib/store";
import { formatTokens } from "../../lib/fileTypes";
import { Button, RowName, inputCls } from "../ui";
import Select from "../Select";
import { CapIcons, capsHint } from "../Caps";
import RangeField from "../RangeField";

// The building blocks every settings page uses: a card, a row with its control, sliders, model pickers, key fields.
export const Card = ({ title, desc, children, action }) => (
  <section className="rounded-2xl border border-line bg-elev">
    {(title || action) && (
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-line px-4 py-3.5 @md:px-5 [&:has(+:empty)]:border-b-0">
        {/* the text takes the room beside the action: with a long text the button fell under it, on the left */}
        <div className="min-w-0 flex-1 basis-56"><h3 className="text-[14px] font-semibold @xl:text-[15px]">{title}</h3>{desc && <p className="mt-0.5 text-xs text-muted @xl:text-[12.5px]">{desc}</p>}</div>
        {action}
      </div>
    )}
    <div className="divide-y divide-line">{children}</div>
  </section>
);

// A page of settings. On a wide screen its cards stand in two columns (Cols > Col), each with its own height; below that
// they follow one another. A column alone takes the whole width.
export const Page = ({ children }) => <div className="flex flex-col gap-4 @[1240px]:gap-5">{children}</div>;
export const Cols = ({ children }) => <div className="flex flex-col gap-4 @[1240px]:grid @[1240px]:grid-cols-2 @[1240px]:items-start @[1240px]:gap-5">{children}</div>;
export const Col = ({ children }) => <div className="@container min-w-0 only:col-span-2"><div className="flex flex-col gap-4 @[1240px]:gap-5">{children}</div></div>;

// tight: a small control (switch) on the right, the text takes the rest of the row at every width.
// Layout follows the width of the settings column (container query), not the window: a narrow app window
// with the sidebar open stacks label and control instead of squeezing the text into a thin column.
const InRow = createContext(false); // the control column of a row: a button group fills it, so all controls line up
export const Row = ({ label, desc, children, stack, tight }) => (
  <div className={`flex gap-3 px-4 py-3.5 @md:px-5 ${stack ? "flex-col" : tight ? "items-center justify-between" : "flex-col @xl:flex-row @xl:items-center @xl:justify-between"}`}>
    <div className={`min-w-0 ${tight ? "flex-1" : stack ? "" : "@xl:max-w-[48%]"}`}><div className="text-[13px] font-medium @xl:text-[14px]">{label}</div>{desc && <div className="mt-0.5 text-xs leading-snug text-muted @xl:text-[12.5px]">{desc}</div>}</div>
    <div className={stack ? "min-w-0" : tight ? "shrink-0" : "min-w-0 @xl:w-[280px] @xl:shrink-0 @2xl:w-[320px]"}><RowName.Provider value={typeof label === "string" ? label : ""}><InRow.Provider value={!stack && !tight}>{children}</InRow.Provider></RowName.Provider></div>
  </div>
);

// One choice out of a few, always on one line. When the words do not fit the place (a narrow column, a phone, a
// language with longer words) the same choices are shown as a list instead of breaking into a second line.
export function Segmented({ value, options, onChange, disabled, label }) {
  const fill = useContext(InRow);
  const box = useRef(null), strip = useRef(null);
  const [fits, setFits] = useState(true);
  useLayoutEffect(() => {
    const measure = () => {
      if (box.current?.clientWidth && strip.current) setFits(Math.max(strip.current.scrollWidth, strip.current.offsetWidth) <= box.current.clientWidth + 1);
    };
    measure();
    const seen = new ResizeObserver(measure);
    seen.observe(box.current);
    seen.observe(strip.current);
    return () => seen.disconnect();
  }, [options.map((o) => o.label).join("|")]);
  return (
    <div ref={box} className={`relative w-full min-w-0 ${fits ? "" : "overflow-hidden"}`}>
      <div ref={strip} role="group" aria-label={label} aria-hidden={!fits}
        className={`rounded-xl bg-hover p-1 ${fill ? "flex w-full" : "inline-flex w-max"} ${fits ? "" : "pointer-events-none invisible absolute start-0 top-0"}`}>
        {options.map((o) => (
          <button key={o.id} type="button" onClick={() => value !== o.id && onChange(o.id)} aria-pressed={value === o.id} disabled={disabled} tabIndex={fits ? undefined : -1}
            className={`flex items-center justify-center gap-1.5 whitespace-nowrap rounded-lg py-1.5 text-[13px] transition ${fill ? "flex-auto px-2" : "px-3"} ${value === o.id ? "bg-elev font-medium shadow-sm" : "text-muted hover:text-fg"}`}>
            {o.icon && <o.icon size={14} />}{o.label}{o.extra}
          </button>
        ))}
      </div>
      {!fits && <Select value={value} onChange={onChange} disabled={disabled} ariaLabel={label} className="w-full"
        options={options.map((o) => ({ value: o.id, label: o.label, icon: o.icon ? <o.icon size={14} /> : undefined }))} />}
    </div>
  );
}

export function SliderRow({ label, desc, onCommit, ...range }) {
  return (
    <Row label={label} desc={desc}>
      <RangeField {...range} onCommit={(v) => v != null && onCommit(v)} />
    </Row>
  );
}

// All models of all usable providers as grouped Select options.
// vision=true: vision-capable models are listed first and the others are marked "No vision".
// noAgents: without the subscription programs (a helper job reaches them without pictures and without the app's tools).
export function useModelOptions(vision = false, cloudOnly = false, noAgents = false) {
  const models = useStore((s) => s.models);
  const t = useT();
  return useMemo(() => Object.entries(models).filter(([, p]) => (!cloudOnly || !p.local) && (!noAgents || !p.subscription)).sort(([, a], [, b]) => b.local - a.local).flatMap(([pid, p]) => {
    const list = p.models.map((m) => ({
      value: `${pid}:${m.id}`, label: m.id, group: `${p.name} · ${p.local ? t("local") : p.subscription ? t("subscription") : t("cloud")}`,
      badge: m.context ? formatTokens(m.context) : undefined,
      icons: <CapIcons m={m} />, keywords: capsHint(t, m),
      hint: [m.down && `⚠ ${t(`cd_${m.down}`)}`, !m.down && m.first_ms >= 15000 && `⚠ ${t("model_slow", { s: Math.round(m.first_ms / 1000) })}`, vision && m.vision === false && `⚠ ${t("cap_no_vision")}`, m.size && `${(m.size / 1e9).toFixed(1)} GB`].filter(Boolean).join(" · ") || undefined,
      rank: vision ? (m.vision ? 0 : m.vision == null ? 1 : 2) : 0,
    }));
    return vision ? list.sort((a, b) => a.rank - b.rank) : list;
  }), [models, vision, cloudOnly, noAgents]);
}

export function ModelSelect({ value, onChange, allowEmpty, vision, cloudOnly, noAgents, emptyLabel, without }) {
  const t = useT();
  const listed = useModelOptions(vision, cloudOnly, noAgents);
  const options = without ? listed.filter((o) => o.value === value || !without.includes(o.value)) : listed;
  const opts = allowEmpty ? [{ value: "", label: `— ${emptyLabel || t("none")} —` }, ...options] : options;
  return <Select value={value || ""} onChange={onChange} options={opts} searchable placeholder={t("select_model")} />;
}

// A form that waits for its Save button: the page header says so instead of "all changes saved"
export function useDraft(dirty) {
  useEffect(() => {
    if (!dirty) return undefined;
    const add = (n) => useStore.setState((s) => ({ drafts: Math.max(0, (s.drafts || 0) + n) }));
    add(1);
    return () => add(-1);
  }, [!!dirty]);
}

export function SecretField({ name, label, desc, placeholder }) {
  const t = useT();
  const has = useStore((s) => !!s.settings?.secrets?.[name]);
  const [v, setV] = useState("");
  useDraft(!!v);
  const st = useStore.getState();
  const save = async () => { if (!v) return; await st.setSecret(name, v); setV(""); st.notify(t("saved"), "ok"); };
  return (
    <Row label={label} desc={desc}>
      <div className="flex gap-2">
        <input type="password" autoComplete="off" value={v} onChange={(e) => setV(e.target.value)} onKeyDown={(e) => e.key === "Enter" && save()}
          placeholder={has ? "•••••••• " + t("key_saved") : placeholder} className={`${inputCls} font-mono ${v ? "!border-warn" : ""}`} />
        {v ? <Button variant="primary" onClick={save}><Save size={14} /></Button>
          : has && <Button onClick={() => st.setSecret(name, null).then(() => st.notify(t("key_removed"), "ok"))}><X size={14} /></Button>}
      </div>
    </Row>
  );
}

export function TextSetting({ section, field, label, desc, placeholder }) {
  const saved = useStore((x) => x.settings?.[section]?.[field] || "");
  const [v, setV] = useState(saved);
  const st = useStore.getState();
  const dirty = v !== saved;
  useDraft(dirty);
  const save = () => st.updateSettings({ [section]: { [field]: v.trim() } });
  return (
    <Row label={label} desc={desc}>
      <div className="flex gap-2">
        <input value={v} onChange={(e) => setV(e.target.value)} placeholder={placeholder} className={`${inputCls} font-mono ${dirty ? "!border-warn" : ""}`}
          onKeyDown={(e) => e.key === "Enter" && dirty && save()} />
        {dirty && <Button variant="primary" onClick={save}><Save size={14} /></Button>}
      </div>
    </Row>
  );
}

// Settings few people touch: one closed line at the end of a card (or a card of its own), opened with a click
export function Advanced({ title, desc, children, open: start = false }) {
  const t = useT();
  const [open, setOpen] = useState(start);
  return (
    <div>
      <button type="button" onClick={() => setOpen(!open)} aria-expanded={open}
        className="flex w-full items-center gap-2 px-4 py-3 text-start hover:bg-hover/60 @md:px-5">
        <SlidersHorizontal size={14} className="shrink-0 text-subtle" />
        <span className="min-w-0 flex-1"><span className="block text-[13px] font-medium">{title || t("set_advanced")}</span>
          {desc && <span className="block text-xs leading-snug text-muted">{desc}</span>}</span>
        <ChevronDown size={15} className={`shrink-0 text-subtle transition ${open ? "rotate-180" : ""}`} />
      </button>
      {open && <div className="fade-in divide-y divide-line border-t border-line">{children}</div>}
    </div>
  );
}
