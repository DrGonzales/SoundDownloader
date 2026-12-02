## MODIFIED Requirements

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

## ADDED Requirements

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
