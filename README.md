# soundsdownloader

`soundsdownloader` ist ein Kommandozeilen-Werkzeug zum Suchen und
Herunterladen von Podcasts aus der **ARD Audiothek**.

## 1. Was macht das Tool?

`soundsdownloader` verbindet drei Aufgaben:

1. **Suchen:** Sendungen in der ARD Audiothek über die offizielle GraphQL-API
   finden.
2. **Merken:** Ausgewählte Sendungen in einer Abo-Liste (`abo.json`) speichern,
   anzeigen und wieder entfernen.
3. **Herunterladen:** Alle Folgen der abonnierten Sendungen automatisch nach
   `downloads/` laden.

Der Download ist inkrementell: Bereits vorhandene Folgen werden übersprungen.
Ein erneuter Aufruf entspricht damit einem Abo-Update und lädt nur neue oder
fehlende Folgen.

Weitere Eigenschaften:

- Parallele Downloads mit `CPU-Threads / 2` Workern, maximal 4
- Automatische Wiederholversuche bei temporären Netzwerkfehlern
- Atomare Downloads über `.part`-Dateien (keine halben MP3s)
- Doppelte Abo-Einträge werden anhand der Podcast-ID erkannt und abgelehnt
- Dateisystemtaugliche Dateinamen mit Veröffentlichungsdatum
- Keine externen Python-Pakete nötig (nur Standardbibliothek)

Die heruntergeladenen Dateien landen unter:

```text
downloads/<Sendungstitel>/<YYYY-MM-DD> - <Folgentitel>.<Endung>
```

`soundsdownloader` lädt ausschließlich Inhalte, die die ARD Audiothek über
ihre API zum Download anbietet. Bitte die jeweiligen Nutzungsbedingungen
beachten.

## 2. Wie arbeitet das Tool?

Das Programm wird direkt über das Python-Skript gestartet (alternativ
`python -m soundsdl`):

```bash
python soundsdownloader.py [SUCHBEGRIFF] [OPTIONEN]
```

Ohne Argumente zeigt `soundsdownloader` die vollständige Hilfe an:

```bash
python soundsdownloader.py --help
```

### 2.1 Parameter

| Parameter | Bedeutung |
|---|---|
| `SUCHBEGRIFF` | Suchbegriff, z. B. `"Tatort"` oder `"Kein Mucks"`. Entfällt bei `--download`, `--list` und `--remove`. |
| `-n ANZAHL`, `--limit ANZAHL` | Maximale Anzahl angezeigter Treffer. Standard: `10`, Minimum: `1`. |
| `--fuzzy` | Auch unscharfe Treffer der API anzeigen. Ohne diese Option werden nur Treffer ausgegeben, deren Titel alle Suchwörter enthält. |
| `--json` | Treffer als JSON-Array auf `stdout` ausgeben. Hinweise und Fehler gehen nach `stderr`. |
| `--add [DATEI]` | Suchtreffer zur Abo-Liste hinzufügen. Der Suchbegriff muss davor stehen. Standarddatei: `abo.json`. |
| `-l [DATEI]`, `--list [DATEI]` | Abo-Liste durchnummeriert anzeigen. Standarddatei: `abo.json`. |
| `-r NUMMER`, `--remove NUMMER` | Eintrag mit dieser Nummer nach Rückfrage entfernen. |
| `--abo DATEI` | Abo-Datei für `--list` und `--remove`. Standard: `abo.json`. |
| `--download [DATEI]` | Alle Folgen der Abo-Liste nach `downloads/` herunterladen. Standarddatei: `abo.json`. |
| `-j N`, `--jobs N` | Anzahl paralleler Downloads. Standard: `CPU-Threads / 2`, maximal 4. `0` bedeutet automatisch. |
| `--version` | Version anzeigen und beenden. |
| `-h`, `--help` | Hilfe anzeigen und beenden. |

Nicht alle Optionen lassen sich kombinieren:

- `--download` ist nicht mit einem Suchbegriff, `--add` oder `--json` kombinierbar.
- `--list` und `--remove` sind nicht mit einem Suchbegriff, `--add`, `--download`, `--json` oder `--fuzzy` kombinierbar.
- `-j/--jobs` ist nur zusammen mit `--download` erlaubt.

Beispiele:

```bash
# Suchen
python soundsdownloader.py "Tatort"
python soundsdownloader.py "Krimi" -n 20
python soundsdownloader.py "Tatort" --fuzzy
python soundsdownloader.py "Tatort" --json

# Abo-Liste pflegen
python soundsdownloader.py "Tatort" --add
python soundsdownloader.py "Tatort" --add meine_abos.json
python soundsdownloader.py --list
python soundsdownloader.py --list meine_abos.json
python soundsdownloader.py --remove 3
python soundsdownloader.py --remove 3 --abo meine_abos.json

# Herunterladen
python soundsdownloader.py --download
python soundsdownloader.py --download meine_abos.json
python soundsdownloader.py --download -j 4
```

### 2.2 Suche

`soundsdownloader` fragt die GraphQL-API unter
`https://api.ardaudiothek.de/graphql` ab. Gesucht wird nach Sendungen
(`ProgramSets`), nicht nach einzelnen Folgen.

Die API sucht unscharf und liefert deshalb auch Sendungen, deren Titel nicht
zum Suchbegriff passt. Standardmäßig filtert `soundsdownloader` die
Antworten:

- Groß-/Kleinschreibung wird ignoriert.
- Umlaute und `ß` werden vereinheitlicht (`ä` → `ae`, `ö` → `oe`, `ü` → `ue`,
  `ß` → `ss`).
- Füllwörter wie `und`, `der`, `die`, `das`, `and` und `the` werden ignoriert.
- Ein Treffer wird nur angezeigt, wenn **alle** übrigen Suchwörter im Titel
  vorkommen.

Da durch diese Prüfung Treffer wegfallen können, holt `soundsdownloader`
intern mehr Kandidaten von der API als am Ende angezeigt werden (höchstens
100). Gibt es keine passenden Treffer, aber unscharfe API-Ergebnisse,
erscheint ein Hinweis auf `--fuzzy`.

API-Aufrufe werden bei temporären Netzwerkfehlern (Timeouts, `408`, `425`,
`429` und `5xx`) bis zu dreimal mit steigender Wartezeit wiederholt.

### 2.3 Abo-Liste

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

Beim Hinzufügen mit `--add`:

- Die Treffer werden an die bestehende Liste angehängt.
- Bereits vorhandene Podcasts werden anhand ihrer `id` erkannt.
- Neue Treffer werden hinzugefügt; bereits vorhandene werden nicht doppelt
  eingetragen und mit Namen als vorhanden gemeldet. Sind alle Treffer schon
  vorhanden, bleibt die Datei unverändert.
- Die Datei wird atomar geschrieben (temporäre Datei + `os.replace`), damit sie
  bei einem Abbruch nicht beschädigt wird.

`--list` zeigt die Einträge durchnummeriert mit Titel, Herausgeber,
Folgenzahl und ID an. Mit dieser Nummer kann der Eintrag über `--remove`
entfernt werden. Vor dem Entfernen fragt `soundsdownloader` nach; nur `j`,
`ja`, `y` oder `yes` bestätigen den Vorgang.

`--abo DATEI` legt bei `--list` und `--remove` eine andere Abo-Datei fest.
Bei `--download` wird die Datei direkt als Argument übergeben.

### 2.4 Download

Für jede Sendung lädt `soundsdownloader` die Folgen seitenweise über die
GraphQL-API (100 Folgen pro Seite, inklusive Pagination).

- Es werden nur veröffentlichte Folgen berücksichtigt.
- Folgen mit `allowDownload: false` werden übersprungen.
- Bevorzugt wird `downloadUrl`, sonst `url`.
- Der Zielordner ist `downloads/<Sendungstitel>/` im aktuellen
  Arbeitsverzeichnis. Das gilt auch für die fertigen Builds.
- Der Dateiname lautet `YYYY-MM-DD - <Folgentitel>.<Endung>`; ohne Datum
  entfällt das Datum. Die Endung folgt dem `mimeType` der Audioquelle
  (`.mp3`, `.m4a`, `.aac`, `.ogg`; Standard `.mp3`). Ungültige Zeichen werden
  ersetzt, der Titel wird auf 120 Zeichen gekürzt. Ergeben zwei Folgen denselben
  Namen, erhält die spätere ihre ID als Suffix (`... [ID].mp3`).
- Existiert die Zieldatei bereits, wird die Folge übersprungen. Die
  Zusammenfassung trennt „vorhanden" und „ohne Download".
- Mehrfach in der Abo-Liste stehende Podcast-IDs werden nur einmal geladen.

Downloads laufen parallel. Die Standardzahl berechnet sich so:

```text
max(1, min(CPU-Threads / 2, 4))
```

| CPU-Threads | parallele Downloads |
|------------:|--------------------:|
| 1           | 1                   |
| 2           | 1                   |
| 4           | 2                   |
| 8           | 4                   |
| 16          | 4                   |

Mit `-j/--jobs` lässt sich die Zahl manuell setzen; sie wird ebenfalls auf
maximal 4 begrenzt.

Jeder Download wird zuerst als `.part`-Datei geschrieben und erst nach
erfolgreichem Abschluss umbenannt. Bei einem Fehler wird die `.part`-Datei
entfernt und der Download bis zu dreimal wiederholt; dauerhafte Fehler wie
HTTP 404 werden nicht wiederholt. Ein fehlgeschlagener Download bricht den
restlichen Lauf nicht ab. Mit Strg+C lässt sich der Lauf sauber abbrechen
(Exit-Code `130`, keine `.part`-Dateien).

### 2.5 Exit-Codes

| Code | Bedeutung |
|-----:|-----------|
| `0`  | Erfolg, ggf. mit übersprungenen Folgen |
| `1`  | API-, Abo- oder Download-Fehler |
| `2`  | Ungültige Argumente, z. B. `--limit 0` oder eine ungültige Eintragsnummer |
| `130` | Durch Strg+C abgebrochen |

### 2.6 Tests

```bash
python -m unittest discover -s tests
```

Die Tests nutzen nur die Standardbibliothek und benötigen kein Netzwerk.

Der Code ist im Paket `soundsdl/` nach Aufgaben getrennt; `soundsdownloader.py`
ist nur das Startskript:

| Modul | Aufgabe |
|---|---|
| `cli.py` | Argumente, Optionsprüfung, `main()` |
| `commands.py` | Suche, Abo-Liste anzeigen und bearbeiten |
| `download.py` | paralleler, atomarer, abbrechbarer Download |
| `api.py` | GraphQL-Zugriff und Abruf der Folgen |
| `subscriptions.py` | Abo-Datei lesen und schreiben |
| `search.py` | Titelfilter für unscharfe Treffer |
| `filenames.py` | Dateinamen und Endungen |
| `models.py` | `Podcast`, `Episode`, `DownloadStats` |
| `errors.py`, `config.py`, `version.py` | Ausnahmen, Konstanten, Version |

### 2.7 Releases

Neben dem Start über Python stehen unter
[GitHub Releases](https://github.com/DrGonzales/SoundDownloader/releases)
fertige, versionierte Builds für Linux und Windows zum Download bereit
(Releases `vMAJOR.MINOR.PATCH`). Welche Dateien enthalten sind und wie sie
gestartet werden, beschreibt Abschnitt 3.

## 3. Projekt nach dem Auschecken aufsetzen

### Voraussetzungen

- Git
- Python 3.10 oder neuer
- Internetzugang zur ARD-Audiothek-API

Es werden **keine externen Python-Pakete** benötigt; `requirements.txt`
enthält deshalb keine Pakete, nur Hinweise. `pip install -r requirements.txt`
ist trotzdem Teil des Standard-Setups.

### Fertige Builds herunterladen

Für Linux und Windows werden die ausführbaren Dateien automatisch in GitHub
Actions gebaut und als versioniertes Release (z. B. `v1.2.0`)
unter [GitHub Releases](https://github.com/DrGonzales/SoundDownloader/releases)
bereitgestellt:

- `soundsdownloader-linux-x86_64` (Linux, x86_64)
- `soundsdownloader-windows-x86_64.exe` (Windows, x86_64)
- `SHA256SUMS` (Prüfsummen)

Ein Release entsteht, wenn auf `main` ein Tag der Form `vX.Y.Z` gepusht wird
(Trunk-based: `main` ist immer releasefähig; Tags mit Suffix wie `-rc.1`
werden als Vorab-Version markiert). Pushes und Pull Requests auf `main`
bauen und testen nur, ohne zu veröffentlichen. Für die Ausführung ist keine Python-Installation nötig.

Unter Linux:

```bash
chmod +x soundsdownloader-linux-x86_64
./soundsdownloader-linux-x86_64 --help
```

Unter Windows in einer Konsole:

```powershell
.\soundsdownloader-windows-x86_64.exe --help
```

`abo.json` und `downloads/` beziehen sich auf das aktuelle
Arbeitsverzeichnis. Am einfachsten die Executable in einen eigenen Ordner
legen und dort starten. Die Dateien sind nicht signiert; Windows SmartScreen
kann deshalb warnen.

### Klonen und virtuelle Umgebung anlegen

```bash
git clone https://github.com/DrGonzales/SoundDownloader.git
cd SoundDownloader

python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt
```

Unter Windows:

```powershell
py -m venv .venv
.venv\Scripts\activate

python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Installation prüfen

```bash
python soundsdownloader.py --help
python soundsdownloader.py "Tatort" -n 5
```

Der zweite Befehl fragt die ARD-Audiothek ab und zeigt bis zu fünf Treffer.

### Erste Schritte

```bash
# Podcast suchen
python soundsdownloader.py "Tatort"

# Treffer zur Abo-Liste hinzufügen
python soundsdownloader.py "Tatort" --add

# Abo-Liste anzeigen
python soundsdownloader.py --list

# Alle abonnierten Sendungen herunterladen
python soundsdownloader.py --download
```

Die Downloads landen im aktuellen Arbeitsverzeichnis unter `downloads/`.
Dieses Verzeichnis wird von Git ignoriert.

### Release-Build lokal erstellen

Die Pipeline nutzt PyInstaller. Lokal lässt sich derselbe Build erzeugen:

```bash
source .venv/bin/activate
pip install -r requirements-build.txt

pyinstaller --clean --noconfirm --onefile --name soundsdownloader soundsdownloader.py
```

Das Ergebnis liegt unter `dist/soundsdownloader` (Linux) bzw.
`dist\soundsdownloader.exe` (Windows).
`build/`, `dist/` und `*.spec` werden nicht committet.

### Aktualisieren

```bash
git pull
source .venv/bin/activate
pip install -r requirements.txt
```
