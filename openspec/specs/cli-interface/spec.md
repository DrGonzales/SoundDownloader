# cli-interface Specification

## Purpose

`soundsdownloader` wird ausschließlich über die Kommandozeile bedient. Ein
Aufruf führt entweder eine Suche, die Verwaltung der Abo-Liste oder einen
Download aus. Diese Spec beschreibt Aufrufe, Optionskombinationen, Ausgaben
und Exit-Codes.

## Requirements

### Requirement: Datenablage im Arbeitsverzeichnis

`soundsdownloader` SHALL die Abo-Liste und das Download-Verzeichnis relativ
zum aktuellen Arbeitsverzeichnis auflösen. Ohne Dateiangabe wird `abo.json`
im aktuellen Arbeitsverzeichnis gelesen bzw. angelegt; `downloads/` wird dort
erzeugt. Dies gilt auch für PyInstaller-Builds.

#### Scenario: Start aus einem anderen Verzeichnis

- **WHEN** das Programm aus einem Verzeichnis gestartet wird
- **THEN** bezieht sich `abo.json` auf dieses Verzeichnis
- **AND** `downloads/` wird in diesem Verzeichnis angelegt

### Requirement: Hilfe ohne Argumente

Das Programm SHALL beim Aufruf ohne Argumente die vollständige Hilfe anzeigen
und mit Exit-Code 0 beenden.

#### Scenario: Aufruf ohne Argumente

- **WHEN** `soundsdownloader` ohne Argumente gestartet wird
- **THEN** werden Usage, Beschreibung, Optionen und Beispiele auf `stdout` ausgegeben
- **AND** der Prozess endet mit Exit-Code 0

#### Scenario: Hilfe über Option anzeigen

- **WHEN** `soundsdownloader --help` oder `soundsdownloader -h` ausgeführt wird
- **THEN** wird die Hilfe auf `stdout` ausgegeben
- **AND** der Prozess endet mit Exit-Code 0

### Requirement: Suche nach Sendungen

Das Programm SHALL die ARD Audiothek nach Sendungen durchsuchen und
standardmäßig höchstens zehn Treffer ausgeben. Einzelne Folgen sind nicht
Teil der Suche.

#### Scenario: Suche mit Standardlimit

- **WHEN** `soundsdownloader "Tatort"` ohne weitere Optionen ausgeführt wird
- **THEN** werden höchstens zehn Treffer durchnummeriert ausgegeben
- **AND** jeder Treffer nennt Titel sowie vorhandene Angaben zu Herausgeber,
  Folgenzahl und ID
- **AND** der Prozess endet mit Exit-Code 0

#### Scenario: Trefferzahl begrenzen

- **WHEN** die Option `-n ANZAHL` oder `--limit ANZAHL` gesetzt ist
- **THEN** werden höchstens `ANZAHL` Treffer ausgegeben
- **AND** es werden höchstens 100 Kandidaten von der API berücksichtigt

#### Scenario: Ungültiges Limit

- **WHEN** `--limit` kleiner als 1 ist
- **THEN** erscheint eine Fehlermeldung auf `stderr`
- **AND** der Prozess endet mit Exit-Code 2

#### Scenario: Keine Treffer

- **WHEN** die Suche keine passenden Sendungen liefert
- **THEN** erscheint ein Hinweis auf `stdout`, dass keine Podcasts gefunden wurden
- **AND** der Prozess endet mit Exit-Code 0

### Requirement: Titelfilter und unscharfe Treffer

Ohne `--fuzzy` SHALL das Programm nur Treffer anzeigen, deren Titel alle
Suchwörter enthält. Groß-/Kleinschreibung sowie Umlaute und `ß` werden dabei
vereinheitlicht; Füllwörter wie `und`, `and`, `the`, `der`, `die` und `das`
werden ignoriert. Mit `--fuzzy` entfällt der Titelfilter.

#### Scenario: Unscharfe Treffer ausblenden

- **WHEN** die API Treffer liefert, deren Titel nicht alle Suchwörter enthält
- **THEN** werden diese Treffer nicht ausgegeben
- **AND** ein Hinweis nennt die Anzahl der ausgeblendeten Treffer und verweist
  auf `--fuzzy`

#### Scenario: Unscharfe Treffer anzeigen

- **WHEN** `--fuzzy` gesetzt ist
- **THEN** werden die Treffer der API ohne Titelfilter ausgegeben

#### Scenario: Nur unscharfe Treffer vorhanden

- **WHEN** kein Treffer den Titelfilter erfüllt, die API aber unscharfe
  Treffer liefert
- **THEN** erscheint auf `stderr` ein Hinweis auf `--fuzzy`
- **AND** der Prozess endet mit Exit-Code 0

### Requirement: JSON-Ausgabe

Mit `--json` SHALL das Programm die Treffer als JSON-Array auf `stdout`
ausgeben. Hinweise und Fehlermeldungen gehen nach `stderr`.

#### Scenario: Treffer als JSON

- **WHEN** `--json` gesetzt ist
- **THEN** enthält `stdout` ausschließlich das JSON-Array der Treffer mit den
  Feldern `id`, `title`, `episode_count`, `path` und `publisher`
- **AND** Hinweise zu Filtern oder Abos erscheinen auf `stderr`
- **AND** der Prozess endet mit Exit-Code 0

### Requirement: Exklusive Betriebsarten

Die Betriebsarten Suche, `--add`, `--list`, `--remove` und `--download`
SHALL nicht unzulässig kombiniert werden. `-j/--jobs` ist nur zusammen mit
`--download` erlaubt und darf nicht negativ sein.

#### Scenario: Unzulässige Kombination

- **WHEN** ein Suchbegriff mit `--download`, `--list` oder `--remove`
  kombiniert wird oder zwei Betriebsarten gleichzeitig gesetzt sind
- **THEN** erscheint eine Fehlermeldung auf `stderr`
- **AND** der Prozess endet mit Exit-Code 2

#### Scenario: Jobs ohne Download

- **WHEN** `-j/--jobs` ohne `--download` gesetzt ist
- **THEN** erscheint eine Fehlermeldung auf `stderr`
- **AND** der Prozess endet mit Exit-Code 2

### Requirement: Podcasts zur Abo-Liste hinzufügen

Mit `--add [DATEI]` SHALL das Programm die gefundenen Treffer zur Abo-Liste
hinzufügen. Ohne Dateiangabe wird `abo.json` verwendet. Der Suchbegriff muss
vor `--add` stehen. Bereits vorhandene Podcasts werden nicht doppelt
eingetragen; neue Treffer werden trotzdem hinzugefügt.

#### Scenario: Neue Podcasts hinzufügen

- **WHEN** `soundsdownloader "Tatort" --add` ausgeführt wird und keiner der
  Treffer in `abo.json` steht
- **THEN** werden die Treffer an die bestehende Liste angehängt
- **AND** die Anzahl der hinzugefügten Podcasts wird gemeldet
- **AND** die Datei wird atomar geschrieben
- **AND** der Prozess endet mit Exit-Code 0

#### Scenario: Teilweise bereits vorhandene Podcasts

- **WHEN** ein Teil der ausgewählten Treffer bereits in der Abo-Liste steht
- **THEN** werden nur die neuen Treffer hinzugefügt
- **AND** die vorhandenen werden mit Namen als bereits vorhanden gemeldet
- **AND** der Prozess endet mit Exit-Code 0

#### Scenario: Ausschließlich vorhandene Podcasts

- **WHEN** alle ausgewählten Treffer bereits in der Abo-Liste stehen
- **THEN** wird die Datei nicht verändert
- **AND** ein Hinweis nennt die bereits vorhandenen Podcasts
- **AND** der Prozess endet mit Exit-Code 0

#### Scenario: Suchbegriff fehlt

- **WHEN** `--add` ohne Suchbegriff davor verwendet wird
- **THEN** erscheint eine Fehlermeldung auf `stderr`
- **AND** der Prozess endet mit Exit-Code 2

#### Scenario: Ungültige Abo-Datei

- **WHEN** die Abo-Datei kein gültiges JSON oder keine Liste von Objekten enthält
- **THEN** erscheint eine Fehlermeldung auf `stderr`
- **AND** der Prozess endet mit Exit-Code 1

### Requirement: Abo-Liste anzeigen

Mit `--list [DATEI]` SHALL das Programm die Einträge durchnummeriert anzeigen.
Ohne Dateiangabe wird `abo.json` verwendet; `--abo DATEI` hat Vorrang.

#### Scenario: Einträge anzeigen

- **WHEN** `soundsdownloader --list` ausgeführt wird
- **THEN** werden die Einträge ab 1 nummeriert mit Titel sowie vorhandenen
  Angaben zu Herausgeber, Folgenzahl und ID ausgegeben
- **AND** ein Hinweis nennt den Befehl zum Entfernen eines Eintrags
- **AND** der Prozess endet mit Exit-Code 0

#### Scenario: Leere Abo-Liste

- **WHEN** die Abo-Datei nicht existiert oder eine leere Liste enthält
- **THEN** erscheint ein Hinweis, dass die Liste leer ist
- **AND** der Prozess endet mit Exit-Code 0

#### Scenario: Abo-Datei nicht lesbar

- **WHEN** die Abo-Datei nicht gelesen werden kann
- **THEN** erscheint eine Fehlermeldung auf `stderr`
- **AND** der Prozess endet mit Exit-Code 1

### Requirement: Eintrag aus der Abo-Liste entfernen

Mit `--remove NUMMER` SHALL das Programm den gewählten Eintrag erst nach einer
Bestätigung entfernen. `--abo DATEI` legt eine andere Abo-Datei fest.

#### Scenario: Entfernen bestätigen

- **WHEN** `--remove NUMMER` mit einer gültigen Nummer ausgeführt und die
  Rückfrage mit `j`, `ja`, `y` oder `yes` beantwortet wird
- **THEN** wird der Eintrag entfernt
- **AND** die verbleibende Anzahl wird gemeldet
- **AND** die Datei wird atomar geschrieben
- **AND** der Prozess endet mit Exit-Code 0

#### Scenario: Entfernen abbrechen

- **WHEN** die Rückfrage nicht bestätigt wird oder keine Eingabe möglich ist
- **THEN** bleibt die Abo-Liste unverändert
- **AND** der Prozess endet mit Exit-Code 0

#### Scenario: Ungültige Nummer

- **WHEN** die Nummer kleiner als 1 oder größer als die Anzahl der Einträge ist
- **THEN** erscheint eine Fehlermeldung auf `stderr`
- **AND** der Prozess endet mit Exit-Code 2

#### Scenario: Leere Abo-Liste

- **WHEN** die Abo-Liste leer ist
- **THEN** erscheint ein Hinweis, dass nichts zu entfernen ist
- **AND** der Prozess endet mit Exit-Code 0

### Requirement: Exit-Codes

Das Programm SHALL Exit-Code 0 bei Erfolg, 1 bei Laufzeitfehlern und 2 bei
ungültigen Argumenten verwenden.

#### Scenario: Erfolgreicher Lauf

- **WHEN** ein Befehl ohne Fehler abgeschlossen wird
- **THEN** endet der Prozess mit Exit-Code 0
- **AND** übersprungene Folgen oder eine leere Abo-Liste gelten als Erfolg

#### Scenario: Laufzeitfehler

- **WHEN** ein API-, Abo- oder Download-Fehler auftritt
- **THEN** endet der Prozess mit Exit-Code 1

#### Scenario: Ungültige Argumente

- **WHEN** Argumente ungültig sind oder unzulässig kombiniert werden
- **THEN** endet der Prozess mit Exit-Code 2

### Requirement: Versionsanzeige

Mit `--version` SHALL das Programm seine Version auf `stdout` ausgeben und
mit Exit-Code 0 enden. Release-Builds tragen die Version des Git-Tags ohne
führendes `v`.

#### Scenario: Version anzeigen

- **WHEN** `soundsdownloader --version` ausgeführt wird
- **THEN** lautet die Ausgabe `soundsdownloader <Version>`
- **AND** der Prozess endet mit Exit-Code 0

#### Scenario: Release-Build

- **WHEN** ein Build aus dem Tag `v1.2.0` entsteht
- **THEN** meldet `--version` die Version `1.2.0`
