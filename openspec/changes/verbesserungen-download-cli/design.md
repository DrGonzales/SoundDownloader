# Design: Verbesserungen an Download und CLI

## Strg+C

`main()` fängt `KeyboardInterrupt` ab, gibt „Abgebrochen." auf `stderr` aus
und liefert 130. Beim Abbruch setzt `download_podcast` ein globales
`CANCEL_EVENT` (`threading.Event`) und beendet den `ThreadPoolExecutor` mit
`shutdown(wait=True, cancel_futures=True)`; noch nicht gestartete Downloads
entfallen. Laufende Downloads prüfen das Event nach jedem gelesenen Block
(`copy_stream`), brechen mit `DownloadCancelled` ab und löschen ihre
`.part`-Datei im `finally` von `download_file`. Ohne das Event würde der
Abbruch warten, bis alle laufenden Downloads fertig sind.

## Dateiendung

`Episode` erhält das Feld `mime_type` der gewählten Quelle. Zuordnung:
`audio/mpeg` → `.mp3`, `audio/mp4`/`audio/x-m4a` → `.m4a`, `audio/aac` →
`.aac`, `audio/ogg` → `.ogg`; alles andere oder fehlend → `.mp3`. Die
bestehende Prüfung „Zieldatei vorhanden" gilt für den so gebildeten Namen.

## --add

`add_subscriptions` fügt nur unbekannte IDs hinzu und liefert zusätzlich die
vorhandenen Treffer. `find_existing_subscriptions` entfällt. Die Ausgabe
nennt hinzugefügte und bereits vorhandene Podcasts; vorhandene werden nicht
erneut aufgelistet, neue schon.

## Zusammenfassung

`DownloadStats` trennt `skipped_existing` und `skipped_unavailable`. Die
Ausgabe lautet z. B. `2 geladen, 5 übersprungen (3 vorhanden, 2 ohne
Download), 0 Fehler`.

## --version

Modulkonstante `__version__ = "0.0.0-dev"` in `soundsdl/version.py`, im
User-Agent verwendet. Der Release-Workflow ersetzt sie bei Tag-Builds per
`sed` durch den Tag ohne `v`.

## Alternativen

- **Version aus `git describe` zur Laufzeit:** funktioniert nicht in
  PyInstaller-Builds ohne Repository.
- **Endung aus der URL ableiten:** URLs enthalten nicht immer eine Endung.
