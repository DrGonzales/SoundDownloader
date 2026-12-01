# podi

`podi` ist ein kleines Kommandozeilen-Werkzeug zum Suchen und Herunterladen
von Podcasts aus der **ARD Audiothek**.

Es kann Sendungen suchen, eine Abo-Liste (`abo.json`) pflegen und alle Folgen
der abonnierten Podcasts automatisch nach `downloads/` herunterladen.
Bereits vorhandene Dateien werden übersprungen, sodass ein erneuter Aufruf
quasi einem Abo-Update entspricht.

## Funktionen

- Podcasts in der ARD Audiothek suchen
- Treffer in einer Abo-Liste (`abo.json`) speichern
- Doppelte Abo-Einträge werden erkannt und mit Hinweis abgelehnt
- Abo-Liste durchnummeriert anzeigen
- Einträge nach Rückfrage aus der Abo-Liste entfernen
- Alle Folgen der abonnierten Sendungen herunterladen
- Vorhandene Folgen überspringen (inkrementelles Update)
- Parallele Downloads: `CPU-Threads / 2`, maximal 4
- Automatische Wiederholversuche bei temporären Netzwerkfehlern
- Atomare Downloads über `.part`-Dateien (keine halben MP3s)
- Dateisystemtaugliche Dateinamen mit Veröffentlichungsdatum
- Keine externen Python-Pakete nötig (nur Standardbibliothek)

## Installation

### Voraussetzungen

- Linux/macOS (getestet unter Linux)
- Python 3.10 oder neuer
- Internetzugang zur ARD-Audiothek-API

### Schritte

```bash
cd /home/anthes/media/podi

# Virtuelle Umgebung anlegen (falls noch nicht vorhanden)
python3 -m venv .venv

# Skripte ausführbar machen
chmod +x podi podsearch.py

# Test
./podi
```

Es müssen **keine Pakete installiert werden** – `podsearch.py` verwendet
ausschließlich die Python-Standardbibliothek.

### Optional: `podi` überall verfügbar machen

Alias in `~/.zshrc` (oder `~/.bashrc`) ergänzen:

```bash
echo "alias podi='/home/anthes/media/podi/podi'" >> ~/.zshrc
source ~/.zshrc
```

Danach reicht von überall:

```bash
podi download
```

Alternativ einen Symlink nach `~/.local/bin` anlegen:

```bash
ln -s /home/anthes/media/podi/podi ~/.local/bin/podi
```

## Hilfe

```bash
./podi           # vollständige Hilfe (auch ohne Parameter)
./podi --help    # vollständige, nach Themen gruppierte Hilfe
```

Ohne Parameter startet `podi` direkt mit der vollständigen Hilfe. Das
Argument `--help` ist damit optional.

## Schnellstart

```bash
# 1. Podcast suchen
./podi "Tatort"

# 2. Treffer zur Abo-Liste hinzufügen
./podi add "Tatort"

# 3. Alle abonnierten Podcasts herunterladen
./podi download
```

Die Dateien landen unter:

```text
downloads/<Sendungstitel>/<YYYY-MM-DD> - <Folgentitel>.mp3
```

## Benutzung

### Suchen

```bash
./podi "Kalk & Welk"
./podi "Krimi" -n 20
./podi "Tatort" --json
./podi "Tatort" --fuzzy
```

Die API sucht unscharf. Standardmäßig werden nur Treffer angezeigt, deren
Titel alle Suchwörter enthält. Mit `--fuzzy` werden auch unscharfe Treffer
angezeigt.

### Abo-Liste pflegen

```bash
# Treffer zu abo.json hinzufügen
./podi add "Kein Mucks"

# Andere Abo-Datei verwenden
./podi add "Kein Mucks" meine_abos.json
```

Bereits vorhandene Podcasts werden anhand ihrer ID erkannt. Ist ein Podcast
schon in der Abo-Liste, wird die Datei nicht verändert: `podi` gibt einen
Hinweis aus und beendet den Aufruf, ohne den Eintrag doppelt anzulegen.

### Abo-Liste anzeigen

```bash
# Standard: abo.json, durchnummeriert
./podi list

# Andere Abo-Datei
./podi list meine_abos.json
```

Die Ausgabe enthält pro Zeile die Nummer, den Titel sowie – falls vorhanden –
Herausgeber, Folgenzahl und ID:

```text
Abo-Liste abo.json: 3 Eintraege
 1. Auf der Spur - ARD Ermittlerkrimis  (ARD, 152 Folgen, id 94582432)
 2. Kalk & Welk  (ARD, 126 Folgen, id 10777871)
 3. Wischmeyers Stundenhotel  (Bremen Zwei, 88 Folgen, id 59505860)

Eintrag entfernen: podi remove NUMMER
```

### Eintrag entfernen

```bash
# Eintrag Nummer 3 aus abo.json entfernen
./podi remove 3

# Andere Abo-Datei
./podi remove 3 meine_abos.json
```

Vor dem Entfernen zeigt `podi` den Eintrag an und fragt nach:

```text
Eintrag 3: Wischmeyers Stundenhotel
Wirklich entfernen? [j/N]
```

Erst bei `j`, `ja`, `y` oder `yes` wird die Datei geändert. Jede andere
Eingabe bricht ab, ohne etwas zu verändern.

### Herunterladen

```bash
# Standard: abo.json -> downloads/
./podi download

# Andere Abo-Datei
./podi download meine_abos.json

# Anzahl paralleler Downloads explizit setzen (wird auf 4 begrenzt)
./podi download -j 4
```

`podi download` entspricht direkt:

```bash
.venv/bin/python podsearch.py --download
```

### Alle Optionen von `podi`

```text
$ podi --help

usage: podi [SUCHBEGRIFF] [OPTIONEN]
       podi --download [DATEI] [OPTIONEN]
       podi --list [DATEI]
       podi --remove NUMMER [--abo DATEI]

Podcasts aus der ARD Audiothek suchen, merken und herunterladen.

podi durchsucht die ARD Audiothek, verwaltet eine Abo-Liste
(Standard: abo.json) und lädt alle Folgen der abonnierten
Sendungen nach downloads/.

Suchen:
  SUCHBEGRIFF                 Suchbegriff, z. B. "Tatort" oder "Kein Mucks".
                              Entfällt bei --download, --list und --remove.
  -n ANZAHL, --limit ANZAHL   maximale Trefferzahl (Standard: 10).
  --fuzzy                     auch unscharfe Treffer der API anzeigen.
  --json                      Treffer als JSON ausgeben.

Abo-Liste:
  --add [DATEI]               Suchtreffer zur Abo-Liste hinzufügen. Der
                              Suchbegriff muss davor stehen (Standard:
                              abo.json).
  -l [DATEI], --list [DATEI]  Abo-Liste durchnummeriert anzeigen (Standard:
                              abo.json).
  -r NUMMER, --remove NUMMER  Eintrag mit NUMMER nach Rückfrage entfernen.
  --abo DATEI                 Abo-Datei für --list und --remove (Standard:
                              abo.json).

Download:
  --download [DATEI]          alle Folgen der Abo-Liste nach downloads/
                              herunterladen (Standard: abo.json).
  -j N, --jobs N              parallele Downloads; Standard: CPU-Threads/2,
                              maximal 4.

Allgemein:
  -h, --help                  diese Hilfe anzeigen und beenden.

Beispiele:
  podi "Tatort"              Podcasts suchen
  podi add "Tatort"          Treffer zur Abo-Liste hinzufügen
  podi list                  Abo-Liste nummeriert anzeigen
  podi remove 3              Eintrag 3 nach Rückfrage entfernen
  podi download              alle Abos herunterladen
  podi download -j 4         mit maximal 4 parallelen Downloads

Hinweis:
  "podi" ist ein Wrapper um podsearch.py. Die Optionen sind
  identisch; die Kurzbefehle add, list, remove und download
  werden intern in die passenden Optionen umgewandelt.
  Ohne Parameter wird diese Hilfe angezeigt.
```

## Wie es funktioniert

### 1. Suche

`podsearch.py` fragt die GraphQL-API unter
`https://api.ardaudiothek.de/graphql` ab. Gesucht wird nach Sendungen
(`ProgramSets`), nicht nach einzelnen Folgen.

Die API liefert auch unscharfe Treffer. Deshalb prüft `podi` zusätzlich, ob
alle Suchwörter im Titel vorkommen. Umlaute und `ß` werden dabei
normalisiert, Füllwörter wie `und`, `der` oder `die` ignoriert.

### 2. Abo-Liste

Die Abo-Liste ist eine JSON-Datei mit einem Objekt pro Podcast:

```json
[
  {
    "id": "94582432",
    "title": "Auf der Spur - ARD Ermittlerkrimis",
    "episode_count": 152,
    "path": "/sendung/auf-der-spur-ard-ermittlerkrimis/urn:ard:show:1b3dd6076b453726/",
    "publisher": "ARD"
  }
]
```

Beim Hinzufügen wird die Datei atomar geschrieben (temporäre Datei +
`os.replace`), damit sie bei einem Abbruch nicht beschädigt wird.

### 3. Folgen laden

Für jede Sendung werden die Folgen seitenweise über die GraphQL-API geladen
(100 Folgen pro Seite, inklusive Pagination). Verwendet wird bevorzugt
`downloadUrl`, sonst `url`. Folgen mit `allowDownload: false` werden
übersprungen.

### 4. Dateien speichern

- Zielordner: `downloads/<Sendungstitel>/`
- Dateiname: `YYYY-MM-DD - <Folgentitel>.mp3`
- Ungültige Zeichen werden ersetzt, der Name wird auf 120 Zeichen gekürzt.
- Existiert die Zieldatei bereits, wird die Folge übersprungen.

### 5. Parallele Downloads

Downloads sind I/O-lastig, deshalb verwendet `podi` Threads
(`ThreadPoolExecutor`), keine Prozesse.

Die Anzahl der Worker berechnet sich so:

```text
max(1, min(CPU-Threads / 2, 4))
```

Beispiele:

| CPU-Threads | parallele Downloads |
|------------:|--------------------:|
| 1           | 1                   |
| 2           | 1                   |
| 4           | 2                   |
| 8           | 4                   |
| 16          | 4                   |

Mit `-j/--jobs` kann die Zahl manuell gesetzt werden, wird aber ebenfalls auf
maximal 4 begrenzt.

### 6. Fehlerbehandlung

- Netzwerk- und HTTP-Fehler werden bis zu 3-mal mit steigender Wartezeit
  wiederholt.
- Downloads werden zuerst als `.part`-Datei geschrieben und erst nach
  erfolgreichem Abschluss umbenannt.
- Bei einem Fehler wird die `.part`-Datei entfernt.
- Ein fehlgeschlagener Download bricht den restlichen Lauf nicht ab.
- Der Exit-Code ist `1`, wenn mindestens ein Download fehlgeschlagen ist.

## Projektstruktur

```text
podi/
├── podi              # Shell-Wrapper für kurze Aufrufe
├── podsearch.py      # Hauptprogramm (Suche, Abo-Liste, Download)
├── abo.json          # Abo-Liste
├── downloads/        # Standard-Zielordner für heruntergeladene Folgen
├── README.md
├── audio.py          # älteres Experiment, wird nicht benötigt
├── pa.py             # älterer RSS-Downloader, wird nicht benötigt
└── podi.py           # ältere erste Version, wird nicht benötigt
```

Der Wrapper `podi` wechselt automatisch in den Projektordner. Dadurch landen
Downloads unabhängig vom aktuellen Arbeitsverzeichnis immer in
`/home/anthes/media/podi/downloads`.

## Problembehandlung

**Keine Treffer gefunden**

Die ARD-API sucht unscharf, `podi` filtert standardmäßig aber streng nach
Titel. Mit `--fuzzy` werden alle API-Treffer angezeigt:

```bash
./podi "Suchbegriff" --fuzzy
```

**API nicht erreichbar**

`podi` versucht es automatisch bis zu 3-mal. Bei anhaltenden Problemen
Internetzugang und Erreichbarkeit von `api.ardaudiothek.de` prüfen.

**Download fehlgeschlagen**

Einfach erneut ausführen:

```bash
./podi download
```

Bereits vollständig geladene Folgen werden übersprungen, nur fehlende oder
unvollständige Dateien werden erneut geladen.

**Zu viele oder zu wenige parallele Downloads**

```bash
./podi download -j 1   # langsam / schonend
./podi download -j 4   # maximal parallel
```

## Hinweis

`podi` lädt ausschließlich Inhalte, die die ARD Audiothek über ihre API zum
Download anbietet. Bitte die jeweiligen Nutzungsbedingungen beachten.
