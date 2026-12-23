import { useStore, useT } from "../../lib/store";
import { formatPercent, formatTokens } from "../../lib/fileTypes";
import RangeField from "../RangeField";
import { Advanced, Card, Col, Cols, Row, SliderRow } from "./parts";

const Size = ({ children }) => <span className="font-mono text-[13px]">{children}</span>;

// Settings page: Context. What the chosen model holds first, then when older messages are shortened.
export default function Context() {
  const t = useT();
  const c = useStore((x) => x.settings.context);
  const ctx = useStore((x) => x.context);
  const st = useStore.getState();
  const save = (patch) => st.updateSettings({ context: patch }).then(() => st.loadContext()).catch(() => {});
  const soft = c.soft_request_tokens || 96000, hard = c.max_request_tokens || 0;
  const wanted = ctx?.adjustable ? c.num_ctx?.[ctx.model] : 0;
  return (
    <Cols>
      {ctx?.max > 0 && (
        <Col><Card title={t("context_window")} desc={ctx.model.split(":").slice(1).join(":")}>
          {ctx.adjustable
            ? <SliderRow label={t("context_size")} desc={wanted > ctx.current ? t("ctx_ram_cut", { n: formatTokens(ctx.current), want: formatTokens(wanted) }) : t("context_size_hint")}
              value={ctx.current} min={2048} max={ctx.max} log format={formatTokens}
              onCommit={(v) => st.setModelContext(ctx.model, v).then(() => st.loadContext()).catch(() => {})} />
            : <Row tight label={t("context_size")} desc={t("context_cloud_desc")}><Size>{formatTokens(ctx.current)}</Size></Row>}
          {ctx.compress_at > 0 && <Row tight label={t("ctx_shortens_at")} desc={t("ctx_shortens_at_desc")}><Size>{formatTokens(ctx.compress_at)}</Size></Row>}
        </Card></Col>
      )}
      <Col><Card title={t("context_compress")} desc={t("context_compress_desc")}>
        <SliderRow label={t("compress_threshold")} desc={t("compress_threshold_desc")} value={c.compress_threshold}
          min={40} max={95} format={formatPercent} onCommit={(v) => save({ compress_threshold: v })} />
        <Advanced>
          <SliderRow label={t("keep_recent")} desc={t("keep_recent_desc")} value={c.keep_recent ?? 6}
            min={0} max={20} onCommit={(v) => save({ keep_recent: v })} />
          {/* the target never lies above the limit: moving one past the other takes the other along */}
          <SliderRow label={t("soft_request_tokens")} desc={t("soft_request_tokens_desc")} value={soft}
            min={8000} max={1000000} log format={formatTokens} onCommit={(v) => save({ soft_request_tokens: v, ...(hard && v > hard ? { max_request_tokens: v } : {}) })} />
          <Row label={t("max_request_tokens")} desc={t("max_request_tokens_desc")}>
            <RangeField value={hard || null} min={16000} max={2000000} log format={formatTokens} auto={t("budget_unlimited")} autoAt={2000000}
              onCommit={(v) => save({ max_request_tokens: v || 0, ...(v && v < soft ? { soft_request_tokens: v } : {}) })} />
          </Row>
        </Advanced>
      </Card></Col>
    </Cols>
  );
}
