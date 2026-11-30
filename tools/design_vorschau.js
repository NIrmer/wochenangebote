// ===== Design-Vorschau: Hintergrund x Stil x Hell/Dunkel (nur im Branch design-vorschlaege) =====
const BGS = __BGS__;
const IMGS = __IMGS__;
const STILE = [["karten", "Glas-Karten"], ["apple", "Apple-Regel"]];
const ST = { bg: 0, stil: "karten", modus: "hell" };
// Helle Varianten – alle zielen auf bessere Lesbarkeit über Fotos
const MODI = [["dunkel", "☾ Dunkel"], ["hell", "☀ Hell"], ["schleier", "☀ Starker Schleier"], ["band", "☀ Foto nur oben"],
              ["tint", "☀ Helles Glas"], ["duo", "☀ Entsättigt"], ["vignette", "☀ Heller Kern"]];
function hellVariante(c, v) {
  if (v === "schleier") return { ...c, blur: 12, veil: .62 };
  if (v === "band") return { ...c, blur: 6, veil: .4, band: true };
  if (v === "tint") return { ...c, blur: 6, veil: .25 };
  if (v === "duo") return { ...c, blur: 5, veil: .28, filter: "grayscale(.9) sepia(.15) brightness(1.18) contrast(.85)" };
  if (v === "vignette") return { ...c, blur: 5, veil: 0, vignette: true };
  return c;
}
document.body.insertAdjacentHTML("afterbegin", `<div id="bgl" aria-hidden="true"></div>`);
// Lensing: Verschiebungskarte = neutral (128/128) in der Mitte, Rot/Grün-Verlauf nur am Rand -> Licht wird nur am Rand gebrochen
{ const map = encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" preserveAspectRatio="none">
<defs><linearGradient id="r"><stop offset="0" stop-color="#000"/><stop offset="1" stop-color="#f00"/></linearGradient>
<linearGradient id="g" x2="0" y2="1"><stop offset="0" stop-color="#000"/><stop offset="1" stop-color="#0f0"/></linearGradient>
<filter id="b"><feGaussianBlur stdDeviation="6"/></filter></defs>
<rect width="100" height="100" fill="url(#r)"/><rect width="100" height="100" fill="url(#g)" style="mix-blend-mode:screen"/>
<rect x="11" y="11" width="78" height="78" rx="14" fill="rgb(128,128,128)" filter="url(#b)"/></svg>`);
  document.body.insertAdjacentHTML("afterbegin", `<svg width="0" height="0" style="position:absolute" aria-hidden="true">
  <filter id="lens" x="0" y="0" width="1" height="1" primitiveUnits="objectBoundingBox" color-interpolation-filters="sRGB">
    <feImage href="data:image/svg+xml,${map}" x="0" y="0" width="1" height="1" preserveAspectRatio="none" result="map"/>
    <feDisplacementMap in="SourceGraphic" in2="map" scale=".06" xChannelSelector="R" yChannelSelector="G" result="d"/>
    <feColorMatrix in="d" type="saturate" values="1.25"/></filter></svg>`);
  if (navigator.userAgentData?.brands?.some(b => /Chromium|Google Chrome|Edge/.test(b.brand))) document.documentElement.classList.add("lens");
}
function baueHintergrund(c) {
  let r = 7; const rnd = () => (r = (r * 9301 + 49297) % 233280) / 233280;
  const bg = c.foto ? `url(${IMGS[c.foto]}) ${c.pos || "center"} / cover` : c.bg;
  let h = `<div class="b${c.band ? " band" : ""}" style="background:${bg};filter:blur(${c.blur || 0}px) ${c.filter || "saturate(1.1)"}"></div>`;
  if (c.emo) {
    const emo = [...c.emo], n = c.n || 24, sp = 4;
    h += `<div class="ems" style="filter:blur(${c.emblur || 0}px)">`;
    for (let k = 0; k < n; k++) h += `<span class="em" style="font-size:${c.size || 120}px;left:${(k % sp) * 27 - 8 + rnd() * 14}%;top:${Math.floor(k / sp) * (100 / Math.ceil(n / sp)) - 6 + rnd() * 8}%;transform:rotate(${rnd() * 70 - 35}deg) scale(${.7 + rnd() * .7})">${emo[k % emo.length]}</span>`;
    h += `</div>`;
  }
  if (c.bokeh) for (let k = 0; k < (c.n || 30); k++) {
    const s = 30 + rnd() * 140;
    h += `<span class="bk" style="width:${s}px;height:${s}px;left:${rnd() * 100 - 5}%;top:${rnd() * 100 - 5}%;background:${c.bokeh[k % c.bokeh.length]};opacity:${.25 + rnd() * .55};filter:blur(10px);mix-blend-mode:${c.mix || "screen"}"></span>`;
  }
  if (c.veil) h += `<div class="veil${c.band ? " band" : ""}" style="background:${c.veil > 0 ? `rgba(255,255,255,${c.veil})` : `rgba(0,0,0,${-c.veil})`}"></div>`;
  if (c.vignette) h += `<div class="veil" style="background:radial-gradient(75% 85% at 50% 55%, rgba(255,255,255,.82) 0%, rgba(255,255,255,.66) 55%, rgba(255,255,255,.1) 100%)"></div>`;
  document.querySelector("#bgl").innerHTML = h;
}
function zeige() {
  const de = document.documentElement, b = BGS[ST.bg];
  if (!MODI.some(m => m[0] === ST.modus)) ST.modus = "hell";
  const dunkel = ST.modus === "dunkel";
  de.dataset.theme = dunkel ? "clear-nacht" : "clear";
  de.dataset.layer = "1"; de.dataset.clear = ST.stil; de.dataset.modus = dunkel ? "dunkel" : "hell"; de.dataset.hell = ST.modus;
  baueHintergrund(dunkel ? { ...b.dunkel, pos: b.pos } : hellVariante({ ...b.hell, pos: b.pos }, ST.modus));
  document.querySelector("#tname").innerHTML = b.name + `<small>${ST.bg + 1}/${BGS.length} · ${b.credit.replace(" / Unsplash", "")}</small>`;
  document.querySelector("#tstil").textContent = STILE.find(x => x[0] === ST.stil)[1];
  document.querySelector("#tmodus").textContent = MODI.find(m => m[0] === ST.modus)[1];
  const meta = document.querySelector('meta[name="theme-color"]'); if (meta) meta.content = ST.modus === "dunkel" ? "#120e0c" : "#f3efe8";
  try { localStorage.setItem("design2", JSON.stringify(ST)); } catch {}
}
document.body.insertAdjacentHTML("beforeend", `<div class="themebar" role="group" aria-label="Design wählen">
  <button class="pfeil" id="tprev" aria-label="Vorheriger Hintergrund">‹</button><button class="name" id="tname"></button>
  <button class="pfeil" id="tnext" aria-label="Nächster Hintergrund">›</button>
  <button class="opt" id="tstil" aria-label="Stil wechseln"></button><button class="opt mod" id="tmodus" aria-label="Hell/Dunkel-Variante"></button></div>`);
const weiter = d => { ST.bg = (ST.bg + d + BGS.length) % BGS.length; zeige(); };
document.querySelector("#tprev").onclick = () => weiter(-1);
document.querySelector("#tnext").onclick = () => weiter(1);
document.querySelector("#tname").onclick = () => weiter(1);
document.querySelector("#tstil").onclick = () => { ST.stil = ST.stil === "karten" ? "apple" : "karten"; zeige(); };
document.querySelector("#tmodus").onclick = () => { const i = MODI.findIndex(m => m[0] === ST.modus); ST.modus = MODI[(i + 1) % MODI.length][0]; zeige(); };
document.addEventListener("keydown", e => { if (e.key === "ArrowRight") weiter(1); if (e.key === "ArrowLeft") weiter(-1); });
{ const q = new URLSearchParams(location.search);
  try { Object.assign(ST, JSON.parse(localStorage.getItem("design2") || "{}")); } catch {}
  if (q.get("bg")) ST.bg = Math.max(0, BGS.findIndex(b => b.id === q.get("bg")));
  if (q.get("stil")) ST.stil = q.get("stil");
  if (q.get("modus")) ST.modus = q.get("modus");
  if (!BGS[ST.bg]) ST.bg = 0;
  zeige(); }
