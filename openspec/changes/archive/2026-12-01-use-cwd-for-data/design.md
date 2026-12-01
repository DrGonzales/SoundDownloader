# Design: Ablage im Arbeitsverzeichnis

## Ausgangslage

`run_downloads()` setzt den Zielordner bisher auf
`application_dir() / "downloads"`. `application_dir()` liefert das Verzeichnis
des Skripts bzw. bei PyInstaller-Builds das Verzeichnis von
`sys.executable`. Die Abo-Liste wird dagegen bereits über den relativen Pfad
`abo.json` aus dem aktuellen Arbeitsverzeichnis gelesen.

## Entscheidung

Der Zielordner wird als relativer Pfad `Path("downloads")` aufgelöst. Damit
folgt er dem aktuellen Arbeitsverzeichnis, genau wie `abo.json` und
benutzerdefinierte Dateipfade. Das Verhalten ist bei Python-Start und bei
PyInstaller-Builds identisch.

## Alternativen

- **Ablage neben dem Skript beibehalten:** erfordert weiterhin zwei Orte und
  `application_dir()`; widerspricht der Anforderung.
- **Ablage neben der Abo-Datei:** würde bei `--download /pfad/abo.json` den
  Download-Ordner an die Abo-Datei binden. Das ändert das Verhalten für
  explizite Dateipfade und ist nicht gewünscht.

## Auswirkungen

`application_dir()` wird entfernt. Die Erzeugung des Ordners erfolgt
weiterhin über `mkdir(parents=True, exist_ok=True)`, jetzt relativ zum
Arbeitsverzeichnis.
