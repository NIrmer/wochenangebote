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

# ---------- Varianten MIT Hintergrund-Motiv + starkem Milchglas ----------
from PIL import Image, ImageFilter, ImageEnhance
import io, glob, random
def jpg(C, q=60):
    b = io.BytesIO(); C.save(b, "JPEG", quality=q)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
def collage(seed=7):
    random.seed(seed)
    files = sorted(glob.glob(f"{R}/img/*-p.webp")); random.shuffle(files)
    cols, rows, t = 5, 8, 150
    C = Image.new("RGB", (cols * t, rows * t), "white"); k = 0
    for f in files:
        if k >= cols * rows: break
        try: im = Image.open(f).convert("RGB")
        except Exception: continue
        w, h = im.size; s0 = min(w, h)
        C.paste(im.crop(((w - s0) // 2, (h - s0) // 2, (w + s0) // 2, (h + s0) // 2)).resize((t, t)), ((k % cols) * t, (k // cols) * t)); k += 1
    return C
def produktwand(bg=(250, 236, 214), seed=3):
    """Freigestellte Produktfotos (weißer Hintergrund) verstreut auf Farbe."""
    random.seed(seed)
    files = [f for f in sorted(glob.glob(f"{R}/img/*.webp")) if not f.endswith("-p.webp") and "/w-" not in f]
    random.shuffle(files)
    C = Image.new("RGB", (900, 1400), bg)
    for f in files[:70]:
        try: im = Image.open(f).convert("RGBA")
        except Exception: continue
        g = im.convert("L").point(lambda v: 0 if v > 238 else 255)   # Weiß -> transparent
        im.putalpha(g.filter(ImageFilter.GaussianBlur(1)))
        sz = random.randint(140, 300); im.thumbnail((sz, sz))
        C.paste(im, (random.randint(-60, 840), random.randint(-60, 1340)), im)
    return C
def hell(C, f): return Image.blend(C, Image.new("RGB", C.size, "white"), f)
def dunkel(C, f): return ImageEnhance.Brightness(C).enhance(f)
coll = ImageEnhance.Color(collage()).enhance(1.25)
IMG = {
  "weich": jpg(coll.filter(ImageFilter.GaussianBlur(6))),
  "roh": jpg(coll.filter(ImageFilter.GaussianBlur(3)), 55),
  "pastell": jpg(hell(coll, .45).filter(ImageFilter.GaussianBlur(6))),
  "nacht": jpg(dunkel(coll, .4).filter(ImageFilter.GaussianBlur(6))),
  "wand": jpg(produktwand()),
  "wand-gruen": jpg(produktwand((214, 236, 214), 11)),
}

GLAS_HELL = dict(bg="#f3efe8", text="#1d1a16", muted="#4f4840", accent="#e0481b", accent_soft="rgba(224,72,27,.16)",
        surface="rgba(255,255,255,.62)", surface2="rgba(255,255,255,.48)", border="rgba(255,255,255,.75)", line="rgba(0,0,0,.08)",
        chip="rgba(255,255,255,.55)", pic="rgba(255,255,255,.92)", bar="rgba(255,255,255,.55)", hl="rgba(255,255,255,.95)", shadow="rgba(0,0,0,.18)",
        ok="#1f7a45", ok_soft="rgba(31,122,69,.15)", warn="#8a5600", warn_soft="rgba(255,190,60,.3)")
GLAS_DUNKEL = dict(bg="#121212", text="#fbf7f2", muted="#d4cbc0", accent="#ffb347", accent_soft="rgba(255,179,71,.2)",
        surface="rgba(24,22,24,.5)", surface2="rgba(24,22,24,.38)", border="rgba(255,255,255,.2)", line="rgba(255,255,255,.14)",
        chip="rgba(255,255,255,.14)", pic="rgba(255,255,255,.92)", bar="rgba(18,16,18,.5)", hl="rgba(255,255,255,.22)", shadow="rgba(0,0,0,.45)",
        ok="#7ee2a8", ok_soft="rgba(126,226,168,.16)", warn="#ffd27a", warn_soft="rgba(255,210,122,.18)")
H = lambda **kw: {**GLAS_HELL, **kw}
D = lambda **kw: {**GLAS_DUNKEL, **kw}
# (id, Name, Schema, Farben, Hintergrund-CSS, Ebene: blur = Unschärfe Hintergrund, emo/bokeh/lava = Motiv-Elemente)
LIQ = H(text="#1a1410", muted="#3d332b", line="rgba(255,255,255,.35)", pic="rgba(255,255,255,.88)",
        bar="rgba(255,255,255,.22)", chip="rgba(255,255,255,.22)", surface="rgba(255,255,255,.2)", surface2="rgba(255,255,255,.12)")
NEU = [
  # Liquid Glass: Milchglas NUR auf dem Hintergrund (Unschärfe + weißer Schleier), Karten fast klar mit Lichtkanten
  # Apple Liquid Glass, Variante "Clear" (WWDC25 "Meet Liquid Glass"): keine Füllung, kein Rand – sichtbar nur durch
  # Lichtbrechung am Rand (Lensing), Glanzlicht, Tiefe und Schatten. Lesbarkeit über Abdunklungs-/Aufhellungsschicht hinter dem Glas.
  ("clear", "Clear Glass", "light", LIQ, f"url({IMG['roh']}) center / cover", dict(blur=12, veil=.24, clear="karten")),
  ("clear-apple", "Clear Glass nach Apple-Regel", "light", LIQ, f"url({IMG['roh']}) center / cover", dict(blur=12, veil=.24, clear="apple")),
  ("clear-motiv", "Clear Glass, mehr Motiv", "light", LIQ, f"url({IMG['roh']}) center / cover", dict(blur=5, veil=.3, clear="karten")),
  ("clear-nacht", "Clear Glass Nacht", "dark", D(surface="transparent", bar="transparent", chip="transparent"),
   f"url({IMG['roh']}) center / cover", dict(blur=12, veil=-.5, clear="karten")),
  ("collage", "Marktcollage weich", "light", H(), f"url({IMG['weich']}) center / cover", dict(blur=22)),
  ("collage-pastell", "Collage Pastell", "light", H(accent="#d4412a"), f"url({IMG['pastell']}) center / cover", dict(blur=18)),
  ("collage-nacht", "Collage Nacht", "dark", D(), f"url({IMG['nacht']}) center / cover", dict(blur=20)),
  ("produktwand", "Produktwand", "light", H(accent="#c2410c"), f"url({IMG['wand']}) center / cover", dict(blur=14)),
  ("produktwand-gruen", "Produktwand Grün", "light", H(accent="#2f7d4f", accent_soft="rgba(47,125,79,.15)"), f"url({IMG['wand-gruen']}) center / cover", dict(blur=14)),
  ("obstschale", "Obstschale", "light", H(accent="#d23c6a", accent_soft="rgba(210,60,106,.15)"),
   "radial-gradient(70% 50% at 0% 0%, #ffd9b0 0%, transparent 60%), radial-gradient(70% 50% at 100% 100%, #ffe9a8 0%, transparent 60%), #fff4e4",
   dict(blur=0, emo="🍊🍎🍐🍇🍌🍓🍋🥝🍑🍒🍍🥭", size=150, n=26, emblur=9)),
  ("gemuesebeet", "Gemüsebeet", "light", H(accent="#2f7d4f", accent_soft="rgba(47,125,79,.15)"),
   "linear-gradient(180deg, #e3f3d6, #c8e6b5)", dict(blur=0, emo="🥦🥬🥒🫑🥕🌽🍅🧅🥔🍆", size=150, n=26, emblur=9)),
  ("zitrus", "Zitrus", "light", H(accent="#d9480f"),
   "linear-gradient(160deg, #fff3a6, #ffc76b 55%, #ff9a4d)", dict(blur=0, emo="🍋🍊🍋🍊🍈", size=170, n=22, emblur=10)),
  ("beeren", "Beeren", "dark", D(accent="#ff7eb6", accent_soft="rgba(255,126,182,.18)"),
   "linear-gradient(160deg, #4a0d2e, #2a0a3a 60%, #12061c)", dict(blur=0, emo="🍓🫐🍒🍇🍓🫐", size=160, n=24, emblur=10)),
  ("holzkiste", "Holzkiste", "light", H(accent="#b4461a"),
   "repeating-linear-gradient(0deg, #c8915a 0 120px, #b97e48 120px 124px, #d39d66 124px 240px, #a86f3d 240px 244px)",
   dict(blur=4, emo="🍎🥕🍐🥬🍊🥔🍅🧅", size=130, n=22, emblur=7)),
  ("markise", "Markise rot", "light", H(accent="#c4122e", accent_soft="rgba(196,18,46,.14)"),
   "repeating-linear-gradient(115deg, #e8363c 0 56px, #fff6ec 56px 112px)", dict(blur=10)),
  ("markise-gruen", "Markise grün", "light", H(accent="#1f6f43", accent_soft="rgba(31,111,67,.14)"),
   "repeating-linear-gradient(115deg, #2f8f57 0 56px, #f6f2e6 56px 112px)", dict(blur=10)),
  ("lichter", "Weihnachtsmarkt", "dark", D(accent="#ffc24b"),
   "radial-gradient(80% 60% at 50% 110%, #5a1f0c 0%, transparent 70%), linear-gradient(180deg, #0d1020, #1d0f14)",
   dict(blur=0, bokeh=["#ffcf6b", "#ff9f43", "#ffe8a3", "#ff6b4a", "#fff3d1"], n=38)),
  ("lava", "Lava", "dark", D(accent="#ff8a3d"), "#1a0f1f", dict(blur=0, lava=True)),
]

css = ["/* ===== DESIGN-VORSCHLÄGE (Branch design-vorschlaege) ===== */"]
THEMES = THEMES[:1] + NEU + THEMES[1:]
THEMES = [t for t in THEMES if t[0] in ("aktuell", "clear", "clear-nacht")]   # Vorschau nutzt nur noch diese beiden Grundstile
for tid, name, scheme, v, bgimg, *_ in THEMES:
    if not v: continue
    bgimg = "none"   # Hintergrund kommt aus der Foto-Ebene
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
#bgl .b { position: absolute; inset: -8%; background: var(--bgimg); }
#bgl .ems { position: absolute; inset: -5%; }
#bgl .em { position: absolute; line-height: 1; filter: saturate(1.25); }
#bgl .bk { position: absolute; border-radius: 50%; filter: blur(6px); mix-blend-mode: screen; }
#bgl .blob { position: absolute; width: 60vmax; height: 60vmax; border-radius: 50%; filter: blur(40px); opacity: .85; mix-blend-mode: screen; }
#bgl .blob.b1 { background: #ff3d6e; left: -20vmax; top: -10vmax; animation: lava1 22s ease-in-out infinite alternate; }
#bgl .blob.b2 { background: #ff9f1c; right: -25vmax; top: 20vh; animation: lava2 26s ease-in-out infinite alternate; }
#bgl .blob.b3 { background: #7b2ff7; left: 10vw; bottom: -30vmax; animation: lava3 30s ease-in-out infinite alternate; }
@keyframes lava1 { to { transform: translate(30vw, 40vh) scale(1.2); } }
@keyframes lava2 { to { transform: translate(-40vw, 30vh) scale(.8); } }
@keyframes lava3 { to { transform: translate(20vw, -50vh) scale(1.15); } }
@media (prefers-reduced-motion: reduce) { #bgl .blob { animation: none; } }
/* starkes Milchglas bei Motiv-Hintergründen */
html[data-layer] :is(.card, .tab, .search, .chips select, .toggle, .raster) {
  -webkit-backdrop-filter: blur(40px) saturate(200%); backdrop-filter: blur(40px) saturate(200%);
  box-shadow: inset 0 1px 0 var(--glass-hl), inset 0 0 0 1px rgba(255,255,255,.08), 0 10px 30px -12px var(--glass-shadow); }
html[data-layer] .controls { -webkit-backdrop-filter: blur(44px) saturate(200%); backdrop-filter: blur(44px) saturate(200%); }
html[data-layer] header h1, html[data-layer] header .meta { background: var(--glass-bar); padding: 2px 10px; border-radius: 12px;
  -webkit-backdrop-filter: blur(30px); backdrop-filter: blur(30px); width: fit-content; }
html[data-layer] header .meta { margin-top: 6px; }
html[data-layer] h2 { background: var(--glass-bar); padding: 6px 12px; border-radius: 999px; -webkit-backdrop-filter: blur(30px); backdrop-filter: blur(30px); width: fit-content; }
html[data-layer] :is(.subhead, footer, #hinweise, .hint) { background: var(--glass-bar); padding: 4px 10px; border-radius: 10px; width: fit-content;
  -webkit-backdrop-filter: blur(30px); backdrop-filter: blur(30px); color: var(--text); }
#bgl .veil { position: absolute; inset: 0; }
/* ===== Liquid Glass: klare Flächen, nur Lichtkanten + Glanz, kaum Unschärfe ===== */
html[data-glass] :is(.card, .tab, .search, .chips select, .toggle, .raster) {
  background: linear-gradient(135deg, rgba(255,255,255,var(--ga1)) 0%, rgba(255,255,255,var(--ga2)) 55%, rgba(255,255,255,calc(var(--ga1) * .6)) 100%);
  -webkit-backdrop-filter: blur(var(--gb)) saturate(var(--gsat)); backdrop-filter: blur(var(--gb)) saturate(var(--gsat));
  border: 1px solid rgba(255,255,255,.55);
  box-shadow: inset 0 1.5px 0 rgba(255,255,255,.95), inset 1px 0 0 rgba(255,255,255,.45), inset 0 -1px 0 rgba(255,255,255,.25),
              inset 0 0 22px rgba(255,255,255,var(--gglow)), 0 12px 32px -16px rgba(40,10,0,.45); }
/* ganz klares Glas: kein Schleier, nur Kanten – helle Lichtkante oben/links, dunkle Brechungskante unten/rechts */
html[data-rim] :is(.card, .tab, .search, .chips select, .toggle, .raster) {
  border: 1px solid rgba(255,255,255,.7);
  box-shadow: inset 0 2px 1px -1px rgba(255,255,255,1), inset 2px 0 1px -1px rgba(255,255,255,.7),
              inset 0 -2px 2px -1px rgba(90,30,0,.18), inset -2px 0 2px -1px rgba(90,30,0,.12),
              inset 0 0 0 1px rgba(255,255,255,.12), 0 14px 30px -18px rgba(40,10,0,.5); }
html[data-rim] .card::after { display: none; }  /* keine weiße Tönung – nur Unschärfe + Kanten */
html[data-rim] :is(.name, .now) { text-shadow: 0 1px 2px rgba(255,255,255,.45); }
html[data-rim] .card.normal { background: transparent; }
html[data-glass][data-theme="liquid-nacht"] :is(.card, .tab, .search, .chips select, .toggle, .raster) {
  border-color: rgba(255,255,255,.22); box-shadow: inset 0 1.5px 0 rgba(255,255,255,.45), inset 1px 0 0 rgba(255,255,255,.18),
  inset 0 0 22px rgba(255,255,255,.06), 0 12px 32px -16px rgba(0,0,0,.6); }
html[data-glass] .card { overflow: visible; }
html[data-glass] .card::after { content: ""; position: absolute; inset: 0; border-radius: inherit; pointer-events: none;
  background: radial-gradient(120% 70% at 0% 0%, rgba(255,255,255,.38) 0%, transparent 45%),
              radial-gradient(80% 50% at 100% 100%, rgba(255,255,255,.16) 0%, transparent 55%); mix-blend-mode: soft-light; }
html[data-glass] .card.normal { background: linear-gradient(135deg, rgba(255,255,255,calc(var(--ga1) * .7)), rgba(255,255,255,var(--ga2))); }
html[data-glass] .tab[aria-pressed="true"] { background: rgba(255,255,255,.85); color: #1a1410; }
html[data-glass][data-theme="liquid-nacht"] .tab[aria-pressed="true"] { background: rgba(255,255,255,.9); }
html[data-glass] .pic { box-shadow: 0 4px 14px -6px rgba(0,0,0,.25); }
html[data-glass] :is(.name, .now) { text-shadow: 0 0 14px rgba(255,255,255,.55); }
html[data-glass] .save { color: #a8190a; text-shadow: 0 0 8px rgba(255,255,255,.8); }
html[data-glass][data-theme="liquid-nacht"] .save { color: #ffc46b; text-shadow: 0 1px 6px rgba(0,0,0,.6); }
html[data-glass] .was s { color: var(--muted); }
html[data-glass][data-theme="liquid-nacht"] :is(.name, .now) { text-shadow: 0 1px 10px rgba(0,0,0,.5); }
/* Die klebende Leiste liegt über dem Inhalt -> leichte Unschärfe nötig, damit Reiter lesbar bleiben */
html[data-glass] .controls { background: rgba(255,255,255,.14); -webkit-backdrop-filter: blur(14px) saturate(180%); backdrop-filter: blur(14px) saturate(180%);
  border-bottom: 1px solid rgba(255,255,255,.5); box-shadow: inset 0 -1px 0 rgba(255,255,255,.3); }
html[data-glass][data-theme="liquid-nacht"] .controls { background: rgba(10,8,8,.22); border-bottom-color: rgba(255,255,255,.18); }
html[data-glass] :is(header h1, header .meta, h2, .subhead, footer, #hinweise, .hint) { background: rgba(255,255,255,.16);
  -webkit-backdrop-filter: none; backdrop-filter: none; border: 1px solid rgba(255,255,255,.45); box-shadow: inset 0 1px 0 rgba(255,255,255,.8); }
html[data-glass][data-theme="liquid-nacht"] :is(header h1, header .meta, h2, .subhead, footer, #hinweise, .hint) { background: rgba(0,0,0,.12); border-color: rgba(255,255,255,.18); box-shadow: inset 0 1px 0 rgba(255,255,255,.25); }
/* ===== Querformat: Leiste als schwebendes Glas-Panel statt randlos ===== */
@media (orientation: landscape) and (min-width: 600px) {
  html[data-theme]:not([data-theme="aktuell"]) .controls { margin: 0 0 6px; padding: 8px 10px; border-radius: 20px; border: 1px solid var(--glass-border); }
  html[data-glass] .controls { border: 1px solid rgba(255,255,255,.5); }
  html[data-layer] header { padding-top: calc(12px + env(safe-area-inset-top)); }
  html[data-layer] header .meta { margin-top: 0; }
  .themebar { bottom: calc(8px + env(safe-area-inset-bottom)); }
  .themebar .name { min-width: 150px; }
  .sharebar { bottom: calc(64px + env(safe-area-inset-bottom)) !important; }
}
/* ===== Apple Liquid Glass "Clear": keine Füllung, keine Kontur ===== */
html[data-clear] :is(.card, .tab, .search, .chips select, .toggle, .raster, h2, header h1, header .meta, .subhead, footer, #hinweise, .hint) {
  background: transparent; border: 0; -webkit-backdrop-filter: none; backdrop-filter: none; }
/* Glas-Körper: Tiefe durch weiche Innenschatten (keine Linie), Glanzlicht oben links, weicher Schatten darunter */
html[data-clear] :is(.tab, .search, .chips select, .toggle, .raster) , html[data-clear="karten"] .card {
  box-shadow: inset 0 10px 14px -12px rgba(255,255,255,.55), inset 0 -12px 18px -14px rgba(60,20,0,.22),
              inset 12px 0 16px -16px rgba(255,255,255,.35), inset -12px 0 16px -16px rgba(60,20,0,.12),
              0 14px 30px -20px rgba(40,10,0,.45); }
html[data-clear="karten"] .card::after, html[data-clear] .tab::after { content: ""; position: absolute; pointer-events: none; inset: 0; border-radius: inherit;
  background: radial-gradient(34% 8% at 22% 2%, rgba(255,255,255,.45), transparent 100%),
              radial-gradient(22% 6% at 84% 98.5%, rgba(255,255,255,.35), transparent 100%); filter: blur(1px); }
html[data-clear] .tab { position: relative; }
/* Lichtbrechung am Rand (Chrome/Edge; Safari/Firefox zeigen die Fläche ohne Brechung) */
html.lens[data-clear] :is(.tab, .search, .chips select, .toggle, .raster), html.lens[data-clear="karten"] .card {
  -webkit-backdrop-filter: url(#lens) !important; backdrop-filter: url(#lens) !important; }
html[data-clear="karten"] .card.normal { box-shadow: inset 0 8px 12px -11px rgba(255,255,255,.45), inset 0 -10px 14px -12px rgba(60,20,0,.18); }
/* Apple-Regel: Glas nur auf der Steuerungsebene, Angebote sind Inhalt -> ohne Glas, nur Bild + Text */
html[data-clear="apple"] .card, html[data-clear="apple"] .card.normal { box-shadow: none !important; background: transparent !important;
  -webkit-backdrop-filter: none !important; backdrop-filter: none !important; }
html[data-clear="apple"] .list { gap: 4px; }
html[data-clear="apple"] .card + .card::before { content: ""; position: absolute; left: 98px; right: 10px; top: -3px; height: 1px; background: rgba(60,20,0,.12); }
html[data-modus="dunkel"][data-clear="apple"] .card + .card::before { background: rgba(255,255,255,.1); }
html[data-clear="apple"] .card::after { display: none; }
@media (orientation: landscape) and (min-width: 600px) { html[data-clear="apple"] .card + .card::before { display: none; } }
html[data-clear] .tab[aria-pressed="true"] { background: rgba(30,20,14,.82) !important; color: #fff !important; }
html[data-clear] .tab[aria-pressed="true"] small { color: rgba(255,255,255,.75); }
html[data-clear] .chips select.aktiv { background: rgba(30,20,14,.82) !important; color: #fff !important; }
html[data-clear] :is(.name, .now) { text-shadow: none; }
html[data-clear] .save { color: #a8190a; }
html[data-modus="hell"] h1 span { color: #b3300c; }
html[data-modus="dunkel"] h1 span { color: #ffb45e; }
html[data-clear] .pic { box-shadow: 0 6px 16px -8px rgba(40,10,0,.35); }
html[data-clear] h2 { padding-left: 0; }
/* Leiste oben: kein Glaskasten, sondern Apples "Scroll-Kanten-Effekt" – Inhalt löst sich nach oben weich auf */
html[data-clear] .controls { background: transparent; border: 0; box-shadow: none; -webkit-backdrop-filter: none; backdrop-filter: none; }
html[data-clear] .controls::before { content: ""; position: absolute; inset: 0 -16px -28px; z-index: -1; pointer-events: none;
  -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px);
  -webkit-mask-image: linear-gradient(#000 60%, transparent); mask-image: linear-gradient(#000 60%, transparent);
  background: linear-gradient(rgba(255,240,230,.25), transparent); }
@media (orientation: landscape) and (min-width: 600px) { html[data-clear] .controls { border: 0 !important; } html[data-clear] .controls::before { display: none; } }
/* dunkle Variante */
html[data-clear][data-theme="clear-nacht"] :is(.tab, .search, .chips select, .toggle, .raster), html[data-theme="clear-nacht"] .card {
  box-shadow: inset 0 10px 14px -12px rgba(255,255,255,.28), inset 0 -12px 18px -14px rgba(0,0,0,.45),
              inset 12px 0 16px -16px rgba(255,255,255,.18), 0 14px 30px -20px rgba(0,0,0,.7); }
html[data-theme="clear-nacht"] .card::after, html[data-theme="clear-nacht"] .tab::after { opacity: .5; }
html[data-theme="clear-nacht"] .tab[aria-pressed="true"] { background: rgba(255,255,255,.88) !important; color: #1a1410 !important; }
html[data-theme="clear-nacht"] .tab[aria-pressed="true"] small { color: #5a4a40; }
html[data-theme="clear-nacht"] .save { color: #ffc46b; }
html[data-theme="clear-nacht"] .controls::before { background: linear-gradient(rgba(0,0,0,.25), transparent); }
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
#credit { position: fixed; z-index: 29; right: 8px; bottom: calc(66px + env(safe-area-inset-bottom)); font-size: 10px; }
#credit a { color: #fff; text-decoration: none; background: rgba(0,0,0,.35); padding: 2px 7px; border-radius: 999px; }
.themebar .opt { background: rgba(255,255,255,.16); padding: 8px 11px; }
.themebar .mod { font-size: 12px; padding: 8px 11px; max-width: 128px; white-space: normal; line-height: 1.15; }
/* Hell-Variante "Foto nur oben": Foto als Band, darunter ruhiges Papier */
html[data-hell="band"] body { background: #f6f1ea; }
#bgl .band { bottom: auto; height: 46vh; -webkit-mask-image: linear-gradient(#000 55%, transparent); mask-image: linear-gradient(#000 55%, transparent); }
html[data-hell="band"] #bgl { background: linear-gradient(#f6f1ea, #efe7dc); }
/* Hell-Variante "Helles Glas": Apples Variante "Regular" – Karten hell getönt, dafür sicher lesbar */
html[data-hell="tint"][data-clear="karten"] .card, html[data-hell="tint"] :is(.tab, .search, .chips select, .toggle, .raster) {
  background: rgba(255,255,255,.72) !important; -webkit-backdrop-filter: blur(20px) saturate(160%) !important; backdrop-filter: blur(20px) saturate(160%) !important; }
html[data-hell="tint"][data-clear="karten"] .card.normal { background: rgba(255,255,255,.6) !important; }
html[data-hell="tint"][data-clear="apple"] .list { background: rgba(255,255,255,.72); border-radius: 20px; padding: 6px;
  -webkit-backdrop-filter: blur(20px); backdrop-filter: blur(20px); }
@media (max-width: 420px) { .themebar .name { min-width: 104px; } .themebar .pfeil { padding: 4px 8px; } }
.sharebar { bottom: calc(76px + env(safe-area-inset-bottom)) !important; }
''')

# ---------- Vorschau-Auswahl: 6 Hintergründe x Stil (Glas-Karten / Apple-Regel) x Hell/Dunkel ----------
U = lambda k: f"url({IMG[k]}) center / cover"
# Stockfotos von Unsplash (Unsplash-Lizenz: frei nutzbar, Nennung freiwillig) – liegen in design/stock/
FOTOS = [  # id, Name, Datei, Bildausschnitt, Fotograf, Unsplash-ID
  ("marktstand", "Marktstand", "marktstand.jpg", "center", "Alexander Schimmeck", "EgQFo9WzaP8"),
  ("obstauslage", "Obstauslage", "obstauslage.jpg", "center", "Markus Winkler", "9YruHV5FqMA"),
  ("bauernmarkt", "Bauernmarkt", "bauernmarkt.jpg", "center", "Lumin Osity", "GPxxXAbzsXU"),
  ("gemuesestand", "Gemüsestand", "gemuesestand.jpg", "center", "Shelley Pauls", "Zaiuy5dKeCk"),
  ("aepfel", "Äpfel & Birnen", "aepfel.jpg", "center", "Nathan Jeon", "JqSMv9pxPrE"),
  ("bunter-markt", "Bunter Markt", "bunter-markt.jpg", "center", "Ivan Sabayuki", "2WmVYrCwEKg"),
  ("brokkoli", "Brokkoli & Möhren", "brokkoli.jpg", "center", "Anastasiya Badun", "HRqHaLhil64"),
  ("weihnachtsmarkt", "Weihnachtsmarkt Bremen", "weihnachtsmarkt.jpg", "center 70%", "Peter Schulz", "ricCG4Bvg7o"),
  ("lichterkette", "Lichterkette", "lichterkette.jpg", "center", "Jez Timms", "iRj4ZDsPZ20"),
]
def klein(pfad, w=760, q=52):   # für die eingebettete Vorschau verkleinern (Datei muss unter ~1,5 MB bleiben)
    im = Image.open(pfad).convert("RGB"); im.thumbnail((w, w)); return jpg(im, q)
IMGS = {f[0]: klein(f"{R}/design/stock/{f[2]}") for f in FOTOS}
BGS = [dict(id=i, name=n, pos=pos, credit=f"Foto: {fo} / Unsplash", link=f"https://unsplash.com/photos/{uid}",
            hell=dict(foto=i, blur=4, veil=.42), dunkel=dict(foto=i, blur=4, veil=-.58)) for i, n, _, pos, fo, uid in FOTOS]
# Verläufe (reines CSS, keine Bilddatei): mehrere weiche Farbflecken übereinander ("Mesh-Verlauf")
RG = lambda *f: ", ".join(f"radial-gradient({g} at {x}% {y}%, {c} 0%, transparent 62%)" for g, x, y, c in f)
VERLAEUFE = [
  ("aurora", "Aurora",
   RG(("60% 50%", 5, 5, "#ffc6e3"), ("55% 45%", 95, 15, "#bcd0ff"), ("60% 50%", 85, 90, "#bff3dd"), ("50% 40%", 10, 95, "#e2ccff")) + ", #eef0fb",
   RG(("60% 50%", 5, 5, "#5b2a7a"), ("55% 45%", 95, 20, "#1f3f8f"), ("60% 50%", 85, 90, "#0f5f57"), ("50% 40%", 10, 95, "#3b1f6b")) + ", #0d0b1a"),
  ("sonnenuntergang", "Sonnenuntergang",
   "linear-gradient(160deg, #ffb38a 0%, #ff8fa3 40%, #c99cff 75%, #a6b8ff 100%)",
   "linear-gradient(160deg, #8a3418 0%, #7a1f4a 40%, #3e1a6b 75%, #141433 100%)"),
  ("zitrus", "Zitrus",
   RG(("65% 55%", 0, 0, "#fff38a"), ("60% 50%", 100, 30, "#ffc85a"), ("70% 55%", 40, 100, "#ff9e5e")) + ", #fff3d6",
   RG(("65% 55%", 0, 0, "#6b5a0a"), ("60% 50%", 100, 30, "#7a4a0a"), ("70% 55%", 40, 100, "#7a2a10")) + ", #1a1208"),
  ("minze", "Minze & Salbei",
   RG(("60% 50%", 0, 10, "#c9f2dc"), ("55% 45%", 100, 20, "#f2efd0"), ("65% 55%", 70, 100, "#a9e3d2")) + ", #eaf4ec",
   RG(("60% 50%", 0, 10, "#1d4a35"), ("55% 45%", 100, 20, "#3a3a1a"), ("65% 55%", 70, 100, "#0f4a44")) + ", #08140f"),
  ("ozean", "Ozean",
   RG(("60% 50%", 10, 0, "#bfe8ff"), ("60% 50%", 95, 40, "#9fd8e8"), ("70% 55%", 20, 100, "#c5d2ff")) + ", #edf5fb",
   RG(("70% 55%", 15, 0, "#0d5c7d"), ("60% 50%", 100, 40, "#0b3d6b"), ("70% 60%", 30, 100, "#06514f")) + ", #050d16"),
  ("beere", "Beere",
   RG(("60% 50%", 0, 0, "#ffc2d9"), ("60% 50%", 100, 25, "#e3b5ff"), ("70% 55%", 50, 100, "#ff9ec4")) + ", #fbeef4",
   RG(("60% 50%", 0, 0, "#6b1240"), ("60% 50%", 100, 25, "#4a1a7a"), ("70% 55%", 50, 100, "#7a0f3a")) + ", #12060d"),
]
BGS += [dict(id=i, name=n, pos="center", credit="Verlauf", link="",
             hell=dict(bg=h, blur=0, veil=0), dunkel=dict(bg=d, blur=0, veil=0)) for i, n, h, d in VERLAEUFE]
js = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "design_vorschau.js"), encoding="utf-8").read()
js = js.replace("__BGS__", json.dumps(BGS, ensure_ascii=False)).replace("__IMGS__", json.dumps(IMGS))


out = src
out = out.replace("<title>Wochenangebote BS</title>", "<title>Design-Vorschläge</title>")
out = out.replace("</style>", "\n".join(css) + "\n</style>", 1)
# Daten eingebettet statt angebote.json / version.json
a = out.index('fetch("version.json"'); b = out.index("}).catch(() => {});", a) + len("}).catch(() => {});")
out = out[:a] + "// (Versionsprüfung in der Vorschau aus)" + out[b:]
out = out.replace('''    const r = await fetch("angebote.json", { cache: "no-cache" });
    DATA = await r.json();''', "    DATA = DUMMY;")
out = out.replace("<script>", "<script>\nconst DUMMY = " + json.dumps(dd, ensure_ascii=False) + ";\n", 1)
out = out.replace("init();\n</script>", "init();\n" + js + "</script>", 1)
assert "DATA = DUMMY;" in out
os.makedirs(f"{R}/design", exist_ok=True)
open(f"{R}/design/index.html", "w", encoding="utf-8").write(out)
print(len(out) // 1024, "KB")
