// The terminal window was closed and the app goes on in the background (or came back into a window). The page stays as it
// is: what is open, typed or scrolled does not change. Requests made in the few seconds between the two processes wait
// here and go out when the app answers.
let gate = null, open = null;

export const moving = () => gate;

// late(): it takes longer than a blink, done(ok, changed): the app answers again (another process when changed), or a
// minute has passed. ended: the user switched it off; nothing is held back, only the return is looked for.
export function waitForApp({ boot, ended, late, done }) {
  if (!ended) gate = new Promise((r) => { open = r; });
  const release = () => { open?.(); gate = open = null; };
  const began = Date.now();
  let told = false, over = false;
  const look = async () => {
    let now = "";
    try {
      const r = await fetch("/api/health", { cache: "no-store" });
      if (r.ok) now = (await r.json()).boot || "";
    } catch { /* between the two */ }
    if (now && !(ended && now === boot)) {
      release();
      dispatchEvent(new Event("online")); // the event socket connects at once
      if (!over) done(true, now !== boot);
      return;
    }
    if (!told && Date.now() - began > 1200) { told = true; late?.(); }
    if (!ended && !over && Date.now() - began > 60000) { over = true; release(); done(false, true); return; }
    setTimeout(look, ended ? 2000 : 400);
  };
  look();
}
