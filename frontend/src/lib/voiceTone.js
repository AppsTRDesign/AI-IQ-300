// What a voice panel outside Settings > Voices shows: the tone of Settings > Voices until the user moves a slider here
// (an untouched slider said 1.00x while the saved speed was read), and which voice stood in for the chosen one.
const KEYS = ["rate", "pitch", "emotion"];
const START = { rate: 1, pitch: 0, emotion: 0.5 };

export const toneOf = (settings) => Object.fromEntries(KEYS.map((k) => [k, settings?.voice?.[k] ?? START[k]]));
// The value with the saved tone filled in, and back: what equals the saved tone is left out, so it keeps following it
export const withTone = (value, settings) => {
  const base = toneOf(settings);
  return { ...base, ...Object.fromEntries(Object.entries(value || {}).filter(([k, v]) => !(k in base) || v != null)) };
};
export const ownTone = (value, settings) => {
  const base = toneOf(settings);
  return Object.fromEntries(Object.entries(value || {}).filter(([k, v]) => v !== undefined && !(k in base && v === base[k])));
};

// [{from, to, why: "off" | "failed"}] from the server -> one sentence each, with the voices' names
export function swapNotes(t, swaps, voices) {
  const name = (id) => voices?.find((v) => v.id === id)?.name || id;
  return (swaps || []).map((s) => t(s.why === "off" ? "voice_swap_off" : "voice_swap_failed", { from: name(s.from), to: name(s.to) }));
}
