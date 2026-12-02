# download Specification

## Purpose

Mit `--download` lädt `soundsdownloader` alle veröffentlichten Folgen der
abonnierten Sendungen herunter. Diese Spec beschreibt Quelle, Zielstruktur,
Auswahl der Audiodateien, Parallelität, Fehlerbehandlung und Exit-Codes.

## Requirements

### Requirement: Abo-Liste als Quelle

`--download [DATEI]` SHALL alle Sendungen aus der angegebenen Abo-Liste
verarbeiten. Ohne Dateiangabe wird `abo.json` verwendet.

#### Scenario: Fehlende Abo-Datei

- **WHEN** die angegebene Abo-Datei nicht existiert
- **THEN** erscheint eine Fehlermeldung mit Hinweis auf `--add` auf `stderr`
- **AND** der Prozess endet mit Exit-Code 1

#### Scenario: Leere Abo-Liste

- **WHEN** die Abo-Datei eine leere Liste enthält
- **THEN** erscheint ein Hinweis, dass keine Podcasts vorhanden sind
- **AND** der Prozess endet mit Exit-Code 0

#### Scenario: Doppelte Einträge

- **WHEN** dieselbe Sendungs-ID mehrfach in der Abo-Liste steht
- **THEN** wird die Sendung nur einmal verarbeitet

### Requirement: Folgen einer Sendung laden

Das Programm SHALL alle veröffentlichten Folgen einer Sendung über die
GraphQL-API abrufen. Folgen werden seitenweise geladen, bis keine weitere
Seite mehr vorhanden ist.

#### Scenario: Mehr als eine Seite

- **WHEN** eine Sendung mehr als 100 veröffentlichte Folgen hat
- **THEN** werden die Folgen über alle Seiten hinweg vollständig berücksichtigt

#### Scenario: Sendung nicht gefunden

- **WHEN** die API eine Sendung nicht liefert
- **THEN** erscheint eine Fehlermeldung für diese Sendung auf `stderr`
- **AND** die übrigen Sendungen werden weiterhin verarbeitet

### Requirement: Zielstruktur

Die Folgen SHALL unter `downloads/<Sendungstitel>/` gespeichert werden. Das
Verzeichnis `downloads/` liegt im aktuellen Arbeitsverzeichnis. Dateinamen
enthalten nach Möglichkeit das Veröffentlichungsdatum im Format
`<JJJJ-MM-TT> - <Titel>.<Endung>`. Die Endung richtet sich nach dem
`mimeType` der Audioquelle: `audio/mpeg` → `.mp3`, `audio/mp4` und
`audio/x-m4a` → `.m4a`, `audio/aac` → `.aac`, `audio/ogg` → `.ogg`; fehlt der
`mimeType` oder ist er unbekannt, wird `.mp3` verwendet.

#### Scenario: Folge mit Datum

- **WHEN** eine Folge ein gültiges Veröffentlichungsdatum besitzt
- **THEN** lautet der Dateiname `<JJJJ-MM-TT> - <Titel>.<Endung>`

#### Scenario: Folge ohne Datum

- **WHEN** eine Folge kein gültiges Veröffentlichungsdatum besitzt
- **THEN** lautet der Dateiname `<Titel>.<Endung>`

#### Scenario: Endung nach mimeType

- **WHEN** die gewählte Audioquelle den `mimeType` `audio/mp4` hat
- **THEN** endet der Dateiname auf `.m4a`

#### Scenario: Unbekannter mimeType

- **WHEN** der `mimeType` fehlt oder unbekannt ist
- **THEN** endet der Dateiname auf `.mp3`

#### Scenario: Start aus einem anderen Verzeichnis

- **WHEN** `--download` aus einem Verzeichnis gestartet wird, das nicht dem
  Speicherort des Skripts entspricht
- **THEN** wird `downloads/` in diesem Arbeitsverzeichnis angelegt

#### Scenario: Ungültige Zeichen im Namen

- **WHEN** ein Titel oder Sendungsname Zeichen enthält, die im Dateisystem
  unzulässig sind
- **THEN** werden diese Zeichen durch `_` ersetzt
- **AND** der Name wird auf eine zulässige Länge gekürzt
- **AND** ein leerer Name wird durch `podcast` ersetzt

#### Scenario: Gleicher Dateiname bei mehreren Folgen

- **WHEN** zwei Folgen derselben Sendung denselben Dateinamen ergeben
- **THEN** erhält die spätere Folge ihre ID in eckigen Klammern als Suffix

### Requirement: Vorhandene Folgen überspringen

Das Programm SHALL Folgen überspringen, deren Zieldatei bereits existiert.
Vorhandene Dateien werden nicht überschrieben.

#### Scenario: Erneuter Download-Lauf

- **WHEN** eine Folge bereits vollständig heruntergeladen wurde
- **THEN** wird sie nicht erneut geladen
- **AND** sie zählt als übersprungen

### Requirement: Auswahl der Audiodatei

Pro Folge SHALL genau eine Audioquelle gewählt werden. Eine Quelle mit
`downloadUrl` wird gegenüber `url` bevorzugt. Quellen mit
`allowDownload: false` werden nicht verwendet.

#### Scenario: Download-URL vorhanden

- **WHEN** eine Folge eine `downloadUrl` und eine `url` anbietet
- **THEN** wird `downloadUrl` verwendet

#### Scenario: Download nicht erlaubt

- **WHEN** alle Audioquellen einer Folge `allowDownload: false` haben
- **THEN** wird die Folge übersprungen

#### Scenario: Folge ohne Audioquelle

- **WHEN** eine Folge keine nutzbare Audio-URL besitzt
- **THEN** wird sie übersprungen
- **AND** sie zählt nicht als Fehler

### Requirement: Parallele Downloads

Folgen einer Sendung SHALL parallel geladen werden. Standardmäßig werden
`CPU-Threads / 2` Worker verwendet, mindestens 1 und höchstens 4. `--jobs N`
setzt die Zahl manuell; sie wird ebenfalls auf 4 begrenzt. `-j 0` bedeutet
automatische Wahl. Sendungen werden nacheinander verarbeitet.

#### Scenario: Automatische Worker-Zahl

- **WHEN** `--download` ohne `--jobs` ausgeführt wird
- **THEN** werden `CPU-Threads / 2` Worker verwendet, begrenzt auf 1 bis 4

#### Scenario: Manuelle Worker-Zahl

- **WHEN** `--jobs N` mit `N` größer als 4 gesetzt ist
- **THEN** werden höchstens 4 Folgen gleichzeitig geladen

#### Scenario: Sequenzieller Download

- **WHEN** `--jobs 1` gesetzt ist
- **THEN** werden die Folgen nacheinander geladen

### Requirement: Atomare Downloads und Wiederholungen

Jede Datei SHALL zuerst als `.part`-Datei geschrieben und erst nach
erfolgreichem Abschluss umbenannt werden. Bei einem Fehler wird die
`.part`-Datei entfernt; der Download wird insgesamt bis zu drei Mal versucht.

#### Scenario: Erfolgreicher Download

- **WHEN** eine Folge vollständig geladen wurde
- **THEN** wird die `.part`-Datei in den endgültigen Dateinamen umbenannt

#### Scenario: Fehler beim Download

- **WHEN** ein Download nach allen Versuchen fehlschlägt
- **THEN** wird die `.part`-Datei entfernt
- **AND** die Folge zählt als Fehler
- **AND** der restliche Lauf wird fortgesetzt

### Requirement: Zusammenfassung und Exit-Code

Das Programm SHALL pro Sendung und am Ende des Laufs eine Zusammenfassung mit
heruntergeladenen, übersprungenen und fehlgeschlagenen Folgen ausgeben.
Übersprungene Folgen werden nach „vorhanden" und „ohne Download"
aufgeschlüsselt.

#### Scenario: Alle Downloads erfolgreich

- **WHEN** keine Folge fehlschlägt
- **THEN** endet der Prozess mit Exit-Code 0

#### Scenario: Mindestens ein Fehler

- **WHEN** mindestens eine Folge oder Sendung nicht geladen werden konnte
- **THEN** endet der Prozess mit Exit-Code 1
- **AND** die übrigen Sendungen und Folgen werden weiterhin verarbeitet

#### Scenario: Aufschlüsselung übersprungener Folgen

- **WHEN** Folgen übersprungen wurden, weil die Datei existiert oder keine
  Audioquelle verfügbar ist
- **THEN** nennt die Zusammenfassung beide Anzahlen getrennt

### Requirement: Abbruch durch den Benutzer

Das Programm SHALL bei Strg+C den Lauf beenden, ohne `.part`-Dateien
zurückzulassen, und mit Exit-Code 130 enden.

#### Scenario: Abbruch während des Downloads

- **WHEN** der Benutzer während eines Downloads Strg+C drückt
- **THEN** erscheint ein Hinweis auf `stderr`
- **AND** es bleiben keine `.part`-Dateien zurück
- **AND** der Prozess endet mit Exit-Code 130
