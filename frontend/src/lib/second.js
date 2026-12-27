import { useEffect, useReducer } from "react";

// Whole seconds since `since` (ms), one step at a time. An interval of its own drifts against the clock and starts anew
// with every remount: the counter stood still for a moment and then skipped a second (the user, 2026-12-25). Here the
// next change is asked for at the moment the second is really full.
export function useSeconds(since, on = true) {
  const [, tick] = useReducer((n) => n + 1, 0);
  useEffect(() => {
    if (!on || !since) return undefined;
    let id;
    const next = () => { id = setTimeout(() => { tick(); next(); }, 1000 - ((((Date.now() - since) % 1000) + 1000) % 1000) + 5); };
    next();
    return () => clearTimeout(id);
  }, [since, on]);
  return Math.max(0, Math.floor((Date.now() - (since || Date.now())) / 1000));
}
