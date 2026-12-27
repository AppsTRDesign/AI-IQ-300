import { useCallback, useState } from "react";

// What the reader opened or closed stays so when the running task's view is replaced by the finished message: the step
// list, the to-do list and the files card were built anew and closed again at the task's end (finding 1334). Keyed by
// something both views share (the first step's id, the first to-do); only a choice the reader made is kept.
const OPEN = new Map();

export function useKeptOpen(key, initial) {
  const [open, set] = useState(() => (key && OPEN.has(key) ? OPEN.get(key) : initial));
  const setOpen = useCallback((v) => set((o) => {
    const n = typeof v === "function" ? v(o) : v;
    if (key) OPEN.set(key, n);
    return n;
  }), [key]);
  return [open, setOpen];
}
