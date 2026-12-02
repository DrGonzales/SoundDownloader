## MODIFIED Requirements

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

## ADDED Requirements

### Requirement: Abbruch durch den Benutzer

Das Programm SHALL bei Strg+C den Lauf beenden, ohne `.part`-Dateien
zurückzulassen, und mit Exit-Code 130 enden.

#### Scenario: Abbruch während des Downloads

- **WHEN** der Benutzer während eines Downloads Strg+C drückt
- **THEN** erscheint ein Hinweis auf `stderr`
- **AND** es bleiben keine `.part`-Dateien zurück
- **AND** der Prozess endet mit Exit-Code 130
