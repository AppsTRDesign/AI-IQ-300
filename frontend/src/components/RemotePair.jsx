import { useEffect, useState } from "react";
import { Loader2, Smartphone } from "lucide-react";
import { api } from "../lib/api";

// The page opened on a phone that is not paired yet (remote control). The language files are behind pairing, so the
// few words here carry their own Turkish / English.
const L = {
  tr: { title: "Bu cihazı eşleştirin", body: "Bilgisayarda AI IQ 300 > Ayarlar > Uzaktan kontrol > \"Telefon eşleştir\" ile çıkan QR kodu tarayın ya da kodu buraya yazın.",
    code: "Eşleştirme kodu", go: "Eşleştir", bad: "Kod yanlış ya da süresi dolmuş. Bilgisayarda yeni bir kod oluşturun.", pairing: "Eşleştiriliyor…" },
  en: { title: "Pair this device", body: "On the computer open AI IQ 300 > Settings > Remote control > \"Pair a phone\" and scan the QR code, or type the code here.",
    code: "Pairing code", go: "Pair", bad: "The code is wrong or expired. Make a new one on the computer.", pairing: "Pairing…" },
};

export default function RemotePair({ onPaired }) {
  const w = L[(navigator.language || "en").toLowerCase().startsWith("tr") ? "tr" : "en"];
  const [code, setCode] = useState(() => new URLSearchParams(location.search).get("pair") || "");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const send = async (c = code) => {
    if (!c.trim()) return;
    setBusy(true); setErr("");
    try {
      await api.post("/api/remote/pair", { code: c.trim() });
      history.replaceState(null, "", location.pathname); // the used code leaves the address bar
      onPaired();
    } catch { setErr(w.bad); } finally { setBusy(false); }
  };
  useEffect(() => { if (code) send(code); }, []);
  return (
    <div className="grid h-full place-items-center bg-bg p-6 text-fg">
      <div className="w-full max-w-sm rounded-2xl border border-line bg-elev p-6 text-center shadow-xl">
        <div className="mx-auto mb-3 grid h-12 w-12 place-items-center rounded-2xl bg-accent/10 text-accent"><Smartphone size={24} /></div>
        <h1 className="text-[17px] font-semibold">{w.title}</h1>
        <p className="mt-2 text-[13px] leading-relaxed text-muted">{w.body}</p>
        <form onSubmit={(e) => { e.preventDefault(); send(); }} className="mt-4 space-y-2">
          <input value={code} onChange={(e) => setCode(e.target.value.toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, 8))}
            aria-label={w.code} placeholder={w.code} autoCapitalize="characters" autoComplete="one-time-code"
            className="w-full rounded-xl border border-line bg-bg px-3 py-2.5 text-center font-mono text-[18px] tracking-[0.3em] outline-none focus:border-accent" />
          <button disabled={busy || code.length < 8} className="flex w-full items-center justify-center gap-2 rounded-xl bg-accent py-2.5 text-[14px] font-medium text-accent-fg disabled:opacity-40">
            {busy && <Loader2 size={15} className="animate-spin" />}{busy ? w.pairing : w.go}
          </button>
        </form>
        {err && <p className="mt-3 text-[12.5px] text-danger">{err}</p>}
      </div>
    </div>
  );
}
