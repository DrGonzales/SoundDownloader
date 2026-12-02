# Trunk-based Release-Pipeline mit versionierten Releases

## Why

Die Pipeline veröffentlicht bei jedem Push auf `main` einen unversionierten
Vorab-Build im beweglichen Release `main-latest`. Nutzer können dadurch keine
feste Version referenzieren, und Releases lassen sich nicht nachvollziehbar
zuordnen. Ein trunk-based Ablauf trennt Prüfen (jeder Commit) von
Veröffentlichen (bewusst gesetzter Versions-Tag).

## What Changes

- Push auf `main` und Pull Requests bauen und testen beide Executables, ohne
  zu veröffentlichen.
- Ein Tag der Form `vMAJOR.MINOR.PATCH` auf `main` löst ein GitHub Release mit
  den Executables und `SHA256SUMS` aus; Release Notes werden automatisch
  generiert.
- Tags mit Suffix (z. B. `v1.2.0-rc.1`) werden als Vorab-Version markiert.
- **BREAKING:** Das bewegliche Release `main-latest` entfällt.
- README beschreibt den Release-Ablauf.

## Impact

- Betroffene Specs: `program-name` (Requirement „Release-Artefakte")
- Betroffene Dateien: `.github/workflows/release.yml`, `README.md`
- Keine Änderung an `soundsdownloader.py`, keine neuen Abhängigkeiten
