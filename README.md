# Bücher für Home Assistant

Verwalte deine Bücher direkt in Home Assistant: vier Leselisten, Lesefortschritt,
Bewertungen und eine kleine Lesestatistik. Autor, Seitenzahl und Cover kommen
automatisch von [Open Library](https://openlibrary.org). Alle Daten bleiben lokal
in Home Assistant gespeichert.

## Funktionen

- **Eigener Menüpunkt „Bücher“ in der Seitenleiste** mit Regalansicht, Cover-Kacheln,
  Suche mit Trefferliste und Buchdetails (Status, Seite, Sterne, Notizen).
- **Einrichtung über die Oberfläche**, ganz ohne YAML.
- **Vier Listen als To-do-Listen:** „Will lesen“, „Lese gerade“, „Gelesen“, „Abgebrochen“.
- **Buch per ISBN oder Titel hinzufügen**, einfach in eine Liste tippen oder per Service.
- **Lesefortschritt:** aktuelle Seite eintragen, der Sensor zeigt die Prozent.
- **Bewertung** mit 1 bis 5 Sternen.
- **Sensoren:** Bücher dieses Jahr, aktuelles Buch (mit Cover), Lesefortschritt, Seiten gesamt.
- **Services** für Automationen, Skripte und Assist.

## Installation über HACS

1. HACS öffnen, oben rechts **⋮ → Benutzerdefinierte Repositories**.
2. `https://github.com/daniel23883/ha-books` eintragen, Kategorie **Integration**.
3. „Bücher“ herunterladen und Home Assistant neu starten.
4. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Bücher**.

> HACS kann nur öffentliche Repositories installieren.

Manuell: Ordner `custom_components/books` nach `config/custom_components/` kopieren
und neu starten.

## Bedienung

### Panel in der Seitenleiste

Nach der Einrichtung erscheint links der Menüpunkt **Bücher**:

- **Oben** siehst du das aktuelle Buch mit Fortschrittsbalken, die Bücher und Seiten
  dieses Jahres und alle gelesenen Seiten.
- **Reiter** für „Will lesen“, „Lese gerade“, „Gelesen“ und „Abgebrochen“ zeigen
  deine Bücher als Cover-Kacheln.
- **Buch hinzufügen:** Titel, Autor oder ISBN suchen, den passenden Treffer anklicken,
  Liste wählen, fertig. Ohne Treffer geht es auch nur mit dem Titel.
- **Ein Klick auf ein Buch** öffnet die Details: Liste wechseln, Seite per Schieberegler,
  1 bis 5 Sterne, Notizen, Löschen.

Die To-do-Listen, Sensoren und Services unten funktionieren weiterhin für
Automationen, Dashboards und Assist.

### Listen

| Liste | Abhaken bewirkt |
| --- | --- |
| Will lesen | Buch wandert nach „Lese gerade“ |
| Lese gerade | Buch wandert nach „Gelesen“ |
| Gelesen | Haken entfernen schiebt es zurück nach „Lese gerade“ |
| Abgebrochen | Buch wandert wieder nach „Lese gerade“ |

Ein neuer Eintrag in einer Liste wird als ISBN oder Titel bei Open Library gesucht.
Ein Eintrag umbenennen ändert den Titel, löschen entfernt das Buch.

### Services

Bücher werden über `book` per Titel (auch Teil des Titels), ISBN oder ID gefunden.

```yaml
# Buch per ISBN hinzufügen
action: books.add_book
data:
  isbn: "978-3-423-71592-8"
  status: want_to_read   # want_to_read | reading | read | abandoned

# Aktuelle Seite eintragen (auf der letzten Seite wird das Buch "Gelesen")
action: books.set_page
data:
  book: Der Hobbit
  page: 120

# Liste wechseln
action: books.set_status
data:
  book: Der Hobbit
  status: abandoned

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
| Aktuelles Buch | Titel des zuletzt begonnenen Buchs, Cover als Bild, Seite und Autor als Attribute |
| Lesefortschritt | Prozent des aktuellen Buchs, alle angefangenen Bücher als Attribut |
| Seiten gesamt | Gelesene Seiten aller Bücher |

### Beispiel: Fortschritt per Assist-Satz

```yaml
automation:
  - alias: "Seite eintragen per Sprache"
    triggers:
      - trigger: conversation
        command: "Ich bin auf Seite {seite}"
    actions:
      - action: books.set_page
        data:
          book: "{{ state_attr('sensor.bucher_aktuelles_buch', 'book_id') }}"
          page: "{{ trigger.slots.seite | int }}"
      - set_conversation_response: "Notiert, Seite {{ trigger.slots.seite }}."
```

## Entwicklung

```bash
pip install -r requirements_test.txt
pytest
```

## Lizenz

MIT
