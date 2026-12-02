# AGENTS.md

Anweisungen für KI-Agenten und Mitwirkende in diesem Repository.

## Projektüberblick

`soundsdownloader` ist ein Kommandozeilen-Werkzeug zum Suchen und
Herunterladen von Podcasts aus der **ARD Audiothek**. Es durchsucht die
GraphQL-API, verwaltet eine Abo-Liste (`abo.json`) und lädt alle Folgen der
abonnierten Sendungen nach `downloads/`.

- Einstiegspunkt: `soundsdownloader.py` (schlankes Startskript, Python 3.10+,
  nur Standardbibliothek); die Logik liegt im Paket `soundsdl/`
- Module in `soundsdl/`: `cli` (Argumente, Einstieg), `commands` (Suche, Abo-Anzeige),
  `download`, `api`, `subscriptions`, `search`, `filenames`, `models`, `errors`,
  `config`, `version`
- Tests: `python -m unittest discover -s tests`
- Abo-Liste: `abo.json`
- Download-Ziel: `downloads/` (in `.gitignore`, nicht committen)
- API-Dokumentation: `ard-audiothek-api.md`
- Laufzeitabhängigkeiten: `requirements.txt` (derzeit keine externen Pakete)
- Build-Abhängigkeiten: `requirements-build.txt` (PyInstaller)
- Release-Pipeline: `.github/workflows/release.yml`
- Ausgabe und Dokumentation sind **auf Deutsch**
- Setup und Parameter sind in `README.md` dokumentiert

## Arbeitsweise

- Änderungen bleiben klein und nachvollziehbar; keine ungefragten Umbauten.
- Neue Laufzeitabhängigkeiten sind zu vermeiden. Das Projekt nutzt
  ausschließlich die Python-Standardbibliothek.
- Bestehendes Verhalten beibehalten, sofern die Aufgabe es nicht ausdrücklich
  ändert: parallele Downloads mit `CPU-Threads / 2` (maximal 4), atomare
  Downloads über `.part`-Dateien, Überspringen vorhandener Folgen.
- Dateien werden atomar geschrieben (temporäre Datei + `os.replace`).
- CLI-Ausgaben, Fehlermeldungen und Dokumentation auf Deutsch halten.
- Laufzeitdaten (`abo.json`, `downloads/`) liegen im aktuellen
  Arbeitsverzeichnis. Das funktioniert auch in PyInstaller-Builds.
- `downloads/`, `.venv/`, `__pycache__/`, `build/`, `dist/` und `*.spec` nicht
  committen.

## Commit-Konvention: Conventional Commits

Alle Commits verwenden **Conventional Commits**:

```text
<typ>(<scope>): <kurze Beschreibung>
```

Regeln:

- Typ ist erforderlich, Scope optional.
- Beschreibung im Imperativ, klein geschrieben, ohne Punkt am Ende.
- Erste Zeile maximal ~72 Zeichen.
- Body nach einer Leerzeile für Details und Begründungen.
- Breaking Changes im Footer mit `BREAKING CHANGE: <Beschreibung>`.

Erlaubte Typen:

| Typ        | Verwendung                                      |
|------------|-------------------------------------------------|
| `feat`     | neues Feature                                  |
| `fix`      | Fehlerbehebung                                 |
| `docs`     | nur Dokumentation                              |
| `style`    | Formatierung, keine Verhaltensänderung         |
| `refactor` | Umbau ohne neues Feature oder Bugfix           |
| `perf`     | Performance-Verbesserung                       |
| `test`     | Tests hinzufügen oder ändern                   |
| `build`    | Build-System oder Abhängigkeiten               |
| `ci`       | CI/Konfiguration                               |
| `chore`    | Wartung, keine Produktänderung                 |
| `revert`   | vorherigen Commit rückgängig machen            |

Sinnvolle Scopes: `cli`, `search`, `subs`, `download`, `docs`, `deps`.

Beispiele:

```text
feat(download): parallele Worker auf vier begrenzen
fix(subs): doppelte Abo-Einträge verhindern
docs(readme): Download-Verzeichnis dokumentieren
refactor(cli): Hilfetexte gruppieren
```

## Requirements mit OpenSpec

Anforderungen und Verhaltensänderungen werden mit **OpenSpec** geplant und
dokumentiert. OpenSpec ist in diesem Repository initialisiert:

```text
openspec/
├── config.yaml     # Projektkontext und Regeln
├── specs/          # gültige Anforderungen
└── changes/        # geplante Änderungen
    └── archive/    # abgeschlossene Änderungen
```

### Workflow

1. **Vor** einer Verhaltensänderung eine Änderung vorschlagen:
   `/openspec-propose <kurze-beschreibung>`
   Erzeugt `openspec/changes/<change-name>/` mit Proposal, Specs, Design und
   Tasks.
2. Plan prüfen und bei Bedarf anpassen:
   `/openspec-update-change`
3. Umsetzung entlang der Tasks:
   `/openspec-apply-change`
4. Bei Bedarf Specs übernehmen:
   `/openspec-sync-specs`
5. Nach Abschluss archivieren:
   `/openspec-archive-change`

Nützliche CLI-Befehle (sofern `openspec` installiert ist):

```bash
openspec list                 # offene Änderungen
openspec list --specs         # gültige Specs
openspec validate <change>    # Änderung prüfen
openspec show <change>        # Änderung anzeigen
openspec archive <change>     # Änderung archivieren
```

### Regeln für Specs

- Anforderungen beschreiben **Verhalten**, nicht die Implementierung.
- Jede Anforderung enthält mindestens ein Szenario mit `WHEN`/`THEN`.
- Struktur-Überschriften und `SHALL`/`MUST` bleiben auf Englisch; der
  Fließtext ist Deutsch.
- Änderungen an bestehenden Specs als Delta im Change-Ordner formulieren,
  nicht direkt in `openspec/specs/` editieren.
- Kein Code für ein neues Feature, bevor die zugehörige OpenSpec-Änderung
  vorgeschlagen und abgestimmt ist. Kleine Bugfixes und reine
  Dokumentationskorrekturen sind davon ausgenommen.

## Definition of Done

- Verhalten getestet (mindestens manuell über die CLI).
- Bei Änderungen am Einstiegspunkt: PyInstaller-Build und `--help` der
  erzeugten Executable geprüft.
- `README.md` bei sichtbaren Änderungen aktualisiert.
- OpenSpec-Change vollständig und `openspec validate <change>` erfolgreich.
- Commit entspricht Conventional Commits.
- Keine generierten Dateien, Downloads oder virtuellen Umgebungen im Commit.
