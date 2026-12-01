## ADDED Requirements

### Requirement: Datenablage im Arbeitsverzeichnis

`soundsdownloader` SHALL die Abo-Liste und das Download-Verzeichnis relativ
zum aktuellen Arbeitsverzeichnis auflösen. Ohne Dateiangabe wird `abo.json`
im aktuellen Arbeitsverzeichnis gelesen bzw. angelegt; `downloads/` wird dort
erzeugt. Dies gilt auch für PyInstaller-Builds.

#### Scenario: Start aus einem anderen Verzeichnis

- **WHEN** das Programm aus einem Verzeichnis gestartet wird
- **THEN** bezieht sich `abo.json` auf dieses Verzeichnis
- **AND** `downloads/` wird in diesem Verzeichnis angelegt
