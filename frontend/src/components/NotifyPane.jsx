import { useEffect, useState } from "react";
import { Bell, BellRing, Coffee, Inbox, Loader2, MessageSquare, Monitor, Send, Smartphone } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { disablePush, enablePush, notifyState, pushOn } from "../lib/notify";
import { notifyError } from "../lib/errors";
import { Button, Toggle, inputCls } from "./ui";
import Select from "./Select";

// Settings > Notifications (backend/app/notifier.py, notify_api.py): where automation messages go - the computer's
// own notification centre, Web Push to this and paired devices, Discord, Telegram, SMS - and the keep-awake rule of
// automations. Keys are written once and never shown back (only "saved").
function Section({ icon: Icon, title, desc, children }) {
  return (
    <section className="rounded-2xl border border-line bg-elev">
      <div className="border-b border-line px-4 py-3.5 @md:px-5">
        <h3 className="flex items-center gap-2 text-[14px] font-semibold"><Icon size={15} className="text-accent" />{title}</h3>
        {desc && <p className="mt-0.5 text-xs leading-snug text-muted">{desc}</p>}
      </div>
      <div className="divide-y divide-line">{children}</div>
    </section>
  );
}

const Line = ({ label, desc, children }) => (
  <div className="flex flex-col gap-2 px-4 py-3 @md:px-5 @xl:flex-row @xl:items-center @xl:justify-between">
    <div className="min-w-0 flex-1"><div className="text-[13px] font-medium">{label}</div>{desc && <div className="mt-0.5 text-xs leading-snug text-muted">{desc}</div>}</div>
    <div className="min-w-0 @xl:w-[340px] @xl:shrink-0">{children}</div>
  </div>
);

function SecretField({ name, saved, placeholder, onSave }) {
  const t = useT();
  const [v, setV] = useState("");
  return (
    <div className="flex gap-2">
      <input type="password" autoComplete="off" className={inputCls} value={v} onChange={(e) => setV(e.target.value)}
        placeholder={saved ? t("nt_saved_secret") : placeholder} />
      <Button disabled={!v.trim()} onClick={() => onSave({ [name]: v.trim() }).then(() => setV(""))}>{t("save")}</Button>
      {saved && <Button variant="danger" onClick={() => onSave({ [name]: "" })}>{t("delete")}</Button>}
    </div>
  );
}

export default function NotifyPane() {
  const t = useT();
  const notify = useStore((s) => s.notify);
  const [d, setD] = useState(null);
  const [testing, setTesting] = useState("");
  const [sms, setSms] = useState(null);
  const [chat, setChat] = useState("");
  const [chats, setChats] = useState(null);
  const [waPhone, setWaPhone] = useState("");
  const [push, setPush] = useState(pushOn());
  const load = () => api.get("/api/notify").then((r) => { setD(r); setSms(r.sms); setChat(r.telegram?.chat_id || ""); setWaPhone(r.whatsapp?.phone_id || ""); })
    .catch((e) => notify(t("nt_load_failed"), "error", e.message));
  useEffect(() => { load(); }, []);
  if (!d) return <div className="grid h-40 place-items-center"><Loader2 size={18} className="animate-spin text-accent" /></div>;

  const save = (patch) => api.put("/api/notify", patch).then((r) => { setD(r); return r; })
    .catch((e) => { notify(t("nt_save_failed"), "error", e.message); throw e; });
  const on = (list, id) => (list || []).includes(id);
  const flip = (key, id, v) => save({ [key]: v ? [...new Set([...(d[key] || []), id])] : (d[key] || []).filter((x) => x !== id) });
  const test = async (channel) => {
    setTesting(channel);
    try {
      const r = await api.post("/api/notify/test", { channel });
      r.result === "ok" ? notify(t("nt_test_ok"), "ok") : notify(t("nt_test_failed"), "error", notifyError(t, r.result));
    } catch (e) { notify(t("nt_test_failed"), "error", notifyError(t, e.message)); }
    setTesting("");
  };
  const TestBtn = ({ ch }) => (
    <Button onClick={() => test(ch)} disabled={!!testing}>{testing === ch ? <Loader2 size={13} className="animate-spin" /> : <Send size={13} />}{t("nt_test")}</Button>
  );
  const prov = d.providers[sms?.provider] || null;
  const provOpts = [{ value: "", label: t("nt_sms_choose") },
    ...Object.entries(d.providers).map(([id, p]) => ({ value: id, label: p.name, hint: p.region === "tr" ? t("nt_sms_tr") : t("nt_sms_global") }))];
  const ns = notifyState();
  const togglePush = async (v) => {
    try {
      if (v) await enablePush(api); else await disablePush(api);
      setPush(v); load();
    } catch (e) { notify(t("nt_push_failed"), "error", t(`nt_state_${e.message}`) || e.message); }
  };
  const awakeOpts = [{ id: "off", key: "nt_awake_off" }, { id: "runs", key: "nt_awake_runs" }, { id: "timed", key: "nt_awake_timed" }];

  return (
    <div className="space-y-4">
      <Section icon={Coffee} title={t("nt_awake")} desc={t("nt_awake_desc")}>
        <div className="flex flex-wrap items-center gap-2 px-4 py-3 @md:px-5">
          <div className="inline-flex flex-wrap rounded-xl bg-hover p-1">
            {awakeOpts.map((o) => (
              <button key={o.id} onClick={() => save({ keep_awake: o.id })}
                className={`rounded-lg px-3 py-1.5 text-[13px] transition ${d.keep_awake.mode === o.id ? "bg-elev font-medium shadow-sm" : "text-muted hover:text-fg"}`}>{t(o.key)}</button>
            ))}
          </div>
          <span className={`text-[12px] ${d.keep_awake.active ? "text-ok" : "text-muted"}`}>
            {d.keep_awake.active ? t("nt_awake_active", { method: d.keep_awake.method }) : t("nt_awake_idle")}
          </span>
        </div>
      </Section>

      <Section icon={Bell} title={t("nt_events")} desc={t("nt_events_desc")}>
        {d.all_events.map((ev) => (
          <Line key={ev} label={t(`nt_ev_${ev}`)}>
            <div className="flex justify-end"><Toggle checked={on(d.events, ev)} onChange={(v) => flip("events", ev, v)} /></div>
          </Line>
        ))}
      </Section>

      <Section icon={Monitor} title={t("nt_local")} desc={t("nt_local_desc")}>
        <Line label={t("nt_desktop")} desc={d.desktop ? t("nt_desktop_desc", { method: d.desktop }) : t("nt_desktop_missing")}>
          <div className="flex items-center justify-end gap-2"><TestBtn ch="desktop" /><Toggle checked={on(d.channels, "desktop")} onChange={(v) => flip("channels", "desktop", v)} /></div>
        </Line>
        <Line label={t("nt_push")} desc={t("nt_push_desc", { n: d.push_devices })}>
          <div className="flex items-center justify-end gap-2"><TestBtn ch="push" /><Toggle checked={on(d.channels, "push")} onChange={(v) => flip("channels", "push", v)} /></div>
        </Line>
        <Line label={t("nt_push_here")} desc={ns === "insecure" ? t("nt_state_insecure") : ns === "unsupported" ? t("nt_state_unsupported") : ns === "denied" ? t("nt_state_denied") : t("nt_push_here_desc")}>
          <div className="flex justify-end"><Toggle checked={push} disabled={ns === "insecure" || ns === "unsupported"} onChange={togglePush} /></div>
        </Line>
      </Section>

      <Section icon={MessageSquare} title="Discord" desc={t("nt_discord_desc")}>
        <Line label={t("nt_discord_url")}>
          <SecretField name="notify_discord_webhook" saved={d.saved.notify_discord_webhook} placeholder="https://discord.com/api/webhooks/..." onSave={(s) => save({ secrets: s })} />
        </Line>
        <Line label={t("nt_channel_on")}>
          <div className="flex items-center justify-end gap-2"><TestBtn ch="discord" /><Toggle checked={on(d.channels, "discord")} onChange={(v) => flip("channels", "discord", v)} /></div>
        </Line>
      </Section>

      <Section icon={Send} title="Telegram" desc={t("nt_telegram_desc")}>
        <Line label={t("nt_telegram_token")}>
          <SecretField name="notify_telegram_token" saved={d.saved.notify_telegram_token} placeholder="123456:ABC..." onSave={(s) => save({ secrets: s })} />
        </Line>
        <Line label={t("nt_telegram_chat")} desc={t("nt_telegram_chat_desc")}>
          <div className="flex gap-2">
            <input className={inputCls} value={chat} onChange={(e) => setChat(e.target.value)} placeholder="123456789" />
            <Button onClick={() => save({ telegram: { chat_id: chat } }).then(() => notify(t("saved"), "ok"))}>{t("save")}</Button>
            <Button onClick={() => api.get("/api/notify/telegram/chats").then((r) => setChats(r.chats)).catch((e) => notify(t("nt_telegram_find_failed"), "error", e.message))}>{t("nt_telegram_find")}</Button>
          </div>
          {chats && (chats.length ? (
            <div className="mt-2 flex flex-wrap gap-1.5">
              {chats.map((c) => <button key={c.id} onClick={() => setChat(c.id)} className="rounded-lg bg-hover px-2 py-1 text-[12px] hover:bg-active">{c.name || c.id} · {c.id}</button>)}
            </div>
          ) : <div className="mt-2 text-[12px] text-muted">{t("nt_telegram_none")}</div>)}
        </Line>
        <Line label={t("nt_channel_on")}>
          <div className="flex items-center justify-end gap-2"><TestBtn ch="telegram" /><Toggle checked={on(d.channels, "telegram")} onChange={(v) => flip("channels", "telegram", v)} /></div>
        </Line>
      </Section>

      <Section icon={Smartphone} title="SMS" desc={t("nt_sms_desc")}>
        <Line label={t("nt_sms_provider")}>
          <Select value={sms?.provider || ""} onChange={(v) => setSms({ ...sms, provider: v })} options={provOpts} />
        </Line>
        {prov && (<>
          <Line label={t(`nt_f_${prov.key}`)}>
            <SecretField name="notify_sms_key" saved={d.saved.notify_sms_key} placeholder={t(`nt_f_${prov.key}`)} onSave={(s) => save({ secrets: s })} />
          </Line>
          {prov.secret && (
            <Line label={t(`nt_f_${prov.secret}`)}>
              <SecretField name="notify_sms_secret" saved={d.saved.notify_sms_secret} placeholder={t(`nt_f_${prov.secret}`)} onSave={(s) => save({ secrets: s })} />
            </Line>
          )}
          <Line label={t(`nt_f_${prov.from}`)}><input className={inputCls} value={sms.from || ""} onChange={(e) => setSms({ ...sms, from: e.target.value })} /></Line>
          {prov.base && <Line label={t(`nt_f_${prov.base}`)}><input className={inputCls} value={sms.base || ""} onChange={(e) => setSms({ ...sms, base: e.target.value })} /></Line>}
          <Line label={t("nt_sms_to")} desc={t("nt_sms_to_desc")}>
            <input className={inputCls} value={sms.to || ""} onChange={(e) => setSms({ ...sms, to: e.target.value })} placeholder="+90 5xx xxx xx xx" />
          </Line>
        </>)}
        <div className="flex flex-wrap items-center justify-end gap-2 px-4 py-3 @md:px-5">
          <Button onClick={() => save({ sms }).then(() => notify(t("saved"), "ok"))}>{t("save")}</Button>
          <TestBtn ch="sms" />
          <span className="text-[12.5px] text-muted">{t("nt_channel_on")}</span>
          <Toggle checked={on(d.channels, "sms")} onChange={(v) => flip("channels", "sms", v)} />
        </div>
      </Section>

      {/* Incoming messages (2026-12-16): the same channels can start automations and answer the sender */}
      <Section icon={Inbox} title={t("nt_in_title")} desc={t("nt_in_desc")}>
        <Line label={t("nt_in_telegram")} desc={t("nt_in_telegram_desc")}><span /></Line>
        <Line label={t("nt_in_discord_bot")} desc={t("nt_in_discord_bot_desc")}>
          <SecretField name="notify_discord_bot_token" saved={d.saved.notify_discord_bot_token} placeholder="MTA..." onSave={(s) => save({ secrets: s })} />
        </Line>
        <Line label={t("nt_in_wa_token")} desc={t("nt_in_wa_desc")}>
          <SecretField name="notify_whatsapp_token" saved={d.saved.notify_whatsapp_token} placeholder="EAAG..." onSave={(s) => save({ secrets: s })} />
        </Line>
        <Line label={t("nt_in_wa_phone")}>
          <div className="flex gap-2">
            <input className={inputCls} value={waPhone} onChange={(e) => setWaPhone(e.target.value)} placeholder="1234567890" />
            <Button onClick={() => save({ whatsapp: { phone_id: waPhone } }).then(() => notify(t("saved"), "ok"))}>{t("save")}</Button>
          </div>
        </Line>
        <Line label="SMS" desc={t("nt_in_sms_desc")}><span /></Line>
      </Section>

      <p className="flex items-start gap-2 px-1 text-[12px] leading-snug text-muted"><BellRing size={14} className="mt-0.5 shrink-0" />{t("nt_footer")}</p>
    </div>
  );
}
