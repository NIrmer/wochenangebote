# Wochenangebote Braunschweig

Website: https://wochenangebote-bs.de

Zeigt die gefilterten Prospekt-Angebote von LIDL (Celler Str.), REWE (Wendenring) und EDEKA Center Görge.

- `index.html` – die Seite (statisch, kein Build)
- `angebote.json` – Daten der aktuellen Woche, wird jeden Sonntag vom geplanten Auftrag aktualisiert
- `tools/prospekt_scraper.py` – Noahs Scraper (wird vom Sonntagsauftrag direkt aus dem Repo ausgeführt), schreibt Notion-Markdown und `angebote.json`

## /restaurants

- `restaurants/index.html` – Restaurant-Liste von Noah & Helen (Liquid-Glass-Design, statisch). Bewerten, Hinzufügen, Bearbeiten direkt auf der Seite.
- Daten live in **Firebase Firestore** (Collection `restaurants`, `personen`); Login mit Google, schreiben dürfen nur die in den Firestore-Regeln eingetragenen Konten.
- `restaurants/data.json` – Startliste (wird beim ersten Login einmalig nach Firestore übernommen) und Anzeige, solange Firebase nicht erreichbar ist.
- `restaurants/config.json` – `firebase` (Web-App-Konfiguration, öffentlich unbedenklich) und optional `google_maps_api_key` (Places API New + Maps JavaScript API, auf `wochenangebote-bs.de/*` beschränkt) für Fotos, Live-Öffnungszeiten und Google-Bewertungen.

## /apple-news

- `apple-news/index.html` : Apple-News-Seite (Liquid-Glass-Design, statisch, ohne Build). Lädt `apple-news.json` und zeigt immer nur den aktuellen Stand, kein Archiv.
- `apple-news/apple-news.json` : Daten der Seite. Werden täglich um 7:20 Uhr vom geplanten Auftrag "Apple News täglich (Fokus EU/Siri AI)" komplett überschrieben.
- Nicht von der Angebotsseite verlinkt, `noindex`.

Format von `apple-news.json`:

```json
{
  "stand": "09.12.2026, 07:25",
  "status": {
    "label": "Status",
    "titel": "Siri AI auf iPhone und iPad in der EU",
    "wert": "weiterhin blockiert"
  },
  "gruppen": [
    {
      "titel": "EU, Siri und Apple Intelligence",
      "leer": "Text, falls es in dieser Gruppe nichts Neues gibt",
      "eintraege": [
        {
          "titel": "Schlagzeile",
          "text": "Ein bis zwei Sätze",
          "quelle": "Golem",
          "url": "https://...",
          "zeit": "09.12.2026, 08:49"
        }
      ]
    }
  ]
}
```

Die erste Gruppe wird blau getönt, ihr erster Eintrag läuft als große Top-Kachel. Die `status`-Kachel steht ganz oben und entfällt, wenn `status` fehlt. `leer`, `url`, `quelle` und `zeit` sind optional. Hell- und Dunkelmodus folgen dem System.

## /raclette

- `raclette/index.html` : Raclette-Companion fürs Handy (Liquid-Glass-Design, statisch, ohne Build). Vorbereitungsliste mit Gewürzen, 8 Pfännchen mit Timer und Zähler, Grillplatten-Hinweise, Sterne und Siegerehrung. Pfännchen und Zeiten stehen oben im Skript in `PF`, `PL` und `VOR`.
- Tischmodus: ab 1000 px Breite im Querformat (iPad) zeigt der Reiter Pfännchen alle 8 mit Startknopf je Person, die Grillplatte und große Timer. Eigener Zähler je Person, kein Abgleich mit den Handys.
- `raclette/bilder.js` : zeichnet Pfännchen und Zutaten als SVG. Nach Änderungen `?v=` in `index.html` hochzählen.
- Alles wird nur im Browser gespeichert (`localStorage`), kein Login. Die Sterne von zwei Handys werden über einen 5-stelligen Code zusammengelegt.
- Nicht von der Angebotsseite verlinkt, `noindex`.

## /dnd

- `dnd/index.html` : Klangpult fürs Handy zum D&D-Abenteuer "Der letzte Glockenschlag" (Liquid-Glass-Design, statisch, ohne Build). Acht Szenen mit Musik und Geräuschen zum An- und Ausschalten, Zeitstopp und zwölf Glockenschlägen. Die Szenen stehen im Skript in `SZENE`.
- `dnd/klang.js` : erzeugt alle Geräusche im Browser. Nach Änderungen `?v=` in `index.html` hochzählen.
- `dnd/musik/` : 14 Stücke von Kevin MacLeod (incompetech.com), Lizenz CC BY 4.0, in der Lautstärke angepasst. Die Nennung unten auf der Seite muss stehen bleiben.
- Nicht von der Angebotsseite verlinkt, `noindex`.
