// Klangmaschine: alle Geräusche werden im Browser berechnet. Läuft mit AudioContext und OfflineAudioContext.
function Klang(ctx, dest) {
  const R = Math.random, rr = (a, b) => a + R() * (b - a), sr = ctx.sampleRate;
  const mk = (type, p = {}) => { const n = ctx['create' + type](); for (const k in p) n[k] && n[k].setValueAtTime ? n[k].setValueAtTime(p[k], 0) : n[k] = p[k]; return n; };
  const chain = (...n) => { n.reduce((a, b) => (a.connect(b), b)); return n[0]; };

  const noise = kind => {
    const L = sr * 7, F = sr, buf = ctx.createBuffer(2, L, sr);
    for (let c = 0; c < 2; c++) {
      const x = new Float32Array(L + F); let b0 = 0, b1 = 0, b2 = 0, br = 0;
      for (let i = 0; i < x.length; i++) {
        const w = R() * 2 - 1;
        if (kind === 'white') x[i] = w * .5;
        else if (kind === 'pink') { b0 = .99765 * b0 + w * .099046; b1 = .963 * b1 + w * .2965164; b2 = .57 * b2 + w * 1.0526913; x[i] = (b0 + b1 + b2 + w * .1848) * .16; }
        else { br = (br + .02 * w) / 1.02; x[i] = br * 3; }
      }
      const d = buf.getChannelData(c);
      for (let i = 0; i < L; i++) { const m = i < F ? i / F : 1; d[i] = x[i] * Math.sqrt(m) + (i < F ? x[L + i] * Math.sqrt(1 - m) : 0); }
    }
    return buf;
  };
  const N = { white: noise('white'), pink: noise('pink'), brown: noise('brown') };

  const hall = sec => {
    const L = sr * sec | 0, b = ctx.createBuffer(2, L, sr);
    for (let c = 0; c < 2; c++) { const d = b.getChannelData(c); let lp = 0; for (let i = 0; i < L; i++) { const t = i / L; lp += ((R() * 2 - 1) - lp) * (.65 - .5 * t); d[i] = lp * Math.pow(1 - t, 2.6); } }
    return mk('Convolver', { buffer: b });
  };

  const master = mk('Gain', { gain: .8 }), lim = mk('DynamicsCompressor', { threshold: -10, ratio: 12, attack: .003, release: .25, knee: 6 });
  chain(master, lim, dest);
  const path = () => { const dry = mk('Gain', { gain: 1 }), wet = mk('Gain', { gain: 1 }), out = mk('Gain', { gain: 1 }), c = hall(3.2); dry.connect(out); chain(wet, c, mk('Gain', { gain: .5 }), out); out.connect(master); return { dry, wet, out }; };
  const main = path(), fxweg = path(); let fx = fxweg;
  const musik = mk('Gain', { gain: 1 }), gd = mk('Gain', { gain: 1 }), gw = mk('Gain', { gain: 1 }); musik.connect(main.dry); gd.connect(main.dry); gw.connect(main.wet);

  // Bausteine
  const play = (buf, t, dur) => { const s = mk('BufferSource', { buffer: buf, loop: true }); s.start(t, R() * 6); if (dur) s.stop(t + dur); return s; };
  const env = (t, a, peak, d) => { const g = mk('Gain', { gain: 0 }); g.gain.setValueAtTime(.0001, t); g.gain.linearRampToValueAtTime(peak, t + a); g.gain.exponentialRampToValueAtTime(.0001, t + a + d); return g; };
  const to = (node, o, pan, rev) => { const p = mk('StereoPanner', { pan: Math.max(-1, Math.min(1, pan || 0)) }); node.connect(p); p.connect(o.dry); if (rev) { const g = mk('Gain', { gain: rev }); p.connect(g); g.connect(o.wet); } };
  const hiss = (o, t, { b = 'white', type = 'bandpass', f = 1000, f2, q = 1, g = .2, a = .002, d = .05, pan = 0, rev = 0 }) => {
    const s = play(N[b], t, a + d + .05), fl = mk('BiquadFilter', { type, frequency: f, Q: q }), e = env(t, a, g, d);
    if (f2) { fl.frequency.setValueAtTime(f, t); fl.frequency.exponentialRampToValueAtTime(f2, t + a + d); }
    chain(s, fl, e); to(e, o, pan, rev);
  };
  const ping = (o, t, { f = 440, f2, g = .2, a = .002, d = 1, pan = 0, rev = 0, type = 'sine' }) => {
    const s = mk('Oscillator', { type, frequency: f }), e = env(t, a, g, d);
    if (f2) { s.frequency.setValueAtTime(f, t); s.frequency.exponentialRampToValueAtTime(f2, t + a + d * .5); }
    chain(s, e); s.start(t); s.stop(t + a + d + .05); to(e, o, pan, rev);
  };
  const vox = (o, t, dur, f0, f1, F1, F2, g, pan, rev) => {
    const s = mk('Oscillator', { type: 'sawtooth', frequency: f0 }); s.frequency.setValueAtTime(f0, t); s.frequency.linearRampToValueAtTime(f1, t + dur);
    const e = mk('Gain', { gain: 0 }); e.gain.setValueAtTime(0, t); e.gain.linearRampToValueAtTime(g, t + dur * .3); e.gain.linearRampToValueAtTime(0, t + dur);
    for (const [F, q, k] of [[F1, 5, 1], [F2, 8, .45]]) { const b = mk('BiquadFilter', { type: 'bandpass', frequency: F, Q: q }), h = mk('Gain', { gain: k }); chain(s, b, h, e); }
    s.start(t); s.stop(t + dur + .02); to(e, o, pan, rev);
  };
  const midi = n => 440 * 2 ** ((n - 69) / 12);

  // Dauerklänge: jede Funktion bekommt einen eigenen Ausgang und liefert optional tick(von, bis)
  const events = (gap, fn) => { let n = null; return (a, b) => { if (n === null || n < a - 1) n = a + R() * gap(); while (n < b) { fn(n); n += gap(); } }; };
  const wind = (lo, hi, g, pfeif) => o => {
    const s = play(N.pink, 0), f = mk('BiquadFilter', { type: 'lowpass', frequency: (lo + hi) / 2, Q: .6 }), v = mk('Gain', { gain: g });
    chain(s, f, v, o.dry);
    const lfo = (fr, amt, par) => { const l = mk('Oscillator', { frequency: fr }), k = mk('Gain', { gain: amt }); chain(l, k); k.connect(par); l.start(0); };
    lfo(.071, (hi - lo) / 2.6, f.frequency); lfo(.19, (hi - lo) / 7, f.frequency); lfo(.053, g * .45, v.gain); lfo(.16, g * .22, v.gain);
    if (pfeif) { const s2 = play(N.pink, 0), b = mk('BiquadFilter', { type: 'bandpass', frequency: 620, Q: 16 }), w = mk('Gain', { gain: pfeif }); chain(s2, b, w); w.connect(o.dry); w.connect(o.wet); lfo(.09, 170, b.frequency); lfo(.047, 90, b.frequency); lfo(.11, pfeif * .8, w.gain); }
  };
  const feuer = g => o => {
    chain(play(N.brown, 0), mk('BiquadFilter', { type: 'lowpass', frequency: 260 }), mk('Gain', { gain: g * .28 }), o.dry);
    chain(play(N.pink, 0), mk('BiquadFilter', { type: 'bandpass', frequency: 900, Q: .5 }), mk('Gain', { gain: g * .1 }), o.dry);
    const a = events(() => -Math.log(R()) / 11, t => hiss(o, t, { f: rr(1200, 6500), q: rr(1, 4), g: g * .9 * R() ** 2.2, d: rr(.006, .03), pan: rr(-.5, .5) }));
    const b = events(() => rr(1.2, 5), t => { hiss(o, t, { f: rr(500, 1500), q: 1.5, g: g * rr(.5, .9), d: rr(.03, .08), pan: rr(-.4, .4), rev: .1 }); for (let i = 0; i < 6; i++) hiss(o, t + rr(.02, .3), { f: rr(2500, 7000), q: 3, g: g * .25 * R(), d: .012, pan: rr(-.5, .5) }); });
    return (x, y) => { a(x, y); b(x, y); };
  };
  const menge = o => {
    chain(play(N.pink, 0), mk('BiquadFilter', { type: 'bandpass', frequency: 620, Q: .7 }), mk('Gain', { gain: .03 }), o.dry);
    const V = Array.from({ length: 13 }, (_, k) => {
      const f = k % 2 ? rr(100, 145) : rr(175, 260), s = mk('Oscillator', { type: 'sawtooth', frequency: f }), a = mk('BiquadFilter', { type: 'bandpass', frequency: 500, Q: 5 }), b = mk('BiquadFilter', { type: 'bandpass', frequency: 1400, Q: 8 }), h = mk('Gain', { gain: .5 }), e = mk('Gain', { gain: 0 });
      chain(s, a, e); chain(s, b, h, e); s.start(0); to(e, o, rr(-.85, .85), .25);
      return { s, a, b, e, f, g: rr(.04, .12), n: null, left: 0 };
    });
    return (x, y) => { for (const v of V) { if (v.n === null || v.n < x - 1) v.n = x + rr(0, 1.5); while (v.n < y) { if (v.left-- <= 0) { v.left = 3 + R() * 9 | 0; v.n += rr(.3, 1.8); continue; } const d = rr(.09, .24), t = v.n, f = v.f * rr(.88, 1.22); v.s.frequency.setValueAtTime(f, t); v.s.frequency.linearRampToValueAtTime(f * rr(.86, 1.06), t + d); v.a.frequency.setValueAtTime(rr(320, 800), t); v.b.frequency.setValueAtTime(rr(950, 2200), t); v.e.gain.setValueAtTime(0, t); v.e.gain.linearRampToValueAtTime(v.g, t + d * .3); v.e.gain.linearRampToValueAtTime(0, t + d); v.n += d * rr(1.02, 1.3); } } };
  };
  const tick = (o, t, f, g, pan, rev) => { ping(o, t, { f, g, d: .035, pan, rev }); ping(o, t, { f: f * 2.71, g: g * .5, d: .02, pan, rev }); hiss(o, t, { f: f * 1.6, q: 2, g: g * .7, d: .008, pan, rev }); };
  const tock = (o, t, g, pan) => { ping(o, t, { f: 92, f2: 58, g, d: .5, pan, rev: .5 }); ping(o, t, { f: 311, g: g * .25, d: .25, pan, rev: .5 }); hiss(o, t, { b: 'brown', type: 'lowpass', f: 500, g: g * .9, d: .09, pan, rev: .4 }); };
  const schwung = (o, t, g, dir) => { const d = .75, s = play(N.pink, t, d + .1), f = mk('BiquadFilter', { type: 'bandpass', frequency: 230, Q: 1.1 }), e = mk('Gain', { gain: 0 }), p = mk('StereoPanner', { pan: -dir }); f.frequency.setValueAtTime(230, t); f.frequency.exponentialRampToValueAtTime(1050, t + d / 2); f.frequency.exponentialRampToValueAtTime(220, t + d); e.gain.setValueAtTime(0, t); e.gain.linearRampToValueAtTime(g, t + d / 2); e.gain.linearRampToValueAtTime(0, t + d); p.pan.setValueAtTime(-dir * .9, t); p.pan.linearRampToValueAtTime(dir * .9, t + d); chain(s, f, e, p); p.connect(o.dry); p.connect(o.wet); };
  const uhrwerk = o => {
    let bis = 0, gap = .3, h = 0, dir = 1;
    chain(play(N.brown, 0), mk('BiquadFilter', { type: 'lowpass', frequency: 130 }), mk('Gain', { gain: .22 }), o.dry);
    const kl = events(() => gap * rr(.96, 1.04), t => { if (t > bis) { bis = t + rr(1.2, 3.4); gap = [.085, .13, .3, .3, .55, 1.1][R() * 6 | 0]; } h ^= 1; tick(o, t, h ? 1850 : 1480, .11, h ? .25 : -.2, .35); });
    const pe = events(() => [1.5, 1.9, 2.4, 3.6][R() * 4 | 0], t => { schwung(o, t, .85, dir = -dir); tock(o, t + .62, .5, dir * .5); });
    return (a, b) => { kl(a, b); pe(a, b); };
  };
  const uhr = o => { let h = 0; return events(() => 1, t => { h ^= 1; tick(o, t, h ? 980 : 760, .1, .3, .25); }); };
  const eis = o => {
    for (const [f, g] of [[55, .05], [110, .05], [110.5, .05], [220.4, .035], [221, .035], [329.8, .03], [330.9, .03]]) chain(mk('Oscillator', { frequency: f }), mk('Gain', { gain: g }), o.dry).start(0);
    const a = events(() => rr(.9, 3.2), t => { const f = midi([88, 91, 93, 95, 98, 100][R() * 6 | 0]); ping(o, t, { f, g: .022, a: rr(.4, 1.1), d: rr(1.5, 3), pan: rr(-.8, .8), rev: 1 }); ping(o, t, { f: f * 1.006, g: .016, a: .6, d: 2.4, pan: rr(-.8, .8), rev: 1 }); });
    const b = events(() => rr(3, 8), t => { for (let i = 0; i < 5; i++) hiss(o, t + i * rr(.02, .09), { f: rr(2500, 5500), q: 9, g: .16 * R(), d: rr(.01, .04), pan: rr(-.7, .7), rev: .7 }); });
    return (x, y) => { a(x, y); b(x, y); };
  };
  // Einzelgeräusche
  const eisbruch = (o, t, n, g) => { hiss(o, t, { f: 1800, q: .6, g: g * .8, d: .18, rev: .5 }); for (let i = 0; i < n; i++) { const u = t + rr(0, .15) + i * i * .0016; ping(o, u, { f: rr(1600, 6800), g: g * .16 * rr(.3, 1), d: rr(.08, .5), pan: rr(-.8, .8), rev: .6 }); hiss(o, u, { f: rr(3000, 8000), q: 5, g: g * .2 * R(), d: .02, pan: rr(-.8, .8), rev: .3 }); } };
  const knall = (o, t, g) => { ping(o, t, { f: 150, f2: 38, g: g * .8, d: .6, rev: .5 }); hiss(o, t, { type: 'lowpass', f: 5200, f2: 260, g, d: .4, rev: .7 }); };
  const rakete = (o, t, pan) => { ping(o, t, { f: rr(600, 800), f2: rr(2000, 2700), g: .035, a: .1, d: .95, pan, rev: .4 }); hiss(o, t, { f: 1500, f2: 4200, q: 1.5, g: .1, a: .1, d: .8, pan, rev: .3 }); const b = t + rr(.95, 1.15); ping(o, b, { f: 95, f2: 34, g: .6, d: .8, pan, rev: .7 }); hiss(o, b, { b: 'pink', type: 'lowpass', f: 1800, f2: 150, g: .7, d: .7, pan, rev: .8 }); for (let i = 0; i < 34; i++) hiss(o, b + .25 + R() ** .7 * 1.5, { f: rr(3000, 8000), q: 3, g: .12 * R(), d: .015, pan: pan + rr(-.3, .3), rev: .35 }); };
  const FX = {
    stopp: t => { for (const [f, g, d] of [[1318, .13, 5], [1320.5, .1, 5], [3951, .03, 3], [65, .3, 1.6]]) ping(fx, t, { f, g, d, rev: .9 }); },
    weiter: t => { hiss(fx, t, { b: 'pink', f: 300, f2: 2600, q: .8, g: .25, a: .5, d: .6, rev: .6 }); },
    glocke: (t, g = 1) => { const f = 207.65; for (const [r, a, d] of [[.5, .34, 11], [1, .3, 7.5], [1.004, .16, 7], [1.19, .26, 5.5], [1.5, .12, 4], [2, .42, 4.8], [2.007, .2, 4.4], [2.51, .16, 2.8], [2.66, .1, 2], [3.01, .16, 2], [4.1, .07, 1.1], [5.43, .05, .7], [6.8, .03, .45]]) ping(fx, t, { f: f * r, g: a * g * .62, a: .004, d, pan: (r % 1 - .5) * .3, rev: .5 }); hiss(fx, t, { f: 1500, q: .7, g: .22 * g, d: .05, rev: .5 }); },
    schritte: t => { for (let i = 0; i < 6; i++) { const u = t + i * .56 + rr(-.03, .03), p = i % 2 ? .2 : -.2; for (let k = 0; k < 22; k++) hiss(fx, u + k * .009 + R() * .01, { f: rr(900, 3800), q: 1.6, g: .17 * Math.sin((k + 1) / 23 * Math.PI) * rr(.4, 1), d: .012, pan: p }); hiss(fx, u, { b: 'brown', type: 'lowpass', f: 240, g: .4, a: .02, d: .12, pan: p }); } },
    boeller: t => { hiss(fx, t, { f: 5200, q: 2, g: .1, a: .3, d: .5 }); knall(fx, t + .85, 1); },
    klinge: t => { hiss(fx, t, { f: 900, f2: 3600, q: 1.6, g: .28, a: .07, d: .1 }); const u = t + .16; for (const f of [1870, 2790, 3960, 5210, 6630]) ping(fx, u, { f: f * rr(.98, 1.02), g: .08, d: rr(.25, .8), rev: .35 }); hiss(fx, u, { f: 4000, q: .8, g: .3, d: .03 }); },
    treffer: t => { ping(fx, t, { f: 160, f2: 55, g: .7, d: .22 }); hiss(fx, t, { b: 'pink', type: 'lowpass', f: 1400, g: .7, d: .07, rev: .1 }); },
    rakete: t => rakete(fx, t, rr(-.5, .5)),
    pendel: t => { schwung(fx, t, 1.3, 1); tock(fx, t + .5, .9, .4); for (let i = 0; i < 16; i++) hiss(fx, t + .5 + R() ** 2 * .5, { f: rr(500, 2600), q: 3, g: .45 * R(), d: rr(.01, .05), pan: rr(-.4, .6), rev: .3 }); },
    reif: t => { for (let i = 0; i < 90; i++) { const x = i / 90; hiss(fx, t + x * 4 + R() * .05, { f: rr(3500, 8500), q: 7, g: .13 * R() * Math.sin(x * Math.PI), d: rr(.006, .02), pan: x * 1.4 - .7, rev: .4 }); } for (let i = 0; i < 5; i++) ping(fx, t + i * .8, { f: midi([88, 91, 93, 95, 100][i]), g: .03, a: .25, d: 1.6, rev: .9 }); },
    eisbruch: t => eisbruch(fx, t, 46, 1),
    seite: t => { hiss(fx, t, { f: 2200, f2: 5200, q: .7, g: .13, a: .12, d: .22 }); hiss(fx, t + .3, { f: 1500, q: .8, g: .16, d: .05 }); },
    traene: t => { for (const [f, d] of [[2637, 1.4], [3520, 1.1], [5274, .6]]) ping(fx, t, { f, g: .1, d, rev: .9 }); ping(fx, t + .16, { f: 3136, g: .04, d: .8, rev: .9 }); },
    frost: t => { hiss(fx, t, { b: 'pink', f: 400, f2: 2600, q: .9, g: .75, a: .6, d: 1.3, rev: .5 }); hiss(fx, t + .2, { f: 6500, q: 1, g: .1, a: .6, d: 1.2, rev: .4 }); eisbruch(fx, t + .9, 14, .4); },
    kerze: t => { hiss(fx, t, { b: 'pink', f: 700, q: .7, g: .4, a: .04, d: .16 }); hiss(fx, t + .2, { f: 5500, f2: 2500, q: 1.2, g: .06, a: .05, d: .7 }); },
    jubel: t => { for (let i = 0; i < 46; i++) { const u = t + rr(0, 2.2), f = R() < .5 ? rr(160, 250) : rr(270, 430); vox(fx, u, rr(.6, 1.7), f * .85, f * rr(1, 1.3), rr(600, 900), rr(1100, 1700), rr(.03, .075), rr(-.9, .9), .35); } hiss(fx, t, { b: 'pink', f: 1300, q: .5, g: .14, a: .8, d: 3, rev: .3 }); },
    salve: t => { for (let i = 0; i < 3; i++) rakete(fx, t + i * .4 + rr(0, .3), rr(-.8, .8)); }
  };

  // Lautstärken, abgestimmt auf Handylautsprecher
  const PEGEL = { menge: 5, feuer: 1.9, ofen: 2.2, wind: .8, windfern: .8, uhrwerk: 1.5, uhr: 3, eis: 1.7 };
  const FXPEGEL = { weiter: 2, schritte: 3.4, boeller: 1.1, klinge: 1.7, treffer: 1.6, rakete: 1.3, salve: 1.2, reif: 4, eisbruch: 1.4, seite: 4.5, traene: 1.5, frost: 1.6, jubel: 5, glocke: 1.25 };
  // Aus Einzelgeräuschen wird ein Dauerklang mit natürlichen Pausen
  const immer = (pause, namen) => o => {
    const weg = {}; for (const n of namen) { const d = mk('Gain', { gain: FXPEGEL[n] }), w = mk('Gain', { gain: FXPEGEL[n] }); d.connect(o.dry); w.connect(o.wet); weg[n] = { dry: d, wet: w }; }
    let erst = true;
    return events(() => { if (erst) { erst = false; return .15; } return pause(); }, t => { const n = namen[R() * namen.length | 0]; fx = weg[n]; FX[n](t); fx = fxweg; });
  };
  const SCHICHT = {
    menge, feuer: feuer(.5), ofen: feuer(.26), wind: wind(320, 1300, .42, .7), windfern: wind(260, 620, .4, .3), uhrwerk, uhr, eis,
    schritte: immer(() => 3.36, ['schritte']),
    raketen: immer(() => rr(.7, 2.6), ['rakete', 'rakete', 'rakete', 'boeller']),
    kampf: immer(() => rr(.5, 1.9), ['klinge', 'klinge', 'treffer']),
    sichel: immer(() => rr(.9, 2.6), ['klinge', 'treffer', 'frost']),
    reif: immer(() => rr(4.2, 6), ['reif']), seiten: immer(() => rr(4, 9), ['seite']), traenen: immer(() => rr(2.4, 6), ['traene']), frost: immer(() => rr(3, 6), ['frost']),
    jubel: immer(() => rr(1.8, 2.8), ['jubel']), feuerwerk: immer(() => rr(.9, 2), ['rakete', 'salve', 'salve'])
  };
  const spiel = (n, t, ...a) => { const k = FXPEGEL[n] || 1, d = mk('Gain', { gain: k }), w = mk('Gain', { gain: k }); d.connect(fxweg.dry); w.connect(fxweg.wet); fx = { dry: d, wet: w }; FX[n](t, ...a); fx = fxweg; setTimeout(() => { d.disconnect(); w.disconnect(); }, 20000); };

  // Steuerung
  const aktiv = new Map();
  const an = (name, t = ctx.currentTime, blende = 2) => { if (aktiv.has(name)) return; const g = mk('Gain', { gain: 0 }), w = mk('Gain', { gain: 0 }); for (const x of [g, w]) { x.gain.setValueAtTime(0, t); x.gain.linearRampToValueAtTime(PEGEL[name] || 1, t + blende); } g.connect(gd); w.connect(gw); aktiv.set(name, { g, w, tick: SCHICHT[name]({ dry: g, wet: w }), bis: t }); };
  const aus = (name, blende = 2) => { const s = aktiv.get(name); if (!s) return; aktiv.delete(name); const t = ctx.currentTime; for (const x of [s.g, s.w]) { x.gain.cancelScheduledValues(t); x.gain.setValueAtTime(x.gain.value, t); x.gain.linearRampToValueAtTime(0, t + blende); } setTimeout(() => { s.g.disconnect(); s.w.disconnect(); }, blende * 1000 + 300); };
  const pumpe = ziel => { for (const s of aktiv.values()) { if (s.tick && ziel > s.bis) { s.tick(Math.max(s.bis, ctx.currentTime), ziel); s.bis = ziel; } } };
  return {
    an, aus, pumpe, aktiv, spiel,
    fx: (n, ...a) => spiel(n, ctx.currentTime + .03, ...a),
    musik,
    lautMusik: v => musik.gain.setTargetAtTime(v, ctx.currentTime, .05),
    lautGeraeusch: v => { for (const p of [gd.gain, gw.gain, fxweg.out.gain]) p.setTargetAtTime(v, ctx.currentTime, .05); },
    halt: () => { const t = ctx.currentTime; main.out.gain.cancelScheduledValues(t); main.out.gain.setTargetAtTime(0, t, .008); },
    los: s => { const t = ctx.currentTime; main.out.gain.cancelScheduledValues(t); main.out.gain.setTargetAtTime(1, t, s || .4); }
  };
}
