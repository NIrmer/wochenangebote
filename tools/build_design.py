import json, base64, os, re, copy
R = "/home/claude/wochenangebote"
src = open(f"{R}/index.html", encoding="utf-8").read()
d = json.load(open(f"{R}/angebote.json"))

# ---------- Dummy-Daten: je Markt 9 Highlights (mit Bild als data-URI) + 6 weitere ----------
def uri(p):
    if not p or p.startswith("http") or not os.path.exists(f"{R}/{p}"): return None
    return "data:image/webp;base64," + base64.b64encode(open(f"{R}/{p}", "rb").read()).decode()
dd = copy.deepcopy(d)
dd["hinweise"] = "Dies ist eine Design-Vorschau mit Beispieldaten."
dd["ausgeblendet"] = []
for m in dd["maerkte"]:
    seen, hl = set(), []
    for a in m["angebote"]:
        if a["gruppe"] in seen and len(hl) < 6: continue
        seen.add(a["gruppe"]); hl.append(a)
        if len(hl) >= 9: break
    for a in hl:
        a["bild"] = uri(a["bild"]); a["prospekt"] = a["bild"]
    m["angebote"] = hl
    w = [a for a in m["weitere"] if a.get("preis")][:6]
    for a in w: a["bild"] = None; a["prospekt"] = None
    m["weitere"] = w

# ---------- Themes: alle "Liquid Glass" (durchscheinende, unscharfe Flächen über farbigem Hintergrund) ----------
THEMES = [
  # id, Name, Farbschema, Variablen, Hintergrund (Ebenen)
  ("aktuell", "Aktuell", "light", None, None),
  ("aurora", "Aurora", "light",
   dict(bg="#eef0fb", text="#1d1b2e", muted="#5f5b78", accent="#6d4aff", accent_soft="rgba(109,74,255,.14)",
        surface="rgba(255,255,255,.55)", surface2="rgba(255,255,255,.35)", border="rgba(255,255,255,.75)", line="rgba(80,70,140,.14)",
        chip="rgba(255,255,255,.5)", pic="rgba(255,255,255,.85)", bar="rgba(245,244,255,.55)", hl="rgba(255,255,255,.9)", shadow="rgba(60,40,140,.12)",
        ok="#16865a", ok_soft="rgba(22,134,90,.14)", warn="#a05a00", warn_soft="rgba(255,170,60,.22)"),
   "radial-gradient(60% 50% at 10% 10%, #ffd1e8 0%, transparent 60%), radial-gradient(55% 45% at 90% 15%, #c9d8ff 0%, transparent 60%),"
   "radial-gradient(60% 50% at 80% 85%, #c8f5e4 0%, transparent 60%), radial-gradient(50% 40% at 15% 90%, #e5d4ff 0%, transparent 60%), #eef0fb"),
  ("tiefsee", "Tiefsee", "dark",
   dict(bg="#06141f", text="#e8f6ff", muted="#8fb2c6", accent="#3ad6ff", accent_soft="rgba(58,214,255,.16)",
        surface="rgba(20,55,80,.45)", surface2="rgba(20,55,80,.28)", border="rgba(150,220,255,.18)", line="rgba(150,220,255,.14)",
        chip="rgba(120,200,255,.12)", pic="rgba(240,250,255,.92)", bar="rgba(6,25,40,.55)", hl="rgba(180,235,255,.22)", shadow="rgba(0,0,0,.35)",
        ok="#5ef0a8", ok_soft="rgba(94,240,168,.14)", warn="#ffc561", warn_soft="rgba(255,197,97,.16)"),
   "radial-gradient(70% 55% at 15% 0%, #0d5c7d 0%, transparent 65%), radial-gradient(60% 50% at 100% 40%, #0b3d6b 0%, transparent 60%),"
   "radial-gradient(70% 60% at 30% 100%, #06514f 0%, transparent 65%), linear-gradient(180deg, #071a29, #040c14)"),
  ("markt", "Markthalle", "light",
   dict(bg="#f4efe6", text="#2a2118", muted="#7a6c5c", accent="#e2551d", accent_soft="rgba(226,85,29,.13)",
        surface="rgba(255,252,246,.58)", surface2="rgba(255,252,246,.38)", border="rgba(255,255,255,.8)", line="rgba(120,90,50,.14)",
        chip="rgba(255,250,240,.6)", pic="rgba(255,255,255,.9)", bar="rgba(250,244,234,.6)", hl="rgba(255,255,255,.95)", shadow="rgba(110,70,20,.12)",
        ok="#2f7a4b", ok_soft="rgba(47,122,75,.14)", warn="#9a6400", warn_soft="rgba(240,180,0,.2)"),
   "radial-gradient(50% 45% at 0% 20%, #ffc49b 0%, transparent 60%), radial-gradient(45% 40% at 100% 0%, #ffe39a 0%, transparent 60%),"
   "radial-gradient(55% 50% at 90% 90%, #bfe3a8 0%, transparent 60%), radial-gradient(40% 35% at 20% 95%, #ffb3a1 0%, transparent 60%), #f4efe6"),
  ("neon", "Mitternacht", "dark",
   dict(bg="#0b0912", text="#f4f0ff", muted="#a49cbf", accent="#c6ff3d", accent_soft="rgba(198,255,61,.14)",
        surface="rgba(40,30,70,.42)", surface2="rgba(40,30,70,.26)", border="rgba(220,200,255,.16)", line="rgba(220,200,255,.12)",
        chip="rgba(200,170,255,.12)", pic="rgba(250,248,255,.93)", bar="rgba(15,10,28,.55)", hl="rgba(230,210,255,.2)", shadow="rgba(0,0,0,.45)",
        ok="#7dffb2", ok_soft="rgba(125,255,178,.14)", warn="#ffd36b", warn_soft="rgba(255,211,107,.16)"),
   "radial-gradient(50% 40% at 0% 0%, rgba(255,40,180,.55) 0%, transparent 65%), radial-gradient(55% 45% at 100% 30%, rgba(120,60,255,.55) 0%, transparent 65%),"
   "radial-gradient(50% 40% at 20% 100%, rgba(0,180,255,.35) 0%, transparent 65%), #0b0912"),
  ("salbei", "Salbei", "light",
   dict(bg="#e9efe6", text="#1d2a20", muted="#5f7064", accent="#2f7d4f", accent_soft="rgba(47,125,79,.14)",
        surface="rgba(250,253,248,.55)", surface2="rgba(250,253,248,.35)", border="rgba(255,255,255,.75)", line="rgba(40,80,50,.13)",
        chip="rgba(250,255,248,.55)", pic="rgba(255,255,255,.9)", bar="rgba(238,245,235,.6)", hl="rgba(255,255,255,.9)", shadow="rgba(30,70,40,.12)",
        ok="#2f7d4f", ok_soft="rgba(47,125,79,.14)", warn="#8a5a00", warn_soft="rgba(220,170,60,.22)"),
   "radial-gradient(55% 45% at 5% 5%, #cfe6c4 0%, transparent 60%), radial-gradient(50% 45% at 95% 20%, #f3e7c9 0%, transparent 60%),"
   "radial-gradient(60% 50% at 80% 95%, #b9dccb 0%, transparent 60%), #e9efe6"),
  ("sunset", "Sonnenuntergang", "dark",
   dict(bg="#2a1030", text="#fff4f0", muted="#f0c4c8", accent="#ffd166", accent_soft="rgba(255,209,102,.18)",
        surface="rgba(255,255,255,.14)", surface2="rgba(255,255,255,.08)", border="rgba(255,255,255,.28)", line="rgba(255,255,255,.18)",
        chip="rgba(255,255,255,.14)", pic="rgba(255,255,255,.92)", bar="rgba(70,20,60,.35)", hl="rgba(255,255,255,.35)", shadow="rgba(40,0,30,.3)",
        ok="#9dffc8", ok_soft="rgba(157,255,200,.16)", warn="#ffe08a", warn_soft="rgba(255,224,138,.18)"),
   "linear-gradient(160deg, #ff7e5f 0%, #d9467a 38%, #7b2d8f 70%, #2a1030 100%)"),
  ("graphit", "Graphit", "dark",
   dict(bg="#141517", text="#f2f2f3", muted="#9a9ca3", accent="#ff5a36", accent_soft="rgba(255,90,54,.15)",
        surface="rgba(255,255,255,.07)", surface2="rgba(255,255,255,.04)", border="rgba(255,255,255,.12)", line="rgba(255,255,255,.09)",
        chip="rgba(255,255,255,.08)", pic="rgba(245,245,247,.95)", bar="rgba(20,21,23,.6)", hl="rgba(255,255,255,.14)", shadow="rgba(0,0,0,.4)",
        ok="#5fd38d", ok_soft="rgba(95,211,141,.14)", warn="#f0b64a", warn_soft="rgba(240,182,74,.15)"),
   "radial-gradient(45% 35% at 85% 0%, rgba(255,90,54,.22) 0%, transparent 70%), radial-gradient(50% 40% at 0% 100%, rgba(90,120,255,.16) 0%, transparent 70%), #141517"),
]

# ---------- Varianten MIT Hintergrund-Motiv (damit der Glas-Effekt sichtbar wird) ----------
from PIL import Image, ImageFilter, ImageEnhance
import io, glob, random
def collage(dunkel=False):
    random.seed(7)
    files = sorted(glob.glob(f"{R}/img/*-p.webp")); random.shuffle(files)
    cols, rows, t = 6, 9, 180
    C = Image.new("RGB", (cols * t, rows * t), "white")
    k = 0
    for f in files:
        if k >= cols * rows: break
        try: im = Image.open(f).convert("RGB")
        except Exception: continue
        w, h = im.size; s0 = min(w, h)
        im = im.crop(((w - s0) // 2, (h - s0) // 2, (w + s0) // 2, (h + s0) // 2)).resize((t, t))
        C.paste(im, ((k % cols) * t, (k // cols) * t)); k += 1
    C = C.filter(ImageFilter.GaussianBlur(2))
    C = ImageEnhance.Color(C).enhance(1.35)
    if dunkel: C = ImageEnhance.Brightness(C).enhance(0.45)
    b = io.BytesIO(); C.save(b, "JPEG", quality=62)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
COLL_HELL, COLL_DUNKEL = collage(), collage(True)

GLAS_HELL = dict(bg="#f3efe8", text="#1d1a16", muted="#4f4840", accent="#e0481b", accent_soft="rgba(224,72,27,.16)",
        surface="rgba(255,255,255,.52)", surface2="rgba(255,255,255,.38)", border="rgba(255,255,255,.7)", line="rgba(0,0,0,.08)",
        chip="rgba(255,255,255,.5)", pic="rgba(255,255,255,.9)", bar="rgba(255,255,255,.45)", hl="rgba(255,255,255,.95)", shadow="rgba(0,0,0,.18)",
        ok="#1f7a45", ok_soft="rgba(31,122,69,.15)", warn="#8a5600", warn_soft="rgba(255,190,60,.3)")
GLAS_DUNKEL = dict(bg="#121212", text="#fbf7f2", muted="#d4cbc0", accent="#ffb347", accent_soft="rgba(255,179,71,.2)",
        surface="rgba(20,20,22,.42)", surface2="rgba(20,20,22,.3)", border="rgba(255,255,255,.2)", line="rgba(255,255,255,.14)",
        chip="rgba(255,255,255,.14)", pic="rgba(255,255,255,.92)", bar="rgba(15,15,17,.4)", hl="rgba(255,255,255,.22)", shadow="rgba(0,0,0,.45)",
        ok="#7ee2a8", ok_soft="rgba(126,226,168,.16)", warn="#ffd27a", warn_soft="rgba(255,210,122,.18)")
EMO_OBST = "🍊🥦🍋🍓🥕🍇🥑🍎🍆🫑🍌🥬🍅🍐🌽🍉🥝🍒"
NEU = [
  ("collage", "Marktcollage", "light", GLAS_HELL, f"url({COLL_HELL}) center / cover", "bild"),
  ("collage-dunkel", "Collage dunkel", "dark", GLAS_DUNKEL, f"url({COLL_DUNKEL}) center / cover", "bild"),
  ("obst", "Obst & Gemüse", "light", {**GLAS_HELL, "accent": "#d23c6a", "accent_soft": "rgba(210,60,106,.15)"},
   "radial-gradient(60% 50% at 0% 0%, #ffe2c2 0%, transparent 60%), radial-gradient(60% 50% at 100% 100%, #d4f2d0 0%, transparent 60%), #fff6ea", "emoji"),
  ("markise", "Markise", "light", {**GLAS_HELL, "accent": "#c4122e", "accent_soft": "rgba(196,18,46,.14)"},
   "repeating-linear-gradient(115deg, #e8363c 0 46px, #fff6ec 46px 92px)", "streifen"),
  ("lava", "Lava", "dark", {**GLAS_DUNKEL, "accent": "#ff8a3d"}, "#1a0f1f", "lava"),
]

css = ["/* ===== DESIGN-VORSCHLÄGE (Branch design-vorschlaege) ===== */"]
THEMES = THEMES[:1] + NEU + THEMES[1:]
for tid, name, scheme, v, bgimg, *_ in THEMES:
    if not v: continue
    css.append(f'''html[data-theme="{tid}"] {{ color-scheme: {scheme};
  --bg: {v["bg"]}; --surface: {v["surface"]}; --line: {v["line"]}; --text: {v["text"]}; --muted: {v["muted"]};
  --accent: {v["accent"]}; --accent-soft: {v["accent_soft"]}; --ok: {v["ok"]}; --ok-soft: {v["ok_soft"]};
  --warn: {v["warn"]}; --warn-soft: {v["warn_soft"]}; --chip: {v["chip"]}; --pic: {v["pic"]};
  --surface2: {v["surface2"]}; --glass-border: {v["border"]}; --glass-bar: {v["bar"]}; --glass-hl: {v["hl"]}; --glass-shadow: {v["shadow"]};
  --bgimg: {bgimg}; }}''')
css.append('''
html[data-theme]:not([data-theme="aktuell"]) body { background: var(--bg); }
html[data-theme]:not([data-theme="aktuell"]) body::before { content: ""; position: fixed; inset: -10%; z-index: -1; background: var(--bgimg); }
html[data-theme]:not([data-theme="aktuell"]) :is(.card, .tab, .search, .chips select, .toggle, .raster) {
  background: var(--surface); border: 1px solid var(--glass-border);
  -webkit-backdrop-filter: blur(22px) saturate(180%); backdrop-filter: blur(22px) saturate(180%);
  box-shadow: inset 0 1px 0 var(--glass-hl), 0 8px 28px -10px var(--glass-shadow); }
html[data-theme]:not([data-theme="aktuell"]) .card { border-radius: 20px; }
html[data-theme]:not([data-theme="aktuell"]) .card.normal { background: var(--surface2); box-shadow: inset 0 1px 0 var(--glass-hl); }
html[data-theme]:not([data-theme="aktuell"]) .pic { border-radius: 14px; }
html[data-theme]:not([data-theme="aktuell"]) .tab { border-radius: 14px; }
html[data-theme]:not([data-theme="aktuell"]) .search { border-radius: 999px; padding-left: 16px; }
html[data-theme]:not([data-theme="aktuell"]) .controls {
  background: var(--glass-bar); border-bottom: 1px solid var(--glass-border);
  -webkit-backdrop-filter: blur(26px) saturate(180%); backdrop-filter: blur(26px) saturate(180%);
  margin: 0 -16px; padding-left: 16px; padding-right: 16px; border-radius: 0 0 22px 22px; }
html[data-theme]:not([data-theme="aktuell"]) .tab[aria-pressed="true"] { background: var(--text); color: var(--bg); border-color: transparent; }
html[data-theme]:not([data-theme="aktuell"]) .chips select.aktiv { background: var(--accent); color: var(--bg); }
html[data-theme]:not([data-theme="aktuell"]) .pic .emo { background: var(--surface); -webkit-backdrop-filter: blur(10px); backdrop-filter: blur(10px); border-color: var(--glass-border); }
html[data-theme]:not([data-theme="aktuell"]) h2 { opacity: .9; }
html[data-theme]:not([data-theme="aktuell"]) .search::placeholder { color: var(--muted); opacity: .85; }
html[data-theme="sunset"] .search::placeholder { color: rgba(255,255,255,.75); }
html[data-theme="sunset"] h1 span, html[data-theme="neon"] h1 span { color: var(--accent); }
html[data-theme="tiefsee"] .now, html[data-theme="neon"] .now { color: var(--text); }
/* Hintergrund-Motive */
#bgl { position: fixed; inset: 0; z-index: -1; overflow: hidden; pointer-events: none; display: none; }
html[data-layer] #bgl { display: block; }
html[data-layer] body::before { display: none; }
#bgl .b { position: absolute; inset: -4%; background: var(--bgimg); }
html[data-layer="bild"] #bgl .b { filter: blur(1.5px) saturate(1.1); }
html[data-layer="streifen"] #bgl .b { filter: blur(1px); }
#bgl .em { position: absolute; font-size: 92px; line-height: 1; filter: saturate(1.3); }
html:not([data-layer="emoji"]) #bgl .em { display: none; }
#bgl .blob { position: absolute; width: 60vmax; height: 60vmax; border-radius: 50%; filter: blur(40px); opacity: .85; mix-blend-mode: screen; }
html:not([data-layer="lava"]) #bgl .blob { display: none; }
#bgl .blob:nth-child(1) { background: #ff3d6e; left: -20vmax; top: -10vmax; animation: lava1 22s ease-in-out infinite alternate; }
#bgl .blob:nth-child(2) { background: #ff9f1c; right: -25vmax; top: 20vh; animation: lava2 26s ease-in-out infinite alternate; }
#bgl .blob:nth-child(3) { background: #7b2ff7; left: 10vw; bottom: -30vmax; animation: lava3 30s ease-in-out infinite alternate; }
@keyframes lava1 { to { transform: translate(30vw, 40vh) scale(1.2); } }
@keyframes lava2 { to { transform: translate(-40vw, 30vh) scale(.8); } }
@keyframes lava3 { to { transform: translate(20vw, -50vh) scale(1.15); } }
@media (prefers-reduced-motion: reduce) { #bgl .blob { animation: none; } }
/* starker Milchglas-Effekt bei Motiv-Hintergründen */
html[data-layer] :is(.card, .tab, .search, .chips select, .toggle, .raster) {
  -webkit-backdrop-filter: blur(30px) saturate(190%); backdrop-filter: blur(30px) saturate(190%); }
html[data-layer] .controls { -webkit-backdrop-filter: blur(34px) saturate(190%); backdrop-filter: blur(34px) saturate(190%); }
html[data-layer] header { text-shadow: 0 1px 12px var(--glass-hl); }
html[data-layer] header .meta, html[data-layer] h2, html[data-layer] .subhead, html[data-layer] .hint { 
  display: inline-block; }
html[data-layer] header h1, html[data-layer] header .meta { background: var(--glass-bar); padding: 2px 10px; border-radius: 12px;
  -webkit-backdrop-filter: blur(20px); backdrop-filter: blur(20px); width: fit-content; }
html[data-layer] h2 { background: var(--glass-bar); padding: 6px 12px; border-radius: 999px; -webkit-backdrop-filter: blur(20px); backdrop-filter: blur(20px); }
html[data-layer] footer, html[data-layer] .wrap > section, html[data-layer] #hinweise { color: var(--text); }
/* Umschalter */
.themebar { position: fixed; z-index: 30; left: 50%; transform: translateX(-50%); bottom: calc(14px + env(safe-area-inset-bottom));
  display: flex; align-items: center; gap: 4px; padding: 5px; border-radius: 999px; max-width: calc(100vw - 24px);
  background: rgba(30,30,35,.55); color: #fff; border: 1px solid rgba(255,255,255,.25);
  -webkit-backdrop-filter: blur(24px) saturate(180%); backdrop-filter: blur(24px) saturate(180%); box-shadow: 0 10px 30px rgba(0,0,0,.3); }
.themebar button { border: 0; background: transparent; color: inherit; font: inherit; font-size: 13px; font-weight: 600; cursor: pointer;
  border-radius: 999px; padding: 8px 10px; white-space: nowrap; }
.themebar .pfeil { font-size: 18px; padding: 4px 12px; }
.themebar .name { min-width: 128px; text-align: center; display: flex; flex-direction: column; line-height: 1.1; }
.themebar .name small { font-weight: 400; opacity: .7; font-size: 11px; }
.sharebar { bottom: calc(76px + env(safe-area-inset-bottom)) !important; }
''')

names = [(t[0], t[1], t[5] if len(t) > 5 else "") for t in THEMES]
js = '''
// ===== Design-Umschalter (nur im Branch design-vorschlaege) =====
const THEMES = %s;
function setTheme(i) {
  i = (i + THEMES.length) %% THEMES.length;
  const [id, name, layer] = THEMES[i];
  document.documentElement.dataset.theme = id;
  if (layer) document.documentElement.dataset.layer = layer; else delete document.documentElement.dataset.layer;
  document.querySelector("#tname").innerHTML = name + `<small>Design ${i + 1} von ${THEMES.length}</small>`;
  const meta = document.querySelector('meta[name="theme-color"]'); if (meta) meta.content = getComputedStyle(document.documentElement).getPropertyValue("--bg").trim();
  try { localStorage.setItem("design", id); } catch {}
  window.__ti = i;
  try { history.replaceState(null, "", "?design=" + id); } catch {}  // in Vorschau-Rahmen (srcdoc) nicht erlaubt
}
{ // Hintergrund-Ebene: Bild/Streifen (.b), große Obst-Emojis, Lava-Blasen
  const emo = [..."__EMO__"]; let h = '<div class="b"></div><div class="blob"></div><div class="blob"></div><div class="blob"></div>';
  let r = 3; const rnd = () => (r = (r * 9301 + 49297) %% 233280) / 233280;
  for (let k = 0; k < 34; k++) h += `<span class="em" style="left:${(k %% 5) * 22 - 6 + rnd() * 12}%%;top:${Math.floor(k / 5) * 15 - 4 + rnd() * 8}%%;transform:rotate(${rnd() * 60 - 30}deg) scale(${.7 + rnd() * .8})">${emo[k %% emo.length]}</span>`;
  document.body.insertAdjacentHTML("afterbegin", `<div id="bgl" aria-hidden="true">${h}</div>`);
}
document.body.insertAdjacentHTML("beforeend", `<div class="themebar" role="group" aria-label="Design wählen">
  <button class="pfeil" id="tprev" aria-label="Vorheriges Design">‹</button><button class="name" id="tname"></button>
  <button class="pfeil" id="tnext" aria-label="Nächstes Design">›</button></div>`);
document.querySelector("#tprev").onclick = () => setTheme(window.__ti - 1);
document.querySelector("#tnext").onclick = () => setTheme(window.__ti + 1);
document.querySelector("#tname").onclick = () => setTheme(window.__ti + 1);
document.addEventListener("keydown", e => { if (e.key === "ArrowRight") setTheme(window.__ti + 1); if (e.key === "ArrowLeft") setTheme(window.__ti - 1); });
{ let start = new URLSearchParams(location.search).get("design"); try { start = start || localStorage.getItem("design"); } catch {}
  setTheme(Math.max(0, THEMES.findIndex(t => t[0] === start))); }
''' % json.dumps(names, ensure_ascii=False)

out = src
out = out.replace("<title>Wochenangebote BS</title>", "<title>Design-Vorschläge</title>")
out = out.replace("</style>", "\n".join(css) + "\n</style>", 1)
# Daten eingebettet statt angebote.json / version.json
a = out.index('fetch("version.json"'); b = out.index("}).catch(() => {});", a) + len("}).catch(() => {});")
out = out[:a] + "// (Versionsprüfung in der Vorschau aus)" + out[b:]
out = out.replace('''    const r = await fetch("angebote.json", { cache: "no-cache" });
    DATA = await r.json();''', "    DATA = DUMMY;")
out = out.replace("<script>", "<script>\nconst DUMMY = " + json.dumps(dd, ensure_ascii=False) + ";\n", 1)
js = js.replace("__EMO__", EMO_OBST)
out = out.replace("init();\n</script>", "init();\n" + js + "</script>", 1)
assert "DATA = DUMMY;" in out
os.makedirs(f"{R}/design", exist_ok=True)
open(f"{R}/design/index.html", "w", encoding="utf-8").write(out)
print(len(out) // 1024, "KB")
