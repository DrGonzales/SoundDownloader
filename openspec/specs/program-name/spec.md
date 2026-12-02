# program-name Specification

## Purpose

Der Name `soundsdownloader` wird in CLI, Dokumentation, Release-Pipeline und
Specs einheitlich verwendet.

## Requirements

### Requirement: Einheitlicher Programmname

Das Programm SHALL in der CLI-Hilfe, der Dokumentation, der Release-Pipeline
und den OpenSpec-Specs als `soundsdownloader` bezeichnet werden.

#### Scenario: Hilfe anzeigen

- **WHEN** `soundsdownloader --help` ausgeführt wird
- **THEN** verwendet die Usage-Zeile `soundsdownloader`
- **AND** alle Beispiele in der Hilfe verwenden `soundsdownloader`

#### Scenario: Dokumentation prüfen

- **WHEN** die Projektdokumentation den Programmnamen nennt
- **THEN** wird `soundsdownloader` verwendet
- **AND** der frühere Programmname kommt nicht mehr vor

### Requirement: Release-Artefakte

Die Release-Pipeline SHALL ausführbare Dateien mit den Namen
`soundsdownloader-linux-x86_64` und `soundsdownloader-windows-x86_64.exe`
sowie eine Prüfsummendatei `SHA256SUMS` als versioniertes Release
veröffentlichen. Die Veröffentlichung MUST durch einen Tag der Form
`vMAJOR.MINOR.PATCH` ausgelöst werden.

#### Scenario: Build von main

- **WHEN** ein Commit auf `main` gepusht oder ein Pull Request geöffnet wird
- **THEN** baut und testet die Pipeline beide ausführbaren Dateien
- **AND** veröffentlicht kein Release

#### Scenario: Versions-Tag

- **WHEN** ein Tag `vMAJOR.MINOR.PATCH` gepusht wird
- **THEN** baut die Pipeline beide ausführbaren Dateien
- **AND** veröffentlicht sie zusammen mit `SHA256SUMS` in einem Release mit dem Namen des Tags
- **AND** die Release Notes werden automatisch erzeugt

#### Scenario: Vorab-Version

- **WHEN** ein Tag mit Suffix wie `v1.2.0-rc.1` gepusht wird
- **THEN** wird das Release als Vorab-Version markiert
