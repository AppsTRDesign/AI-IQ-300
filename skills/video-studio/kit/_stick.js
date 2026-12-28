// Hand-drawn stick figures: poses are angles from "straight down" (degrees, + = forwards), lines are redrawn 8 times a second so they live.
(() => {
  const C = CFG, svg = document.getElementById('st'), W = innerWidth, H = innerHeight, M = Math.min(W, H), tall = H > W * 1.3;
  const ink = C.ink, S = Math.sin, PI = Math.PI, R = PI / 180;
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  const w = (t, f, a, p = 0) => S((t * f + p) * 2 * PI) * a;
  const base = (t) => ({ y: w(t, .5, .5), t: 0, h: 0, a: [-14, -6], b: [14, 8], c: [-9, -5], d: [9, 5], face: 'ok' });
  const step = (t, f, k) => { const p = w(t, f, 1), q = w(t, f, 1, .25); return { y: Math.abs(q) * 2 * k, t: 5 * k, a: [-p * 32 * k, -p * 32 * k + 24 * k], b: [p * 32 * k, p * 32 * k + 24 * k], c: [p * 30 * k, p * 30 * k - Math.max(0, -q) * 42 * k], d: [-p * 30 * k, -p * 30 * k - Math.max(0, q) * 42 * k] }; };
  const ACT = {
    stand: (t) => ({}),
    wave: (t) => ({ b: [104, 158 + w(t, 1.8, 26)], face: 'happy', h: w(t, .9, 4) }),
    talk: (t) => ({ b: [38 + w(t, .8, 14), 95 + w(t, 1.3, 20)], a: [-20 + w(t, .6, 6), 20 + w(t, .9, 14)], face: 'talk', h: w(t, 1.1, 3) }),
    walk: (t) => ({ ...step(t, 1.1, 1), face: 'happy', go: 1 }),
    run: (t) => ({ ...step(t, 2, 1.55), t: 16, face: 'shock', go: 2 }),
    jump: (t) => { const k = Math.abs(S(t * 1.3 * PI)); return { y: k * 26, a: [-50 - k * 65, -60 - k * 95], b: [50 + k * 65, 60 + k * 95], c: [-14 - k * 16, -14 + k * 20], d: [14 + k * 16, 14 - k * 20], face: 'laugh' }; },
    dance: (t) => ({ y: Math.abs(w(t, 1.1, 5)), t: w(t, 1.1, 13), h: w(t, 1.1, -12), a: [-95 + w(t, 1.1, 45), -150 + w(t, 1.1, 40)], b: [95 + w(t, 1.1, 45), 150 + w(t, 1.1, 40)], c: [-18 + w(t, 1.1, 16), -4], d: [18 + w(t, 1.1, 16), 4], face: 'laugh', prop: 'notes' }),
    think: (t) => ({ b: [30, 158 + w(t, .7, 5)], a: [8, 82], h: 9 + w(t, .35, 4), face: 'think', prop: 'question' }),
    idea: (t) => { const k = Math.min(1, t * 3); return { y: S(Math.min(1, t * 2.2) * PI) * 12, b: [112 * k, 172 * k], a: [-20, 30], face: 'laugh', prop: 'bulb' }; },
    shrug: (t) => ({ y: 1 + w(t, .8, 1), a: [-34, -112 + w(t, .8, 7)], b: [34, 112 - w(t, .8, 7)], h: 8, face: 'flat', prop: 'question' }),
    point: (t) => ({ b: [88 + w(t, 1.4, 4), 90 + w(t, 1.4, 4)], a: [-26, 38], t: 3, face: 'happy' }),
    shock: (t) => ({ y: Math.max(0, S(Math.min(1, t * 3) * PI)) * 16, a: [-70, -158 + w(t, 7, 3)], b: [70, 158 + w(t, 7, 3)], h: w(t, 7, 2), c: [-17, -10], d: [17, 10], face: 'shock', prop: 'bang' }),
    angry: (t) => ({ a: [-42, 44 + w(t, 5, 4)], b: [42, -44 + w(t, 5, 4)], c: [-15, -9], d: [15, w(t, 2, 10)], h: w(t, 5, 3), t: 4, face: 'angry', prop: 'steam' }),
    cry: (t) => ({ t: 11, h: 15 + w(t, 2, 3), a: [38, 142 + w(t, 2, 6)], b: [46, 150 + w(t, 2, 6)], face: 'sad', prop: 'tears' }),
    win: (t) => ({ y: Math.abs(w(t, 1.2, 9)), a: [-116 + w(t, 1.2, 10), -164], b: [116 - w(t, 1.2, 10), 164], c: [-17, -9], d: [17, 9], face: 'laugh', prop: 'confetti' }),
    love: (t) => ({ a: [24, 118], b: [36, 126], t: w(t, .6, 5), h: w(t, .6, 7), face: 'love', prop: 'hearts' }),
    sleep: (t) => ({ sit: 1, y: w(t, .3, .7), t: 9, h: 24 + w(t, .3, 4), a: [18, 26], b: [24, 30], c: [84, 6], d: [78, 0], face: 'sleep', prop: 'zzz' }),
    work: (t) => ({ sit: 1, t: 8, h: 6 + w(t, .4, 3), a: [40, 86 + w(t, 4, 7)], b: [44, 86 + w(t, 4, 7, .4)], c: [84, 6], d: [80, 0], face: 'flat', prop: 'desk' }),
    phone: (t) => ({ b: [30, 122], a: [24, 112], h: 17, face: t % 3 < 1.6 ? 'flat' : 'laugh', prop: 'phone' }),
    fall: (t) => { const k = Math.min(1, Math.max(0, t - .35) * 2.6), e = k * k; return { rot: -86 * e, dx: 42 * e, up: 13 * e, y: S(Math.min(1, t * 2.4) * PI) * 10, a: [-110 * (1 - e) - 60, -150 + 40 * e], b: [110 * (1 - e) + 60, 150 - 40 * e], c: [-22, -30 + w(t, 3, 8) * e], d: [40, 20 + w(t, 3, 8, .3) * e], face: k < 1 ? 'shock' : 'dizzy', prop: k >= 1 ? 'stars' : '' }; },
    carry: (t) => ({ ...step(t, .8, .6), t: -7, a: [72, 100], b: [78, 104], face: 'sweat', prop: 'box', go: .6 }),
  };
  const PLACES = {
    none: () => '',
    room: (g, x) => ln(x(4), g - M * .55, x(24), g - M * .55) + rect(x(62), g - M * .72, M * .26, M * .24) + ln(x(62) + M * .13, g - M * .72, x(62) + M * .13, g - M * .48) + rect(x(5), g - M * .5, M * .2, M * .5) + ln(x(5), g - M * .3, x(5) + M * .2, g - M * .3) + ln(x(5) + M * .08, g - M * .55, x(5) + M * .08, g - M * .64) + circle(x(5) + M * .08, g - M * .68, M * .045),
    office: (g, x) => [0, 1, 2].map((i) => rect(x(6) + i * M * .3, g - M * .74, M * .22, M * .22)).join('') + rect(x(78), g - M * .3, M * .14, M * .3) + ln(x(78), g - M * .15, x(78) + M * .14, g - M * .15),
    street: (g, x) => [[2, .42, .22], [25, .62, .2], [46, .36, .25], [72, .56, .23]].map(([a, h, b]) => rect(x(a), g - M * h, M * b, M * h) + [0, 1].map((i) => [0, 1].map((j) => rect(x(a) + M * b * (.16 + i * .42), g - M * h + M * (.06 + j * .13), M * b * .26, M * .07)).join('')).join('')).join(''),
    park: (g, x) => [[10, .4], [82, .5]].map(([a, h]) => ln(x(a), g, x(a), g - M * h * .55) + circle(x(a), g - M * h * .8, M * h * .33)).join('') + circle(x(56), g - M * .82, M * .07) + [30, 34, 60, 66].map((a) => ln(x(a), g, x(a) + M * .012, g - M * .035)).join(''),
    school: (g, x) => rect(x(18), g - M * .76, W * .64, M * .36) + ln(x(24), g - M * .66, x(48), g - M * .66) + ln(x(24), g - M * .59, x(40), g - M * .59) + `<text x="${x(66)}" y="${g - M * .52}" font-size="${M * .1}" fill="${C.a}">2+2</text>`,
  };
  let seed = 1;
  const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647 - .5; };
  let wob = 1;
  const f = (n) => n.toFixed(1), j = (v) => v + rnd() * wob;
  const ln = (x1, y1, x2, y2) => `<path d="M${f(j(x1))} ${f(j(y1))}Q${f((x1 + x2) / 2 + rnd() * wob * 2)} ${f((y1 + y2) / 2 + rnd() * wob * 2)} ${f(j(x2))} ${f(j(y2))}"/>`;
  const rect = (x, y, a, b) => ln(x, y, x + a, y) + ln(x + a, y, x + a, y + b) + ln(x + a, y + b, x, y + b) + ln(x, y + b, x, y);
  const circle = (x, y, r, fill = 'none') => { let d = ''; for (let i = 0; i <= 9; i++) { const a = i / 9 * 2 * PI, q = r + (i % 9 ? rnd() * wob * .8 : 0); d += (i ? 'L' : 'M') + f(x + Math.cos(a) * q) + ' ' + f(y + S(a) * q); } return `<circle cx="${f(j(x))}" cy="${f(j(y))}" r="${f(r)}" fill="${fill}"/>`; };
  const heart = (x, y, r) => `<path fill="${C.a}" stroke="none" d="M${f(x)} ${f(y + r)}C${f(x - r * 2)} ${f(y - r * .4)} ${f(x - r * .8)} ${f(y - r * 1.5)} ${f(x)} ${f(y - r * .4)}C${f(x + r * .8)} ${f(y - r * 1.5)} ${f(x + r * 2)} ${f(y - r * .4)} ${f(x)} ${f(y + r)}Z"/>`;
  const word = (x, y, s, txt, col = C.a) => `<text x="${f(j(x))}" y="${f(j(y))}" font-size="${f(s)}" fill="${col}" stroke="none" text-anchor="middle">${txt}</text>`;

  function face(k, x, y, r, t) {
    const e = r * .36, blink = t % 2.7 > 2.55, dot = (sx, big = .1) => `<circle cx="${f(x + sx)}" cy="${f(y - r * .1)}" r="${f(r * big)}" fill="${ink}" stroke="none"/>`, dash = (sx) => ln(x + sx - r * .14, y - r * .1, x + sx + r * .14, y - r * .1);
    const smile = (d) => `<path d="M${f(x - r * .4)} ${f(y + r * .3)}Q${f(x)} ${f(y + r * (.3 + d))} ${f(x + r * .4)} ${f(y + r * .3)}"/>`, open = (a, b) => `<ellipse cx="${f(x)}" cy="${f(y + r * .42)}" rx="${f(r * a)}" ry="${f(r * b)}" fill="${ink}" stroke="none"/>`;
    const eyes = blink ? dash(-e) + dash(e) : dot(-e) + dot(e), brow = (a, b) => ln(x - e - r * .18, y - r * a, x - e + r * .18, y - r * b) + ln(x + e - r * .18, y - r * b, x + e + r * .18, y - r * a);
    const cross = (sx) => ln(x + sx - r * .13, y - r * .23, x + sx + r * .13, y + r * .03) + ln(x + sx + r * .13, y - r * .23, x + sx - r * .13, y + r * .03);
    return { ok: eyes + smile(.18), happy: eyes + smile(.42), laugh: eyes + `<path fill="${ink}" d="M${f(x - r * .42)} ${f(y + r * .22)}Q${f(x)} ${f(y + r * 1.05)} ${f(x + r * .42)} ${f(y + r * .22)}Z"/>`,
      talk: eyes + open(.2, .06 + Math.abs(S(t * 13)) * .17), flat: eyes + ln(x - r * .3, y + r * .4, x + r * .3, y + r * .4), think: dot(-e) + dot(e) + brow(.5, .42) + ln(x - r * .12, y + r * .42, x + r * .34, y + r * .34),
      shock: dot(-e, .15) + dot(e, .15) + brow(.52, .62) + open(.17, .25), angry: eyes + brow(.56, .3) + smile(-.3), sad: dash(-e) + dash(e) + brow(.34, .52) + smile(-.32), sleep: dash(-e) + dash(e) + open(.1, .08),
      love: heart(x - e, y - r * .1, r * .17) + heart(x + e, y - r * .1, r * .17) + smile(.42), dizzy: cross(-e) + cross(e) + open(.13, .13), sweat: eyes + brow(.36, .5) + ln(x - r * .3, y + r * .42, x + r * .3, y + r * .42) + `<path d="M${f(x + r * 1.15)} ${f(y - r * .5)}q${f(r * .2)} ${f(r * .38)} 0 ${f(r * .38)}q${f(-r * .2)} 0 0 ${f(-r * .38)}" fill="${C.b}" stroke="none"/>` }[k] || eyes + smile(.2);
  }

  function props(k, u, P, t) {
    const { hx, hy, r, hand, hand2, ground } = P, pop = Math.min(1, t * 3);
    if (k === 'question') return word(hx + r * 1.9, hy - r * 1.1 + w(t, .8, u * 1.5), u * 21 * pop, '?');
    if (k === 'bang') return word(hx - r * 1.5, hy - r * 1.2, u * 23 * pop, '!') + word(hx + r * 1.5, hy - r * 1.2, u * 23 * pop, '!');
    if (k === 'bulb') { const y = hy - r * 2.7; return `<g stroke="${C.a}">` + circle(hx, y, u * 7 * pop, C.b) + ln(hx - u * 3, y + u * 8, hx + u * 3, y + u * 8) + [0, 1, 2, 3, 4].map((i) => { const a = (-160 + i * 35) * R, q = 10 + w(t, 2, 1); return ln(hx + Math.cos(a) * u * q, y + S(a) * u * q, hx + Math.cos(a) * u * (q + 4), y + S(a) * u * (q + 4)); }).join('') + '</g>'; }
    if (k === 'steam') return `<g stroke="${C.a}">` + [-1, 1].map((s) => ln(hx + s * r * 1.15, hy - r * .6, hx + s * (r * 1.6 + w(t, 3, u * 1.5)), hy - r * 1.2) + ln(hx + s * r * 1.25, hy - r * .1, hx + s * (r * 1.8 + w(t, 3, u * 1.5)), hy - r * .3)).join('') + '</g>';
    if (k === 'tears') return [0, .33, .66].map((o) => { const q = (t * 1.4 + o) % 1; return `<ellipse cx="${f(hx + (o - .33) * r * 2.2)}" cy="${f(hy + r * .4 + q * u * 30)}" rx="${f(u * 1.3)}" ry="${f(u * 2.2)}" fill="${C.b}" stroke="none" opacity="${f(1 - q)}"/>`; }).join('') + `<ellipse cx="${f(hx)}" cy="${f(ground)}" rx="${f(Math.min(20, 4 + t * 4) * u)}" ry="${f(u * 2)}" fill="${C.b}" stroke="none" opacity=".6"/>`;
    if (k === 'hearts' || k === 'notes') return [0, .25, .5, .75].map((o, i) => { const q = (t * .5 + o) % 1, x = hx + (i % 2 ? 1 : -1) * (r * 1.5 + S(q * 6 + i) * u * 4), y = hy + r - q * u * 46; return `<g opacity="${f(Math.min(1, (1 - q) * 2))}">` + (k === 'hearts' ? heart(x, y, u * (2.5 + q * 2)) : word(x, y, u * 13, i % 2 ? '♪' : '♫')) + '</g>'; }).join('');
    if (k === 'zzz') return [0, .33, .66].map((o) => { const q = (t * .4 + o) % 1; return `<g opacity="${f(1 - q)}">` + word(hx + r + q * u * 20, hy - r - q * u * 26, u * (7 + q * 10), 'z') + '</g>'; }).join('');
    if (k === 'stars') return [0, 1, 2].map((i) => { const a = t * 5 + i * 2.1; return word(hx + Math.cos(a) * r * 1.6, hy - r * .2 + S(a) * r * .7, u * 11, '★'); }).join('');
    if (k === 'confetti') return Array.from({ length: 26 }, (_, i) => { const q = (t * .55 + i * .137) % 1, x = hx + ((i * 73) % 100 - 50) * u * 1.5 + S(t * 4 + i) * u * 2; return `<rect x="${f(x)}" y="${f(hy - u * 42 + q * u * 118)}" width="${f(u * 2.4)}" height="${f(u * 1.4)}" fill="${[C.a, C.b, ink][i % 3]}" stroke="none" transform="rotate(${(i * 40 + t * 300) % 360 | 0} ${f(x)} ${f(hy - u * 42 + q * u * 118)})"/>`; }).join('');
    if (k === 'phone') return `<g transform="rotate(14 ${f(hand[0])} ${f(hand[1])})"><rect x="${f(hand[0] - u * 1)}" y="${f(hand[1] - u * 7)}" width="${f(u * 5)}" height="${f(u * 9)}" rx="${f(u)}" fill="${C.a}"/></g>`;
    if (k === 'desk') { const x = P.x + u * 17, y = ground - u * 33; return ln(x - u * 6, y, x + u * 34, y) + ln(x, y, x, ground) + ln(x + u * 30, y, x + u * 30, ground) + `<path fill="${C.a}" d="M${f(x + u * 3)} ${f(y - u)}L${f(x + u * 17)} ${f(y - u)}L${f(x + u * 22)} ${f(y - u * 14)}L${f(x + u * 9)} ${f(y - u * 14)}Z"/>` + rect(P.x - u * 9, ground - u * 20, u * 17, u * .1); }
    if (k === 'box') { const x = Math.max(hand[0], hand2[0]) - u * 7, y = Math.min(hand[1], hand2[1]) - u * 15; return `<rect x="${f(x)}" y="${f(y)}" width="${f(u * 21)}" height="${f(u * 17)}" fill="${C.b}"/>` + ln(x, y + u * 6, x + u * 21, y + u * 6); }
    return '';
  }

  function man(who, t, x, ground, u) {
    const act = ACT[who.act] || ACT.stand, p = { ...base(t), ...act(t) };
    if (C.d < 90 && p.go) x += (Math.min(t / C.d, 1) - .5) * M * .5 * Math.min(1.4, p.go) * who.flip;
    x += (p.dx || 0) * u * who.flip; ground -= (p.up || 0) * u;
    const F = who.flip, dir = (a) => [S(a * R) * F, Math.cos(a * R)], leg = p.sit ? 21 : 38.5;
    const hip = [x, ground - (leg + p.y) * u], top = dir(180 - p.t), neck = [hip[0] + top[0] * 31 * u * 1, hip[1] + top[1] * 31 * u];
    const limb = (o, [a, b], l1, l2) => { const q = dir(a), e = [o[0] + q[0] * l1 * u, o[1] + q[1] * l1 * u], s = dir(b), h = [e[0] + s[0] * l2 * u, e[1] + s[1] * l2 * u]; return [`<path d="M${f(o[0])} ${f(o[1])}Q${f(j((o[0] + e[0]) / 2 + q[0] * u))} ${f(j((o[1] + e[1]) / 2))} ${f(j(e[0]))} ${f(j(e[1]))}L${f(j(h[0]))} ${f(j(h[1]))}"/>`, h]; };
    const sh = [neck[0] - top[0] * 4 * u, neck[1] - top[1] * 4 * u], r = 12 * u, ht = dir(180 - p.t - p.h), hx = neck[0] + ht[0] * r, hy = neck[1] + ht[1] * r;
    const A = limb(sh, p.a, 16, 17), D = limb(sh, p.b, 16, 17), L = limb(hip, p.c, 19, 20), K = limb(hip, p.d, 19, 20);
    const foot = (h) => ln(h[0], h[1], h[0] + 5 * u * F, h[1]);
    const P = { x, hx, hy, r, hand: D[1], hand2: A[1], ground };
    const body = A[0] + L[0] + foot(L[1]) + K[0] + foot(K[1]) + ln(neck[0], neck[1], hip[0], hip[1]) + (who.col ? `<path stroke="${who.col}" stroke-width="${f(5 * u)}" d="M${f(neck[0])} ${f(neck[1] + u)}L${f(neck[0] - 6 * u * F)} ${f(neck[1] + 7 * u + w(t, 1.5, u))}"/><path stroke="${who.col}" stroke-width="${f(4.2 * u)}" d="M${f(neck[0] - 4 * u)} ${f(neck[1] + u)}L${f(neck[0] + 4 * u)} ${f(neck[1] + u)}"/>` : '') + D[0]
      + circle(hx, hy, r, C.paper) + `<g stroke-width="${f(1.7 * u)}">${face(who.mood || p.face, hx + F * r * .12, hy, r, t)}</g>`;
    const turn = p.rot ? ` transform="rotate(${f(p.rot * F)} ${f(x)} ${f(ground)})"` : '';
    svg.insertAdjacentHTML('beforeend', `<ellipse cx="${f(x)}" cy="${f(ground + u)}" rx="${f(15 * u)}" ry="${f(1.8 * u)}" fill="${ink}" opacity=".13"/><g fill="none" stroke="${ink}" stroke-width="${f(2.9 * u)}" stroke-linecap="round" stroke-linejoin="round"><g${turn}>${body}</g>${props(p.prop, u, p.rot ? { ...P, hx: x + F * -58 * u * -1 * (p.rot < 0 ? -1 : 1), hy: ground - 16 * u } : P, t)}</g>`);
    return { x: hx, y: hy - r };
  }

  window.pose = (t0) => {
    const t = Math.floor(t0 * 12 + 1e-6) / 12, two = C.who.length > 1, ground = H * (tall ? .66 : .84), u = M / 100 * (two ? .56 : .66) * (tall ? (two ? 1.12 : 1.22) : 1);
    seed = 7 + Math.floor(t * 8) * 977; wob = M * .0042;
    svg.innerHTML = '';
    const x = (p) => p / 100 * W;
    svg.insertAdjacentHTML('beforeend', `<g fill="none" stroke="${ink}" stroke-width="${f(M * .006)}" stroke-linecap="round" opacity=".3" font-family="'Patrick Hand'">${(PLACES[C.place] || PLACES.none)(ground, x)}</g><g stroke="${ink}" stroke-width="${f(M * .008)}" stroke-linecap="round" fill="none">${ln(-9, ground + M * .008, W / 2, ground + M * .008)}${ln(W / 2, ground + M * .008, W + 9, ground + M * .008)}</g>`);
    C.who.forEach((m, i) => {
      const at = man(m, t, two ? W * (i ? .74 : .26) : W * (m.act === 'work' ? .4 : .5), ground, u), b = document.getElementById('b' + i);
      if (b) { const bw = b.offsetWidth, bx = Math.max(M * .05, Math.min(W - bw - M * .05, at.x - bw / 2)); b.style.left = bx + 'px'; b.style.bottom = Math.min(H * .97 - b.offsetHeight, H - Math.min(at.y, ground - 60 * u) + (m.act === 'idea' ? 34 : m.act === 'win' || m.act === 'jump' ? 17 : 12) * u) + 'px'; b.style.setProperty('--tx', Math.max(M * .05, Math.min(bw - M * .09, at.x - bx)) + 'px'); }
    });
    return t;
  };
})();
