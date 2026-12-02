# Design: Trunk-based Releases

## Ausgangslage

`release.yml` läuft bei Push auf `main` (mit Pfadfilter), baut per Matrix für
Linux und Windows und überschreibt Assets des Releases `main-latest`.

## Entscheidung

- **Trigger:** `push` auf `main`, `push` von Tags `v*.*.*`, `pull_request` auf
  `main` und `workflow_dispatch`. Der Pfadfilter entfällt, damit jeder Commit
  geprüft wird.
- **Build-Job:** unverändert (PyInstaller, `--help`-Test, Artefakt-Upload).
- **Release-Job:** läuft nur bei `github.ref_type == 'tag'`. Er erzeugt
  `SHA256SUMS` und veröffentlicht mit `softprops/action-gh-release` unter dem
  Tag-Namen mit `generate_release_notes`. `prerelease` ist gesetzt, wenn der
  Tag-Name `-` enthält.
- **Concurrency:** Gruppe pro Workflow und Ref; Abbruch laufender Läufe nur
  für Nicht-Tags, damit Releases nie abgebrochen werden.
- Das Löschen alter Assets entfällt, da jedes Release einen eigenen Tag hat.

## Alternativen

- **release-please/semantic-release:** automatisiert Versionen aus
  Conventional Commits, erhöht aber Komplexität; für dieses Projekt vorerst
  nicht nötig und später ergänzbar.
- **`main-latest` zusätzlich behalten:** widerspricht dem Ziel eines
  eindeutigen Release-Wegs.

## Auswirkungen

Das Release und der Tag `main-latest` auf GitHub bleiben bestehen, bis sie
manuell gelöscht werden. Neue Builds erscheinen erst nach einem Versions-Tag.
