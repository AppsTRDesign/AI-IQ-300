export type Money = { cents: number; currency: string };

const RX = /^(-?)(\d+)(?:\.(\d{1,2}))?\s+([A-Z]{3})$/;

export function parseMoney(text: string): Money {
  const m = RX.exec(String(text).trim());
  if (!m) throw new Error(`not a money amount: ${text}`);
  const cents = Number(m[2]) * 100 + Number((m[3] ?? '').padEnd(2, '0') || '0');
  return { cents: m[1] ? -cents : cents, currency: m[4] };
}

export function add(a: Money, b: Money): Money {
  if (a.currency !== b.currency) throw new Error('currency mismatch');
  return { cents: a.cents + b.cents, currency: a.currency };
}

export function format(m: Money): string {
  const abs = Math.abs(m.cents);
  const s = `${Math.floor(abs / 100)}.${String(abs % 100).padStart(2, '0')}`;
  return `${m.cents < 0 ? '-' : ''}${s} ${m.currency}`;
}

export function allocate(m: Money, ratios: number[]): Money[] {
  if (!ratios.length || ratios.some((r) => !(r > 0))) throw new Error('ratios must be positive');
  const total = ratios.reduce((s, r) => s + r, 0);
  const parts = ratios.map((r) => Math.floor((m.cents * r) / total));
  let left = m.cents - parts.reduce((s, p) => s + p, 0);
  for (let i = 0; left > 0; i++, left--) parts[i % parts.length] += 1;
  return parts.map((c) => ({ cents: c, currency: m.currency }));
}
