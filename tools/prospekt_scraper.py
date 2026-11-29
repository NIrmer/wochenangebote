"""
Prospekt-Angebote für Noahs 3 Märkte in Braunschweig auslesen und nach Watchlist filtern.

  LIDL  Celler Straße 81        -> kaufDA Filialseite -> strukturierte JSON-Angebote
  REWE  Wendenring 2            -> kaufDA Filialseite -> strukturierte JSON-Angebote ("Dein Markt")
  EDEKA Center Görge, Hamburger Str. 280
                                -> goerge-markt.de -> Yumpu-Prospekt (nur Bilder)
                                -> Seitenbilder (--edeka-pages) -> von Claude ausgelesen -> edeka.json (--edeka-json)

Ist ein Angebot wirklich reduziert? LIDL/REWE drucken den Originalpreis oft nicht ab. Deshalb:
  --crops DIR     lädt die Prospekt-Ausschnitte der Treffer ohne Normalpreis -> DIR/liste.json
  --aktion FILE   Einstufung je Ausschnitt (von Claude): rabatt / aktion / kein
                  "kein" = keine Hervorhebung im Prospekt -> wird ausgeblendet

Ausgaben: --notion-md (Notion-Seite) und --site-json (Website wochenangebote-bs.de)

pip install requests
Alle Quellen sind inoffiziell und können sich ändern.
"""
import os, re, json, requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/128", "Accept-Language": "de-DE"}
LAT, LNG = 52.2833, 10.5150

# label: (kaufDA-Filialseite, kaufDA-Publisher-ID, kaufDA-Händlerseite Braunschweig als Fallback)
STORES = {
    "LIDL":  ("https://www.kaufda.de/Filialen/Braunschweig/Lidl-Celler-Strasse/v-f33837", "1013",
              "https://www.kaufda.de/Filialen/Braunschweig/Lidl/v-r74"),
    "REWE":  ("https://www.kaufda.de/Filialen/Braunschweig/REWE-Braunschweig-Wendenring-1-Wendenring-REWE/v-f471086941", "1062",
              "https://www.kaufda.de/Filialen/Braunschweig/REWE/v-r101"),
}
QUELLEN = {}
CACHE_FILE = "prospekt_cache.json"  # merkt sich den filialgenauen Prospekt, falls kaufDA ihn mal nicht anzeigt
GOERGE_ANGEBOTE = "https://goerge-markt.de/angebote"
# EDEKA-Blätterkatalog des E-Center Görge. Der aktuelle Link steht jede Woche auf EDEKA_PROSPEKTSEITE
# (edeka.de blockt Skripte aus der Cloud -> der Lauf liest ihn per WebFetch aus und übergibt ihn mit --edeka-katalog).
# EDEKA_KATALOG = zuletzt bekannter Link, nur Notlösung. Yumpu (goerge-markt.de) blockt die Cloud seit KW 42.
EDEKA_PROSPEKTSEITE = "https://www.edeka.de/maerkte/403858/prospekte/"
EDEKA_KATALOG = "https://blaetterkatalog.edeka.de/MINDEN/4038588"

# ======================= WATCHLIST =======================
# any     : mind. ein Muster muss passen (Name + Marke + Beschreibung + Kategorie)
# all     : zusätzlich muss eins dieser Muster passen
# exclude : Treffer verwerfen
# want    : gewünschte Variante (z. B. Zero). Fehlt sie, aber "versch. Sorten" steht da -> "Sorten prüfen"
# store   : nur in diesem Markt
# prio    : 1 = Kernprodukt, 2 = nice to have
LEBER_TEE = [r"leberwurst", r"teewurst", r"pommersche", r"leberpastete"]
TIER = [r"tierfutter", r"katze", r"hund", r"\bfutter\b", r"purina", r"whiskas", r"felix\b"]
WATCHLIST = [
    # ---------- Prio 1 ----------
    {"name": "Vegane Alternativen", "prio": 1,
     "any": [r"rügenwalder", r"vegan", r"veggie", r"vegetarisch", r"pflanzlich", r"planted", r"like meat", r"\blike\b"],
     "all": [r"rügenwalder", r"wurst", r"aufschnitt", r"hack", r"schnitzel", r"nugget", r"frikadell", r"burger",
             r"salami", r"mühlen", r"filet", r"geschnetzelt", r"bratwurst", r"cordon", r"schinken", r"fleischalternative",
             r"bällchen", r"würfel", r"steak"],
     "exclude": LEBER_TEE + [r"joghurt", r"drink", r"\bkäse", r"milch"]},
    {"name": "Rinderhack", "prio": 1,
     "any": [r"rinderhack", r"rinder-hack", r"hackfleisch vom rind", r"rinder.?hackfleisch", r"tatar"],
     "exclude": [r"gemischt", r"halb und halb", r"schwein"]},
    {"name": "Hähnchennuggets", "prio": 1,
     "any": [r"nugget"], "all": [r"hähnchen", r"chicken", r"geflügel", r"huhn"], "exclude": TIER},
    {"name": "Hähnchen", "prio": 1,
     "any": [r"hähnchen", r"hühnchen", r"chicken", r"geflügel", r"pollo"],
     "exclude": LEBER_TEE + TIER + [r"nudel", r"noodle", r"finesse", r"\bente", r"gans", r"brühe", r"fond\b", r"chips"]},
    {"name": "Pute", "prio": 1, "any": [r"\bpute", r"puten", r"truthahn"], "exclude": LEBER_TEE + TIER},
    {"name": "Softdrinks & Energy", "prio": 1,  # nur Markengetränke, keine Eigenmarken; Zero ist meist mit im Angebot
     "any": [r"coca.?cola", r"\bcoke\b", r"fanta", r"sprite", r"mezzo.?mix", r"pepsi", r"7.?up", r"seven.?up",
             r"schwip.?schwap", r"mirinda", r"dr\.? ?pepper", r"schweppes", r"mountain dew", r"red bull",
             r"monster", r"rockstar", r"fuze", r"lipton ice", r"\blift\b", r"\bspezi\b"],
     "exclude": [r"\bja!", r"\briver\b", r"freeway", r"k-?classic", r"gut ?& ?günstig", r"herzstücke", r"beste wahl",
                 r"booster", r"solevita", r"\bbillig", r"bier", r"radler", r"likör", r"wein", r"kaffee", r"muffin"]},
    {"name": "Zero Sirup", "prio": 1,
     "any": [r"sirup"], "exclude": [r"goldsaft", r"zuckerrüben", r"rübenkraut", r"ahorn", r"agave", r"dattel", r"husten"],
     "want": r"zero|ohne zucker|zuckerfrei|light|kalorienarm"},
    {"name": "Skyr", "prio": 1, "any": [r"skyr"]},
    {"name": "Quark & Joghurt", "prio": 1,
     "any": [r"magerquark", r"speisequark", r"\bquark\b", r"griechisch", r"\bgreek\b", r"protein.{0,15}joghurt", r"joghurt.{0,15}protein"],
     "exclude": [r"kuchen", r"torte", r"bällchen", r"brötchen", r"stollen", r"riegel", r"keks"]},
    {"name": "Nimm's leicht", "prio": 1, "any": [r"nimm'?s ?leicht"]},
    {"name": "Herta Finesse Aufschnitt", "prio": 1, "any": [r"\bfinesse\b"],
     "all": [r"herta", r"aufschnitt", r"hähnchen", r"schinken", r"pute", r"geflügel"], "exclude": [r"rasier", r"haar", r"shampoo"]},
    {"name": "Harry Anno 1688", "prio": 1, "any": [r"anno ?1688", r"harry.{0,10}1688", r"\b1688\b"]},
    {"name": "Hummus", "prio": 1, "any": [r"hummus", r"houmous"]},
    {"name": "Eier", "prio": 1, "any": [r"\beier\b", r"freilandeier", r"bodenhaltung", r"\bfreiland\b.*eier"],
     "exclude": [r"spätzle", r"nudel", r"likör", r"überraschung", r"schoko", r"oster", r"teigwaren", r"salat", r"ravioli", r"pudding", r"plätzchen", r"gebäck"]},
    {"name": "Light-Käse", "prio": 1,
     "any": [r"light", r"\bleicht", r"fettreduziert", r"fettarm", r"\b(?:[5-9]|1[0-6])\s?% fett"],
     "all": [r"käse", r"mozzarella", r"gouda", r"emmentaler", r"reibekäse", r"streukäse", r"feta", r"patros", r"hirtenkäse"],
     "exclude": [r"frischkäse", r"philadelphia", r"kuchen"]},
    {"name": "Schlemmerfilet & Fischstäbchen", "prio": 1,
     "any": [r"schlemmer.?filet", r"schlemmer.?lachs", r"fischstäbchen", r"fisch-stäbchen", r"backfisch-stäbchen"]},
    {"name": "TK-Fertiggerichte", "prio": 1,
     "any": [r"frosta", r"fertiggericht", r"pfanne", r"gericht", r"bowl", r"curry", r"risotto", r"paella", r"lasagne", r"\bmenü"],
     "all": [r"tiefkühl", r"tiefgefroren", r"\btk\b", r"frosta"],
     "exclude": [r"pizza", r"flammkuchen", r"baguette", r"\beis\b", r"kuchen", r"torte", r"pommes", r"kroketten",
                 r"brötchen", r"croissant", r"dessert", r"gemüsepfanne", r"gemüse-pfanne", r"gemüse-mix", r"gemüsemix",
                 r"nugget", r"sticks", r"snack", r"fischstäbchen", r"schlemmer", r"smoothie"]},
    {"name": "Fertiggerichte gekühlt", "prio": 1,
     "any": [r"youcook", r"fertiggericht", r"\bbowl\b", r"salatbowl", r"to go.{0,40}(bowl|salat|suppe|wrap|sandwich|gericht|curry|pasta|lasagne)",
             r"gekühlt.{0,30}gericht", r"lasagne", r"curry"],
     "exclude": [r"tiefkühl", r"tiefgefroren", r"\btk\b", r"burger", r"melone", r"kokos", r"obst", r"snack", r"hot.?dog"] + TIER},
    {"name": "Iglo Spinat mit Blubb", "prio": 1, "any": [r"blubb", r"rahm.?spinat", r"iglo.*spinat", r"spinat.*iglo"]},
    {"name": "Gustavo Gusto", "prio": 1, "any": [r"gustavo"]},
    {"name": "Proteinpulver", "prio": 1, "any": [r"protein.?pulver", r"eiweiß.?pulver", r"whey", r"protein.?shake"], "exclude": TIER},
    {"name": "Philadelphia", "prio": 1, "any": [r"philadelphia"]},
    {"name": "Körniger Frischkäse", "prio": 1, "any": [r"körnig", r"hüttenkäse", r"cottage"], "exclude": [r"brot\b", r"brötchen"]},
    {"name": "Haferflocken", "prio": 1, "any": [r"haferflocken", r"\bhafer\b.*flocken", r"porridge", r"oats"],
     "exclude": [r"riegel", r"keks", r"cookie", r"drink", r"milch", r"krusti", r"brötchen", r"brot\b"]},
    {"name": "Proteinpudding / High Protein", "prio": 1,
     "any": [r"protein", r"eiweiß", r"\bkoro\b", r"more nutrition", r"\besn\b"],
     "exclude": [r"pulver", r"whey"] + TIER},
    # ---------- Prio 2 ----------
    {"name": "Nüsse & Erdnussbutter", "prio": 2,
     "any": [r"nüsse", r"\bnuss\b", r"mandeln", r"cashew", r"walnuss", r"haselnusskern", r"pistazie", r"erdnüsse",
             r"erdnussbutter", r"erdnussmus", r"nussmix", r"nuss-mix", r"studentenfutter", r"macadamia", r"pekan"],
     "exclude": [r"schoko", r"nougat", r"nutella", r"praline", r"likör", r"\böl\b", r"drink", r"milch", r"waffel", r"keks",
                 r"cookie", r"kuchen", r"\beis\b", r"joghurt", r"ritter", r"milka", r"creme", r"knacker", r"brot\b", r"kakao"]},
    {"name": "Gemüse (frisch & TK)", "prio": 2,
     "any": [r"gemüse", r"brokkoli", r"broccoli", r"blumenkohl", r"paprika", r"zucchini", r"möhre", r"karotte",
             r"spinat", r"champignon", r"\bpilze", r"zwiebel", r"(?<!knob)lauch", r"porree", r"rosenkohl", r"weißkohl", r"rotkohl",
             r"spitzkohl", r"wirsing", r"erbsen", r"bohnen", r"edamame", r"kürbis", r"aubergine", r"spargel", r"radieschen",
             r"rucola", r"feldsalat", r"blattsalat", r"eisbergsalat", r"kopfsalat", r"salatherz", r"gurke", r"tomate",
             r"süßkartoffel", r"mais\b", r"sellerie", r"fenchel", r"kohlrabi"],
     "exclude": [r"chips", r"ketchup", r"pesto", r"sauce", r"soße", r"saft", r"suppe", r"brühe", r"konserve", r"\bglas\b",
                 r"\bdose\b", r"gewürzgurke", r"pizza", r"\bkuchen", r"nudelsalat", r"kartoffelsalat", r"fleischsalat",
                 r"wurstsalat", r"eiersalat", r"popcorn", r"\böl\b", r"aufstrich", r"kaffee", r"caff", r"café", r"crema",
                 r"espresso", r"chorizo", r"tapas", r"halloween", r"schnitz", r"nüsse", r"bonus", r"säfte", r"brot\b", r"olive",
                 r"\bente\b"] + TIER},
    {"name": "Kartoffeln", "prio": 2,
     "any": [r"kartoffel", r"drillinge", r"\bfrühkartoffel", r"gnocchi", r"rösti", r"knödel", r"\bpuffer"],
     "exclude": [r"chips", r"pommes", r"kroketten", r"püree", r"wedges", r"fresh cut", r"sticks", r"süßkartoffel",
                 r"gitter", r"gespenst", r"halloween", r"smiles"]},
    {"name": "Milch", "prio": 2,
     "any": [r"h-?milch", r"\bmilch\b", r"fettarme milch", r"vollmilch"],
     "exclude": [r"schoko", r"milchschnitte", r"milchreis", r"kaffee", r"drink", r"hafer", r"mandel", r"soja", r"kondens",
                 r"\beis\b", r"brötchen", r"schnitte", r"mädchen", r"latte", r"mix", r"getränk", r"pudding", r"kakao",
                 r"shake", r"butter", r"käse", r"joghurt", r"quark", r"kefir", r"buttermilch", r"dickmilch", r"waffel"]},
    {"name": "Reis & Nudeln (LIDL)", "prio": 2, "store": "LIDL",
     "any": [r"\breis\b", r"basmati", r"jasmin", r"nudel", r"spaghetti", r"penne", r"fusilli", r"farfalle", r"pasta",
             r"vollkornnudel", r"tagliatelle"],
     "exclude": [r"milchreis", r"waffel", r"chips", r"fertig", r"suppe", r"salat", r"sauce", r"soße", r"pfanne", r"brot",
                 r"brötchen", r"toast", r"bowl", r"gericht", r"tiefgefroren", r"maschine", r"topf", r"kocher", r"dampfnudel",
                 r"zahnpasta"]},
    {"name": "Gewürze", "prio": 2,
     "any": [r"gewürzmischung", r"gewürzmühle", r"\bgewürze\b", r"gewürzsalz", r"ostmann", r"fuchs gewürz",
             r"kotan[yý]i", r"just spices", r"würzmischung"],
     "exclude": [r"gurke", r"ketchup", r"chips", r"spekulatius", r"traminer", r"regal", r"marinade", r"gyros", r"ferdi"]},
    {"name": "Marken-Tee", "prio": 2, "any": [r"\btee\b", r"teekanne", r"meßmer", r"messmer", r"yogi", r"pukka", r"twinings",
                                              r"onno behrends", r"westminster", r"milford", r"goldmännchen", r"bünting", r"lipton"],
     "all": [r"teekanne", r"meßmer", r"messmer", r"yogi", r"pukka", r"twinings", r"onno", r"westminster", r"milford",
             r"goldmännchen", r"bünting", r"lipton", r"ostfriesen", r"tee"],
     "exclude": [r"eistee", r"ice tea", r"tee-?licht", r"teelicht", r"volvic", r"tee-extrakt", r"fuze"]},
    {"name": "Drogerie & Haushalt", "prio": 2, "nonfood": True,
     "any": [r"drogerie und haushalt", r"duschgel", r"dusche\b", r"shampoo", r"deo", r"zahnpasta", r"zahncreme",
             r"zahnbürste", r"waschmittel", r"weichspüler", r"spülmittel", r"geschirrreiniger", r"spülmaschinen",
             r"toilettenpapier", r"küchentücher", r"küchenrolle", r"taschentücher", r"reiniger", r"rasier"],
     "exclude": [r"silvercrest", r"nähen", r"lichtblick", r"rollo", r"adblue", r"enteiser", r"scheibenfrost", r"cockpit",
                 r"besteck", r"backform", r"servierplatte", r"frischhaltedosen", r"\btier", r"\bfell", r"staubsauger",
                 r"mixer", r"fritteuse", r"kabel", r"wischroboter", r"baumwollband", r"elektronik und technik",
                 r"parkside", r"livarno", r"rowenta", r"lötspitze", r"silikon", r"mopp", r"schale", r"steingut", r"porzellan",
                 r"teller", r"tasse", r"becher", r"tognana", r"\bdeko", r"vase", r"kerze", r"sodastream",
                 # langlebige Haushaltswaren (nur Verbrauchsartikel gewünscht, Noah 19.10.2026)
                 r"kleiderbügel", r"kehrgarnitur", r"handfeger", r"wäschewanne", r"wäschekorb", r"wäscheständer",
                 r"wäscheklammer", r"bügel", r"schutzhülle", r"aufbewahrung", r"box mit deckel", r"box", r"eimer",
                 r"starter-?set", r"feuerzeug", r"niederdruck", r"\btopf\b", r"trinkflasche", r"haartrockner", r"föhn",
                 r"rotationsrasierer", r"folienrasierer", r"haarschneider", r"teleskop", r"wischer", r"reinigungshelfer", r"bürste(?!.{0,3}zahn)", r"besen",
                 r"glas", r"gläser", r"kristallglas", r"aperitif", r"champus", r"tasse", r"teller", r"schüssel",
                 r"handtuch", r"geschirrtuch", r"lappen(?!.{0,10}tücher)", r"schwammtuch", r"korb", r"regal",
                 # Geräte/Gebrauchsgüter/Reisen statt Verbrauchsartikel (KW 44)
                 r"matratze", r"wc-?sitz", r"duschkopf", r"munddusche", r"bartschneider", r"haarschneider", r"bügler",
                 r"akupressur", r"druck- und sog", r"\bspa\b", r"übernachtung", r"halbpension"]},
]
# ======================= WAS WIR NICHT KAUFEN (Noah, 12.10.2026) =======================
# Gilt für alle Lebensmittel-Kategorien
NIE = [r"bedientheke", r"mariniert", r"marinade", r"aspik", r"sülze", r"terrine", r"paw patrol", r"\bkids\b",
       r"kinder", r"ferdi fuchs", r"dino", r"linsenwaffel", r"tress brüder", r"auflauf", r"gefüllte",
       # Alkohol nie als Highlight
       r"\d ?% ?vol", r"schaumwein", r"champagn", r"cr[ée]mant", r"prosecco", r"\bsekt\b", r"\bcava\b", r"likör",
       r"spirituose", r"\bbrut\b", r"rotwein", r"weißwein", r"roséwein", r"glühwein"]
SALAT_FERTIG = [r"salatbowl", r"\bbowl\b", r"bohnensalat", r"nudelsalat", r"krautsalat", r"kartoffelsalat", r"salat-?mix",
                r"salatschale", r"fleischsalat", r"eiersalat", r"thunfischsalat", r"salat to go", r"salatteller"]
ZUSATZ_AUSSCHLUSS = {
    # Geflügel-Aufschnitt essen wir nur von Herta Finesse; nichts Vormariniertes, keine Keulen/Poularde
    "Hähnchen": [r"aufschnitt", r"kochschinken", r"geflügelbrust", r"gebacken", r"kebab", r"poularde", r"keule", r"schenkel",
                 r"pollofino", r"pfanne", r"crispy", r"schlemmerfrühstück", r"wurst", r"würstchen", r"gyros", r"curry"],
    "Hähnchennuggets": [],
    "Pute": [r"pelmeni", r"teigtasche", r"aufschnitt", r"truthahnbrust", r"schinken", r"wurst", r"pfanne",
             r"schlemmerfrühstück", r"geschnetzeltes.{0,20}sauce"],
    "Nüsse & Erdnussbutter": [r"\blose\b", r"maronen", r"esskastanie", r"plunder", r"brötchen", r"küsschen"],
    "Softdrinks & Energy": [r"rockstar"],
    "Fertiggerichte gekühlt": SALAT_FERTIG + [r"salat"],
    "TK-Fertiggerichte": [r"herzstücke.{0,40}(auflauf|gratin)"],
    "Gemüse (frisch & TK)": SALAT_FERTIG + [r"hot-?dog", r"börek", r"rote bete", r"rote beete", r"kohlrabi", r"süßkartoffel", r"gefüllte paprika",
                              r"hering", r"schmalz", r"frischkäse", r"schnittkäse", r"kürbiskern", r"funny.?frisch",
                              r"arabica", r"kaffee", r"frikassee", r"barista", r"espresso"],
    "Kartoffeln": [r"bratkartoffel", r"omelett", r"gratin", r"puffer", r"rösti", r"knödel", r"gnocchi", r"salat", r"auflauf"],
    "Milch": [r"vollmilch", r"hemme", r"3[,.]5", r"choc", r"weihnachtsfigur"],
    "Proteinpudding / High Protein": SALAT_FERTIG + [r"curry", r"protein\+"],
    "Nudeln (LIDL)": [r"delverde", r"glocken", r"ravioli", r"tortellini"],
    # Drogerie: nur was wir wirklich nutzen
    "Drogerie & Haushalt": [
        r"sagrotan.{0,60}(wäsche|hygienespüler|xxl|3 ?l)", r"wäsche-?hygienespüler", r"\baxe\b", r"zahnbürste",
        r"colgate(?!.{0,40}max ?white)", r"sensodyne", r"swiffer", r"weißer riese", r"\bariel\b", r"\bspee\b", r"\btide\b",
        r"\bcoral\b", r"der general", r"vernel", r"airfryer", r"\bfa\b", r"rexona", r"old spice",
        r"^(?!.*nivea).*\bdeo", r"vanish", r"kneipp", r"wc.?frisch", r"somat", r"\bfit\b", r"palmolive", r"palm-olive",
        r"head ?& ?shoulders", r"softlan", r"jule", r"jolea", r"müllbeutel", r"müllsäcke", r"butterbrot", r"backpapier",
        r"gefrierbeutel", r"frischhaltefolie", r"alufolie"],
}
WATCHLIST = [w for w in WATCHLIST if w["name"] != "Reis & Nudeln (LIDL)"] + [
    {"name": "Nudeln (LIDL)", "prio": 2, "store": "LIDL",
     "any": [r"nudel", r"spaghetti", r"penne", r"fusilli", r"farfalle", r"pasta", r"tagliatelle", r"barilla", r"combino"],
     "exclude": [r"waffel", r"chips", r"fertig", r"suppe", r"salat", r"sauce", r"soße", r"pfanne", r"brot", r"brötchen",
                 r"bowl", r"gericht", r"tiefgefroren", r"maschine", r"topf", r"dampfnudel", r"zahnpasta", r"pesto", r"sauce"]}]
for w in WATCHLIST:
    if w["name"] == "Kartoffeln":   # nur rohe Kartoffeln
        w["any"] = [r"\bkartoffeln\b", r"speisekartoffel", r"drillinge", r"\bfrühkartoffel"]
    if w["name"] == "Milch":        # Milch nur bei LIDL interessant (z. B. H-Milch 1,5 %)
        w["store"] = "LIDL"
    w["exclude"] = list(w.get("exclude") or []) + ZUSATZ_AUSSCHLUSS.get(w["name"], []) + ([] if w.get("nonfood") else NIE)
# Highlights ergänzt (Noah, 01.11.2026)
WATCHLIST += [
    {"name": "Dr. Oetker Intermezzo", "prio": 1, "any": [r"intermezzo"], "exclude": NIE},
    {"name": "Tillman's Toasty", "prio": 1, "any": [r"toasty"], "exclude": NIE},
    {"name": "Mozzarella", "prio": 1, "any": [r"mozzarella"], "exclude": NIE + [r"sticks", r"pizza", r"salat"]},
    {"name": "Thomy Hollandaise", "prio": 2, "any": [r"thomy.{0,40}hollandaise", r"hollandaise.{0,40}thomy"]},
]
# Highlights-Runde (Noah, 02.11.2026)
NIE_OHNE_GEFUELLT = [x for x in NIE if x != r"gefüllte"]
GEFLUEGEL = [r"geflügel", r"hähnchen", r"\bpute", r"puten", r"truthahn", r"chicken"]
WATCHLIST += [
    {"name": "Gustavo Gusto", "prio": 1, "any": [r"gustavo"]} if not any(w["name"] == "Gustavo Gusto" for w in WATCHLIST) else None,
    {"name": "Kerrygold Butter", "prio": 1, "any": [r"kerrygold"], "all": [r"butter"], "exclude": NIE},
    {"name": "Weight Watchers", "prio": 1, "any": [r"weight ?watchers"], "exclude": NIE},
    {"name": "Protein-/Light-Eis", "prio": 1, "any": [r"\beis\b", r"eiscreme", r"ice ?cream", r"\bicecream"],
     "all": [r"protein", r"light", r"kalorienreduziert", r"kalorienarm", r"\bzero\b", r"ohne zucker"], "exclude": NIE},
    {"name": "Zuckerfreie Limo", "prio": 1,
     "any": [r"\bzero\b", r"light", r"zuckerfrei", r"ohne zucker", r"kalorienarm", r"\bdeit\b", r"more fizi", r"\bfizi\b"],
     "all": [r"limo", r"cola", r"getränk", r"erfrischung", r"drink", r"fizi", r"deit", r"brause", r"soda", r"orange", r"zitrone", r"mate"],
     "exclude": NIE + [r"bier", r"radler", r"sirup", r"milch", r"kaffee", r"joghurt", r"pudding", r"\beis\b", r"wein"]},
    {"name": "Salami & Schinken", "prio": 2,
     "any": [r"salami", r"schinken"],
     "exclude": NIE + GEFLUEGEL + [r"rohschinken", r"roher", r"parma", r"prosciutto", r"serrano", r"speck",
                                   r"schwarzwälder", r"katenschinken", r"abraham", r"bierwurst", r"mortadella", r"schinkenwurst", r"vegan", r"rügenwalder", r"mühlen", r"pizza", r"schinkenwürfel", r"nudel", r"käse-?schinken",
                                   r"toast", r"baguette", r"brötchen", r"croissant", r"\bstange"]},
    {"name": "Käse", "prio": 2,
     # Hartkäse zum Reiben, Feta, Edel-/Weichkäse – KEIN Schnittkäse (Gouda nur light -> Kategorie Light-Käse)
     "any": [r"grana padano", r"parmesan", r"parmigiano", r"\bfeta\b", r"hirtenkäse", r"camembert", r"\bbrie\b",
             r"burrata", r"bergkäse", r"gruy[eè]re", r"géramont", r"ziegenkäse", r"manchego", r"pecorino", r"comté",
             r"peyrigoux", r"affinois", r"rosmarin hexe", r"st\.? ?albray", r"chaumes", r"weichkäse", r"edelpilz", r"gorgonzola",
             r"roquefort", r"blauschimmel", r"rotschmier"],
     "exclude": NIE + [r"schnittkäse", r"gouda", r"leerdammer", r"frischkäse", r"schmelzkäse", r"käsekuchen", r"kuchen", r"cracker", r"chips", r"snack", r"stange",
                       r"brötchen", r"pizza", r"back-?camembert", r"backkäse", r"back-käse", r"babybel", r"kiri", r"milkana",
                       r"spätzle", r"fleischkäse", r"leberkäse", r"sauce", r"soße", r"\bdip", r"fondue", r"nudel", r"tortellini"]},
    {"name": "Obst", "prio": 2,
     "any": [r"banane", r"beere", r"\bäpfel", r"\bapfel\b", r"birne", r"orange", r"mandarine", r"clementine", r"zitrone",
             r"grapefruit", r"mango", r"melone", r"trauben", r"\bkiwi", r"ananas", r"granatapfel", r"granatäpfel", r"papaya",
             r"passionsfrucht", r"avocado", r"pflaume", r"physalis", r"limette", r"nektarine", r"pfirsich", r"kirschen"],
     "exclude": NIE + [r"saft", r"nektar", r"smoothie", r"konfitüre", r"marmelade", r"gelee", r"kuchen", r"joghurt", r"\beis\b",
                       r"chips", r"gummi", r"schorle", r"likör", r"wein", r"punsch", r"comtess", r"sauce", r"müsli", r"riegel",
                       r"\btee\b", r"limo", r"getränk", r"drink", r"essig", r"aroma", r"bonbon", r"schokolade", r"pudding", r"dessert",
                       r"melonen-mix", r"to go", r"wasser\b", r"sekt", r"cider", r"waffel", r"keks", r"winterapfel", r"granini",
                       r"säfte", r"almighurt", r"matjes", r"heringsfilet", r"\brum\b", r"finesse", r"ice tea", r"salat", r"hefeteig"]},
    {"name": "Pesto & Pastasauce", "prio": 2,
     "any": [r"pesto", r"pastasauce", r"pasta-?sauce", r"tomatensauce", r"tomatensoße", r"passata", r"polpa", r"\bsugo\b",
             r"tomato al gusto", r"arrabbiata", r"napoletana"],
     "exclude": NIE + [r"nudel", r"gnocchi", r"chips", r"gefüllt"]},
    {"name": "Zero-/Light-Saucen", "prio": 2,
     "any": [r"sauce", r"soße", r"dressing", r"ketchup", r"mayo", r"remoulade"],
     "all": [r"\bzero\b", r"light", r"kalorienarm", r"kalorienreduziert", r"ohne zucker", r"zuckerfrei", r"\b0 ?%"],
     "exclude": NIE},
    {"name": "Konfitüre", "prio": 2, "any": [r"konfitüre", r"marmelade", r"fruchtaufstrich", r"\bgelee\b"],
     "exclude": NIE + [r"nutella", r"kuchen", r"keks", r"plätzchen"]},
    {"name": "Toast", "prio": 2, "any": [r"\btoast\b", r"toastbrot", r"sandwich", r"golden toast"],
     "exclude": NIE + [r"toaster", r"toasty", r"käse", r"schinken", r"\bto go\b"]},
    {"name": "Wraps, Pita & Fladenbrot", "prio": 2, "any": [r"\bwraps?\b", r"\bpita", r"fladenbrot", r"\bnaan"],
     "exclude": NIE + [r"chips", r"to go", r"döner"]},
    {"name": "Gnocchi", "prio": 2, "any": [r"gnocchi"], "exclude": NIE_OHNE_GEFUELLT},
]
WATCHLIST = [w for w in WATCHLIST if w]
for w in WATCHLIST:
    if w["name"] == "Nüsse & Erdnussbutter":
        w["any"] = w["any"] + [r"nussmus", r"mandelmus", r"cashewmus", r"haselnussmus"]
    extra = {"Hähnchen": [r"pommes", r"panini", r"gänse", r"\bfix\b", r"puten", r"\bpute", r"tasche"],
             "Pute": [r"salami", r"wurst"],
             "Salami & Schinken": [r"schnitzel", r"braten", r"steak", r"kotelett"],
             "Zuckerfreie Limo": [r"bonbon", r"kaugummi"],
             "Konfitüre": [r"paprika"],
             "Nüsse & Erdnussbutter": [r"champagn", r"\bwein", r"sekt", r"wurst", r"bier"],
             # Gemüse-Runde 02.11.: kein Kohl außer Brokkoli/Blumenkohl, keine Hülsenfrüchte aus Dose/Glas, kein Ingwer/Kräuter
             "Gemüse (frisch & TK)": [r"rotkohl", r"weißkohl", r"rosenkohl", r"wirsing", r"spitzkohl", r"grünkohl", r"kichererbsen",
                                      r"weiße bohnen", r"kidney", r"\bmais\b", r"goldmais", r"ingwer", r"kräuter", r"basilikum",
                                      r"petersilie", r"schnittlauch", r"sol ?& ?mar", r"pringles", r"pommes", r"\bfix\b", r"wurst", r"mett",
                                      r"gurkensalat", r"eintopf", r"tomatenmark", r"knorr", r"maggi"]}.get(w["name"])
    if extra:
        w["exclude"] = list(w.get("exclude") or []) + extra
# Reihenfolge: Drogerie und Prio-2 bleiben hinten
WATCHLIST.sort(key=lambda w: (w.get("nonfood", False), w["prio"]))

EMOJI = {"Vegane Alternativen": "🌱", "Rinderhack": "🐄", "Hähnchennuggets": "🐔", "Hähnchen": "🍗", "Pute": "🦃",
         "Softdrinks & Energy": "🥤", "Zero Sirup": "🧃", "Skyr": "🥛", "Quark & Joghurt": "🥄", "Nimm's leicht": "🧈",
         "Herta Finesse Aufschnitt": "🥪", "Harry Anno 1688": "🍞", "Hummus": "🫘", "Eier": "🥚", "Light-Käse": "🧀",
         "TK-Fertiggerichte": "🍲", "Fertiggerichte gekühlt": "🥡", "Schlemmerfilet & Fischstäbchen": "🐟",
         "Iglo Spinat mit Blubb": "🥬", "Gustavo Gusto": "🍕", "Proteinpulver": "💪", "Philadelphia": "🥯",
         "Körniger Frischkäse": "🥣", "Haferflocken": "🌾", "Proteinpudding / High Protein": "🍮",
         "Gemüse (frisch & TK)": "🥦", "Kartoffeln": "🥔", "Milch": "🍼", "Nudeln (LIDL)": "🍝",
         "Nüsse & Erdnussbutter": "🥜", "Gewürze": "🧂", "Marken-Tee": "🍵", "Drogerie & Haushalt": "🧴"}
# ======================= Grobkategorien (für "Alle Angebote") =======================
# Gleiche Namen wie die EDEKA-Kategorien aus dem Prospekt. Reihenfolge = Priorität beim Matching.
GRUPPEN = [
    ("Obst", "🍎", r"\bobst\b|birne|äpfel|apfel\b|banane|trauben|mandarine|clementine|orange|kiwi|beeren|ananas|zitrone|mango|melone"),
    ("Gemüse", "🥕", r"gemüse|kartoffel|salat|pilze|champignon|zwiebel|möhre|karotte|tomate|paprika|gurke|kohl\b|kohl,|brokkoli|zucchini|lauch|kürbis|chicorée|sprossen|hülsenfrüchte"),
    ("Fisch", "🐟", r"fisch|lachs|garnele|thunfisch|hering|forelle|scampi|seelachs|matjes"),
    ("Tiefkühlkost", "🧊", r"tiefkühl|tiefgefroren|> eis\b|pizza|ice cream|eiscreme"),
    ("Fleisch und Wurst", "🥩", r"fleisch|wurst|würst|pastrami|burger|metzger|schinken|salami|geflügel|hähnchen|schwein|\brind|gulasch|braten|steak|hack|mett\b|pute|frikadelle|aufschnitt"),
    ("Molkerei", "🧀", r"käse|milch|joghurt|molkerei|milbona|butter|quark|philadelphia|sahne|mozzarella|gouda|skyr|frischkäse|pudding|\beier\b|"
     r"fruchtzwerge|activia|almighurt|leerdammer|grosse bauer|violife|rama\b"),
    ("Brot und Backwaren", "🥐", r"backwaren|brot(?!aufstrich)|gebäck|kuchen|donut|panettone|toast|brötchen|croissant|stollen|baguette|laugen|bagel|"
     r"sandwich|pancake|muffin|wrap\b"),
    ("Getränke", "🥤", r"> getränke|getränke >|saft|wein\b|weine|bier|kaffee|\btee\b|sekt|spirituose|wasser|rum\b|likör|whisk|\bgin\b|vodka|wodka|limonade|prosecco|glühwein|cola|schorle|energy|coffee|tchibo|espresso"),
    ("Süßigkeiten und Snacks", "🍫", r"süßigkeit|schoko|fruchtgummi|knabber|chips|kekse|gummi|praline|nüsse|riegel|snack|bonbon|lakritz|adventskalender|"
     r"ritter sport|milka|kinder|duplo|trolli|haribo|nougat|marzipan|torrone|krokant|cantuccini|cookie|popcorn|flips|"
     r"kipferl|lebkuchen|weihnachtsmann|wafer|mr\. tom|nesquik|cini minis|müsli|cerealien"),
    ("Drogerie und Haushalt", "🧴", r"drogerie|haushalt|reinig|wasch|pflege|shampoo|dusch|zahn|toilett|küchen(rolle|tücher)|spül|deo"),
]
GRUPPE_EMOJI = {n: e for n, e, _ in GRUPPEN} | {"Lebensmittel": "🛒"}

def gruppe(o):
    """Grobkategorie eines Angebots. EDEKA bringt sie aus dem Prospekt mit, kaufDA über den Kategoriepfad."""
    kat = (o.get("kategorie") or "").strip()
    if kat in GRUPPE_EMOJI:
        return kat
    teile = kat.split(" > ")
    pfad = " > " + " > ".join(teile[1:]) if len(teile) > 1 else ""
    if teile and re.match(r"drogerie und haushalt", teile[0], re.I):
        return "Drogerie und Haushalt"
    text = " | ".join([pfad] + [str(o.get(k) or "") for k in ("produkt", "marke", "info")])
    for name, _, rx in GRUPPEN:
        if re.search(rx, text, re.I):
            return name
    return "Lebensmittel"

def weitere_angebote(alle, sel):
    """Alle übrigen Lebensmittel-Angebote (keine Watchlist-Treffer) + ausgeblendete ('kein') Treffer."""
    sichtbar, versteckt = _sichtbar(sel)
    sel_ids = {r.get("id") for r in sichtbar}
    res, seen = [], set()
    kandidaten = versteckt + [o for o in alle if o.get("id") not in sel_ids]
    for o in kandidaten:
        if not isinstance(o.get("preis"), (int, float)) or not o["preis"]:
            continue
        kat = (o.get("kategorie") or "").strip()
        # nur Lebensmittel & Getränke (Drogerie/Haushalt gibt es nur als Highlight über die Watchlist)
        if (o["markt"] != "EDEKA" and NONFOOD_RX.search(kat)) or gruppe(o) == "Drogerie und Haushalt":
            continue
        if re.search(r"chrysanthem|pflanze|blume|wärmer|kerze|grablicht|gesteck", f"{o.get('produkt')} {kat}", re.I):
            continue
        key = (o["markt"], tuple(sorted((o.get("produkt") or "").split(" / "))), o["preis"])
        if key in seen:
            continue
        seen.add(key)
        res.append({**o, "kategorie_watch": None, "status": "", "hervorhebung": o.get("hervorhebung")})
    reihen = {n: i for i, (n, _, _) in enumerate(GRUPPEN)}
    return sorted(res, key=lambda r: (reihen.get(gruppe(r), 99), r["preis"]))

EMOJI.update({"Dr. Oetker Intermezzo": "🍕", "Tillman's Toasty": "🥪", "Mozzarella": "🤍", "Thomy Hollandaise": "🥫"})
EMOJI.update({"Kerrygold Butter": "🟨", "Weight Watchers": "⚖️", "Protein-/Light-Eis": "🍦", "Zuckerfreie Limo": "🫧",
              "Salami & Schinken": "🥓", "Käse": "🫕", "Obst": "🍎", "Pesto & Pastasauce": "🌿", "Zero-/Light-Saucen": "🥫",
              "Konfitüre": "🍓", "Toast": "🥖", "Wraps, Pita & Fladenbrot": "🫓", "Gnocchi": "🥟"})
# Highlights ergänzt (Noah, 08.11.2026) – immer anzeigen, auch ohne Rabatt/Aktion
WATCHLIST += [
    {"name": "H-Milch", "prio": 2, "any": [r"\bh-?milch\b", r"haltbare.{0,15}milch"],
     "exclude": NIE + [r"haar", r"körper", r"reinigung", r"schoko", r"kakao", r"drink", r"hafer", r"soja", r"mandel"]},
    {"name": "Butcher's Burger Buns", "prio": 2, "any": [r"butcher.{0,25}\bbuns?\b"], "exclude": NIE},
    {"name": "Salakis", "prio": 1, "any": [r"salakis"], "exclude": NIE},
    {"name": "Somersby", "prio": 2, "any": [r"somersby"]},  # Cider – bewusst ohne Alkohol-Ausschluss
    {"name": "Eingelegte Gurken", "prio": 2,
     "any": [r"spreewal", r"gewürzgurk", r"essiggurk", r"senfgurk", r"cornichon", r"eingelegte.{0,15}gurk",
             r"gurken.{0,40}\bglas\b", r"kühne.{0,30}gurk"],
     "exclude": NIE + [r"gurkensalat", r"chips", r"relish", r"\bmini gurke", r"salatgurke"]}]
# Highlights ergänzt (Noah, 15.11.2026) – immer anzeigen, auch ohne Rabatt/Aktion
OHNE_ALK = NIE[NIE.index(r"\d ?% ?vol"):]
WATCHLIST += [
    {"name": "Gemüsebrühe", "prio": 2, "any": [r"gemüse.?brühe", r"gemüse.?bouillon", r"bouillon.{0,20}gemüse", r"brühe.{0,20}gemüse"],
     "exclude": OHNE_ALK + [r"suppe\b", r"eintopf"]},
    {"name": "Rama Cremefine & Kochcreme", "prio": 2,
     "any": [r"cremefine", r"rama.{0,25}(koch|creme|crème|cuisine)", r"kochcreme", r"kochsahne", r"zum kochen", r"\bcuisine\b"],
     "exclude": OHNE_ALK + [r"schlag", r"sprüh", r"schoko", r"eis\b"]},
    {"name": "Milram Käse", "prio": 2, "any": [r"milram"], "all": [r"käse", r"burlander", r"gouda", r"tilsiter", r"edamer",
                                                                    r"bergkäse", r"\bscheiben\b", r"frischkäse", r"butterkäse"],
     "exclude": OHNE_ALK},
    {"name": "Black Tiger Garnelen", "prio": 2, "any": [r"black.?tiger", r"tiger.?garnel", r"tiger.?prawn"], "exclude": OHNE_ALK},
    {"name": "Rindergulasch", "prio": 2, "any": [r"rinder.?gulasch", r"gulasch.{0,25}\brind", r"\brind.{0,25}gulasch"],
     "exclude": OHNE_ALK + [r"suppe", r"eintopf", r"\bdose\b", r"konserve", r"fertiggericht", r"\bfix\b", r"gewürz"]},
    {"name": "Geriebener Käse", "prio": 2, "any": [r"gerieben", r"reibekäse", r"pizzakäse", r"streukäse", r"käse.{0,20}geraspelt"],
     "exclude": OHNE_ALK + [r"kartoffel", r"möhre", r"karotte", r"nuss", r"kokos", r"schoko", r"meerrettich", r"zitrone"]},
    {"name": "Patros", "prio": 2, "any": [r"patros"], "exclude": OHNE_ALK},
    {"name": "Knorr Suppen & Fix", "prio": 2, "any": [r"knorr"], "exclude": OHNE_ALK},
    {"name": "Tomatenmark", "prio": 2, "any": [r"tomatenmark", r"tomaten.?mark"], "exclude": OHNE_ALK},
    {"name": "Passierte Tomaten", "prio": 2, "any": [r"passiert.{0,15}tomat", r"tomat.{0,25}passiert", r"passata"],
     "exclude": OHNE_ALK + [r"suppe"]}]
IMMER_NAMEN = {"H-Milch", "Butcher's Burger Buns", "Salakis", "Somersby", "Eingelegte Gurken",
               "Gemüsebrühe", "Rama Cremefine & Kochcreme", "Milram Käse", "Black Tiger Garnelen", "Rindergulasch",
               "Geriebener Käse", "Patros", "Knorr Suppen & Fix", "Tomatenmark", "Passierte Tomaten"}
EMOJI.update({"Gemüsebrühe": "🍲", "Rama Cremefine & Kochcreme": "🥛", "Milram Käse": "🧀", "Black Tiger Garnelen": "🦐",
              "Rindergulasch": "🥘", "Geriebener Käse": "🧀", "Patros": "🐐", "Knorr Suppen & Fix": "🥣",
              "Tomatenmark": "🍅", "Passierte Tomaten": "🥫"})
EMOJI.update({"H-Milch": "📦", "Butcher's Burger Buns": "🍔", "Salakis": "🐑", "Somersby": "🍏", "Eingelegte Gurken": "🥒"})
# Highlights-Runde (Noah, 29.11.2026)
# RAUS: Pfannen, Heizkissen, Wärmeunterbetten u. ä. (Geräte/Gebrauchsgüter, nur Verbrauchsartikel gewünscht)
GEBRAUCHSGUT = [r"pfanne", r"\bwok", r"bräter", r"heizkissen", r"heizdecke", r"wärme.?(unterbett|zudecke|decke|kissen|flasche)",
                r"sanitas", r"silit", r"\bwmf\b", r"fissler", r"tefal", r"kühltonne", r"kühlbox", r"\btonne\b",
                r"eau de (parfum|toilette)", r"parfum", r"geschenk.?(set|packung|box)", r"washbag", r"waage", r"topper",
                r"massage", r"elektr", r"\bgerät"]
for w in WATCHLIST:
    if w["name"] in ("Drogerie & Haushalt", "Softdrinks & Energy"):
        w["exclude"] = list(w.get("exclude") or []) + GEBRAUCHSGUT
    # REIN: generell Obst und Gemüse (auch Kohl, Sellerie, Süßkartoffel, Rote Bete, Kohlrabi; frisch & TK)
    if w["name"] == "Gemüse (frisch & TK)":
        frei = {r"rotkohl", r"weißkohl", r"rosenkohl", r"wirsing", r"spitzkohl", r"grünkohl", r"kohlrabi", r"süßkartoffel",
                r"rote bete", r"rote beete", r"sellerie"}
        w["exclude"] = [x for x in w["exclude"] if x not in frei] + [r"kaffee", r"bohnen.{0,30}(gemahlen|ganze)", r"käse",
                                                                    r"baguette", r"thunfisch", r"tuna", r"puffer",
                                                                    r"gemahlen", r"prodomo", r"fett i\.? ?tr", r"roulade",
                                                                    r"knallerbse", r"wunderkerze", r"feuerwerk", r"silvester"]
        w["any"] = w["any"] + [r"grünkohl", r"rote bete", r"rote beete", r"chicorée", r"pastinake", r"rübe", r"\bkohl\b"]
    if w["name"] == "Obst":
        w["any"] = w["any"] + [r"äpfel", r"kaki", r"tafeltrauben"]
        w["exclude"] = w["exclude"] + [r"zwerg", r"soft ?cake", r"frischkäse", r"zauber", r"rotkohl", r"preiselbeere"]
    if w["name"] == "Toast":
        w["exclude"] = w["exclude"] + [r"\beis\b", r"waffel"]
    if w["name"] == "Käse":
        w["any"] = w["any"] + [r"stracciatella"]
LACHS_RX = [r"lachs"]
WATCHLIST += [
    {"name": "Iglo Filegro", "prio": 1, "any": [r"filegro"], "exclude": OHNE_ALK},
    {"name": "Lachs", "prio": 1, "any": LACHS_RX,
     "exclude": NIE + [r"lachsschinken", r"lachs-?schinken", r"lachsfarben", r"katze", r"futter", r"schlemmer", r"wildlachs & garnelen", r"lachsbraten",
                      r"kasseler"]},
    {"name": "Bresso", "prio": 1, "any": [r"bresso"], "exclude": OHNE_ALK},
    {"name": "Burrata & Stracciatella", "prio": 1, "any": [r"burrata", r"buratta", r"stracciatella"],
     "exclude": OHNE_ALK + [r"\beis\b", r"eiscreme", r"schoko", r"joghurt", r"pizza"]},
    {"name": "Salat", "prio": 2,
     "any": [r"blattsalat", r"feldsalat", r"eisbergsalat", r"kopfsalat", r"salatherz", r"mischsalat", r"romana", r"rucola",
             r"lollo", r"endivie", r"radicchio", r"babyleaf", r"baby leaf", r"pflücksalat", r"bunter salat", r"eichblatt", r"batavia"],
     "exclude": NIE + [r"dressing", r"krönung", r"fix\b", r"kräuter", r"sauce", r"chips", r"pesto", r"bowl", r"nudel", r"kartoffel", r"fleisch",
                       r"salami", r"baguette", r"thunfisch", r"tuna", r"sandwich", r"wrap"]},
    {"name": "Burger Buns", "prio": 2, "any": [r"burger.?(buns?|brötchen)", r"\bbuns?\b"], "exclude": NIE + [r"hot.?dog"]},
]
# Butcher's Buns gehen in der allgemeinen Burger-Buns-Regel auf
WATCHLIST = [w for w in WATCHLIST if w["name"] != "Butcher's Burger Buns"]
IMMER_NAMEN |= {"Kartoffeln", "Salat", "Iglo Filegro", "Lachs", "Pute", "Bresso", "Burrata & Stracciatella",
                "Gemüse (frisch & TK)", "Obst", "Burger Buns"}
EMOJI.update({"Iglo Filegro": "🐟", "Lachs": "🍣", "Bresso": "🧀", "Burrata & Stracciatella": "🤍", "Salat": "🥬", "Burger Buns": "🍔"})
_ZUERST = ["Iglo Filegro", "Lachs", "Bresso", "Burrata & Stracciatella", "Salat", "Kartoffeln"]   # spezifische Regeln vor allgemeinen
WATCHLIST.sort(key=lambda w: (w.get("nonfood", False), w["prio"], w["name"] not in _ZUERST))
MARKT_TITEL = {"LIDL": "LIDL – Celler Straße 81", "REWE": "REWE – Wendenring 2", "EDEKA": "EDEKA Center Görge – Hamburger Str. 280"}
VARIANT_RX = re.compile(r"versch\.?\s*sorten|verschiedene\s+sorten|versch\.\s|sortiert|sorten|\boder\b|weitere|auswahl", re.I)

# ======================= kaufDA (Lidl, REWE) =======================
def _next_data(url):
    html = requests.get(url, headers=UA, timeout=20).text
    return json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S).group(1))["props"]["pageProps"]["pageInformation"]

# Normalpreis = durchgestrichener Preis im Prospekt (REGULAR) bzw. UVP (RECOMMENDED_RETAIL_PRICE)
NORMAL_TYPES = ("REGULAR_PRICE", "RECOMMENDED_RETAIL_PRICE")

def _normalpreis(deals):
    for t in NORMAL_TYPES:
        werte = [d.get("max") or d.get("min") for d in deals if d.get("type") == t and (d.get("max") or d.get("min"))]
        if werte:
            return max(werte)
    return None

# ======================= Gültigkeit (nur bestimmte Tage?) =======================
WOCHENTAGE = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]

def _lokal(iso):
    """kaufDA-Zeitstempel (UTC) -> Datum in Berlin."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    iso = re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", iso.replace("Z", "+00:00"))
    return datetime.fromisoformat(iso).astimezone(ZoneInfo("Europe/Berlin")).date()

def _tage_kaufda(c, b):
    """[von, bis] als Wochentag-Kürzel, wenn das Angebot kürzer gilt als der Prospekt; sonst None."""
    try:
        v = (c.get("publicationProfiles") or [{}])[0].get("validity") or {}
        if not v.get("startDate") or not v.get("endDate"):
            return None
        von, bis = _lokal(v["startDate"]), _lokal(v["endDate"])
        p_von, p_bis = _lokal(b["validFrom"]), _lokal(b["validUntil"])
        if von <= p_von and bis >= p_bis:
            return None
        von, bis = max(von, p_von), min(bis, p_bis)
        # Woche = Mo–Sa: Sonntag vorher zählt als Mo, Sonntag am Ende als Sa
        v = 0 if von.weekday() == 6 else von.weekday()
        e = 5 if bis.weekday() == 6 or (bis - von).days >= 6 else bis.weekday()
        if v == 0 and e == 5:
            return None
        return [WOCHENTAGE[v], WOCHENTAGE[e]]
    except Exception:
        return None

def tage_text(tage):
    """["Do", "Sa"] -> "ab Do" · ["Mo", "Mi"] -> "bis Mi" · ["Fr", "Fr"] -> "nur Fr" · sonst "Di–Do"."""
    if not tage:
        return ""
    von, bis = tage[0], tage[-1]
    if von == bis:
        return f"nur {von}"
    if bis == "Sa":
        return f"ab {von}"
    if von == "Mo":
        return f"bis {bis}"
    return f"{von}–{bis}"

def _base_price(txt):
    m = re.search(r"1\s*(kg|l)\s*=\s*(\d+[.,]\d+|\d+)", txt or "", re.I)
    return (float(m.group(2).replace(",", ".")), m.group(1).lower()) if m else (None, None)

def _pick_brochures(label, url, pid, city_url):
    """Filialprospekt = 'viewer'-Slot der Filialseite. Der Slot wird manchmal mit Werbung belegt ->
    dann Cache (diese Woche schon gesehen) oder alle Prospekte des Händlers in der Nähe (regional)."""
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    pi = _next_data(url)
    pid_of = lambda b: str(b["publisher"].get("id", "")).replace("DE-", "")
    allb = {b["contentId"]: b for page in (pi, _next_data(city_url)) for v in page["brochures"].values()
            if isinstance(v, list) for b in v if pid_of(b) == pid and b["validUntil"][:10] >= now}
    try:
        cache = json.load(open(CACHE_FILE))
    except Exception:
        cache = {}
    store = [b for b in pi["brochures"].get("viewer", []) if pid_of(b) == pid]
    if store:
        cache[label] = store
        json.dump(cache, open(CACHE_FILE, "w"))
        return store, "filiale"
    cached = [b for b in cache.get(label, []) if b["validUntil"][:10] >= now]
    if cached:
        return cached, "filiale (cache)"
    return list(allb.values()), "regional (alle Prospekte in der Nähe)"

def kaufda_store(label, url, pid, city_url):
    brochures, quelle = _pick_brochures(label, url, pid, city_url)
    print(f"{label}: {len(brochures)} Prospekt(e), Quelle: {quelle}")
    QUELLEN[label] = quelle
    out = []
    for b in brochures:
        d = requests.get(f"https://content-viewer-be.kaufda.de/v1/brochures/{b['contentId']}/pages",
                         params={"partner": "kaufda_web", "lat": LAT, "lng": LNG}, headers=UA, timeout=30).json()
        for page in d.get("contents", []):
            for off in page.get("offers", []):
                c = off.get("content", {})
                prods = c.get("products", [])
                if not prods:
                    continue
                deals = c.get("deals", [])
                aktion = [d for d in deals if d.get("type") not in NORMAL_TYPES] or deals
                deal = min(aktion, key=lambda x: x.get("min") or 1e9) if aktion else {}
                gp, unit = _base_price(deal.get("priceByBaseUnit"))
                normal = _normalpreis(deals)
                names = list(dict.fromkeys(p.get("name") or "" for p in prods))
                brands = list(dict.fromkeys(p.get("brandName") for p in prods if p.get("brandName")))
                desc = " ".join(dict.fromkeys(x.get("paragraph", "") for p in prods for x in p.get("description", [])))
                cats = " > ".join(dict.fromkeys(cp["name"] for p in prods for cp in p.get("categoryPaths", [])))
                out.append({
                    "id": c.get("id"),
                    "markt": label, "produkt": " / ".join(names), "marke": ", ".join(brands) or None,
                    "preis": deal.get("min"), "preisart": deal.get("type"),
                    "normalpreis": normal,
                    "grundpreis": gp, "einheit": unit, "info": desc, "kategorie": cats,
                    "von": b["validFrom"][:10], "bis": b["validUntil"][:10],
                    "tage": _tage_kaufda(c, b),
                    "seite": (page.get("number") or 0) + 1, "bild": c.get("image"),
                    "produktbild": next((im["url"] for p in prods for im in (p.get("images") or []) if im.get("url")), None),
                })
    return out

# ======================= EDEKA Center Görge (Yumpu + Vision) =======================
def goerge_pages(title_prefix="ECenter"):
    html = requests.get(GOERGE_ANGEBOTE, headers=UA, timeout=20).text
    for key in re.findall(r'yumpu\.com/\w+/embed/view/(\w+)', html):
        emb = requests.get(f"https://www.yumpu.com/xx/embed/view/{key}", headers=UA, timeout=20).text
        title = re.search(r"<title>(.*?)</title>", emb, re.S).group(1)
        if not title.startswith(title_prefix):
            continue
        doc_id = re.search(r"document/view/(\d+)", emb).group(1)
        doc = requests.get(f"https://www.yumpu.com/de/document/json2/{doc_id}", headers=UA, timeout=20).json()["document"]
        urls = [doc["base_path"] + p["images"]["large"] + "?" + p["qss"]["large"] for p in doc["pages"]]
        return title, doc["validity"], urls
    raise RuntimeError("E-Center-Prospekt nicht gefunden")

# ======================= Matching =======================
def _rx(patterns, text):
    return any(re.search(p, text, re.I) for p in patterns)

NONFOOD_RX = re.compile(r"^(drogerie und haushalt|heimwerken|möbel|elektronik|tierbedarf|mode|baby|spielzeug|"
                        r"dekoration|dienstleistung|sport und freizeit|medien|auto|saison)", re.I)

def match(o):
    text = " | ".join(str(o.get(k) or "") for k in ("produkt", "marke", "info", "kategorie"))
    # Ausschlüsse nicht auf die Händler-Kategorie anwenden (sonst trifft z. B. "wurst" auf "Fleisch und Wurst")
    text_ohne_kat = " | ".join(str(o.get(k) or "") for k in ("produkt", "marke", "info"))
    kat = (o.get("kategorie") or "").strip()
    # kaufDA-Markenpfade ("… > Marken für Tiere", "Marken > R > REWE …") sagen nichts über das Produkt
    # (z. B. Lachsfilet/Tomaten unter "Tierbedarf und Tierfutter > Marken für Tiere") -> nicht als Non-Food werten
    nonfood = bool(NONFOOD_RX.search(kat)) and not re.search(r"(^|> )marken\b", kat, re.I)
    hits = []
    for w in WATCHLIST:
        if w.get("store") and w["store"] != o["markt"]:
            continue
        if (nonfood and not w.get("nonfood")) or (w.get("nonfood") and not nonfood
                                                    and not re.search(r"drogerie|haushalt", o.get("kategorie") or "", re.I)
                                                    and o["markt"] != "EDEKA"):
            continue
        if not _rx(w["any"], text) or (w.get("all") and not _rx(w["all"], text)) or _rx(w.get("exclude", []), text if w.get("nonfood") else text_ohne_kat):
            continue
        status = "✓"
        if w.get("want") and not re.search(w["want"], text, re.I):
            if VARIANT_RX.search(text):
                status = "Sorten prüfen"
            else:
                continue
        elif VARIANT_RX.search(o.get("info") or ""):
            status = "✓ (mehrere Sorten)"
        hits.append((w, status))
    return hits

def selection(alle):
    res, seen = [], set()
    for o in alle:
        key = (o["markt"], tuple(sorted((o["produkt"] or "").split(" / "))), o["preis"])
        if key in seen:
            continue
        seen.add(key)
        for w, status in match(o):
            res.append({**o, "kategorie_watch": w["name"], "prio": w["prio"], "status": status})
            break  # erste passende Regel reicht
    order = {w["name"]: i for i, w in enumerate(WATCHLIST)}
    return sorted(res, key=lambda r: (r["prio"], order[r["kategorie_watch"]], r["grundpreis"] or 999))

# ======================= Reduziert? =======================
# hervorhebung: "rabatt" (Normalpreis/Prozent bekannt) | "aktion" (als Aktion beworben, Höhe unbekannt)
#               | "kein" (keine Hervorhebung -> ausblenden) | None (nicht geprüft -> wird angezeigt)
def _ist_reduziert(r):
    n, p = r.get("normalpreis"), r.get("preis")
    return isinstance(n, (int, float)) and isinstance(p, (int, float)) and n > p > 0

def _aktion_key(r):
    return f"{r.get('markt')}|{r.get('produkt')}|{r.get('preis')}"

def apply_hervorhebung(sel, aktion, aktion_pfad=None):
    # kaufDA vergibt bei neu veröffentlichten Prospekten neue Angebots-IDs (z. B. zwischen Schritt 4 und 7).
    # Fallback: Einstufung über Markt|Produkt|Preis aus crops/liste.json (liegt neben aktion.json im Arbeitsordner).
    alt = {}
    try:
        for c in json.load(open(os.path.join(os.path.dirname(os.path.abspath(aktion_pfad or "")), "crops", "liste.json"))):
            if c["id"] in aktion:
                alt[_aktion_key(c)] = aktion[c["id"]]
    except Exception:
        pass
    for r in sel:
        a = aktion.get(r.get("id") or "") or alt.get(_aktion_key(r), {})
        if a.get("normal") and not r.get("normalpreis"):
            r["normalpreis"] = a["normal"]
        if a.get("prozent"):
            r["prozent"] = int(a["prozent"])
        if a.get("tage"):
            r["tage"] = a["tage"]
        if _ist_reduziert(r) or r.get("prozent"):
            r["hervorhebung"] = "rabatt"
        else:
            r["hervorhebung"] = a.get("status") or r.get("hervorhebung")
    return sel

def _prozent(r):
    if r.get("prozent"):
        return r["prozent"]
    if _ist_reduziert(r):
        return round((1 - r["preis"] / r["normalpreis"]) * 100)
    return None

def write_crops(sel, folder):
    """Prospekt-Ausschnitte der LIDL/REWE-Treffer ohne Normalpreis laden (zum Ansehen durch Claude)."""
    os.makedirs(folder, exist_ok=True)
    liste = []
    for r in sel:
        if r["markt"] == "EDEKA" or _ist_reduziert(r) or not r.get("bild"):
            continue
        datei = f"{folder}/{r['id']}.jpg"
        open(datei, "wb").write(requests.get(r["bild"], headers=UA, timeout=30).content)
        liste.append({"id": r["id"], "markt": r["markt"], "produkt": r["produkt"], "preis": r["preis"], "datei": datei})
    json.dump(liste, open(f"{folder}/liste.json", "w"), ensure_ascii=False, indent=1)
    print(f"{len(liste)} Ausschnitte nach {folder}/ geladen -> {folder}/liste.json")

def write_bilder(sel, folder, prefix, weitere=(), leeren=True):
    """Thumbnails für die Website: Produktfoto (freigestellt, kaufDA) + Prospekt-Ausschnitt.
    EDEKA: Ausschnitte aus der Prospektseite per bbox (ganze Angebotskachel) und bbox_foto (nur Produktfoto),
    je [x0, y0, x1, y1] als Anteile 0–1. Ordner wird jede Woche geleert."""
    import io, shutil
    from PIL import Image
    if leeren:
        shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder, exist_ok=True)

    def save(im, name, maxsize, quality=80):
        im.thumbnail((maxsize, maxsize))
        im.save(f"{folder}/{name}", "WEBP", quality=quality)
        return f"{prefix}/{name}"

    def load(url):
        return Image.open(io.BytesIO(requests.get(url, headers=UA, timeout=30).content))

    n = 0
    sichtbar_ids = {id(r) for r in _sichtbar(sel)[0]}
    for i, r in enumerate(sel):
        if id(r) not in sichtbar_ids:
            continue
        key = re.sub(r"[^a-z0-9-]", "", str(r.get("id") or i).lower())[:24].rstrip("-")
        try:
            if r["markt"] == "EDEKA":
                bb, seite = r.get("bbox"), r.get("seite")
                pfad = f"edeka_pages/seite_{int(seite):02d}.jpg" if seite else ""
                if bb and os.path.exists(pfad):
                    pg = Image.open(pfad).convert("RGB")
                    w, h = pg.size

                    def cut(b, pad=0.01):
                        x0, y0, x1, y1 = b
                        return pg.crop((int(max(0, (x0 - pad) * w)), int(max(0, (y0 - pad) * h)),
                                        int(min(w, (x1 + pad) * w)), int(min(h, (y1 + pad) * h))))
                    r["img_prospekt"] = save(cut(bb), f"{key}-p.webp", 640)
                    r["img"] = save(cut(r.get("bbox_foto") or bb, 0.005), f"{key}.webp", 320)
            else:
                if r.get("produktbild"):
                    im = load(r["produktbild"])
                    r["img"] = save(im.convert("RGBA") if im.mode in ("P", "LA", "RGBA") else im.convert("RGB"), f"{key}.webp", 320)
                if r.get("bild"):
                    crop = load(r["bild"]).convert("RGB")
                    r["img_prospekt"] = save(crop, f"{key}-p.webp", 640)
                    if not r.get("img"):
                        r["img"] = save(crop.copy(), f"{key}.webp", 320)
            n += bool(r.get("img"))
        except Exception as e:
            print(f"Bild fehlgeschlagen: {r['markt']} {r['produkt']}: {e}")
    print(f"{n} Bilder nach {folder}/")
    # Weitere Angebote: LIDL/REWE direkt von kaufDA verlinken (spart Platz im Repo), EDEKA klein ausschneiden
    m = 0
    for i, r in enumerate(weitere):
        if r["markt"] != "EDEKA":
            r["img"] = r.get("produktbild") or r.get("bild")
            r["img_prospekt"] = r.get("bild") or r.get("produktbild")
            continue
        bb, seite = r.get("bbox"), r.get("seite")
        pfad = f"edeka_pages/seite_{int(seite):02d}.jpg" if seite else ""
        if not (bb and os.path.exists(pfad)):
            continue
        try:
            pg = Image.open(pfad).convert("RGB")
            w, h = pg.size

            def cut(b, pad=0.01):
                x0, y0, x1, y1 = b
                return pg.crop((int(max(0, (x0 - pad) * w)), int(max(0, (y0 - pad) * h)),
                                int(min(w, (x1 + pad) * w)), int(min(h, (y1 + pad) * h))))
            key = re.sub(r"[^a-z0-9-]", "", str(r.get("id") or f"w{i}").lower())[:24].rstrip("-")
            r["img_prospekt"] = save(cut(bb), f"w-{key}-p.webp", 480, 65)
            r["img"] = save(cut(r.get("bbox_foto") or bb, 0.005), f"w-{key}.webp", 180, 72)
            m += 1
        except Exception as e:
            print(f"Bild fehlgeschlagen (weitere): {r['produkt']}: {e}")
    if weitere:
        print(f"{m} EDEKA-Bilder für weitere Angebote")

def print_selection(sel):
    cur = None
    for r in sel:
        if r["kategorie_watch"] != cur:
            cur = r["kategorie_watch"]
            print(f"\n## {cur}")
        gp = f"  [{r['grundpreis']:.2f} €/{r['einheit']}]" if r["grundpreis"] else ""
        app = " (App)" if r["preisart"] == "APP-PREIS" else ""
        flag = "" if r["status"] == "✓" else f"  ⚠ {r['status']}" if "prüfen" in r["status"] else f"  · {r['status'][2:]}"
        hv = f"  [{r.get('hervorhebung')}]" if r.get("hervorhebung") else ""
        info = (r["info"] or "")[:70]
        print(f"  {r['markt']:5} {r['preis']!s:>6} €{app}  {r['produkt']} ({r['marke'] or '-'}){gp}{flag}{hv}\n        {info}")

def _woche_validity():
    """Gültigkeit Mo–Sa der Prospektwoche: sonntags die kommende Woche, sonst die laufende."""
    from datetime import date, timedelta
    heute = date.today()
    mo = heute + timedelta(days=1) if heute.weekday() == 6 else heute - timedelta(days=heute.weekday())
    return {"from": mo.isoformat(), "until": (mo + timedelta(days=5)).isoformat()}

def blaetterkatalog_pages(base=EDEKA_KATALOG, groesse="large"):
    """Seiten-URLs des EDEKA-Blätterkatalogs (bk_1.jpg, bk_2.jpg, … bis zur ersten fehlenden Seite)."""
    base = re.sub(r"/(index\.html)?(#.*)?$", "", base.strip())
    urls = []
    for n in range(1, 120):
        u = f"{base.rstrip('/')}/blaetterkatalog/{groesse}/bk_{n}.jpg"
        try:
            r = requests.head(u, headers=UA, timeout=20)
        except Exception:
            r = requests.head(u, headers=UA, timeout=30)
        if r.status_code != 200 or "image" not in r.headers.get("content-type", ""):
            break
        urls.append(u)
    if not urls:
        raise RuntimeError(f"Blätterkatalog leer/nicht erreichbar: {base}")
    return f"EDEKA Blätterkatalog {base.rstrip('/').rsplit('/', 1)[-1]}", _woche_validity(), urls

def download_edeka_pages(folder="edeka_pages", katalog=None):
    """Lädt die Seitenbilder des Görge-E-Center-Prospekts (zum Auslesen durch Claude).
    1. EDEKA-Blätterkatalog, 2. Fallback Yumpu über goerge-markt.de."""
    os.makedirs(folder, exist_ok=True)
    if not katalog:
        print(f"WARNUNG: kein aktueller Link übergeben (--edeka-katalog, von {EDEKA_PROSPEKTSEITE}) – "
              f"versuche zuletzt bekannten Katalog {EDEKA_KATALOG}")
    quellen = [lambda: blaetterkatalog_pages(katalog)] if katalog else []
    quellen += [lambda: blaetterkatalog_pages(EDEKA_KATALOG), goerge_pages]
    for i, quelle in enumerate(quellen):
        try:
            title, validity, urls = quelle()
            break
        except Exception as e:
            print(f"Quelle {i + 1} fehlgeschlagen: {e}")
    else:
        raise RuntimeError("EDEKA-Prospekt nicht abrufbar")
    import time
    for i, u in enumerate(urls, 1):
        for versuch in range(4):
            try:
                r = requests.get(u, headers=UA, timeout=60)
                r.raise_for_status()
                open(f"{folder}/seite_{i:02d}.jpg", "wb").write(r.content)
                break
            except Exception as e:
                if versuch == 3:
                    raise
                print(f"Seite {i}: {e} – neuer Versuch")
                time.sleep(3 * (versuch + 1))
    json.dump({"title": title, "validity": validity, "pages": len(urls)}, open(f"{folder}/meta.json", "w"))
    print(f"{len(urls)} Seiten nach {folder}/ geladen ({title}, {validity['from'][:10]} bis {validity['until'][:10]})")
    print("Bitte prüfen: Seite 1 muss 'Görge … Hamburger Str. 280' und die richtige KW zeigen.")

def _esc(t):
    return re.sub(r"([\\*~`$\[\]<>{}|^])", r"\\\1", str(t or "")).replace("\n", " ")

# Fleisch: Marke egal -> nur als Info. Sonst: "Marke Produkt" (z. B. "Milbona Skyr", "Gustavo Gusto Steinofenpizza")
FLEISCH = {"Rinderhack", "Hähnchen", "Hähnchennuggets", "Pute"}

def _brand(b):
    parts = [p.strip() for p in re.split(r",| / ", b or "") if p.strip()]
    return [p.title() if p.isupper() and len(p) > 3 else p for p in parts]

def _produkt_info(r):
    name, brands, info = (r["produkt"] or "").strip(), _brand(r["marke"]), (r["info"] or "").strip()
    if r["kategorie_watch"] in FLEISCH:
        if brands:
            info = f"Marke: {' / '.join(brands)} · {info}" if info else f"Marke: {' / '.join(brands)}"
        return name, info
    neu = [b for b in brands if b.lower() not in name.lower()]
    return (" / ".join(neu) + " " + name if neu else name), info

def _kw(sel, stand):
    from datetime import date
    bis = sorted(r["bis"] for r in sel if r.get("bis"))
    return date.fromisoformat(bis[0]).isocalendar()[1] if bis else date.fromisoformat(stand).isocalendar()[1] + 1

def _label(r):
    prod = _produkt_info(r)[0]
    return prod if prod.upper().startswith(r["markt"]) else f"{r['markt']} {prod}"

# Diese Marken/Produkte sind immer Highlights, auch ohne Rabatt/Aktion (Noahs Wunsch)
IMMER_HIGHLIGHT = [r"\blike\b", r"like meat", r"\bspezi\b"]

def _immer(r):
    return (r.get("kategorie_watch") in IMMER_NAMEN
            or _rx(IMMER_HIGHLIGHT, f"{r.get('marke') or ''} {r.get('produkt') or ''}"))

def _sichtbar(sel):
    zeigen = lambda r: r.get("hervorhebung") != "kein" or _immer(r)
    return [r for r in sel if zeigen(r)], [r for r in sel if not zeigen(r)]

def to_notion_md(sel, quellen, stand, hinweise=""):
    kw = _kw(sel, stand)
    sel, aus = _sichtbar(sel)
    counts = " · ".join(f"{m}: {sum(r['markt'] == m for r in sel)}" for m in MARKT_TITEL)
    used = list(dict.fromkeys(r["kategorie_watch"] for r in sel))
    legende = " ".join(f"{EMOJI.get(k, '•')} {_esc(k)}" for k in used)
    md = ['<callout icon="🛒" color="gray_bg">',
          f'\t**KW {kw}** · Stand {stand} · {len(sel)} Treffer ({counts})',
          '\tQuellen: ' + " · ".join(f"{k}: {_esc(v)}" for k, v in quellen.items()),
          '\tNormal = durchgestrichener Preis bzw. UVP aus dem Prospekt · „Aktion“ = im Prospekt als Aktion beworben, Originalpreis nicht angegeben',
          f'\tLegende: {legende}']
    if aus:
        md.append('\tAusgeblendet (im Prospekt nicht als Angebot hervorgehoben): '
                  + " · ".join(_esc(f"{_label(r)} {r['preis']:.2f} €") for r in aus))
    if hinweise:
        md.append(f'\tHinweise: {_esc(hinweise)}')
    md.append('</callout>')
    for markt, titel in MARKT_TITEL.items():
        rows = [r for r in sel if r["markt"] == markt]
        md.append(f"## {titel}")
        if not rows:
            md.append("Keine Treffer.")
            continue
        md += ['<table header-row="true" fit-page-width="true">',
               "\t<tr>\n\t\t<td></td>\n\t\t<td>Produkt</td>\n\t\t<td>Info</td>\n\t\t<td>Preis</td>\n\t\t<td>Normal</td>\n\t\t<td>Grundpreis</td>\n\t</tr>"]
        for r in rows:
            gp = f"{r['grundpreis']:.2f} €/{r['einheit']}" if r["grundpreis"] else ""
            zusatz = [z for z in ("App" if r["preisart"] == "APP-PREIS" else "", tage_text(r.get("tage"))) if z]
            preis = (f"{r['preis']:.2f} €" if isinstance(r["preis"], (int, float)) and r["preis"] else "–") + (f" ({', '.join(zusatz)})" if zusatz else "")
            prod, info = _produkt_info(r)
            n, pz = r.get("normalpreis"), _prozent(r)
            normal = f"{n:.2f} €" if isinstance(n, (int, float)) and n else ""
            if pz:
                normal = f"{normal} (−{pz:d} %)" if normal else f"−{pz:d} %"
            elif not normal and r.get("hervorhebung") == "aktion":
                normal = "Aktion"
            md.append("\t<tr>\n" + "".join(f"\t\t<td>{c}</td>\n" for c in
                      [EMOJI.get(r["kategorie_watch"], "•"), _esc(prod), _esc(info[:90]), preis, normal, gp]) + "\t</tr>")
        md.append("</table>")
    return "\n".join(md)

# ======================= Kurznamen (für die geteilte Einkaufsliste) =======================
KURZ_MAX = 28
KURZ = {}  # produkt -> Kurzname, aus --kurz (von Claude formuliert); sonst Heuristik

def kurzname(name):
    """Prägnanter Name für die Einkaufsliste – nur kürzen, wenn nötig."""
    name = re.sub(r"\s+", " ", name or "").strip()
    if name in KURZ:
        return KURZ[name]
    if len(name) <= KURZ_MAX:
        return name
    s = re.sub(r"\s*\(.*?\)", "", name)
    s = re.split(r"\s*/\s*|\s+oder\s+|,\s*", s)[0]
    s = re.sub(r"\b(Frische[rsn]?|Original|XXL|Classic|Premium|Delikatess|versch\. Sorten)\b\s*", "", s, flags=re.I).strip()
    woerter = s.split()
    while len(" ".join(woerter)) > KURZ_MAX and len(woerter) > 2:
        woerter = woerter[:-1]
    return " ".join(woerter) or name[:KURZ_MAX]

def _site_item(r):
    prod, info = _produkt_info(r)
    watch = r.get("kategorie_watch")
    g = gruppe(r)
    return {
        "id": r.get("id"), "emoji": EMOJI.get(watch, "•") if watch else GRUPPE_EMOJI.get(g, "🛒"),
        "kategorie": watch or g, "gruppe": g,
        "produkt": prod, "kurz": kurzname(prod), "warn": "prüfen" in (r.get("status") or ""), "info": info[:140],
        "preis": r["preis"], "app": r.get("preisart") == "APP-PREIS",
        "normal": r.get("normalpreis"), "ersparnis": _prozent(r),
        "aktion": r.get("hervorhebung") == "aktion",
        "tage": tage_text(r.get("tage")) or None,
        "grundpreis": f"{r['grundpreis']:.2f} €/{r['einheit']}" if r.get("grundpreis") and r.get("einheit") else None,
        "bild": r.get("img"), "prospekt": r.get("img_prospekt"), "seite": r.get("seite"),
    }

def to_site_json(sel, quellen, stand, hinweise="", weitere=()):
    """Daten für die Website (index.html): angebote = Highlights (Watchlist), weitere = alle übrigen Angebote.
    Ausgeblendete ('kein') Treffer landen bei den weiteren Angeboten."""
    from datetime import date
    kw = _kw(sel, stand)
    sel, aus = _sichtbar(sel)
    jahr = date.fromisoformat(stand).year + (1 if date.fromisoformat(stand).isocalendar()[1] > kw + 10 else 0)
    used = list(dict.fromkeys(r["kategorie_watch"] for r in sel))
    maerkte = []
    for markt, titel in MARKT_TITEL.items():
        name, _, adresse = titel.partition(" – ")
        angebote = [_site_item(r) for r in sel if r["markt"] == markt]
        mehr = [_site_item(r) for r in weitere if r["markt"] == markt]
        maerkte.append({"id": markt.lower(), "name": name, "adresse": adresse, "angebote": angebote, "weitere": mehr})
    return {"kw": kw, "stand": stand,
            "von": date.fromisocalendar(jahr, kw, 1).isoformat(), "bis": date.fromisocalendar(jahr, kw, 6).isoformat(),
            "quellen": " · ".join(f"{k}: {v}" for k, v in quellen.items()), "hinweise": hinweise,
            "legende": {EMOJI.get(k, "•"): k for k in used},
            "gruppen": {GRUPPE_EMOJI[n]: n for n in [g for g, _, _ in GRUPPEN] + ["Lebensmittel"]},
            "ausgeblendet": [_label(r) for r in aus],
            "maerkte": maerkte}

if __name__ == "__main__":
    import argparse
    from datetime import date
    ap = argparse.ArgumentParser()
    ap.add_argument("--edeka-pages", action="store_true", help="nur EDEKA-Seitenbilder laden und beenden")
    ap.add_argument("--edeka-katalog", help="aktueller Blätterkatalog-Link von https://www.edeka.de/maerkte/403858/prospekte/ "
                                            "(z. B. https://blaetterkatalog.edeka.de/MINDEN/4038588/index.html)")
    ap.add_argument("--edeka-json", help="bereits extrahierte EDEKA-Angebote einlesen")
    ap.add_argument("--crops", help="Prospekt-Ausschnitte der LIDL/REWE-Treffer ohne Normalpreis in diesen Ordner laden")
    ap.add_argument("--aktion", help="Einstufung der Ausschnitte (JSON: id -> {status, normal, prozent})")
    ap.add_argument("--hinweise", help="Textdatei mit Hinweisen für Callout/Website")
    ap.add_argument("--notion-md", help="Auswahl zusätzlich als Notion-Markdown in diese Datei schreiben")
    ap.add_argument("--site-json", help="Auswahl als Website-Daten (angebote.json) in diese Datei schreiben")
    ap.add_argument("--kurz", help="Kurznamen für lange Produktnamen (JSON: produkt -> kurz), siehe lange_namen.json")
    ap.add_argument("--bilder", help="Produktbilder für die Website in diesen Ordner schreiben (z. B. <repo>/img)")
    a = ap.parse_args()
    if a.edeka_pages:
        download_edeka_pages(katalog=a.edeka_katalog); raise SystemExit
    quellen, alle = QUELLEN, []
    for label, cfg in STORES.items():
        alle += kaufda_store(label, *cfg)
    if a.edeka_json:
        meta = json.load(open("edeka_pages/meta.json")) if os.path.exists("edeka_pages/meta.json") \
            else {"validity": {"from": "", "until": ""}}
        for i, it in enumerate(json.load(open(a.edeka_json))):
            alle.append({"id": f"edeka-{it.get('seite')}-{i}", "markt": "EDEKA", "produkt": it.get("produkt"), "marke": it.get("marke"),
                         "preis": it.get("app_preis") or it.get("preis"),
                         "preisart": "APP-PREIS" if it.get("app_preis") else "SALES_PRICE",
                         "normalpreis": it.get("uvp"), "prozent": it.get("prozent"),
                         "hervorhebung": it.get("hervorhebung"),
                         "grundpreis": it.get("grundpreis"), "einheit": it.get("einheit"),
                         "info": it.get("info") or "", "kategorie": it.get("kategorie") or "",
                         "von": meta["validity"]["from"][:10], "bis": meta["validity"]["until"][:10],
                         "seite": it.get("seite"), "bild": None, "bbox": it.get("bbox"), "bbox_foto": it.get("bbox_foto"),
                         "tage": it.get("tage")})
        quellen["EDEKA"] = "Görge E-Center-Prospekt (aus Bildern ausgelesen)"
    else:
        quellen["EDEKA"] = "nicht ausgelesen"
    sel = selection(alle)
    aktion = json.load(open(a.aktion)) if a.aktion else {}
    apply_hervorhebung(sel, aktion, a.aktion)
    hinweise = open(a.hinweise, encoding="utf-8").read().strip() if a.hinweise and os.path.exists(a.hinweise) else ""
    print(f"{len(alle)} Angebote geladen, {len(sel)} interessant, davon {sum(r.get('hervorhebung') == 'kein' for r in sel)} ausgeblendet")
    print_selection(sel)
    json.dump(alle, open("alle_angebote.json", "w"), ensure_ascii=False, indent=1)
    json.dump(sel, open("auswahl.json", "w"), ensure_ascii=False, indent=1)
    if a.crops:
        write_crops(sel, a.crops)
    stand = date.today().isoformat()
    if a.notion_md:
        open(a.notion_md, "w").write(to_notion_md(sel, quellen, stand, hinweise))
        print(f"Notion-Markdown -> {a.notion_md}")
    if a.kurz and os.path.exists(a.kurz):
        KURZ.update(json.load(open(a.kurz, encoding="utf-8")))
    weitere = weitere_angebote(alle, sel)
    lang = sorted({_produkt_info(r)[0] for r in _sichtbar(sel)[0] + weitere if len(_produkt_info(r)[0]) > KURZ_MAX})
    json.dump(lang, open("lange_namen.json", "w"), ensure_ascii=False, indent=0)
    print(f"{len(lang)} lange Produktnamen -> lange_namen.json (Kurznamen per --kurz kurz.json)")
    if a.bilder:
        write_bilder(sel, a.bilder, os.path.basename(os.path.normpath(a.bilder)), weitere)
    if a.site_json:
        json.dump(to_site_json(sel, quellen, stand, hinweise, weitere), open(a.site_json, "w"), ensure_ascii=False, indent=1)
        print(f"Website-Daten -> {a.site_json} ({len(_sichtbar(sel)[0])} Highlights, {len(weitere)} weitere)")
