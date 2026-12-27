"""
WATCHLIST – welche Angebote auf wochenangebote-bs.de als Highlight erscheinen.
Einzige Stelle für Auswahl-Regeln. Jede Änderung mit einem Testfall in test_watchlist.py absichern.

Grundsätze (Noah, 29.11.2026):
  * Jeder Treffer wird gezeigt – auch ohne Rabatt/Aktion (Rabatt/Aktion ist nur ein Badge).
  * Gesucht wird nur in Produktname + Marke ("name"). Der Kleintext ("info") zählt nur, wo eine Regel
    das ausdrücklich will ("text_all" / "exclude_text"), z. B. "tiefgefroren" oder "% Fett".
  * Drogerie & Haushalt nur über eine feste Liste von Verbrauchsartikeln (keine Geräte, Pfannen, Heizkissen, Parfum).
  * Obst und Gemüse generell: frisch und Tiefkühl pur – keine Konserven/Gläser, keine Kräuter, keine Fertigprodukte.

Felder je Regel:
  name        Anzeigename (Kategorie auf der Website)       emoji   Symbol
  gruppe      Grobkategorie für die Ansicht "Alle Angebote" (eine aus GRUPPEN_NAMEN)
  any         mind. ein Muster muss in Name+Marke passen
  all         zusätzlich muss eins dieser Muster in Name+Marke passen
  text_all    zusätzlich muss eins dieser Muster in Name+Marke+Kleintext passen
  exclude     verwerfen, wenn eins in Name+Marke passt
  exclude_text verwerfen, wenn eins in Name+Marke+Kleintext passt
  want        gewünschte Variante (z. B. Zero). Fehlt sie, steht aber "versch. Sorten" da -> "Sorten prüfen"
  store       nur in diesem Markt          max_preis  teurere Angebote ignorieren (z. B. Kühltonne für 269 €)
  food        False für Drogerie (sonst werden Treffer in Non-Food-Kategorien von kaufDA verworfen)
Reihenfolge = Priorität: die ERSTE passende Regel gewinnt -> spezielle Regeln vor allgemeinen.
"""

GRUPPEN_NAMEN = ["Obst", "Gemüse", "Fisch", "Tiefkühlkost", "Fleisch und Wurst", "Molkerei", "Brot und Backwaren",
                 "Getränke", "Süßigkeiten und Snacks", "Drogerie und Haushalt", "Lebensmittel"]

# ---------- gilt für alle Lebensmittel-Regeln ----------
# Was wir nie kaufen (Noah, 12.10.2026) – im Namen
NIE = [r"sülze", r"terrine", r"paw patrol", r"\bkids\b", r"\bkinder", r"ferdi fuchs", r"\bdino", r"linsenwaffel", r"linsen.{0,40}waffel",
       r"tress brüder", r"auflauf", r"gefüllte", r"bedientheke"]
# ... und auch im Kleintext
NIE_TEXT = [r"(?<!auch )mariniert",  # "auch mariniert erhältlich" = Natur-Variante ok
             r"marinade", r"aspik", r"\bin gelee\b",
            # Alkohol nie als Highlight
            r"\d ?% ?vol", r"schaumwein", r"champagn", r"cr[ée]mant", r"prosecco", r"\bsekt\b", r"\bcava\b", r"likör",
            r"spirituose", r"\bbrut\b", r"rotwein", r"weißwein", r"roséwein", r"glühwein"]
# Geräte/Gebrauchsgüter (nie, auch nicht unter Lebensmittel-Kategorien)
GEBRAUCHSGUT = [r"pfanne(?!.{0,3}(gericht|mix))", r"\bwok\b", r"bräter", r"heiz(kissen|decke|lüfter)", r"wärme.?(unterbett|zudecke|decke|kissen)",
                r"kühl(tonne|box|schrank)", r"maschine", r"\bgerät", r"elektr", r"waage", r"matratze", r"topper",
                r"geschenk.?(set|packung|box)", r"adventskalender", r"monsieur cuisine", r"silvercrest", r"eau de (parfum|toilette)", r"parfum", r"warmflasche"]

LEBER_TEE = [r"leberwurst", r"teewurst", r"pommersche", r"leberpastete", r"pastete"]
TIER = [r"tierfutter", r"katze", r"\bhund", r"\bfutter\b", r"purina", r"whiskas", r"felix\b", r"sheba", r"pedigree"]
GEFLUEGEL = [r"geflügel", r"hähnchen", r"\bpute", r"puten", r"truthahn", r"chicken"]
SALAT_FERTIG = [r"salatbowl", r"\bbowl\b", r"bohnensalat", r"nudelsalat", r"krautsalat", r"kartoffelsalat", r"fleischsalat",
                r"eiersalat", r"thunfischsalat", r"gemüsesalat", r"rohkostsalat", r"wurstsalat", r"gurkensalat", r"obstsalat", r"salat to go", r"salatteller",
                r"möhrensalat", r"karottensalat"]
TK = [r"tiefkühl", r"tiefgefroren", r"\btk\b", r"frosta", r"iglo"]
KONSERVE = [r"\bdose\b", r"\bglas\b", r"konserve", r"abtropfgewicht", r"in salzlake", r"eingelegt"]
EIGENMARKE_SOFTDRINK = [r"\bja!", r"\briver\b", r"freeway", r"k-?classic", r"gut ?& ?günstig", r"herzstücke", r"beste wahl",
                        r"booster", r"solevita", r"\bbillig"]

R = lambda name, emoji, gruppe, **kw: {"name": name, "emoji": emoji, "gruppe": gruppe, **kw}

WATCHLIST = [
    # ================= Kernprodukte =================
    R("Rinderhack", "🐄", "Fleisch und Wurst", any=[r"rinder.?hack", r"hackfleisch vom rind", r"\btatar"],
      exclude=[r"gemischt", r"halb und halb", r"schwein", r"vegan", r"veggie"]),
    R("Hähnchennuggets", "🐔", "Fleisch und Wurst", any=[r"nugget"], all=[r"hähnchen", r"chicken", r"geflügel", r"huhn"],
      exclude=TIER + [r"vegan", r"veggie"]),
    R("Hähnchen", "🍗", "Fleisch und Wurst", any=[r"hähnchen", r"hühnchen", r"chicken", r"geflügel", r"pollo"],
      # Geflügel-Aufschnitt nur von Herta Finesse; nichts Vormariniertes, keine Keulen/Poularde/ganzen Hähnchen
      exclude=LEBER_TEE + TIER + [r"nudel", r"noodle", r"ramen", r"mortadella", r"grillbraten", r"wiener", r"hähnchenschinken", r"finesse", r"\bente", r"gans", r"gänse", r"brühe", r"fond\b", r"chips",
               r"aufschnitt", r"kochschinken", r"geflügelbrust", r"gebacken", r"kebab", r"poularde", r"keule", r"schenkel",
               r"pollo ?fino", r"pfanne", r"crispy", r"schlemmerfrühstück", r"wurst", r"würstchen", r"gyros", r"curry",
               r"pommes", r"panini", r"\bfix\b", r"geflügelrolle", r"plunder", r"puten", r"\bpute", r"tasche", r"vegan", r"veggie", r"grillhähnchen",
               r"freiland hähnchen", r"knacki", r"reis", r"mahlzeit", r"gericht", r"suppe", r"salat", r"cordon",
               r"pizza", r"salami", r"döner"],
      exclude_text=[r"aufschnitt", r"gebraten, ein", r"cordon bleu"]),
    R("Pute", "🦃", "Fleisch und Wurst", any=[r"\bpute", r"puten", r"truthahn"],
      exclude=LEBER_TEE + TIER + [r"pelmeni", r"teigtasche", r"aufschnitt", r"truthahnbrust", r"schinken", r"wurst", r"pfanne",
                                  r"schlemmerfrühstück", r"salami", r"vegan"]),
    R("Lachs", "🍣", "Fisch", any=[r"lachs"],
      exclude=TIER + [r"lachsschinken", r"lachs-?schinken", r"lachsbraten", r"kasseler", r"lachsfarben", r"schlemmer",
                      r"garnelen", r"\bpizza", r"creme", r"aufstrich", r"gebraten", r"seelachs", r"bagel", r"lamm"]),
    R("Iglo Filegro", "🐟", "Tiefkühlkost", any=[r"filegro"]),
    R("Schlemmerfilet & Fischstäbchen", "🐟", "Tiefkühlkost",
      any=[r"schlemmer.?filet", r"schlemmer.?lachs", r"fischstäbchen", r"fisch-stäbchen", r"backfisch-?stäbchen"]),
    R("Vegane Alternativen", "🌱", "Fleisch und Wurst",
      any=[r"rügenwalder", r"vegan", r"veggie", r"vegetarisch", r"pflanzlich", r"planted", r"like meat", r"\blike\b"],
      all=[r"rügenwalder", r"wurst", r"aufschnitt", r"hack", r"schnitzel", r"nugget", r"frikadell", r"burger", r"salami",
           r"mühlen", r"filet", r"geschnetzelt", r"bratwurst", r"cordon", r"schinken", r"bällchen", r"steak", r"\blike\b", r"spicker"],
      exclude=LEBER_TEE + [r"joghurt", r"drink", r"\bkäse", r"milch", r"jackfruit", r"hafer"]),
    R("Skyr", "🥛", "Molkerei", any=[r"skyr"], exclude=[r"drink"]),
    R("Quark & Joghurt", "🥄", "Molkerei",
      any=[r"magerquark", r"speisequark", r"\bquark\b", r"griechisch", r"\bgreek\b", r"protein.{0,15}joghurt", r"joghurt.{0,15}protein"],
      exclude=[r"kuchen", r"torte", r"bällchen", r"brötchen", r"stollen", r"riegel", r"keks", r"creme", r"dessert", r"salat", r"feta",
               r"\böl\b", r"olivenöl", r"tasche"]),
    R("Körniger Frischkäse", "🥣", "Molkerei", any=[r"körnig.{0,15}frischkäse", r"hüttenkäse", r"cottage"]),
    R("Eier", "🥚", "Molkerei", any=[r"\beier\b", r"freilandeier", r"bodenhaltung"],
      exclude=[r"spätzle", r"nudel", r"likör", r"überraschung", r"schoko", r"oster", r"teigwaren", r"salat", r"ravioli",
               r"pudding", r"plätzchen", r"gebäck", r"waffel"]),
    R("Proteinpulver", "💪", "Lebensmittel", any=[r"protein.?pulver", r"eiweiß.?pulver", r"whey", r"protein.?shake"], exclude=TIER),
    R("Proteinpudding / High Protein", "🍮", "Molkerei", any=[r"protein", r"eiweiß", r"\bkoro\b", r"more nutrition", r"\besn\b"],
      exclude=TIER + SALAT_FERTIG + [r"pulver", r"whey", r"curry", r"protein\+", r"\beis\b", r"ice", r"gericht", r"hähnchen"]),
    R("Haferflocken", "🌾", "Lebensmittel", any=[r"haferflocken", r"porridge", r"overnight oats"],
      exclude=[r"riegel", r"keks", r"cookie", r"drink", r"milch", r"krusti", r"brötchen", r"brot\b"]),
    R("Herta Finesse Aufschnitt", "🥪", "Fleisch und Wurst", any=[r"\bfinesse\b"],
      all=[r"herta", r"aufschnitt", r"hähnchen", r"schinken", r"pute", r"geflügel"], exclude=[r"rasier", r"haar", r"shampoo"]),
    R("Light-Käse", "🧀", "Molkerei",
      any=[r"käse", r"mozzarella", r"gouda", r"emmentaler", r"feta", r"patros", r"hirtenkäse"],
      text_all=[r"light", r"\bleicht", r"fettreduziert", r"fettarm", r"\b(?:[5-9]|1[0-6])\s?% fett"],
      exclude=[r"frischkäse", r"philadelphia", r"kuchen", r"bresso", r"snack"]),
    R("Bresso", "🧀", "Molkerei", any=[r"bresso"]),
    R("Philadelphia", "🥯", "Molkerei", any=[r"philadelphia"]),
    R("Burrata & Stracciatella", "🤍", "Molkerei", any=[r"burrata", r"buratta", r"stracciatella"],
      exclude=[r"\beis\b", r"eiscreme", r"schoko", r"joghurt", r"pizza"]),
    R("Mozzarella", "🤍", "Molkerei", any=[r"mozzarella"],
      exclude=[r"sticks", r"pizza", r"salat", r"panini", r"baguette", r"sandwich", r"gratin", r"auflauf", r"brötchen"]),
    R("Salakis", "🐑", "Molkerei", any=[r"salakis"]),
    R("Hummus", "🫘", "Lebensmittel", any=[r"hummus", r"houmous"]),
    R("Nimm's leicht", "🧈", "Molkerei", any=[r"nimm'?s ?leicht"]),
    R("Kerrygold Butter", "🟨", "Molkerei", any=[r"kerrygold"], all=[r"butter"]),
    R("Harry Anno 1688", "🍞", "Brot und Backwaren", any=[r"anno ?1688", r"\b1688\b"]),
    R("Gustavo Gusto", "🍕", "Tiefkühlkost", any=[r"gustavo"]),
    R("Dr. Oetker Intermezzo", "🍕", "Tiefkühlkost", any=[r"intermezzo"]),
    R("Tillman's Toasty", "🥪", "Tiefkühlkost", any=[r"toasty"]),
    R("Weight Watchers", "⚖️", "Lebensmittel", any=[r"weight ?watchers"]),
    R("Iglo Spinat mit Blubb", "🥬", "Tiefkühlkost", any=[r"blubb", r"rahm.?spinat", r"iglo.*spinat", r"spinat.*iglo"]),
    R("TK-Fertiggerichte", "🍲", "Tiefkühlkost",
      any=[r"frosta", r"fertiggericht", r"pfanne", r"gericht", r"bowl", r"curry", r"risotto", r"paella", r"lasagne", r"\bmenü", r"mahlzeit"],
      text_all=TK,
      exclude=[r"pizza", r"flammkuchen", r"baguette", r"\beis\b", r"kuchen", r"torte", r"pommes", r"kroketten", r"brötchen",
               r"croissant", r"dessert", r"gemüsepfanne", r"gemüse-?mix", r"nugget", r"sticks", r"snack", r"fischstäbchen",
               r"schlemmer", r"smoothie", r"herzstücke.{0,40}(auflauf|gratin)", r"ente"]),
    R("Fertiggerichte gekühlt", "🥡", "Lebensmittel",
      any=[r"youcook", r"fertiggericht", r"lasagne", r"curry"], exclude_text=TK,
      exclude=SALAT_FERTIG + TIER + [r"salat", r"burger", r"melone", r"kokos", r"snack", r"hot.?dog", r"paste", r"pulver", r"gewürz"]),
    R("Softdrinks & Energy", "🥤", "Getränke", max_preis=30,  # nur Markengetränke, keine Eigenmarken
      any=[r"coca.?cola", r"\bcoke\b", r"fanta", r"sprite", r"mezzo.?mix", r"pepsi", r"7.?up", r"seven.?up", r"schwip.?schwap",
           r"mirinda", r"dr\.? ?pepper", r"schweppes", r"mountain dew", r"red bull", r"monster", r"fuze", r"lipton ice",
           r"\blift\b", r"\bspezi\b"],
      exclude=EIGENMARKE_SOFTDRINK + [r"bier", r"radler", r"likör", r"wein", r"kaffee", r"muffin", r"rockstar", r"bonbon", r"puppe", r"mattel"]),
    R("Zuckerfreie Limo", "🫧", "Getränke",
      any=[r"\bzero\b", r"light", r"zuckerfrei", r"ohne zucker", r"kalorienarm", r"\bdeit\b", r"fizi"],
      all=[r"limo", r"cola", r"getränk", r"erfrischung", r"drink", r"fizi", r"deit", r"brause", r"soda", r"orange", r"zitrone", r"mate"],
      exclude=[r"bier", r"radler", r"sirup", r"milch", r"kaffee", r"joghurt", r"pudding", r"\beis\b", r"wein", r"bonbon", r"kaugummi"]),
    R("Zero Sirup", "🧃", "Getränke", any=[r"sirup"],
      exclude=[r"goldsaft", r"zuckerrüben", r"rübenkraut", r"ahorn", r"agave", r"dattel", r"husten"],
      want=r"zero|ohne zucker|zuckerfrei|light|kalorienarm"),
    R("Protein-/Light-Eis", "🍦", "Tiefkühlkost", any=[r"\beis\b", r"eiscreme", r"ice ?cream", r"ice bar"],
      all=[r"protein", r"light", r"kalorienreduziert", r"kalorienarm", r"\bzero\b", r"ohne zucker"]),
    # ================= Grundnahrungsmittel & Nice to have =================
    R("Kartoffeln", "🥔", "Gemüse", any=[r"\bkartoffeln\b", r"speisekartoffel", r"drillinge", r"frühkartoffel"],
      exclude=[r"süßkartoffel", r"salat", r"puffer", r"gratin", r"püree", r"knödel", r"chips", r"pommes", r"bratkartoffel", r"herzogin", r"kroketten", r"rösti"]),
    R("Salat", "🥬", "Gemüse",
      any=[r"blattsalat", r"feldsalat", r"eisbergsalat", r"kopfsalat", r"salatherz", r"mischsalat", r"romana", r"rucola",
           r"lollo", r"endivie", r"radicchio", r"baby ?leaf", r"pflücksalat", r"bunter salat", r"eichblatt", r"batavia", r"wurzelsalat", r"ballensalat", r"salat-?mix", r"salatmischung", r"wildkräuter.?salat", r"salat winter"],
      exclude=SALAT_FERTIG + [r"dressing", r"krönung", r"\bfix\b", r"sauce", r"chips", r"pesto", r"salami", r"baguette", r"sandwich", r"wrap"]),
    R("Gemüse", "🥦", "Gemüse",
      any=[r"gemüse", r"brokkoli", r"broccoli", r"blumenkohl", r"paprika", r"zucchini", r"möhre", r"karotte", r"spinat",
           r"champignon", r"\bpilze", r"zwiebel", r"(?<!knob)(?<!sch)lauch", r"porree", r"kohl\b", r"kohlrabi", r"wirsing", r"rosenkohl",
           r"(?<!knall)erbsen", r"bohnen", r"edamame", r"kürbis", r"aubergine", r"spargel", r"radieschen", r"gurke", r"tomate",
           r"süßkartoffel", r"sellerie", r"fenchel", r"rote bete", r"rote beete", r"chicorée", r"pastinake", r"rübe", r"ingwer",
           r"knoblauch", r"mais\b", r"avocado", r"steinpilz", r"pfifferling", r"suppengrün"],
      # frisch und Tiefkühl pur – keine Konserven, keine Fertigprodukte, keine Kräuter
      exclude=SALAT_FERTIG + [r"chips", r"ketchup", r"pesto", r"sauce", r"soße", r"saft", r"suppe(?!ngrün)", r"brühe", r"eintopf",
               r"gewürzgurke", r"essiggurke", r"pizza", r"kuchen", r"popcorn", r"\böl\b", r"aufstrich", r"kaffee", r"chorizo",
               r"tapas", r"nüsse", r"brot\b", r"olive", r"\bente\b", r"käse", r"wurst", r"mett", r"\bfix\b", r"knorr", r"maggi",
               r"tomatenmark", r"passiert", r"passata", r"pringles", r"pommes", r"puffer", r"roulade", r"rahm", r"butter",
               r"baguette", r"thunfisch", r"tuna", r"hot.?dog", r"börek", r"hering", r"frikassee", r"\bpfanne\b", r"gemüsebrühe",
               r"(?<!wild)kräuter(?!.?salat)", r"^(?!.*tomate).*basilikum", r"petersilie", r"schnittlauch", r"gefüllt", r"knabber", r"snack(?! möhren)", r"vegan",
               r"burger", r"feuerwerk", r"wunderkerze", r"kichererbse", r"kidney", r"weiße bohnen", r"shot", r"smoothie",
               r"true fruits", r"pastete", r"schmalz", r"tasche", r"bifi", r"tasty bites", r"geflügel", r"panini", r"mozzarella", r"lassi", r"tee\b", r"teekanne",
               r"kernöl", r"truthahn", r"\bpute", r"hähnchen", r"kasseler", r"bauch\b", r"messer",
               r"silberzwiebel", r"mixed pickles", r"ciabatta", r"krüstchen", r"brötchen", r"gegrillt"],
      exclude_text=KONSERVE + [r"gemahlen", r"ganze bohnen", r"fett i\.? ?tr", r"speckmantel", r"füllung"]),
    R("Obst", "🍎", "Obst",
      any=[r"banane", r"beere", r"äpfel", r"\bapfel\b", r"birne", r"orange", r"mandarine", r"clementine", r"zitrone", r"grapefruit",
           r"mango", r"melone", r"trauben", r"\bkiwi", r"ananas", r"granatapfel", r"granatäpfel", r"papaya", r"passionsfrucht",
           r"pflaume", r"physalis", r"litschi", r"lychee", r"limette", r"nektarine", r"pfirsich", r"kirschen", r"\bkaki", r"cripps", r"pink lady", r"datteln", r"pomelo", r"brombiere", r"\bfeigen?\b", r"pitahaya", r"drachenfrucht"],
      exclude=[r"saft", r"nektar(?!ine)", r"smoothie", r"konfitüre", r"marmelade", r"gelee", r"kuchen", r"joghurt", r"\beis\b", r"chips",
               r"gummi", r"schorle", r"punsch", r"comtess", r"sauce", r"müsli", r"riegel", r"\btee\b", r"limo", r"getränk", r"drink",
               r"essig", r"aroma", r"bonbon", r"schokolade", r"pudding", r"dessert", r"to go", r"wasser\b", r"cider", r"waffel",
               r"keks", r"granini", r"almighurt", r"matjes", r"hering", r"\brum\b", r"finesse", r"ice tea", r"salat", r"hefeteig",
               r"zwerg", r"soft ?cake", r"frischkäse", r"zauber", r"rotkohl", r"preiselbeere", r"getrocknet", r"cranberr", r"\bmix\b",
               r"nüsse", r"knabber", r"likör", r"wein", r"lassi", r"teekanne", r"\btee\b", r"shot",
               r"baguette", r"brot\b", r"spritz", r"allini", r"valensina", r"multi.?vitamin",
               r"froop", r"traum", r"\bcake\b"],
      exclude_text=KONSERVE + [r"schokolade"]),
    R("H-Milch", "📦", "Molkerei", any=[r"\bh-?milch\b", r"haltbare.{0,15}milch"],
      exclude=[r"haar", r"körper", r"reinigung", r"schoko", r"kakao", r"drink", r"hafer", r"soja", r"mandel"]),
    R("Milch (LIDL)", "🍼", "Molkerei", store="LIDL", any=[r"\bmilch\b", r"fettarme milch"],
      exclude=[r"schoko", r"milchschnitte", r"milchreis", r"kaffee", r"drink", r"hafer", r"mandel", r"soja", r"kondens", r"\beis\b",
               r"brötchen", r"schnitte", r"mädchen", r"latte", r"mix", r"getränk", r"pudding", r"kakao", r"shake", r"butter",
               r"käse", r"joghurt", r"quark", r"kefir", r"buttermilch", r"dickmilch", r"waffel", r"vollmilch", r"hemme", r"choc",
               r"weihnachtsfigur", r"rabatt", r"creme", r"crème", r"kugeln"]),
    R("Burger Buns", "🍔", "Brot und Backwaren", any=[r"burger.?(buns?|brötchen)", r"\bbuns?\b"], exclude=[r"hot.?dog", r"patties"]),
    R("Black Tiger Garnelen", "🦐", "Fisch", any=[r"black.?tiger", r"tiger.?garnel", r"tiger.?prawn"]),
    R("Rindergulasch", "🥘", "Fleisch und Wurst", any=[r"rinder.?gulasch", r"gulasch.{0,25}\brind", r"\brind.{0,25}gulasch"],
      exclude=[r"suppe", r"eintopf", r"\bdose\b", r"konserve", r"fertiggericht", r"\bfix\b", r"gewürz"]),
    R("Salami & Schinken", "🥓", "Fleisch und Wurst", any=[r"salami", r"schinken"],
      exclude=GEFLUEGEL + [r"rohschinken", r"roher", r"parma", r"prosciutto", r"serrano", r"speck", r"schwarzwälder",
                           r"katenschinken", r"abraham", r"bierwurst", r"mortadella", r"schinkenwurst", r"vegan", r"rügenwalder",
                           r"mühlen", r"pizza", r"schinkenwürfel", r"nudel", r"käse-?schinken", r"toast", r"baguette", r"brötchen",
                           r"croissant", r"\bstange", r"schnitzel", r"braten", r"steak", r"kotelett", r"gulasch", r"spicker",
                           r"krusten", r"paleta", r"iberico", r"fuet", r"ciabatta"]),
    R("Milram Käse", "🧀", "Molkerei", any=[r"milram"],
      all=[r"käse", r"burlander", r"gouda", r"tilsiter", r"edamer", r"bergkäse", r"\bscheiben\b", r"müritzer", r"butterkäse"]),
    R("Patros", "🐐", "Molkerei", any=[r"patros"]),
    R("Geriebener Käse", "🧀", "Molkerei", any=[r"gerieben", r"reibekäse", r"pizzakäse", r"streukäse", r"finello", r"geraspelt"],
      exclude=[r"kartoffel", r"möhre", r"karotte", r"nuss", r"kokos", r"schoko", r"meerrettich", r"zitrone"]),
    R("Käse", "🫕", "Molkerei",
      # Hartkäse zum Reiben, Feta, Edel-/Weichkäse – KEIN Schnittkäse (Gouda nur light -> Light-Käse)
      any=[r"grana padano", r"parmesan", r"parmigiano", r"\bfeta\b", r"hirtenkäse", r"camembert", r"\bbrie\b", r"bergkäse",
           r"gruy[eè]re", r"géramont", r"ziegenkäse", r"manchego", r"pecorino", r"comté", r"peyrigoux", r"affinois",
           r"rosmarin hexe", r"st\.? ?albray", r"chaumes", r"weichkäse", r"edelpilz", r"gorgonzola", r"roquefort", r"blauschimmel",
           r"rotschmier", r"cambozola", r"saint andré", r"bavaria blu"],
      exclude=[r"schnittkäse", r"gouda", r"leerdammer", r"frischkäse", r"schmelzkäse", r"kuchen", r"cracker", r"chips", r"snack",
               r"stange", r"brötchen", r"pizza", r"back-?camembert", r"backkäse", r"babybel", r"kiri", r"milkana", r"spätzle",
               r"fleischkäse", r"leberkäse", r"sauce", r"soße", r"\bdip", r"fondue", r"nudel", r"tortellini", r"wein", r"creme",
               r"dressing", r"bifi", r"tasty bites"]),
    R("Nüsse & Erdnussbutter", "🥜", "Süßigkeiten und Snacks",
      any=[r"nüsse", r"\bnuss\b", r"mandeln", r"cashew", r"walnuss", r"haselnusskern", r"pistazie", r"erdnüsse", r"erdnussbutter",
           r"erdnussmus", r"nussmix", r"nuss-mix", r"studentenfutter", r"macadamia", r"pekan", r"nussmus", r"mandelmus", r"nusskern"],
      exclude=[r"schoko", r"nougat", r"nutella", r"praline", r"likör", r"\böl\b", r"drink", r"milch", r"waffel", r"keks", r"cookie",
               r"kuchen", r"\beis\b", r"joghurt", r"ritter", r"milka", r"creme", r"knacker", r"brot\b", r"kakao", r"\blose\b", r"edle tropfen", r"trumpf",
               r"maronen", r"esskastanie", r"plunder", r"brötchen", r"küsschen", r"wurst", r"bier", r"snack", r"\bcup\b", r"reese", r"baguette", r"brittle", r"häagen"]),
    R("Nudeln (LIDL)", "🍝", "Lebensmittel", store="LIDL",
      any=[r"nudel", r"spaghetti", r"penne", r"fusilli", r"farfalle", r"pasta", r"tagliatelle", r"barilla", r"combino"],
      exclude=[r"waffel", r"chips", r"fertig", r"suppe", r"salat", r"sauce", r"soße", r"pfanne", r"brot", r"brötchen", r"bowl",
               r"gericht", r"maschine", r"topf", r"dampfnudel", r"zahnpasta", r"pesto", r"delverde", r"glocken", r"ravioli",
               r"tortellini"], exclude_text=TK),
    R("Gnocchi", "🥟", "Lebensmittel", any=[r"gnocchi"]),
    R("Toast", "🥖", "Brot und Backwaren", any=[r"\btoast\b", r"toastbrot", r"golden toast", r"sandwich.?toast"],
      exclude=[r"toaster", r"toasty", r"käse", r"schinken", r"\bto go\b", r"\beis\b", r"waffel"]),
    R("Wraps, Pita & Fladenbrot", "🫓", "Brot und Backwaren", any=[r"\bwraps?\b", r"\bpita(?!haya)", r"fladenbrot", r"\bnaan"],
      exclude=[r"chips", r"to go", r"döner"]),
    R("Pesto & Pastasauce", "🌿", "Lebensmittel",
      any=[r"pesto", r"pastasauce", r"pasta.?sauce", r"tomatensauce", r"tomatensoße", r"\bpolpa", r"\bsugo\b", r"tomato al gusto",
           r"arrabbiata", r"napoletana"], exclude=[r"nudel", r"gnocchi", r"chips", r"gefüllt"]),
    R("Passierte Tomaten", "🥫", "Lebensmittel", any=[r"passiert.{0,15}tomat", r"tomat.{0,25}passiert", r"passata"], exclude=[r"suppe"]),
    R("Tomatenmark", "🍅", "Lebensmittel", any=[r"tomatenmark", r"tomaten.?mark"]),
    R("Zero-/Light-Saucen", "🥫", "Lebensmittel", any=[r"sauce", r"soße", r"dressing", r"ketchup", r"mayo", r"remoulade"],
      all=[r"\bzero\b", r"light", r"kalorienarm", r"kalorienreduziert", r"ohne zucker", r"zuckerfrei", r"\b0 ?%"]),
    R("Thomy Hollandaise", "🥫", "Lebensmittel", any=[r"hollandaise"], all=[r"thomy"]),
    R("Rama Cremefine & Kochcreme", "🥛", "Molkerei",
      any=[r"cremefine", r"rama.{0,25}(koch|creme|crème|cuisine)", r"kochcreme", r"kochsahne", r"\bcuisine\b"],
      exclude=[r"schlag", r"sprüh", r"schoko", r"eis\b"]),
    R("Gemüsebrühe", "🍲", "Lebensmittel", any=[r"gemüse.?brühe", r"gemüse.?bouillon", r"bouillon.{0,20}gemüse", r"brühe.{0,20}gemüse"],
      exclude=[r"suppe\b", r"eintopf"]),
    R("Knorr Suppen & Fix", "🥣", "Lebensmittel", any=[r"knorr"]),
    R("Gewürze", "🧂", "Lebensmittel",
      any=[r"gewürzmischung", r"gewürzmühle", r"\bgewürze\b", r"gewürzsalz", r"ostmann", r"fuchs gewürz", r"kotan[yý]i",
           r"just spices", r"würzmischung"],
      exclude=[r"gurke", r"ketchup", r"chips", r"spekulatius", r"traminer", r"regal", r"marinade", r"gyros", r"ferdi", r"salat"]),
    R("Konfitüre", "🍓", "Lebensmittel", any=[r"konfitüre", r"marmelade", r"fruchtaufstrich", r"\bgelee\b"],
      exclude=[r"nutella", r"kuchen", r"keks", r"plätzchen", r"paprika"]),
    R("Eingelegte Gurken", "🥒", "Lebensmittel",
      any=[r"spreewal", r"gewürzgurk", r"essiggurk", r"senfgurk", r"cornichon", r"eingelegte.{0,15}gurk", r"kühne.{0,30}gurk"],
      exclude=[r"gurkensalat", r"chips", r"relish", r"salatgurke"]),
    R("Marken-Tee", "🍵", "Getränke",
      any=[r"teekanne", r"meßmer", r"messmer", r"yogi", r"pukka", r"twinings", r"onno behrends", r"westminster", r"milford",
           r"goldmännchen", r"bünting", r"ostfriesen.?tee"],
      exclude=[r"eistee", r"ice tea", r"teelicht", r"fuze"]),
    R("Somersby", "🍏", "Getränke", any=[r"somersby"], alkohol_ok=True),  # Cider – bewusst ohne Alkohol-Ausschluss
    # ================= Drogerie & Haushalt: nur diese Verbrauchsartikel =================
    R("Drogerie & Haushalt", "🧴", "Drogerie und Haushalt", food=False, max_preis=25,
      any=[r"spülmittel", r"spül-?tabs", r"spülmaschinen.?tabs", r"geschirr.?(spül|reiniger)", r"\bfinish\b", r"klarspüler",
           r"waschmittel", r"vollwaschmittel", r"colorwaschmittel", r"\bpersil\b", r"waschmittel.?pods", r"\bpods\b",
           r"weichspüler", r"reiniger", r"allzweck", r"bad-?reiniger", r"\bwc-?(reiniger|gel|ente|stein|aktiv)", r"meister proper",
           r"cillit", r"toilettenpapier", r"klopapier", r"küchentücher", r"küchenrolle", r"taschentücher", r"\btempo\b",
           r"duschgel", r"dusche\b", r"duschbad", r"pflegedusche", r"shampoo", r"\bdeo", r"zahnpasta", r"zahncreme",
           r"rasiergel", r"rasierschaum", r"rasierklingen"],
      exclude=[r"\baxe\b", r"colgate(?!.{0,40}max ?white)", r"sensodyne", r"swiffer", r"weißer riese", r"\bariel\b", r"\bspee\b",
               r"\btide\b", r"\bcoral\b", r"der general", r"vernel", r"\bfa\b", r"rexona", r"old spice", r"^(?!.*nivea).*\bdeo",
               r"vanish", r"kneipp", r"wc.?frisch", r"somat", r"\bfit\b", r"palmolive", r"palm-olive", r"head ?& ?shoulders",
               r"softlan", r"jule", r"jolea", r"sagrotan.{0,60}(wäsche|hygienespüler|xxl|3 ?l)", r"hygienespüler", r"\btier",
               r"\bfell", r"auto", r"scheibe", r"enteiser", r"cockpit", r"felgen", r"grill", r"backofen.?spray", r"\bset\b",
               r"bürste", r"spender", r"halter", r"gerät", r"sauger", r"roboter", r"schere", r"messer", r"schärfer", r"fiskars"]),
]

# Allgemeine Sammelregeln (Obst, Gemüse …) zuletzt prüfen, damit spezielle Regeln (Tee, Lassi, Lachs …) vorher greifen
ALLGEMEIN = ["Kartoffeln", "Salat", "Gemüse", "Obst"]
WATCHLIST = ([w for w in WATCHLIST if w["name"] not in ALLGEMEIN and w.get("food", True)]
             + [w for w in WATCHLIST if w["name"] in ALLGEMEIN] + [w for w in WATCHLIST if not w.get("food", True)])
WATCHLIST_NAMEN = [w["name"] for w in WATCHLIST]
EMOJI = {w["name"]: w["emoji"] for w in WATCHLIST}
assert all(w["gruppe"] in GRUPPEN_NAMEN for w in WATCHLIST), [w["name"] for w in WATCHLIST if w["gruppe"] not in GRUPPEN_NAMEN]
assert len(set(WATCHLIST_NAMEN)) == len(WATCHLIST_NAMEN), "Regelnamen doppelt"
