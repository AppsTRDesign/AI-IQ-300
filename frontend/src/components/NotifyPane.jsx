import { useEffect, useRef, useState } from "react";
import { ChevronDown, Loader2, MessageSquare, Monitor, Save, Send, Smartphone, X } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { checkPush, disablePush, enablePush, notifyState, pushOn } from "../lib/notify";
import { notifyError } from "../lib/errors";
import { Button, Toggle, inputCls } from "./ui";
import Select from "./Select";
import { Advanced, Card, Col, Cols, Row, SecretField, Segmented, useDraft } from "./settings/parts";

// Settings > Notifications (backend/app/notifier.py, notify_api.py): where messages go, what sends one, and the
// keep-awake rule of automations. A channel that is not set up yet shows as off: its switch opens its fields.

// One channel: its switch and test in a line, its fields under it
function Channel({ icon: Icon, name, desc, on, ready, busy = null, onFlip, onSetup, onTest, testing, children }) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const flip = async (v) => {
    if (ready || !v) return onFlip(v);
    if (!(await onSetup?.())) setOpen(true); // not set up yet: its fields
  };
  const text = (
    <span className="min-w-0 flex-1"><span className="block text-[13px] font-medium">{name}</span>
      {desc && <span className="block text-xs leading-snug text-muted">{desc}</span>}</span>
  );
  return (
    <div>
      <div className="flex items-center gap-2 px-4 py-3 @md:gap-3 @md:px-5">
        {children ? (
          <button type="button" aria-expanded={open} onClick={() => setOpen(!open)} className="flex min-w-0 flex-1 items-center gap-3 text-start">
            <Icon size={16} className="shrink-0 text-muted" />{text}
            <ChevronDown size={15} className={`shrink-0 text-subtle transition ${open ? "rotate-180" : ""}`} />
          </button>
        ) : <div className="flex min-w-0 flex-1 items-center gap-3"><Icon size={16} className="shrink-0 text-muted" />{text}</div>}
        {ready && on && <Button className="!px-2.5 !py-1 text-xs" onClick={onTest} disabled={!!testing}>{testing === true ? <Loader2 size={13} className="animate-spin" /> : <Send size={13} />}{t("nt_test")}</Button>}
        {ready || !children || onSetup ? <Toggle checked={busy ?? (on && ready)} disabled={busy !== null} onChange={flip} label={name} />
          : <Button className="!px-2.5 !py-1 text-xs" onClick={() => setOpen(true)}>{t("mcps_net_setup")}</Button>}
      </div>
      {open && children && <div className="fade-in divide-y divide-line border-t border-line bg-bg/40 @md:ps-7">{children}</div>}
    </div>
  );
}

// A text of these settings: the save button shows while it differs from what is saved
function TextField({ value, onSave, placeholder, children }) {
  const [v, setV] = useState(value);
  const last = useRef({ v, value });
  useEffect(() => { if (last.current.v === last.current.value) setV(value); }, [value]);
  useEffect(() => { last.current = { v, value }; });
  const dirty = v.trim() !== value;
  useDraft(dirty);
  return (
    <div className="flex gap-2">
      <input className={`${inputCls} ${dirty ? "!border-warn" : ""}`} value={v} onChange={(e) => setV(e.target.value)} placeholder={placeholder}
        onKeyDown={(e) => e.key === "Enter" && dirty && onSave(v.trim())} />
      {dirty && <Button variant="primary" onClick={() => onSave(v.trim())}><Save size={14} /></Button>}
      {children}
    </div>
  );
}

export default function NotifyPane() {
  const t = useT();
  const { notify, persist } = useStore.getState();
  const settings = useStore((s) => s.settings); // a new object whenever anything was saved, in any window
  const running = useStore((s) => Object.values(s.wfLive).filter((r) => r.status === "running").length);
  const [d, setD] = useState(null);
  const [here, setHere] = useState(pushOn() ? "?" : ""); // this browser's id in the device list, "" = off
  const [testing, setTesting] = useState("");
  const [turning, setTurning] = useState(null); // this browser is being added (true) or taken off (false)
  const [chats, setChats] = useState(null);
  const [draft, setDraft] = useState(null); // the SMS form while it is being changed
  useDraft(!!draft);
  const cur = useRef(null), pending = useRef(0), queue = useRef(Promise.resolve());
  const show = (x) => { cur.current = x; setD(x); };
  const load = () => api.get("/api/notify").then((r) => { if (!pending.current) show(r); })
    .catch((e) => !cur.current && notify(t("nt_load_failed"), "error", e.message));
  useEffect(() => { load(); checkPush().then(setHere); }, [settings, running]);
  if (!d) return <div className="grid h-40 place-items-center"><Loader2 size={18} className="animate-spin text-accent" /></div>;

  // Shown at once, saved one after another (persist reports a failure itself, then what is really saved shows again)
  const save = async (patch, now) => {
    if (now) show({ ...cur.current, ...now });
    pending.current += 1;
    const turn = queue.current.then(() => persist(() => api.put("/api/notify", patch)));
    queue.current = turn.catch(() => {});
    try {
      const r = await turn;
      pending.current -= 1;
      if (!pending.current) show(r);
      return r;
    } catch { pending.current -= 1; load(); return null; }
  };
  const flip = (key, id, v) => {
    const list = (cur.current[key] || []).filter((x) => x !== id);
    if (v) list.push(id);
    return save({ [key]: list }, { [key]: list });
  };
  const test = async (channel) => {
    setTesting(channel);
    try {
      const r = await api.post("/api/notify/test", { channel });
      r.result === "ok" ? notify(t("nt_test_ok"), "ok") : notify(t("nt_test_failed"), "error", notifyError(t, r.result));
    } catch (e) { notify(t("nt_test_failed"), "error", notifyError(t, e.message)); }
    setTesting("");
  };
  const channel = (id) => ({ on: d.channels.includes(id), ready: d.ready[id], onFlip: (v) => flip("channels", id, v),
    onTest: () => test(id), testing: testing === id || (testing ? "other" : false) });

  const ns = notifyState();
  const blocked = ["insecure", "unsupported", "denied"].includes(ns);
  const thisDevice = async (v) => {
    setTurning(v); // a new browser profile can take half a minute to sign up at its push service: shown as asked for, meanwhile
    try {
      if (v) await enablePush(api); else await disablePush(api);
      setHere(await checkPush());
      // the switch above follows its devices: on with the first one, off with the last one
      if (v !== cur.current.channels.includes("push") && (v || !others.length)) await flip("channels", "push", v);
      await load();
      return true;
    } catch (e) { notify(t("nt_push_failed"), "error", ["insecure", "unsupported", "denied", "ask"].includes(e.message) ? t(`nt_state_${e.message}`) : e.message); return false; }
    finally { setTurning(null); }
  };
  const others = d.push_list.filter((x) => x.id !== here);
  const pushes = d.channels.includes("push"); // switched off: nothing goes to any device, so none of them shows as on

  const sms = { provider: "", to: "", from: "", base: "", key: "", secret: "", ...d.sms, ...draft };
  const prov = d.providers[sms.provider];
  const moved = sms.provider !== d.sms.provider; // the saved keys belong to the provider chosen before
  const setSms = (x) => setDraft({ ...draft, ...x });
  const saveSms = async () => {
    const { key, secret, ...rest } = sms;
    const secrets = {};
    if (key.trim() || moved) secrets.notify_sms_key = key.trim();
    if (secret.trim() || moved) secrets.notify_sms_secret = secret.trim();
    if (await save({ sms: rest, secrets })) setDraft(null);
  };
  const smsInput = (field, extra = {}) => <input className={inputCls} value={sms[field] || ""} onChange={(e) => setSms({ [field]: e.target.value })} {...extra} />;
  const smsSecret = (field, name) => smsInput(field, { type: "password", autoComplete: "off", placeholder: d.saved[name] && !moved ? `•••••••• ${t("key_saved")}` : "" });
  const awake = d.keep_awake;

  return (
    <Cols>
      <Col><Card title={t("nt_where")}>
        <Channel icon={Monitor} name={t("nt_desktop")} desc={d.ready.desktop ? "" : t("nt_desktop_missing")} {...channel("desktop")} />
        <Channel icon={Smartphone} name={t("nt_push")} desc={d.push_list.length ? t(pushes ? "nt_push_n" : "nt_push_off", { n: d.push_list.length }) : t("nt_push_none")}
          {...channel("push")} busy={turning} onSetup={() => !blocked && thisDevice(true)}>
          <Row tight label={t("nt_push_here")} desc={blocked ? t(`nt_state_${ns}`) : ""}>
            <Toggle checked={turning ?? (pushes && !!here)} disabled={turning !== null || (blocked && !here)} onChange={thisDevice} label={t("nt_push_here")} />
          </Row>
          {others.map((x) => (
            <Row key={x.id} tight label={x.label || t("nt_device")} desc={x.added ? new Date(x.added * 1000).toLocaleDateString(document.documentElement.lang || []) : ""}>
              <Button className="!px-2.5 !py-1 text-xs" onClick={() => persist(() => api.del(`/api/notify/push/devices/${x.id}`)).then(load).catch(() => {})}><X size={13} /> {t("remove")}</Button>
            </Row>
          ))}
        </Channel>
        <Channel icon={MessageSquare} name="Discord" desc={d.ready.discord ? "" : t("nt_not_set")} {...channel("discord")}>
          <SecretField name="notify_discord_webhook" label={t("nt_discord_url")} desc={t("nt_discord_desc")} placeholder="https://discord.com/api/webhooks/..." />
        </Channel>
        <Channel icon={Send} name="Telegram" desc={d.ready.telegram ? "" : t("nt_not_set")} {...channel("telegram")}>
          <SecretField name="notify_telegram_token" label={t("nt_telegram_token")} desc={t("nt_telegram_desc")} placeholder="123456:ABC..." />
          <Row label={t("nt_telegram_chat")} desc={t("nt_telegram_chat_desc")}>
            <TextField value={d.telegram.chat_id || ""} onSave={(v) => save({ telegram: { chat_id: v } })} placeholder="123456789">
              <Button className="shrink-0" disabled={!d.saved.notify_telegram_token}
                onClick={() => api.get("/api/notify/telegram/chats").then((r) => setChats(r.chats)).catch((e) => notify(t("nt_telegram_find_failed"), "error", notifyError(t, e.message)))}>{t("nt_telegram_find")}</Button>
            </TextField>
            {chats && (chats.length ? (
              <div className="mt-2 flex flex-wrap gap-1.5">
                {chats.map((c) => <button key={c.id} onClick={() => save({ telegram: { chat_id: c.id } }).then((r) => r && setChats(null))} className="rounded-lg bg-hover px-2 py-1 text-[12px] hover:bg-active">{c.name || c.id}</button>)}
              </div>
            ) : <div className="mt-2 text-[12px] text-muted">{t("nt_telegram_none")}</div>)}
          </Row>
        </Channel>
        <Channel icon={Smartphone} name="SMS" desc={d.ready.sms ? d.providers[d.sms.provider]?.name : t("nt_not_set")} {...channel("sms")}>
          <Row label={t("nt_sms_provider")} desc={t("nt_sms_desc")}>
            <Select value={sms.provider} onChange={(v) => setSms({ provider: v, key: "", secret: "", from: "", base: "" })} placeholder={t("nt_sms_choose")}
              options={Object.entries(d.providers).map(([id, p]) => ({ value: id, label: p.name, group: t(p.region === "tr" ? "nt_sms_tr" : "nt_sms_global") }))} />
          </Row>
          {prov && <Row label={t(`nt_f_${prov.key}`)}>{smsSecret("key", "notify_sms_key")}</Row>}
          {prov?.secret && <Row label={t(`nt_f_${prov.secret}`)}>{smsSecret("secret", "notify_sms_secret")}</Row>}
          {prov && <Row label={t(`nt_f_${prov.from}`)}>{smsInput("from")}</Row>}
          {prov?.base && <Row label={t(`nt_f_${prov.base}`)}>{smsInput("base")}</Row>}
          {prov && <Row label={t("nt_sms_to")} desc={t("nt_sms_to_desc")}>{smsInput("to", { placeholder: "+90 5xx xxx xx xx" })}</Row>}
          {(prov || draft) && (
            <div className="flex justify-end gap-2 px-4 py-3 @md:px-5">
              {draft && <Button onClick={() => setDraft(null)}>{t("cancel")}</Button>}
              <Button variant="primary" disabled={!draft} onClick={saveSms}><Save size={14} /> {t("save")}</Button>
            </div>
          )}
        </Channel>
      </Card></Col>

      <Col>
      <Card title={t("nt_events")} desc={t("nt_events_desc")}>
        {d.all_events.map((ev) => (
          <Row key={ev} tight label={t(`nt_ev_${ev}`)}><Toggle checked={d.events.includes(ev)} onChange={(v) => flip("events", ev, v)} label={t(`nt_ev_${ev}`)} /></Row>
        ))}
      </Card>

      <Card title={t("nt_awake")} desc={t("nt_awake_desc")}>
        <div className="flex flex-wrap items-center gap-x-3 gap-y-2 px-4 py-3 @md:px-5">
          <Segmented value={awake.mode} onChange={(v) => save({ keep_awake: v }, { keep_awake: { ...awake, mode: v } })}
            options={["off", "runs", "timed"].map((id) => ({ id, label: t(`nt_awake_${id}`) }))} />
          <span className={`text-[12px] ${awake.active ? "text-ok" : "text-muted"}`}>
            {!awake.active ? (awake.method ? t("nt_awake_failed") : "") : awake.reasons.every((r) => r === "remote") || awake.mode === "off" ? t("nt_awake_remote") : t("nt_awake_active")}
          </span>
        </div>
      </Card>

      <Card>
        <Advanced title={t("nt_in_title")} desc={t("nt_in_desc")}>
          <SecretField name="notify_discord_bot_token" label={t("nt_in_discord_bot")} desc={t("nt_in_discord_bot_desc")} placeholder="MTA..." />
          <SecretField name="notify_whatsapp_token" label={t("nt_in_wa_token")} desc={t("nt_in_wa_desc")} placeholder="EAAG..." />
          <Row label={t("nt_in_wa_phone")}>
            <TextField value={d.whatsapp.phone_id || ""} onSave={(v) => save({ whatsapp: { phone_id: v } })} placeholder="1234567890" />
          </Row>
        </Advanced>
      </Card>
      </Col>
    </Cols>
  );
}
