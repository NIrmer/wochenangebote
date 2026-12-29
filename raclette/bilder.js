/* Zeichnet die Pfännchen von oben als SVG. Jede Zutat ist eine kleine Zeichenfunktion,
   die auch als Icon in der Zutatenliste benutzt wird. */
(function () {
  "use strict";

  /* ---------- Hilfen ---------- */
  function rng(seed) {
    let a = seed >>> 0;
    return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  const f = n => Math.round(n * 10) / 10;

  /* weiche, geschlossene Form um (0,0) */
  function blob(rx, ry, seed, n = 9, jit = .16) {
    const r = rng(seed), p = [];
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2, k = 1 - jit + r() * jit * 2;
      p.push([Math.cos(a) * rx * k, Math.sin(a) * ry * k]);
    }
    let d = `M${f(p[0][0])} ${f(p[0][1])}`;
    for (let i = 0; i < n; i++) {
      const p0 = p[(i - 1 + n) % n], p1 = p[i], p2 = p[(i + 1) % n], p3 = p[(i + 2) % n];
      d += `C${f(p1[0] + (p2[0] - p0[0]) / 6)} ${f(p1[1] + (p2[1] - p0[1]) / 6)} ${f(p2[0] - (p3[0] - p1[0]) / 6)} ${f(p2[1] - (p3[1] - p1[1]) / 6)} ${f(p2[0])} ${f(p2[1])}`;
    }
    return d + "Z";
  }
  const at = (x, y, rot, s, inner) => `<g transform="translate(${f(x)} ${f(y)}) rotate(${f(rot)}) scale(${f(s * 100) / 100})">${inner}</g>`;
  const shadow = d => `<path d="${d}" transform="translate(1.5 3)" fill="#1a0d04" opacity=".32"/>`;

  /* ---------- Zutaten, gezeichnet um (0,0), etwa 40 Einheiten groß ---------- */
  const Z = {
    kartoffel(s) {
      const d = blob(21, 19, s, 10, .05), r = rng(s + 5);
      let t = "";
      for (let i = 0; i < 4; i++) t += `<ellipse cx="${f(-11 + r() * 22)}" cy="${f(-10 + r() * 20)}" rx="${f(2.5 + r() * 4)}" ry="${f(1.6 + r() * 2.6)}" fill="#c98526" opacity=".38" transform="rotate(${f(r() * 90)})"/>`;
      return shadow(d) + `<path d="${d}" fill="url(#g-kartoffel)" stroke="#b9822c" stroke-width="1.6"/>${t}<path d="M-13 -7C-9 -14 -1 -16 6 -14" fill="none" stroke="#fff6cf" stroke-width="2.4" stroke-linecap="round" opacity=".75"/>`;
    },
    pilz(s) {
      const d = "M-18 1C-19 -12 -10 -18 0 -18S19 -12 18 1C18 6 12 7 7 5C6 9 7 13 7 16C6 20 -6 20 -7 16C-7 13 -6 9 -7 5C-12 7 -18 6 -18 1Z";
      return shadow(d) + `<path d="${d}" fill="url(#g-pilz)" stroke="#7a4f2c" stroke-width="2"/><path d="M-13 0C-9 -6 9 -6 13 0C8 2 -8 2 -13 0Z" fill="#8f6440" opacity=".85"/><path d="M-10 -11C-6 -15 2 -16 7 -13" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" opacity=".6"/>`;
    },
    speck() {
      const d = "M-24 -6C-16 -12 -10 -1 -2 -6S12 -11 24 -5L24 7C14 1 8 11 0 6S-15 0 -24 7Z";
      return shadow(d) + `<path d="${d}" fill="#a8352c" stroke="#6e1c17" stroke-width="1.4"/><path d="M-24 0C-16 -6 -9 5 -1 0S13 -5 24 1" fill="none" stroke="#f6d9c4" stroke-width="3.6"/><path d="M-22 -4C-15 -9 -9 1 -2 -4" fill="none" stroke="#d9705f" stroke-width="1.6" opacity=".8"/>`;
    },
    rind(s) {
      const d = blob(23, 11, s, 8, .14), d2 = blob(16, 5.6, s + 3, 8, .16);
      return shadow(d) + `<path d="${d}" fill="url(#g-rind)" stroke="#3a1a0f" stroke-width="1.6"/><path d="${d2}" fill="#c2574b" opacity=".85"/><path d="M-12 -1L-6 2M-2 -3L4 1M8 -2L12 1" stroke="#8a3329" stroke-width="1.3" stroke-linecap="round"/><path d="M-16 -6C-9 -10 4 -10 12 -7" fill="none" stroke="#c98a66" stroke-width="1.6" stroke-linecap="round" opacity=".7"/>`;
    },
    zwiebel(s) {
      const r = rng(s); let t = "";
      for (let i = 0; i < 6; i++) {
        const y = -10 + i * 4 + r() * 3, b = -8 + r() * 16, c = ["#a65a1c", "#c67a2b", "#8d4715"][i % 3];
        t += `<path d="M${f(-18 + r() * 6)} ${f(y)}Q${f(b)} ${f(y - 12 + r() * 22)} ${f(13 + r() * 7)} ${f(y + r() * 5)}" fill="none" stroke="${c}" stroke-width="${f(3 + r() * 1.4)}" stroke-linecap="round" opacity=".95"/>`;
      }
      return t + `<path d="M-12 -8Q0 -16 11 -8" fill="none" stroke="#f2c27a" stroke-width="1.4" stroke-linecap="round" opacity=".8"/>`;
    },
    aioli(s) {
      const d = blob(17, 14, s, 8, .14);
      return shadow(d) + `<path d="${d}" fill="url(#g-aioli)" stroke="#dcc88f" stroke-width="1"/><path d="M-8 2C-7 -7 5 -8 7 -1C8 5 -1 6 -2 1" fill="none" stroke="#d9c388" stroke-width="2" stroke-linecap="round"/><circle cx="6" cy="6" r="1" fill="#6b8a3a"/><circle cx="-9" cy="-4" r=".9" fill="#6b8a3a"/><path d="M-9 -7C-6 -10 0 -11 4 -10" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/>`;
    },
    raclette(s) {
      const d = blob(20, 17, s, 9, .16);
      return shadow(d) + `<path d="${d}" fill="url(#g-kaese)" stroke="#dc9a26" stroke-width="1"/><ellipse cx="5" cy="4" rx="7" ry="5" fill="url(#g-braun)"/><ellipse cx="-8" cy="-5" rx="5" ry="3.4" fill="url(#g-braun)"/><path d="M-11 -9C-6 -14 2 -14 8 -11" fill="none" stroke="#fff3b8" stroke-width="2.2" stroke-linecap="round"/>`;
    },
    thymian(s) {
      const r = rng(s); let t = `<path d="M-19 5Q0 -5 20 -3" fill="none" stroke="#6b5a34" stroke-width="1.5" stroke-linecap="round"/>`;
      for (let i = 0; i < 8; i++) {
        const x = -15 + i * 4.8, y = 3.4 - i * 1.1;
        t += `<ellipse cx="${f(x)}" cy="${f(y - 4)}" rx="2" ry="3.7" fill="${i % 2 ? "#5f8a3c" : "#79a350"}" transform="rotate(${f(-20 + r() * 40)} ${f(x)} ${f(y)})"/><ellipse cx="${f(x + 1)}" cy="${f(y + 3.6)}" rx="1.9" ry="3.4" fill="${i % 2 ? "#79a350" : "#4c7430"}" transform="rotate(${f(-20 + r() * 40)} ${f(x)} ${f(y)})"/>`;
      }
      return t;
    },
    zucchini(s) {
      const d = blob(20, 20, s, 12, .025), r = rng(s); let k = "";
      for (let i = 0; i < 7; i++) { const a = i / 7 * 6.283 + r() * .3; k += `<ellipse cx="${f(Math.cos(a) * 8.5)}" cy="${f(Math.sin(a) * 8.5)}" rx="2.6" ry="1.3" fill="#c3c878" transform="rotate(${f(a * 57.3)} ${f(Math.cos(a) * 8.5)} ${f(Math.sin(a) * 8.5)})"/>`; }
      return shadow(d) + `<path d="${d}" fill="url(#g-zucchini)" stroke="#3c6a26" stroke-width="3.4"/>${k}<path d="M-14 6L10 -13M-9 13L15 -6" stroke="#9a6a24" stroke-width="3" stroke-linecap="round" opacity=".42"/>`;
    },
    tomate(s) {
      const d = blob(20, 17, s, 9, .18);
      return shadow(d) + `<path d="${d}" fill="url(#g-tomate)"/><path d="M-10 -8C-5 -12 3 -12 8 -9" fill="none" stroke="#ff9b7a" stroke-width="2.4" stroke-linecap="round" opacity=".8"/><circle cx="4" cy="4" r="2" fill="#7e140c" opacity=".5"/><circle cx="-6" cy="3" r="1.4" fill="#4f7a34"/>`;
    },
    parmesan(s) {
      const r = rng(s); let t = "";
      for (let i = 0; i < 9; i++) t += `<path d="M0 0l${f(5 + r() * 6)} ${f(-2 + r() * 3)}l${f(-2 - r() * 2)} ${f(2.4 + r() * 2)}l${f(-4 - r() * 3)} 0Z" transform="translate(${f(-17 + r() * 28)} ${f(-14 + r() * 27)}) rotate(${f(r() * 360)})" fill="#fbe7a6" stroke="#d2ac4e" stroke-width=".8"/>`;
      return t;
    },
    mozzarella(s) {
      const d = blob(20, 17, s, 8, .12);
      return shadow(d) + `<path d="${d}" fill="url(#g-mozza)" stroke="#e2d3b0" stroke-width="1"/><ellipse cx="4" cy="4" rx="6" ry="4" fill="url(#g-braun)" opacity=".8"/><path d="M-11 -7C-7 -12 2 -13 8 -10" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round"/>`;
    },
    basilikum() {
      const l = "M0 0C-9 -6 -10 -18 0 -23C10 -18 9 -6 0 0Z";
      const one = (rot, c) => `<g transform="rotate(${rot})"><path d="${l}" transform="translate(1 2)" fill="#1a0d04" opacity=".3"/><path d="${l}" fill="${c}" stroke="#28591d" stroke-width="1"/><path d="M0 -2V-19M0 -8L-4 -12M0 -8L4 -12M0 -13L-3 -16M0 -13L3 -16" stroke="#a5d07b" stroke-width=".9" fill="none" opacity=".8"/></g>`;
      return `<g transform="translate(0 6)">${one(-78, "#3f8a2e")}${one(74, "#357a27")}${one(-6, "#56a33c")}</g>`;
    },
    spinat(s) {
      const r = rng(s); let t = "";
      for (let i = 0; i < 4; i++) {
        const d = blob(12, 9, s + i * 7, 8, .24);
        t += `<g transform="translate(${f(-9 + r() * 18)} ${f(-8 + r() * 16)}) rotate(${f(r() * 180)})"><path d="${d}" fill="${["#2c5f24", "#3b7a2e", "#255220", "#48883a"][i]}" stroke="#1b3f17" stroke-width="1"/><path d="M-8 0Q0 -3 9 0" fill="none" stroke="#8dbb6b" stroke-width="1.1" opacity=".75"/></g>`;
      }
      return t;
    },
    knoblauch() {
      const d = "M-3 -8C4 -9 7 -2 5 3C3 8 -4 8 -5 3C-6 0 -4 -3 -3 -8Z";
      const one = (x, y, r) => at(x, y, r, 1.1, `<path d="${d}" transform="translate(.8 1.6)" fill="#1a0d04" opacity=".28"/><path d="${d}" fill="#fdf3da" stroke="#cfa968" stroke-width="1.1"/><path d="M-1 -4Q2 0 0 4" fill="none" stroke="#dcc08a" stroke-width="1"/>`);
      return one(-9, -3, -20) + one(8, -6, 40) + one(2, 9, 100);
    },
    frischkaese(s) {
      const d = blob(16, 13, s, 8, .12);
      return shadow(d) + `<path d="${d}" fill="#fffdf6" stroke="#e3dcc8" stroke-width="1"/><path d="M-9 1C-5 -5 3 5 9 -1" fill="none" stroke="#e2d9c0" stroke-width="2" stroke-linecap="round"/>`;
    },
    feta() {
      const w = (x, y, r, s) => at(x, y, r, s, `<rect x="-7" y="-6" width="16" height="15" rx="2" fill="#1a0d04" opacity=".3"/><rect x="-9" y="-9" width="17" height="15" rx="2" fill="#fffefa" stroke="#d9d2bf" stroke-width="1"/><path d="M-9 3H8V4.5A1.6 1.6 0 0 1 6.5 6H-7.500A1.6 1.6 0 0 1 -9 4.500Z" fill="#dcd4bf"/><circle cx="-3" cy="-4" r="1" fill="#d8cfb6"/><circle cx="3" cy="-1" r="1.3" fill="#e0d8c2"/><path d="M-7 -9H6" stroke="#cf9440" stroke-width="2" opacity=".6" stroke-linecap="round"/>`);
      return w(-9, -5, -14, .95) + w(10, -6, 18, .85) + w(1, 9, 6, .95);
    },
    birne() {
      const d = "M0 -22C6 -22 7 -13 9 -7C12 1 17 5 15 13C13 21 -13 21 -15 13C-17 5 -12 1 -9 -7C-7 -13 -6 -22 0 -22Z";
      return shadow(d) + `<path d="${d}" fill="url(#g-birne)" stroke="#9fae3e" stroke-width="2.2"/><path d="M0 1C5 1 6 12 0 14C-6 12 -5 1 0 1Z" fill="#efe3a8" stroke="#d3c270" stroke-width="1"/><ellipse cx="-1.6" cy="8" rx="1.2" ry="2.6" fill="#5a3516"/><ellipse cx="2" cy="8" rx="1.2" ry="2.6" fill="#5a3516"/><path d="M-6 -8C-5 -14 -3 -18 0 -19" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" opacity=".7"/>`;
    },
    ziege(s) {
      const d = blob(20, 19, s, 11, .04);
      return shadow(d) + `<path d="${d}" fill="#fffdf4" stroke="#d8b878" stroke-width="2.6"/><path d="${blob(15, 14, s + 2, 10, .08)}" fill="none" stroke="#e8b865" stroke-width="3" opacity=".5"/><ellipse cx="5" cy="5" rx="7" ry="5" fill="url(#g-braun)" opacity=".7"/><path d="M-10 -8C-6 -12 2 -13 7 -11" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round"/>`;
    },
    walnuss() {
      const d = "M0 -14C9 -17 17 -9 15 -1C18 7 9 15 0 12C-9 15 -18 7 -15 -1C-17 -9 -9 -17 0 -14Z";
      return shadow(d) + `<path d="${d}" fill="url(#g-nuss)" stroke="#5b3413" stroke-width="1.5"/><path d="M0 -13V11M-3 -9C-9 -11 -12 -5 -8 -3C-13 -1 -11 6 -7 5C-8 9 -3 10 -3 7M3 -9C9 -11 12 -5 8 -3C13 -1 11 6 7 5C8 9 3 10 3 7" fill="none" stroke="#6a3e18" stroke-width="1.8" stroke-linecap="round"/>`;
    },
    beeren() {
      const b = (x, y) => `<circle cx="${x + 1}" cy="${y + 2}" r="6" fill="#1a0d04" opacity=".3"/><circle cx="${x}" cy="${y}" r="6" fill="url(#g-beere)"/><circle cx="${x - 2}" cy="${y - 2}" r="1.5" fill="#fff" opacity=".85"/>`;
      return b(-7, -4) + b(7, -5) + b(1, 7);
    },
    rosmarin() {
      let t = `<path d="M-21 7Q0 0 21 -7" fill="none" stroke="#6b5a34" stroke-width="1.8" stroke-linecap="round"/>`;
      for (let i = 0; i < 10; i++) {
        const x = -18 + i * 4, y = 6 - i * 1.35;
        t += `<path d="M${x} ${f(y)}l5 -9M${x} ${f(y)}l7 7" stroke="${i % 2 ? "#4a7040" : "#6a9358"}" stroke-width="2.2" stroke-linecap="round"/>`;
      }
      return t;
    },
    honig() {
      return `<path d="M-20 -8C-12 -18 -8 8 0 -4S12 -14 9 4S18 14 21 4" fill="none" stroke="#c8740c" stroke-width="7" stroke-linecap="round" opacity=".9"/><path d="M-20 -8C-12 -18 -8 8 0 -4S12 -14 9 4S18 14 21 4" fill="none" stroke="#ffb52e" stroke-width="4.5" stroke-linecap="round"/><path d="M-18 -10C-13 -14 -10 -4 -6 -3" fill="none" stroke="#ffeab0" stroke-width="1.5" stroke-linecap="round"/>`;
    },
    apfel() {
      const d = "M-18 6C-16 -10 -4 -16 4 -15C14 -13 20 -4 18 7C10 1 -8 0 -18 6Z";
      return shadow(d) + `<path d="${d}" fill="url(#g-apfel)" stroke="#c98f3c" stroke-width="1"/><path d="M-17 4C-15 -10 -4 -15.5 4 -14.500C13 -12.5 19 -4 17.5 5" fill="none" stroke="#c0392b" stroke-width="3.4" stroke-linecap="round"/><circle cx="-4" cy="-4" r="1.2" fill="#8a4b17" opacity=".7"/><circle cx="4" cy="-7" r="1" fill="#8a4b17" opacity=".7"/><circle cx="8" cy="-2" r="1.2" fill="#8a4b17" opacity=".7"/>`;
    },
    streusel(s) {
      const r = rng(s); let t = "";
      for (let i = 0; i < 7; i++) {
        const d = blob(5 + r() * 4, 4.5 + r() * 3, s + i * 11, 7, .22), x = -13 + r() * 26, y = -12 + r() * 24;
        t += `<g transform="translate(${f(x)} ${f(y)})">${shadow(d)}<path d="${d}" fill="${["#e0a64e", "#cf8d36", "#eab964"][i % 3]}" stroke="#9c611d" stroke-width="1"/><path d="M-3 -2Q0 -4 2 -3" stroke="#fbe0a4" stroke-width="1.3" fill="none" stroke-linecap="round"/></g>`;
      }
      return t;
    },
    vanille() {
      return `<path d="M-20 2C-14 -14 -4 -12 -3 -2S8 10 10 -2S20 -8 21 2" fill="none" stroke="#d9b04a" stroke-width="8" stroke-linecap="round" opacity=".8"/><path d="M-20 2C-14 -14 -4 -12 -3 -2S8 10 10 -2S20 -8 21 2" fill="none" stroke="#fff0b3" stroke-width="5.6" stroke-linecap="round"/><circle cx="-10" cy="-8" r=".9" fill="#5a3b16"/><circle cx="3" cy="4" r=".9" fill="#5a3b16"/>`;
    },
    keks() {
      let z = ""; const w = 21, h = 17;
      for (let i = 0; i < 7; i++) z += `<circle cx="${f(-w + 3 + i * 6)}" cy="${-h}" r="3.4"/><circle cx="${f(-w + 3 + i * 6)}" cy="${h}" r="3.4"/>`;
      for (let i = 0; i < 6; i++) z += `<circle cx="${-w}" cy="${f(-h + 2 + i * 6)}" r="3.4"/><circle cx="${w}" cy="${f(-h + 2 + i * 6)}" r="3.4"/>`;
      let p = ""; for (let y = -1; y < 2; y++) for (let x = -2; x < 3; x++) p += `<circle cx="${x * 7.5}" cy="${y * 9}" r="1.3"/>`;
      return `<g transform="translate(1.5 3)" fill="#1a0d04" opacity=".3"><rect x="-22" y="-18" width="44" height="36" rx="4"/></g><g fill="#d99f4c">${z}</g><rect x="-21" y="-17" width="42" height="34" rx="2" fill="url(#g-keks)"/><g fill="#9b6322">${p}</g>`;
    },
    schoko() {
      const q = (x, y) => `<rect x="${x}" y="${y}" width="16" height="16" rx="2.5" fill="url(#g-schoko)" stroke="#23100a" stroke-width="1"/><rect x="${x + 3}" y="${y + 3}" width="10" height="10" rx="1.5" fill="none" stroke="#8a5238" stroke-width="1.2"/>`;
      return `<rect x="-15" y="-13" width="34" height="34" rx="3" fill="#1a0d04" opacity=".35"/>` + q(-17, -17) + q(0, -17) + q(-17, 0) + q(0, 0);
    },
    marshmallow(s) {
      const m = (x, y, r, k) => at(x, y, r, k, `<rect x="-9" y="-6" width="21" height="19" rx="7" fill="#1a0d04" opacity=".3"/><rect x="-11" y="-10" width="21" height="19" rx="7" fill="url(#g-marsh)" stroke="#e6d2bd" stroke-width="1"/><ellipse cx="0" cy="-2" rx="7.5" ry="5.5" fill="url(#g-braun)" opacity=".85"/><path d="M-6 -7C-3 -9 3 -9 6 -7" stroke="#fff" stroke-width="1.8" stroke-linecap="round" fill="none"/>`);
      return m(-9, -7, -12, .92) + m(10, -5, 16, .88) + m(0, 10, 4, .95);
    }
  };

  /* gemeinsame Farbverläufe */
  const rad = (id, stops, extra = "") => `<radialGradient id="g-${id}" cx=".38" cy=".32" r=".8" ${extra}>${stops.map(([o, c, a]) => `<stop offset="${o}" stop-color="${c}"${a !== undefined ? ` stop-opacity="${a}"` : ""}/>`).join("")}</radialGradient>`;
  const DEFS = `<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
    ${rad("kartoffel", [[0, "#fdeaa3"], [.65, "#f4cf6a"], [1, "#dda63c"]])}
    ${rad("pilz", [[0, "#f6e7cf"], [.7, "#dcbf98"], [1, "#b38a5c"]])}
    ${rad("rind", [[0, "#8a4a33"], [.7, "#64301f"], [1, "#401b10"]])}
    ${rad("aioli", [[0, "#fffdf0"], [.7, "#fbf0c8"], [1, "#ecd99a"]])}
    ${rad("kaese", [[0, "#ffe894"], [.55, "#ffd052"], [1, "#f0a92c"]])}
    ${rad("mozza", [[0, "#ffffff"], [.7, "#fff8e6"], [1, "#f0dfb8"]])}
    ${rad("zucchini", [[0, "#f3f3bf"], [.7, "#e2e79b"], [1, "#b9cc6a"]])}
    ${rad("tomate", [[0, "#f0573a"], [.6, "#d1321f"], [1, "#a11d12"]])}
    ${rad("birne", [[0, "#fffbe0"], [.75, "#f6edb0"], [1, "#dfd670"]])}
    ${rad("nuss", [[0, "#d6a062"], [.65, "#b67a3c"], [1, "#87501f"]])}
    ${rad("beere", [[0, "#ff6a5c"], [.6, "#c91f2e"], [1, "#7c0c1c"]])}
    ${rad("apfel", [[0, "#fdeeb4"], [.7, "#f4d27a"], [1, "#dfa745"]])}
    ${rad("keks", [[0, "#f4cd86"], [.7, "#e6b15c"], [1, "#cf9340"]])}
    ${rad("schoko", [[0, "#6f3e28"], [.7, "#4d2718"], [1, "#35170d"]])}
    ${rad("marsh", [[0, "#ffffff"], [.7, "#fff6ee"], [1, "#f3dccb"]])}
    <radialGradient id="g-braun"><stop offset="0" stop-color="#8f4310" stop-opacity=".85"/><stop offset=".55" stop-color="#b8641b" stop-opacity=".6"/><stop offset="1" stop-color="#d88a2c" stop-opacity="0"/></radialGradient>
    <linearGradient id="g-pfanne" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5b5a60"/><stop offset=".35" stop-color="#2b2a2f"/><stop offset="1" stop-color="#121115"/></linearGradient>
    <linearGradient id="g-boden" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1b1a1d"/><stop offset="1" stop-color="#323137"/></linearGradient>
    <linearGradient id="g-griff" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#19181b"/><stop offset=".4" stop-color="#56555c"/><stop offset="1" stop-color="#1c1b1f"/></linearGradient>
    <clipPath id="c-pfanne"><rect x="23" y="19" width="194" height="166" rx="27"/></clipPath>
  </defs></svg>`;

  /* Käsefläche, die beim Backen bräunt: k = [x, y, rx, ry, seed] */
  function schmelz(list, fill, stroke, op = .93) {
    let a = "", b = "";
    list.forEach(([x, y, rx, ry, s], i) => {
      const d = blob(rx, ry, s, 11, .17), r = rng(s + 9);
      a += `<g transform="translate(${x} ${y})"><path d="${d}" transform="translate(1.5 3.5)" fill="#3a1d05" opacity=".3"/><path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="1.2" opacity="${op}"/><path d="M${f(-rx * .55)} ${f(-ry * .52)}C${f(-rx * .25)} ${f(-ry * .82)} ${f(rx * .2)} ${f(-ry * .82)} ${f(rx * .45)} ${f(-ry * .6)}" fill="none" stroke="#fffbe0" stroke-width="2.6" stroke-linecap="round" opacity=".7"/></g>`;
      const n = Math.max(3, Math.round(rx / 8));
      for (let j = 0; j < n; j++) {
        const w = 6 + r() * rx * .28, an = r() * 6.28, q = Math.sqrt(r()) * .66;
        b += `<ellipse cx="${f(x + Math.cos(an) * rx * q)}" cy="${f(y + Math.sin(an) * ry * q)}" rx="${f(w)}" ry="${f(w * .68)}" fill="url(#g-braun)"/>`;
      }
      for (let j = 0; j < n; j++) {
        const an = r() * 6.28, q = r() * .7, w = 1.6 + r() * 2.6;
        b += `<circle cx="${f(x + Math.cos(an) * rx * q)}" cy="${f(y + Math.sin(an) * ry * q)}" r="${f(w)}" fill="#ffe9a0" opacity=".55" stroke="#a85c18" stroke-width=".9"/>`;
      }
    });
    return a + `<g class="braun">${b}</g>`;
  }
  const p = (n, x, y, rot = 0, s = 1, seed = 1) => at(x, y, rot, s, Z[n](seed));
  const reihe = (n, pts, s0 = 1) => pts.map(([x, y, r = 0, s = 1], i) => p(n, x, y, r, s, s0 + i * 13)).join("");
  const RACL = ["url(#g-kaese)", "#e09c28"], MOZ = ["url(#g-mozza)", "#e6d4a8"];

  const KART = [[48, 46, 10, 1.15], [92, 40, 50, 1.1], [138, 45, 20, 1.15], [186, 44, 70, 1.12], [44, 92, 80, 1.12], [196, 92, 15, 1.12], [46, 142, 30, 1.15], [92, 156, 60, 1.12], [142, 158, 5, 1.12], [190, 148, 45, 1.15], [90, 96, 25, 1.1], [142, 100, 65, 1.1]];

  const PFANNE = {
    klassiker: () => reihe("kartoffel", KART, 3)
      + reihe("speck", [[70, 66, -24, 1.05], [176, 118, 30, 1.05]], 1)
      + schmelz([[116, 104, 62, 44, 21], [64, 128, 30, 24, 34], [176, 68, 32, 24, 8]], ...RACL)
      + reihe("pilz", [[84, 88, -18, 1.02], [132, 74, 22, 1.05], [156, 122, 60, 1], [102, 136, -40, .98]], 1)
      + reihe("speck", [[116, 108, 12, .95], [58, 140, -30, .9], [190, 92, 70, .85]], 1)
      + reihe("aioli", [[168, 88, 0, .74], [74, 116, 40, .66]], 4)
      + p("thymian", 126, 142, -16, 1.1, 3) + p("thymian", 82, 60, 24, .95, 8),
    rind: () => reihe("kartoffel", KART, 7)
      + schmelz([[84, 82, 48, 38, 41], [158, 122, 50, 38, 12], [60, 142, 30, 24, 5], [180, 58, 28, 22, 77]], ...RACL)
      + p("zwiebel", 122, 100, -10, 1.35, 5) + p("zwiebel", 62, 112, 60, 1.05, 9) + p("zwiebel", 178, 142, 20, 1.05, 14)
      + reihe("rind", [[92, 70, -24, 1.18], [148, 78, 30, 1.18], [104, 136, 14, 1.18], [172, 110, -48, 1.08]], 2)
      + reihe("pilz", [[56, 80, -30, .95], [138, 122, 24, 1], [190, 76, 14, .85], [68, 152, 50, .85]], 1)
      + reihe("aioli", [[120, 98, 0, .72]], 6),
    parmigiana: () => `<rect x="20" y="16" width="200" height="172" fill="#b3261a"/>` + reihe("tomate", [[60, 50, 0, 2], [150, 60, 40, 2.1], [90, 140, 80, 2.1], [180, 144, 10, 2]], 3)
      + reihe("zucchini", [[52, 50, 0, 1.18], [98, 46, 30, 1.18], [146, 50, 60, 1.18], [190, 52, 10, 1.14], [46, 100, 40, 1.16], [94, 98, 70, 1.18], [144, 102, 15, 1.18], [192, 104, 50, 1.14], [54, 150, 20, 1.18], [102, 152, 0, 1.18], [150, 154, 35, 1.18], [194, 150, 80, 1.1]], 5)
      + reihe("tomate", [[74, 74, 0, .8], [168, 78, 30, .8], [122, 128, 60, .85], [172, 132, 0, .6]], 9)
      + schmelz([[92, 76, 34, 26, 51], [156, 112, 38, 28, 18], [72, 138, 28, 20, 66], [178, 56, 22, 17, 31]], ...MOZ)
      + p("parmesan", 124, 66, 0, 1.2, 3) + p("parmesan", 104, 118, 40, 1.2, 8) + p("parmesan", 186, 142, 0, 1, 12)
      + p("basilikum", 126, 98, 0, 1.25) + p("basilikum", 62, 98, -60, .75) + p("basilikum", 186, 84, 70, .7),
    spinat: () => reihe("kartoffel", KART, 11)
      + reihe("spinat", [[60, 62, 0, 1.25], [118, 56, 40, 1.25], [176, 70, 80, 1.25], [82, 116, 20, 1.3], [146, 122, 60, 1.35], [188, 132, 0, 1.1], [54, 146, 90, 1.1], [114, 154, 0, 1]], 3)
      + schmelz([[104, 88, 32, 24, 14], [164, 104, 30, 22, 27], [78, 148, 26, 18, 38]], ...MOZ)
      + reihe("frischkaese", [[142, 66, 0, .8], [116, 128, 30, .75], [56, 100, 0, .7]], 3)
      + p("feta", 84, 74, 10, 1.05) + p("feta", 168, 132, -30, 1.1) + p("feta", 184, 66, 50, .85) + p("feta", 62, 128, 70, .8)
      + p("knoblauch", 128, 98, 0, .8) + p("knoblauch", 102, 158, 50, .65),
    aioli: () => reihe("kartoffel", KART, 19)
      + schmelz([[86, 78, 48, 36, 91], [152, 118, 54, 38, 23], [70, 142, 34, 24, 16], [178, 58, 30, 23, 48]], ...RACL)
      + reihe("aioli", [[74, 72, 0, 1.1], [138, 64, 50, .95], [120, 118, 20, 1.25], [180, 112, 80, .95], [72, 146, 0, .85]], 5),
    ziege: () => reihe("birne", [[56, 56, -32, 1.25], [102, 52, 10, 1.22], [150, 54, 40, 1.22], [194, 66, 80, 1.15], [48, 118, -70, 1.2], [96, 146, 160, 1.2], [150, 148, -150, 1.22], [194, 132, 110, 1.15]], 1)
      + reihe("ziege", [[82, 92, 0, 1.4], [152, 96, 70, 1.45], [116, 138, 130, 1.15], [186, 144, 0, .9]], 6)
      + reihe("walnuss", [[118, 72, 14, .88], [54, 136, 60, .8], [170, 66, -30, .78], [154, 134, 80, .82]], 1)
      + p("beeren", 116, 108, 0, .8) + p("beeren", 56, 86, 70, .65) + p("beeren", 196, 100, 30, .7)
      + p("rosmarin", 92, 116, -30, 1) + p("rosmarin", 172, 116, 50, .85)
      + at(104, 92, 0, 1, `<path d="M-46 -22C-18 -50 -8 32 18 0S62 -40 66 16S26 46 6 40" fill="none" stroke="#c8740c" stroke-width="6" stroke-linecap="round" opacity=".8"/><path d="M-46 -22C-18 -50 -8 32 18 0S62 -40 66 16S26 46 6 40" fill="none" stroke="#ffbe3d" stroke-width="3.6" stroke-linecap="round"/>`),
    crumble: () => `<rect x="20" y="16" width="200" height="172" fill="#c98a35"/>` + reihe("apfel", [[52, 50, 0, 1.2], [100, 44, 30, 1.2], [150, 48, -20, 1.2], [194, 60, 50, 1.15], [46, 100, 80, 1.2], [96, 96, -40, 1.2], [146, 100, 120, 1.2], [194, 112, -70, 1.15], [56, 150, 20, 1.2], [106, 152, -10, 1.2], [156, 152, 40, 1.2], [196, 156, 0, 1.05]], 1)
      + reihe("streusel", [[76, 70, 0, 1.25], [128, 72, 40, 1.3], [172, 82, 80, 1.2], [70, 124, 20, 1.3], [124, 122, 60, 1.35], [174, 130, 10, 1.25], [100, 98, 90, 1.1], [150, 104, 30, 1.1]], 4)
      + `<g class="braun">${[[70, 78, 16], [130, 70, 18], [172, 128, 17], [112, 126, 18], [60, 138, 13]].map(([x, y, r]) => `<ellipse cx="${x}" cy="${y}" rx="${r}" ry="${r * .7}" fill="url(#g-braun)" opacity=".7"/>`).join("")}</g>`
      + at(120, 100, 0, 1, `<path d="M-66 -34C-44 -62 -32 34 -8 -14S30 -44 26 20S58 44 68 4" fill="none" stroke="#c99a35" stroke-width="10" stroke-linecap="round" opacity=".6"/><path d="M-66 -34C-44 -62 -32 34 -8 -14S30 -44 26 20S58 44 68 4" fill="none" stroke="#fff0b3" stroke-width="7.4" stroke-linecap="round"/><path d="M-62 -38C-50 -48 -42 -18 -34 -10M12 -26C22 -28 26 -12 26 0" fill="none" stroke="#fffdf0" stroke-width="2" stroke-linecap="round"/>`),
    smores: () => reihe("keks", [[76, 62, -4, 1.75], [164, 64, 5, 1.7], [78, 142, 5, 1.75], [166, 142, -4, 1.7]], 1)
      + reihe("schoko", [[84, 74, -8, 1.45], [158, 78, 10, 1.4], [118, 134, 4, 1.4]], 1)
      + reihe("marshmallow", [[82, 74, 0, 1.3], [160, 76, 24, 1.3], [118, 124, -10, 1.4], [62, 138, 30, .85], [182, 138, -30, .9]], 1)
      + `<g class="braun">${[[72, 62, 12], [96, 78, 12], [150, 68, 13], [172, 82, 11], [110, 116, 13], [124, 138, 13]].map(([x, y, r]) => `<ellipse cx="${x}" cy="${y}" rx="${r}" ry="${r * .7}" fill="url(#g-braun)" opacity=".75"/>`).join("")}</g>`
  };

  function pfanne(id, label) {
    return `<svg class="pf" viewBox="0 0 240 226" role="img" aria-label="${label || ""}">
      <rect x="104" y="188" width="32" height="36" rx="10" fill="url(#g-griff)"/><rect x="117" y="196" width="4" height="22" rx="2" fill="#fff" opacity=".16"/>
      <rect x="10" y="6" width="220" height="192" rx="38" fill="url(#g-pfanne)"/>
      <rect x="11.5" y="7.5" width="217" height="189" rx="36.5" fill="none" stroke="#fff" stroke-opacity=".22" stroke-width="1.5"/>
      <rect x="22" y="18" width="196" height="168" rx="28" fill="url(#g-boden)"/>
      <g clip-path="url(#c-pfanne)">${PFANNE[id]()}<rect x="21" y="17" width="198" height="170" rx="28" fill="none" stroke="#0b0706" stroke-opacity=".5" stroke-width="7"/></g>
    </svg>`;
  }
  const zutat = n => `<svg class="zt" viewBox="-28 -28 56 56" aria-hidden="true">${Z[n](7)}</svg>`;

  window.BILDER = { DEFS, pfanne, zutat };
})();
