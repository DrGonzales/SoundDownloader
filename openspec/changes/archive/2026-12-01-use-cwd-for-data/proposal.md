# Ablage von Abo-Liste und Downloads im Arbeitsverzeichnis

## Why

Bisher liegt `abo.json` im aktuellen Arbeitsverzeichnis, `downloads/` dagegen
neben dem Skript bzw. der ausführbaren Datei. Wer das Programm aus einem
anderen Verzeichnis startet, findet die Abo-Liste und die Downloads an zwei
verschiedenen Orten. Das ist schwer nachvollziehbar und widerspricht der
Erwartung, dass alle Laufzeitdaten im aktuellen Ordner liegen.

## What Changes

- `downloads/` wird im aktuellen Arbeitsverzeichnis angelegt statt neben dem
  Skript bzw. der ausführbaren Datei.
- `abo.json` bleibt im aktuellen Arbeitsverzeichnis; beide Datenarten folgen
  damit derselben Regel.
- Die Hilfsfunktion `application_dir()` entfällt, da sie nicht mehr benötigt
  wird.
- README, AGENTS.md und die Download-Spec beschreiben die neue Ablageregel.

## Impact

- Betroffene Specs: `download`, `cli-interface`
- Betroffener Code: `run_downloads()` in `soundsdownloader.py`
- Keine neuen Abhängigkeiten, keine Änderung an CLI-Parametern
