"""
Regressionstests für die Watchlist. Aufruf:  python3 tools/test_watchlist.py
Jeder Fehltreffer / jeder verpasste Treffer, der korrigiert wird, bekommt hier eine Zeile – so kommt er nicht wieder.
Format: (markt, produkt, marke, info, kategorie, erwartete Regel oder None)
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prospekt_scraper as P

FAELLE = [
    # ---- KW 53: Fehltreffer / verpasste Treffer
    ("LIDL", "Schlauch-/2-in-1-Warmflasche", "SENSIPLAST", "Extra große Einfüllöffnung", "Apotheke > Marke > sensiplast", None),
    ("EDEKA", "Pitahaya", "", "Stück", "Obst", "Obst"),
    ("EDEKA", "Karotten-Krüstchen", "", "saftiges Weizenbrötchen mit Ölsaaten, Haferflocken und Karotten", "Brot und Backwaren", None),
    ("EDEKA", "Möhrensalat", "", "mit Äpfeln, 100g", "Gemüse", None),
    ("EDEKA", "Gegrillte Champignons", "", "mit Knoblauch und Peperoni in Sonnenblumenöl, 100g", "Gemüse", None),
    ("EDEKA", "Pikante Kirschpaprika", "", "mit Frischkäsecreme-Füllung, süß-pikante Kirschpaprika", "Lebensmittel", None),
    ("REWE", "Salat Winter Edition", "REWE Beste Wahl", "120-g-Btl.", "Marken > R > REWE > REWE Beste Wahl", "Salat"),
    ("REWE", "Lauchzwiebeln", "", "Bund", "Lebensmittel", "Gemüse"),
    # ---- KW 51: verpasste Treffer
    ("LIDL", "Brombieren", "", "Marokko/Portugal Klasse I 125 g", "Lebensmittel > Obst > Beeren > Brombeeren", "Obst"),
    ("REWE", "Wildkräuter Salat", "REWE Beste Wahl", "Italien 125-g-Schale", "Lebensmittel", "Salat"),
    ("EDEKA", "Rispentomaten oder XXL-Basilikum", "EDEKA Bio / EDEKA Herzstücke", "Spanien / Deutschland", "Gemüse", "Gemüse"),
    ("EDEKA", "Feigen, frisch", "", "Brasilien, Kl. I, Stück", "Obst", "Obst"),
    ("REWE", "Schnittlauch / Petersilie", "REWE Beste Wahl", "25-g-Pckg.", "Pflanzen > Kräuter", None),
    # ---- KW 51: Fehltreffer
    ("LIDL", "Monsieur Cuisine compact", "Silvercrest", "Typ SMCC 1100 A1", "Drogerie und Haushalt > Küche", None),
    ("LIDL", "Steirisches Kürbiskernöl g.g.A.", "DELUXE", "Aus der Steiermark je 250 ml", "Lebensmittel", None),
    ("EDEKA", "Truthahnbrust mit Paprikarand", "Müller & Müller", "100g", "Fleisch und Wurst", None),
    ("LIDL", "Premium Prinzessbohnen", "FRESHONA", "Im Speckmantel. Tiefgefroren. 360 g", "Lebensmittel > Tiefkühl", None),
    ("LIDL", "Birnen-Feigen-Haselnuss-Baguette", "DELUXE", "Je 400 g", "Lebensmittel > Brot", None),
    ("LIDL", "Bitter Orange Spritz", "ALLINI", "fruchtig & spritzig 0,75 l", "Getränke", None),
    ("REWE", "Orange / Multi-Vitamin", "Valensina", "versch. Sorten 1-l-Fl. zzgl. 0.25 Pfand", "Getränke", None),
    ("EDEKA", "Geflügelrolle „Premium“", "GUT&GÜNSTIG", "lockerer Plunderteig", "Brot und Backwaren", None),
    ("EDEKA", "Bagel Bengel Lachs", "", "mit Guacamole und Räucherlachs; Stück", "Brot und Backwaren", None),
    ("EDEKA", "Seelachsfilet", "", "Aus der norwegischen See", "Fisch", None),
    # ---- KW 49: Geräte/Gebrauchsgüter raus (Noah 29.11.2026)
    ("LIDL", "Silit Edelstahl-Antihaft-Pfanne", "Silit", "Ø 28 cm", "Drogerie und Haushalt > Küche", None),
    ("LIDL", "Silit Edelstahl-Wokpfanne", "Silit", "", "Drogerie und Haushalt > Küche", None),
    ("LIDL", "Sanitas Heizkissen SHK 22", "Sanitas", "", "Drogerie und Haushalt > Gesundheit", None),
    ("LIDL", "Sanitas Wärmeunterbett", "Sanitas", "", "Drogerie und Haushalt", None),
    ("LIDL", "Coca-Cola Kühltonne", "Coca-Cola", "inkl. 24 Dosen", "Lebensmittel und Getränke > Getränke", None),
    ("LIDL", "Jawhara Eau de Parfum", "", "", "Drogerie und Haushalt > Körperpflege", None),
    ("EDEKA", "Geschenkset „Hydro Koala“", "Vandini", "Shower Gel", "Drogerie und Haushalt", None),
    ("LIDL", "Wunderkerzen / Knallerbsen / Bodenkreisel", "Weco", "", "Saison > Silvester", None),
    # ---- KW 49: neu rein
    ("LIDL", "Deutsche Speisekartoffeln, vorwiegend festkochend", "", "2,5 kg", "Lebensmittel > Obst & Gemüse", "Kartoffeln"),
    ("LIDL", "Mini Romana Salat", "", "2 Stück", "Lebensmittel > Obst & Gemüse", "Salat"),
    ("EDEKA", "Schlemmerfilet oder Filegro", "Iglo", "versch. Sorten", "Tiefkühlkost", "Iglo Filegro"),
    ("REWE", "Lachsfilet", "Deutsche See", "mit Haut 250-g-Schale", "Tierbedarf und Tierfutter > Marken für Tiere", "Lachs"),
    ("LIDL", "Putenbrustfilet", "Metzgerfrisch", "", "Lebensmittel > Fleisch", "Pute"),
    ("LIDL", "Bresso Frischkäse", "Bresso", "", "Lebensmittel > Käse", "Bresso"),
    ("LIDL", "Stracciatella di Burrata", "Deluxe", "", "Lebensmittel > Käse", "Burrata & Stracciatella"),
    ("REWE", "Buns »Brioche«", "Butcher's", "je 250-g-Pckg.", "Lebensmittel", "Burger Buns"),
    ("EDEKA", "Laugen-Burger-Buns", "EDEKA Herzstücke", "4 Stück", "Brot und Backwaren", "Burger Buns"),
    ("REWE", "Rotkohl", "", "geschnitten, je 300-g-Btl.", "Lebensmittel", "Gemüse"),
    ("REWE", "Rosenkohl", "REWE Bio", "tiefgefroren, je 300-g-Pckg.", "Lebensmittel", "Gemüse"),
    ("REWE", "Mini Cherry Rispentomaten", "REWE Beste Wahl", "Kl. I", "Tierbedarf und Tierfutter > Marken für Tiere", "Gemüse"),
    ("REWE", "Cripps Pink", "Pink Lady", "Rote Tafeläpfel, Kl. I", "Lebensmittel > Marken", "Obst"),
    ("REWE", "Helle Tafeltrauben", "", "kernlos 500-g-Schale", "Tierbedarf und Tierfutter > Marken für Tiere", "Obst"),
    ("EDEKA", "Kaki", "", "Spanien, Stück", "Obst", "Obst"),
    # ---- KW 49: Fehltreffer, die vorher durchgerutscht sind
    ("EDEKA", "Diplomat Paprika", "Bauer", "55% Fett i. Tr. z. B.: 150g Frischpack", "Molkerei", None),
    ("EDEKA", "Prodomo", "Dallmayr", "gemahlen oder ganze Bohnen, versch. Sorten 500g Packung", "Getränke", None),
    ("EDEKA", "Feuriges Tuna-Chefbaguette", "", "Thunfisch, mit Rucola, Röstzwiebeln", "Fisch", None),
    ("EDEKA", "Apfel-Zimt-Zauber", "", "Frischkäsezubereitung mit Apfelkompott", "Molkerei", None),
    ("EDEKA", "Wirsing- oder Kohlroulade nach Hausfrauenart", "", "", "Fleisch und Wurst", None),
    ("EDEKA", "Kasseler-Lachsbraten", "Bauerngut", "", "Fleisch und Wurst", None),
    ("LIDL", "Waffel-Sandwich-Eis", "Bon Gelati", "", "Tiefkühlkost", None),
    ("REWE", "Frucht Zwerge Erdbeere Aprikose Banane", "Danone", "", "Lebensmittel > Molkerei", None),
    ("REWE", "Soft Cake", "Griesson", "Orange", "Lebensmittel > Süßwaren", None),
    ("REWE", "Pfefferminze / Waldbeere", "Teekanne", "", "Lebensmittel > Tee", "Marken-Tee"),
    ("EDEKA", "Bio Lassi Mango oder Himbeere", "EDEKA", "", "Molkerei", None),
    ("EDEKA", "Geflügel-Broccoli-Pastete", "Müller & Müller", "", "Fleisch und Wurst", None),
    ("EDEKA", "Mini-Hähnchen Cordon-Bleu", "", "", "Fleisch und Wurst", None),
    ("LIDL", "Kartoffelgratin Mozzarella & Tomate", "Chef Select", "", "Lebensmittel", None),
    ("LIDL", "Milbona 20 % Rabatt", "Milbona", "auf Milbona, z.B. Schlagsahne", "Lebensmittel > Molkerei", None),  # Preis 0
    ("REWE", "Shot Vitamin B / Shot Ingwer", "True Fruits", "", "Lebensmittel > Getränke", None),
    # ---- Bestand, der weiter funktionieren muss
    ("LIDL", "Frische Hähnchen-Brustfilets", "Metzgerfrisch", "Teilstücke. 600 g", "Lebensmittel > Fleisch", "Hähnchen"),
    ("EDEKA", "Skyr", "Arla", "Molkereiprodukt nach isländischer Tradition", "Molkerei", "Skyr"),
    ("EDEKA", "Blütenzarte oder kernige Haferflocken", "Kölln", "500g Packung", "Lebensmittel", "Haferflocken"),
    ("LIDL", "Frisches Rinder-Hackfleisch", "Metzgerfrisch", "Je 500 g", "Lebensmittel > Fleisch", "Rinderhack"),
    ("LIDL", "Fairy Spülmittelkonzentrat", "Fairy", "", "Drogerie und Haushalt > Haushalt", "Drogerie & Haushalt"),
    ("REWE", "Coca-Cola Zero Sugar / Original Taste", "Coca-Cola", "1,25 l", "Lebensmittel > Getränke", "Softdrinks & Energy"),
    ("EDEKA", "Hähnchenbrustfilet Teilstück", "Bauerngut", "das zarteste Stück vom Hähnchen, zum Braten in der Pfanne", "Fleisch und Wurst", "Hähnchen"),
    # ---- KW 50: Fehltreffer raus
    ("REWE", "Big City Pizza BBQ Chicken / Die Backfrische Mozzarella", "Wagner", "tiefgefroren 440-g-Pckg.", "Lebensmittel", None),
    ("EDEKA", "Geflügelsalami", "Gutfried", "versch. Sorten 80g Packung", "Fleisch und Wurst", None),
    ("EDEKA", "Hähnchendöner", "", "gefüllte Teigtasche mit Hähnchenfleisch", "Brot und Backwaren", None),
    ("EDEKA", "Lachsfilet gebraten", "", "mit Beilage und Sauce nach Wahl Portion", "Fisch", None),
    ("LIDL", "Griechisches Natives Olivenöl Extra Chania Kreta g.g.A.", "Sansibar Deluxe", "0,5 l", "Lebensmittel", None),
    ("LIDL", "Griechische Spinattasche", "", "Je Stück", "Lebensmittel", None),
    ("EDEKA", "High-Protein-Linsen-, Erbsen- oder Kichererbsenwaffeln", "EDEKA Bio", "90/100g Packung", "Süßigkeiten und Snacks", None),
    ("EDEKA", "Dinkelbrötchen Tomate-Mozzarella", "", "rustikales Dinkelbrötchen", "Brot und Backwaren", None),
    ("LIDL", "Monster High-Puppe", "MATTEL", "Altersempfehlung: ab 4 Jahren", "Lebensmittel", None),
    ("REWE", "Parmesan Dressing", "REWE Feine Welt", "je 200-ml-Fl.", "Lebensmittel", None),
    ("REWE", "Tasty Bites Italian Parmesan / Tasty Bites Hungarian Paprika", "Bifi", "50-g-Btl.", "Lebensmittel", None),
    ("EDEKA", "Edle Tropfen in Nuss", "Trumpf", "Pralinen, versch. Sorten 200g Packung", "Süßigkeiten und Snacks", None),
    ("EDEKA", "Zwiebel- oder Griebenschmalz", "Bauerngut", "100g", "Fleisch und Wurst", None),
    ("EDEKA", "Granatapfel-Traum", "", "Frischkäsezubereitung in Doppelrahmstufe", "Molkerei", None),
    ("REWE", "Froop Pfirsich-Maracuja / Froop Erdbeere", "Müller", "versch. Sorten 150-g-Becher", "Lebensmittel", None),
    # ---- KW 50: verpasste Treffer rein
    ("LIDL", "Salat-Mix", "", "Klasse I, je 125g", "Lebensmittel > Gemüse > Salat", "Salat"),
    ("EDEKA", "Salatmischung", "GUT&GÜNSTIG", "versch. Sorten 150g/200g Beutel", "Gemüse", "Salat"),
    ("REWE", "Gelbfleischige Honeypomelo / Pinkfleischige Honeypomelo", "", "China Kl. I", "Lebensmittel > Obst", "Obst"),
    ("EDEKA", "Steinpilze oder Pfifferlinge", "EDEKA Herzstücke", "handverlesen 300g Schale", "Gemüse", "Gemüse"),
    # ---- KW 52: Fehltreffer
    ("EDEKA", "Neuseeländische Lammlachse", "", "100g", "Fleisch und Wurst", None),
    ("LIDL", "Lammlachse", "Deluxe", "Ca. 243 g", "Lebensmittel", None),
    ("EDEKA", "Kasseler-Zwiebelbauch", "", "saftig und fein gewürzt, 100g", "Fleisch und Wurst", None),
    ("LIDL", "Gemüsemesser / Kleines Kochmesser / Brotmesser / Santokumesser", "FISKARS", "japanischer Stahl", "Möbel und Wohnen > Küche", None),
    ("LIDL", "Rollsharp Messerschärfer / Allzweckschere", "FISKARS", "Keramik-Schleifscheibe", "Drogerie und Haushalt", None),
    ("LIDL", "Gemüsesalat", "CHEF SELECT", "Versch. Sorten., Gekühlt. je 400 g", "Lebensmittel", None),
    ("LIDL", "Silberzwiebeln/ Mixed Pickles", "LET'S HAVE A PARTY!", "je 300 g", "Lebensmittel > Konserven", None),
    ("EDEKA", "Herzogin-Kartoffeln", "EDEKA Genussmomente", "600g Beutel, tiefgefroren", "Tiefkühlkost", None),
    ("EDEKA", "Traubenspieß", "", "mit Vollmilchschokolade 100g", "Obst", None),
    ("LIDL", "Mini Cake Kirsche / Mini Cake Birne", "BOUJEE", "Tiefgefroren 110 g", "Lebensmittel > Süßigkeiten", None),
    ("EDEKA", "Walnussbaguette", "", "knuspriges Weizenbaguette", "Brot und Backwaren", None),
    ("REWE", "Macadamia Nut Brittle", "Häagen Dazs", "Eiscreme 460-ml-Becher", "Lebensmittel > Eis", None),
    ("REWE", "Hot Chicken Ramen oder Hot Chicken Ramen", "Samyang", "130-g-Btl.", "Lebensmittel", None),
    ("REWE", "Geflügel Mortadella", "Wiesenhof", "versch. Sorten 100-g-Pckg.", "Lebensmittel", None),
    ("EDEKA", "Hähnchen-Grillbraten, Hähnchenbrustfilet oder Geflügel-Braten", "Wiesenhof", "in Scheiben geschnitten, 80g", "Fleisch und Wurst", None),
    ("EDEKA", "Pollo Fino Spicy-Sauce", "Tischfertig", "pikant im Geschmack, SB-verpackt", "Fleisch und Wurst", None),
    ("LIDL", "Hähnchen-Schnitte", "Metzgerfrisch", "Cordon Bleu Art. Je 750 g", "Lebensmittel", None),
    ("EDEKA", "Ciabatta mit Schinken und Röstzwiebeln", "Käfer", "290g Laib", "Brot und Backwaren", None),
    ("LIDL", "Delikatess Geflügel-Wiener", "DULANO", "Versch. Sorten, Gekühlt. je 300 g", "Lebensmittel", None),
    ("LIDL", "Schinken/ Hähnchenschinken", "Herta", "Versch. Sorten, Gekühlt. 140g", "Lebensmittel", None),
    # ---- KW 52: verpasste Treffer
    ("EDEKA", "Norwegisches Lachsfilet", "", "auch mariniert erhältlich, ideal zum Braten, 100g", "Fisch", "Lachs"),
    ("LIDL", "Nektarinen", "", "Klasse I", "Lebensmittel > Obst > Steinobst", "Obst"),
    ("LIDL", "Litschi", "", "Klasse I", "Lebensmittel > Obst > Litschi", "Obst"),
    ("EDEKA", "Ballensalat-Trio-Mix", "EDEKA Herzstücke", "mit Wurzelballen Stück", "Gemüse", "Salat"),
    ("EDEKA", "Suppengrün", "", "500g Bund", "Gemüse", "Gemüse"),
]

def main():
    fehler = 0
    for markt, produkt, marke, info, kat, erwartet in FAELLE:
        preis = 0 if "Rabatt" in produkt else 1.99
        o = {"markt": markt, "produkt": produkt, "marke": marke, "info": info, "kategorie": kat, "preis": preis}
        hits = P.match(o)
        ist = hits[0][0]["name"] if hits else None
        if ist != erwartet:
            fehler += 1
            print(f"FEHLER  {markt:5} {produkt[:45]:45} -> {ist!s:30} erwartet {erwartet}")
    print(f"{len(FAELLE) - fehler}/{len(FAELLE)} Watchlist-Tests ok")
    return fehler

if __name__ == "__main__":
    raise SystemExit(1 if main() else 0)
