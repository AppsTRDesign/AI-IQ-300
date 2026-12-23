import { Component } from "react";
import { TriangleAlert } from "lucide-react";
import { useStore } from "../lib/store";

// A part that cannot be drawn says so in its own place; the rest of the app goes on (one bad link in an answer left the
// whole page white, also after a reload). on: when this value changes (more of the answer arrived), it is tried again.
export default class Broken extends Component {
  state = { error: null };

  static getDerivedStateFromError(error) { return { error }; }

  componentDidUpdate(prev) { if (this.state.error && prev.on !== this.props.on) this.setState({ error: null }); }

  render() {
    if (!this.state.error) return this.props.children;
    const { page, onClose } = this.props, t = useStore.getState().t;
    const again = () => this.setState({ error: null });
    const fresh = () => { try { sessionStorage.removeItem("aiiq_tab"); } catch { /* no storage */ } useStore.getState().newChat(); again(); };
    const button = "rounded-lg border border-line px-2.5 py-1 text-xs hover:bg-hover";
    return (
      <div className={page ? "grid h-full min-h-40 w-full place-items-center p-6" : onClose ? "fixed bottom-4 start-4 z-50 max-w-md" : "my-2"}>
        <div role="alert" className="rounded-xl border border-line bg-elev px-4 py-3 text-[13px] text-fg">
          <div className="flex items-center gap-2 font-medium"><TriangleAlert size={15} className="shrink-0 text-warn" />{t("broken_part")}</div>
          <div className="mt-1 break-words font-mono text-[11px] text-muted" dir="ltr">{String(this.state.error?.message || this.state.error).slice(0, 300)}</div>
          <div className="mt-2 flex flex-wrap gap-2">
            <button className={button} onClick={again}>{t("rc_retry")}</button>
            {page && <button className={button} onClick={fresh}>{t("new_chat")}</button>}
            {onClose && <button className={button} onClick={onClose}>{t("close")}</button>}
          </div>
        </div>
      </div>
    );
  }
}
