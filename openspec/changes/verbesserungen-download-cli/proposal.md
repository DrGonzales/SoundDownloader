# Verbesserungen an Download und CLI

## Why

Bei der Durchsicht des Programmcodes sind mehrere Verhaltenslücken
aufgefallen: Strg+C beendet Downloads unsauber, die Dateiendung ist immer
`.mp3`, `--add` verwirft neue Treffer, sobald ein Treffer schon vorhanden ist,
die Zusammenfassung vermischt zwei Arten von „übersprungen", und die Version
des Programms ist nicht abfragbar.

## What Changes

- Strg+C bricht den Lauf sauber ab: offene Downloads werden gestoppt,
  `.part`-Dateien entfernt, Exit-Code 130.
- Die Dateiendung richtet sich nach dem `mimeType` der gewählten Audioquelle
  (Standard `.mp3`).
- `--add` fügt neue Treffer hinzu und meldet bereits vorhandene, statt bei
  einem Duplikat nichts zu speichern.
- Die Zusammenfassung weist übersprungene Folgen getrennt nach „vorhanden"
  und „ohne Download" aus.
- Neue Option `--version`; Release-Builds tragen die Version des Tags.

## Impact

- Betroffene Specs: `download`, `cli-interface`
- Betroffener Code: Paket `soundsdl/` (`cli`, `commands`, `download`, `filenames`,
  `models`, `subscriptions`, `version`), `.github/workflows/release.yml`
- Betroffene Doku: `README.md`
- Keine neuen Abhängigkeiten
