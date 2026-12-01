## MODIFIED Requirements

### Requirement: Zielstruktur

Die Folgen SHALL unter `downloads/<Sendungstitel>/` gespeichert werden. Das
Verzeichnis `downloads/` liegt im aktuellen Arbeitsverzeichnis. Dateinamen
enthalten nach Möglichkeit das Veröffentlichungsdatum im Format
`<JJJJ-MM-TT> - <Titel>.mp3`.

#### Scenario: Folge mit Datum

- **WHEN** eine Folge ein gültiges Veröffentlichungsdatum besitzt
- **THEN** lautet der Dateiname `<JJJJ-MM-TT> - <Titel>.mp3`

#### Scenario: Folge ohne Datum

- **WHEN** eine Folge kein gültiges Veröffentlichungsdatum besitzt
- **THEN** lautet der Dateiname `<Titel>.mp3`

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
