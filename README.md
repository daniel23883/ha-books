# Bücherschaf für Home Assistant

Diese Integration ist für alle, die Home Assistant und die Companion App bereits nutzen und ihre
Bücher einfach und übersichtlich verwalten möchten, ganz ohne zusätzliche App.

**Bücherschaf** verwaltet deine Bücher direkt in Home Assistant: fünf Listen (von der Wunschliste
bis „Gelesen“), Lesefortschritt, Bewertungen und eine kleine Lesestatistik. Autor, Seitenzahl und
Cover kommen automatisch von [Google Books](https://books.google.com),
[Open Library](https://openlibrary.org) und der
[Deutschen Nationalbibliothek](https://www.dnb.de), deutsche Ausgaben zuerst. Alle Daten bleiben
lokal in Home Assistant gespeichert.

## Funktionen

- **Barcode-Scan:** ISBN-Strichcode mit der Kamera lesen (live oder per Foto).
- **Hörbuch-Dauer:** Bei Hörbüchern wird die Laufzeit bei Audible (deutscher Marktplatz) gesucht und
  eingetragen, oder du gibst sie von Hand ein. Fortschritt und Statistik nutzen die Dauer.
- **Deutsche Cover:** Für deutsche Ausgaben wird, wenn vorhanden, das Cover der Deutschen
  Nationalbibliothek genommen (Home Assistant holt es selbst ab, siehe „Cover“ unten).
- **Wunschliste** für Bücher, die du noch nicht besitzt, getrennt von der Statistik.
- **Lenny**, das Bücherschaf, freut sich mit dir über jedes ausgelesene Buch.
- **Format pro Buch:** Papierbuch, E-Book oder Hörbuch (bei Hörbüchern zählt der Fortschritt in Minuten).
- **Lesestatistik** im Panel: Bücher und Seiten pro Monat oder Jahr, Ø Bewertung, Ø Lesedauer,
  Verteilung nach Format und Bewertung, filterbar nach Jahr und Format.
- **Eigener Menüpunkt „Bücherschaf“ in der Seitenleiste** mit Regalansicht, Cover-Kacheln,
  Suche mit Trefferliste und Buchdetails (Status, Seite, Sterne, Notizen).
- **Einrichtung über die Oberfläche**, ganz ohne YAML.
- **Datum und Umfang pro Buch:** „Begonnen am“, „Beendet am“ und „Seiten gesamt“ lassen sich in
  den Details eintragen.
- **Fünf Listen als To-do-Listen:** „Wunschliste“, „Ungelesen“, „Lese gerade“, „Gelesen“, „Abgebrochen“.
- **Buch per ISBN oder Titel hinzufügen**, einfach in eine Liste tippen oder per Service.
- **Lesefortschritt:** aktuelle Seite eintragen, der Sensor zeigt die Prozent.
- **Bewertung** mit 1 bis 5 Sternen.
- **Sensoren:** Bücher dieses Jahr, aktuelles Buch (mit Cover), Lesefortschritt, Seiten gesamt.
- **Services** für Automationen, Skripte und Assist.

## Installation über HACS

1. HACS öffnen, oben rechts **⋮ → Benutzerdefinierte Repositories**.
2. `https://github.com/daniel23883/ha-books` eintragen, Kategorie **Integration**.
3. „Bücherschaf“ herunterladen und Home Assistant neu starten.
4. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Bücherschaf**.

Voraussetzung ist Home Assistant 2025.8.0 oder neuer.

**Aktualisieren:** In HACS das Update laden, Home Assistant neu starten und die Seite oder die
Companion-App neu laden.

> HACS kann nur öffentliche Repositories installieren.

Manuell: Ordner `custom_components/books` nach `config/custom_components/` kopieren
und neu starten.

## Bedienung

### Panel in der Seitenleiste

Nach der Einrichtung erscheint links der Menüpunkt **Bücherschaf**. Oben im Panel stehen Logo, Name und die installierte Version:

- **Oben** siehst du das aktuelle Buch (zuletzt eine Seite eingetragen oder nach „Lese gerade“
  verschoben) mit Fortschrittsbalken, die Bücher und Seiten
  dieses Jahres und alle gelesenen Seiten. Ist die Gesamtseitenzahl unbekannt, gibt es keinen
  Balken, sondern den Hinweis „Seitenzahl unbekannt“ mit einem Link zum Eintragen.
- **Reiter** für „Wunschliste“, „Ungelesen“, „Lese gerade“, „Gelesen“ und „Abgebrochen“ zeigen
  deine Bücher als Cover-Kacheln. Sobald du Hörbücher hast, heißen sie „Ungelesen/Ungehört“,
  „Lese/Höre gerade“ und „Gelesen/Gehört“, und ein Formatfilter darüber passt die Begriffe an
  („Ungehört“, „Höre gerade“, „Gehört“). Im Detailfenster stehen die Begriffe passend zum
  Format des Buchs. Intern bleiben es immer dieselben fünf Status (`wishlist`, `want_to_read`,
  `reading`, `read`, `abandoned`), Services und Sensoren ändern sich dadurch nicht.
- **Sortierung:** „Wunschliste“ und „Ungelesen/Ungehört“ alphabetisch nach Titel, alle anderen Reiter
  nach Datum absteigend („Gelesen“ nach „Beendet am“, „Lese gerade“ und „Abgebrochen“ nach dem
  Statuswechsel). Die To-do-Listen sortieren genauso.
- **Wunschliste** ist für Bücher, die du noch nicht besitzt. Sie hat einen eigenen Reiter, zählt
  nicht in die Statistik und hat keinen Shop-Link. Per Statuswechsel (zum Beispiel auf
  „Ungelesen“) kommt ein Buch ins Regal.
- **Lenny**, das Bücherschaf, freut sich mit einer kleinen Animation und Sprechblase, wenn du ein
  Buch auf „Gelesen“ oder „Gehört“ setzt. Er verschwindet nach ein paar Sekunden von selbst
  (oder per Tipp).
- **Zurück-Taste (Android):** Ist ein Fenster (Hinzufügen, Details) offen, schließt „Zurück“ das
  Fenster, statt die Seite zu verlassen.
- **Buch hinzufügen:** Titel, Autor oder ISBN eintippen, die Suche startet von selbst.
  Deutsche Ausgaben stehen oben (oder „Alle Sprachen“ wählen). Ein Klick wählt
  einen Treffer aus, ein zweiter Klick wählt ihn wieder ab. Format und Liste stellst du direkt
  unter dem gewählten Buch ein, sie gelten für genau dieses Buch. „Nur mit Titel anlegen“ legt ein
  Papierbuch unter „Ungelesen“ an. Die Auswahl bleibt beim
  Weitersuchen erhalten, erst „N Bücher hinzufügen“ legt alle gewählten Bücher an.
  Bücher, die du schon hast, sind markiert.
- **Statistik:** Oben rechts zwischen „Regal“ und „Statistik“ umschalten. Jahr und Format
  lassen sich filtern. Seiten und Bücher werden nach dem Monat des Abschlusses gezählt,
  Hörbücher zählen nicht bei den Seiten, sondern als Hörzeit.
- **Scannen:** Im Fenster „Buch hinzufügen“ auf „Scannen“ tippen und den Strichcode auf der
  Buchrückseite vor die Kamera halten. Die Live-Kamera braucht eine **HTTPS-Verbindung** zu
  Home Assistant (z. B. Home Assistant Cloud oder eigene Domain). Ohne HTTPS öffnet „Scannen“
  stattdessen die Kamera-App, und das Foto vom Strichcode wird ausgewertet. Alles läuft im
  Browser, es werden keine Bilder hochgeladen. Wird der Code nicht erkannt, kannst du die ISBN
  einfach eintippen.
- **Hörbücher:** Wählst du genau ein Hörbuch zum Hinzufügen, erscheint das Feld „Dauer“ (optional).
  Leer oder bei mehreren Hörbüchern sucht Bücherschaf die Laufzeit automatisch bei Audible. In den Details kannst du die Dauer ändern oder bei Audible zwischen
  mehreren Fassungen wählen (zum Beispiel gekürzt oder ungekürzt). Findet sich nichts,
  bleibt das Feld leer und du kannst es von Hand füllen.
- **Ein Klick auf ein Buch** öffnet die Details: Format und Liste wechseln, „Seiten gesamt“,
  „Begonnen am“ und „Beendet am“, Seite per Schieberegler, 1 bis 5 Sterne, Notizen, Löschen.
  „Hinzugefügt am“ bleibt davon getrennt. „Begonnen am“ füllt sich beim ersten „Lese gerade“
  von selbst, du kannst es jederzeit ändern (nicht in der Zukunft und nicht nach dem Ende).
  Setzt du ein Buch direkt auf „Gelesen“, bleibt der Beginn leer, bis du ihn einträgst.
  „Beendet am“ ist optional. Gelesene Bücher ohne Datum zählen in der Statistik nur unter
  „Alle Jahre“.
- **Seitenzahl:** Sie kommt bevorzugt aus dem Katalog der Deutschen Nationalbibliothek (genau
  die Ausgabe zur ISBN), sonst aus Open Library und Google Books. Fehlt sie trotzdem, trägst du
  sie in den Details bei „Seiten gesamt“ ein. Ohne Seitenzahl gibt es keinen Fortschrittsbalken.
- **Cover:** Die Cover der Deutschen Nationalbibliothek (und die Ausweichquelle Open Library per
  ISBN) holt Home Assistant selbst ab und liefert sie unter `/api/books_cover/<ISBN>` aus, weil
  die DNB Browser-Anfragen abweist. Cover von Google Books und Open Library lädt dein Browser
  direkt von dort. Lädt ein Cover einmal nicht, zeigt das Panel den Titel als Platzhalter.

Die To-do-Listen, Sensoren und Services unten funktionieren weiterhin für
Automationen, Dashboards und Assist.

### Listen

| Liste | Abhaken bewirkt |
| --- | --- |
| Wunschliste | Buch wandert nach „Ungelesen“ |
| Ungelesen | Buch wandert nach „Lese gerade“ |
| Lese gerade | Buch wandert nach „Gelesen“ |
| Gelesen | Haken entfernen schiebt es zurück nach „Lese gerade“ |
| Abgebrochen | Buch wandert wieder nach „Lese gerade“ |

Ein neuer Eintrag in einer Liste wird als ISBN oder Titel gesucht (Google Books, Open Library und
Deutsche Nationalbibliothek, wie bei der Buchsuche unten).
Ein Eintrag umbenennen ändert den Titel, löschen entfernt das Buch.

### Services

Bücher werden über `book` per Titel (auch Teil des Titels), ISBN oder ID gefunden.

```yaml
# Buch per ISBN hinzufügen
action: books.add_book
data:
  isbn: "978-3-423-71592-8"
  status: want_to_read   # wishlist | want_to_read | reading | read | abandoned
  format: ebook          # paper | ebook | audiobook (Standard: paper)
  # duration_minutes: 512  # nur Hörbuch, sonst wird bei Audible gesucht

# Aktuelle Seite eintragen (auf der letzten Seite wird das Buch "Gelesen")
action: books.set_page
data:
  book: Der Hobbit
  page: 120

# Begonnen am / Beendet am setzen (leer löscht, "Beendet am" nur bei gelesenen Büchern)
action: books.set_dates
data:
  book: Der Hobbit
  started: "2026-12-01"
  finished: "2026-12-16"

# Liste wechseln
action: books.set_status
data:
  book: Der Hobbit
  status: abandoned

# Format ändern
action: books.set_format
data:
  book: Der Hobbit
  format: audiobook   # paper | ebook | audiobook

# Bewerten (0 entfernt die Bewertung)
action: books.rate
data:
  book: Der Hobbit
  rating: 4
```

Alle Services geben das Buch als Antwort zurück (`response_variable`).

### Sensoren

| Sensor | Inhalt |
| --- | --- |
| Bücher dieses Jahr | Anzahl der im laufenden Jahr beendeten Bücher, Titel als Attribut |
| Aktuelles Buch | Titel des Buchs in „Lese gerade“, bei dem zuletzt eine Seite eingetragen wurde oder das zuletzt in diesen Status gewechselt ist (das Spätere zählt), Cover als Bild, Seite und Autor als Attribute |
| Lesefortschritt | Prozent des aktuellen Buchs, alle angefangenen Bücher als Attribut |
| Seiten gesamt | Gelesene Seiten aller Bücher |

### Beispiel: Fortschritt per Assist-Satz

Die Entitäts-IDs hängen vom Namen bei der Einrichtung ab. In neuen Installationen heißen sie
zum Beispiel `sensor.bucherschaf_aktuelles_buch`, in älteren Installationen noch
`sensor.bucher_…` (Home Assistant ändert bestehende IDs beim Umbenennen nicht). Die richtige ID
findest du unter **Einstellungen → Geräte & Dienste → Bücherschaf**.

```yaml
automation:
  - alias: "Seite eintragen per Sprache"
    triggers:
      - trigger: conversation
        command: "Ich bin auf Seite {seite}"
    actions:
      - action: books.set_page
        data:
          book: "{{ state_attr('sensor.bucherschaf_aktuelles_buch', 'book_id') }}"
          page: "{{ trigger.slots.seite | int }}"
      - set_conversation_response: "Notiert, Seite {{ trigger.slots.seite }}."
```

## Buchsuche

Die Suche fragt Google Books, Open Library und die Deutsche Nationalbibliothek (findet auch neue deutsche Titel) gleichzeitig ab, führt gleiche Bücher
(auch verschiedene Ausgaben) zu einem Treffer zusammen und sortiert deutsche Ausgaben
nach vorn. Es ist keine Anmeldung nötig. Falls Google Books die Abfragen einmal
begrenzt, kannst du unter **Einstellungen → Geräte & Dienste → Bücherschaf → Konfigurieren**
einen kostenlosen Google-Books-API-Schlüssel eintragen. Fällt eine Quelle aus, nutzt
die Suche die andere.

## Entwicklung

```bash
pip install -r requirements_test.txt
pytest
```

## Datenquellen

Google Books und Open Library (Buchdaten), Deutsche Nationalbibliothek (deutsche Titel, Seitenzahl
und Cover), Audible (Hörbuch-Laufzeit). Abgefragt werden nur Suchbegriff, Titel, Autor und ISBN
der Bücher, die du suchst oder hinzufügst. Home Assistant holt DNB- und Open-Library-Cover per
ISBN ab. Wenn eine Quelle nicht erreichbar ist, läuft alles mit den
übrigen weiter.

## Lizenz

MIT. Der Barcode-Leser `zxing.min.js` ist [@zxing/library](https://github.com/zxing-js/library)
(MIT-Lizenz) in unveränderter Form.
