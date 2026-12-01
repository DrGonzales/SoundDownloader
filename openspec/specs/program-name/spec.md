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
veröffentlichen.

#### Scenario: Build von main

- **WHEN** ein Commit auf `main` gepusht wird
- **THEN** baut die Pipeline beide ausführbaren Dateien
- **AND** veröffentlicht sie im Release `main-latest`
