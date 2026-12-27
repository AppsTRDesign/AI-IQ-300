import { useStore, useT } from "../../lib/store";
import { formatPercent, formatTokens } from "../../lib/fileTypes";
import { Card, Page, SliderRow } from "./parts";

// The chosen model's window as one bar: what is in it now and where older messages begin to be summarized.
function WindowBar({ ctx, keep }) {
  const t = useT();
  const max = ctx.current || ctx.max, at = ctx.compress_at || 0, used = Math.min(ctx.used || 0, max);
  const share = (n) => `${Math.max(0, Math.min(100, (n / max) * 100))}%`;
  const facts = [["bg-accent", "ctx2_used", used], ["bg-warn", "ctx2_starts", at], ["bg-active", "ctx2_window", max]].filter(([, , n]) => n > 0);
  return (
    <div className="space-y-3.5 px-4 py-4 @md:px-5">
      {at > 0 && <p className="text-[13px] leading-relaxed">{t("ctx2_sentence", { at: formatTokens(at), n: keep })}</p>}
      <div className="relative h-2.5 rounded-full bg-hover" role="img" aria-label={facts.map(([, k, n]) => `${t(k)} ${formatTokens(n)}`).join(", ")}>
        <div className="absolute inset-y-0 start-0 rounded-full bg-accent" style={{ width: share(used), minWidth: used ? 6 : 0 }} />
        {at > 0 && <div className="absolute -inset-y-1 w-[3px] rounded-full bg-warn" style={{ insetInlineStart: share(at) }} />}
      </div>
      <dl className="flex flex-wrap gap-x-6 gap-y-1.5 text-[12.5px]">
        {facts.map(([dot, k, n]) => (
          <div key={k} className="flex items-center gap-2"><span className={`h-2 w-2 shrink-0 rounded-full ${dot}`} /><dt className="text-muted">{t(k)}</dt><dd className="font-semibold tabular-nums">{formatTokens(n)}</dd></div>
        ))}
      </dl>
    </div>
  );
}

// Settings page: Context. The chosen model's window as a picture, then the few settings that move the mark in it.
export default function Context() {
  const t = useT();
  const c = useStore((x) => x.settings.context);
  const ctx = useStore((x) => x.context);
  const st = useStore.getState();
  const save = (patch) => st.updateSettings({ context: patch }).then(() => st.loadContext()).catch(() => {});
  const keep = c.keep_recent ?? 6;
  const wanted = ctx?.adjustable ? c.num_ctx?.[ctx.model] : 0;
  return (
    <Page>
      {ctx?.max > 0 && (
        <Card title={t("context_window")} desc={ctx.model.split(":").slice(1).join(":")}>
          <WindowBar ctx={ctx} keep={keep} />
          {ctx.adjustable && <SliderRow label={t("context_size")} desc={wanted > ctx.current ? t("ctx_ram_cut", { n: formatTokens(ctx.current), want: formatTokens(wanted) }) : t("context_size_hint")}
            value={ctx.current} min={2048} max={ctx.max} log format={formatTokens}
            onCommit={(v) => st.setModelContext(ctx.model, v).then(() => st.loadContext()).catch(() => {})} />}
        </Card>
      )}
      <Card title={t("context_compress")}>
        <SliderRow label={t("compress_threshold")} desc={t("compress_threshold_desc")}
          value={c.compress_threshold} min={40} max={95} format={formatPercent} onCommit={(v) => save({ compress_threshold: v })} />
        <SliderRow label={t("keep_recent")} desc={t("keep_recent_desc")} value={keep} min={0} max={20} onCommit={(v) => save({ keep_recent: v })} />
      </Card>
    </Page>
  );
}
