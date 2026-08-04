# mockframe für fremde Projekte verfügbar machen

Stand 2026-08-04. Entwurf abgestimmt, Umsetzung offen.

## Ausgangslage

mockframe funktioniert heute nur auf genau einem Rechner. Die `skill/SKILL.md`
verweist auf `~/PycharmProjects/mockframe`, auf einen Symlink in
`~/.local/bin` und auf `tools/make_synthetic_hdri.py`. Alle drei Pfade
existieren auf keinem anderen System.

Der Zielnutzer hat eine eigene App gebaut, arbeitet mit einem Agenten wie
Claude Code und will ein Produktbild. Er will mockframe benutzen, ohne dessen
Code in sein Repo zu legen. Heute geht das nicht.

## Zielbild

Zwei Zeilen, einmalig:

    /plugin marketplace add moOritzl/claude-plugins
    /plugin install mockframe@moritzlenhard

Danach genügt „mach mir ein Hero-Bild aus dem Screenshot". Der Agent ruft
`uvx mockframe render …`, das Bild landet im Projekt des Nutzers, sonst
nichts. Kein Klon, kein venv, keine Datei im fremden Repo.

Wer nicht mit Claude Code arbeitet, bekommt denselben Nutzen über eine Zeile
im Terminal: `uvx mockframe render shot.png --auto-device`.

## Entscheidungen und ihre Begründung

**Vertrieb über PyPI plus öffentliches Plugin.** Das Paket wird auf PyPI
veröffentlicht, der Name ist frei. Der Release erfolgt vorerst von Hand; ein
GitHub-Actions-Workflow ist bewusst nicht Teil dieses Vorhabens.

**Runtime kompromisslos über `uvx`.** Der Skill kennt genau einen Aufrufweg
und damit genau einen Fehlermodus. Keine Kaskade über PATH, pipx oder venv.
Konsequenz für den Maintainer: über den Skill läuft immer die
veröffentlichte Version, nie der lokale Arbeitsstand. Das ist gewollt — ein
kaputtes Release fällt dadurch zuerst dem Maintainer auf. Zum Entwickeln wird
`.venv/bin/mockframe` explizit aufgerufen.

**Keine Versionsbindung.** Der Skill ruft `uvx mockframe` ohne Pin. Nutzer
bekommen Verbesserungen sofort. Der Preis ist bekannt und akzeptiert: ein
Release kann das Aussehen bereits erzeugter Bilder bei erneutem Lauf ändern.
Determinismus gilt damit innerhalb einer Version, nicht über Versionen
hinweg. Änderungen am Renderergebnis gehören deshalb sichtbar ins CHANGELOG.

**Zwei Repos mit getrennten Rollen.** Der Skill wohnt neben dem Code, der
Marketplace zieht aus. Begründung siehe nächster Abschnitt.

## Architektur

Die Kopplung zwischen Paket und Skill ist auf eine benennbare Fläche
begrenzt: Kommandonamen, Flag-Namen, die vier Presets, die vier Hintergründe
und das Abbruchverhalten bei falschem Seitenverhältnis. Alles andere im Paket
ist frei beweglich, ohne dass der Skill angefasst werden muss. Geräte gehören
ausdrücklich nicht dazu — die SKILL.md zählt keine auf, sondern verweist auf
`mockframe devices` und `--auto-device`. Ein sechstes Gerät bleibt deshalb
ein Tabelleneintrag ohne Plugin-Release.

### moOritzl/mockframe — Code, Skill, Plugin-Manifest

    mockframe/
    ├── .claude-plugin/plugin.json     neu
    ├── skills/mockframe/SKILL.md      aus skill/ verschoben, neu geschrieben
    ├── src/mockframe/
    │   ├── cli.py                     + Unterkommando hdri-synth
    │   ├── hdri_synth.py              aus tools/make_synthetic_hdri.py
    │   └── …                          unverändert
    ├── tests/test_plugin.py           neu
    ├── README.md                      Installationsabschnitt umgebaut
    └── tools/                         entfällt

Skills werden von Claude Code automatisch unter `skills/<name>/SKILL.md` im
Plugin-Wurzelverzeichnis gefunden. Deshalb `skills/mockframe/`, nicht
`skill/`, und deshalb kein expliziter `skills`-Schlüssel in `plugin.json`.

`plugin.json` trägt `name`, `version`, `description`, `author`, `license`,
`homepage`, `repository`, `keywords`. Die Plugin-Version zählt **unabhängig**
von der Paketversion und wird nur erhöht, wenn sich der Text der SKILL.md
ändert. Startwert 0.1.0.

### moOritzl/claude-plugins — nur der Marketplace

Ein neues Repo mit `.claude-plugin/marketplace.json`, Marketplace-Name
`moritzlenhard`. Der Eintrag verweist auf das mockframe-Repo:

```json
{
  "$schema": "https://anthropic.com/claude-code/marketplace.schema.json",
  "name": "moritzlenhard",
  "description": "Werkzeuge von Moritz Lenhard für Claude Code",
  "owner": { "name": "Moritz Lenhard" },
  "plugins": [
    {
      "name": "mockframe",
      "description": "Perspektivische Gerätemockups aus App-Screenshots",
      "source": { "source": "github", "repo": "moOritzl/mockframe" },
      "homepage": "https://github.com/moOritzl/mockframe",
      "license": "MIT"
    }
  ]
}
```

Die Trennung hat einen konkreten Grund. Läge der Marketplace im
mockframe-Repo, stünde die Version an zwei Stellen — in `plugin.json` und im
Marketplace-Eintrag. Genau dieser Fehler ist im ausgelieferten Plugin
`ui-ux-pro-max` nachweisbar, dort steht 2.2.1 gegen 2.5.0. In der getrennten
Fassung braucht der Marketplace-Eintrag überhaupt keine Version, und das
Auseinanderlaufen wird strukturell unmöglich statt nur testgesichert.

Der Skill wohnt trotzdem weiter neben dem Code, im selben Commit und im
selben Testlauf. Ausgezogen ist nur ein Index, und ein Index enthält kein
Wissen, das veralten kann.

**Reihenfolge zwingend:** erst `plugin.json` und `skills/` im mockframe-Repo,
dann der Marketplace. Ein Eintrag, der auf ein Repo ohne Plugin-Manifest
zeigt, produziert bei jedem Installationsversuch einen Fehler.

## SKILL.md

### Was entfällt

Jeder absolute Pfad, die Symlink-Reparatur, die venv-Anleitung und der
Aufruf von `tools/make_synthetic_hdri.py`. Alles davon beschreibt einen
bestimmten Rechner, nicht das Werkzeug.

Die uncommitteten Änderungen an `skill/SKILL.md` fügen die Symlink-Reparatur
gerade erst hinzu. Sie werden von diesem Entwurf ersetzt, nicht erweitert.

### Was bleibt

Das Preset-Urteil einschließlich der Warnung, `tilt-hard` nicht bei lesbarem
Text zu verwenden. Die Begründung des Aspect-Abbruchs und die Warnung vor
`--allow-stretch`. Die Regel, eine Bildserie mit einheitlichem Preset und
Hintergrund zu rendern. Die Abgrenzung gegen App-Store-Slides mit Headline.

Das ist Wissen, das kein `--help` liefert, und der Grund, warum ein Skill
mehr wert ist als eine Zeile in der README.

### Was neu dazukommt

**Kaltstart.** Der erste `uvx mockframe`-Aufruf lädt numpy, Pillow und scipy,
zusammen rund 60 MB. Das dauert je nach Verbindung zehn bis dreißig Sekunden
und ist danach gecached. Der Skill weist den Agenten an, das anzusagen, damit
der erste Aufruf nicht wie ein Hänger wirkt und abgebrochen wird.

**Fehlendes uv.** Der Skill nennt dem Nutzer den Installationsbefehl, führt
ihn aber nicht selbst aus. Auf macOS `brew install uv`, sonst Verweis auf die
offizielle Anleitung. Ein Skill, der ungefragt ein Remote-Skript in eine
Shell leitet, ist die falsche Art von Komfort.

**Herkunft des Screenshots.** Ein Satz dazu, dass `capture` macOS mit Xcode
und einen laufenden Simulator braucht, und dass ansonsten jeder PNG-Pfad
funktioniert.

### Länge

Die SKILL.md wird bei jedem Treffer vollständig in den Kontext geladen.
Länge ist damit Kosten, kein Stilthema. Die entfallende venv- und
Symlink-Sektion umfasst rund fünfzehn Zeilen; das Neue soll dieses Budget
nicht überschreiten. Zielgröße: nicht länger als die heutige Fassung.

## hdri_synth

`tools/make_synthetic_hdri.py` wird zu `src/mockframe/hdri_synth.py` und
bekommt in `cli.py` das Unterkommando `mockframe hdri-synth [OUT]`, Vorgabe
`studio.npy`. Grund: `uvx` legt kein Repo auf die Platte, `tools/` ist nicht
Teil des installierten Pakets. Der heutige Skill-Verweis darauf ist der
einzige harte Bruch für fremde Nutzer.

Die Funktion `make(w=1024, h=512)` wird unverändert übernommen. Sie ist über
`np.random.default_rng(7)` deterministisch, und die README behauptet
Bitgleichheit — ein Hash-Test hält das nach dem Umzug fest.

## README

Der Installationsabschnitt beschreibt heute die Entwickler-venv und steht an
der Stelle, an der ein fremder Leser „wie benutze ich das" erwartet. Die
Reihenfolge dreht sich um.

Neuer Abschnitt „Benutzen" mit zwei kurzen Blöcken: die beiden
`/plugin`-Zeilen für Claude-Code-Nutzer, und `uvx mockframe render
shot.png --auto-device` für alle anderen. Der bisherige venv-Teil wandert
unter „Entwicklung" und behält seinen Wortlaut.

Die zwei Stellen, die `tools/make_synthetic_hdri.py` nennen, werden auf
`mockframe hdri-synth` umgestellt.

## Tests

`tests/test_plugin.py`, neu:

1. `plugin.json` ist valides JSON und enthält `name`, `version`,
   `description`.
2. Die SKILL.md hat Frontmatter mit `name` und `description`.
3. Jedes in der SKILL.md genannte Preset und jeder genannte Hintergrund
   existiert in `scene.PRESETS` beziehungsweise `scene.BACKGROUNDS` — und
   umgekehrt jeder Eintrag dort ist in der SKILL.md dokumentiert.
4. Die SKILL.md enthält keinen absoluten Pfad, geprüft auf `/Users/` und
   `~/`.

Nummer 3 ersetzt Disziplin durch einen Testlauf: ein neues Preset ohne
Dokumentation wird rot, statt still zu einem falschen Skill zu führen.
Nummer 4 ist der Regressionstest für genau den Fehler, den dieses Vorhaben
behebt. Ohne ihn kehrt beim nächsten Debuggen ein Pfad zurück, der nur auf
einem Rechner existiert — die Sorte Fehler, die man selbst nie bemerkt, weil
sie lokal per Definition funktioniert.

Dazu: ein Hash-Test über das von `hdri_synth.make()` erzeugte Array, und eine
Erweiterung von `tests/test_cli.py` um das Unterkommando `hdri-synth`.

Die bestehenden Tests bleiben unberührt. Die uncommittete Änderung an
`cli.py` (`out.parent.mkdir(parents=True, exist_ok=True)`) bleibt und ist
Voraussetzung dafür, dass `-o marketing/hero.png` aus einem fremden Projekt
heraus funktioniert.

## Fehlerbehandlung

**uv fehlt.** Der Skill erkennt das an `command -v uv`, nennt dem Nutzer den
Installationsbefehl und bricht ab. Keine automatische Installation.

**PyPI nicht erreichbar.** `uvx` meldet das selbst verständlich genug. Der
Skill fängt es nicht ab.

**Falsches Seitenverhältnis.** Verhalten unverändert: harter Abbruch mit
Meldung, keine Datei. Das Härten dieser Meldung ist bewusst nicht Teil dieses
Vorhabens.

## Bei der Umsetzung zu prüfen

Der offizielle Marketplace pinnt bei entfernten Quellen zusätzlich `ref` und
`sha`. Ob ein Eintrag ohne diese Felder dem Default-Branch folgt, wird am
realen Verhalten geprüft, bevor die README es zusagt. Falls nicht: `ref` auf
einen Release-Tag setzen und bei jedem Plugin-Release mitziehen.

Der Installationsdurchlauf selbst — `/plugin marketplace add`, `/plugin
install`, ein Rendering aus einem fremden Projektordner heraus — wird
einmal von Hand durchgespielt. Die Manifest-Struktur ist gegen drei
installierte Plugins geprüft, der Durchlauf ist es nicht.

## Nicht im Umfang

Release-Automation über GitHub Actions. Das Härten der Erste-Minute-Erfahrung
(Fehlermeldung beim Aspect-Abbruch, Abdeckung von `--auto-device`). Das
Ablösen von scipy, das für einen einzigen `PchipInterpolator` rund 40 der 60
MB Kaltstart verursacht. Ein `/mockframe`-Slash-Kommando.

Alle vier sind verteidigbar und alle vier sind eigene Vorhaben.

## Reihenfolge

1. `hdri_synth.py` und Unterkommando, mit Hash-Test.
2. `skills/mockframe/SKILL.md` neu schreiben, `skill/` und `tools/` entfernen.
3. `.claude-plugin/plugin.json` anlegen.
4. `tests/test_plugin.py` anlegen, gesamten Testlauf grün bekommen.
5. README umbauen.
6. Paket auf PyPI veröffentlichen.
7. `marketplace.json` im Repo `moOritzl/claude-plugins` anlegen.
8. Installation von Hand durchspielen, aus einem fremden Projektordner.

Schritt 6 vor 7, sonst zeigt der Marketplace auf ein Paket, das `uvx` nicht
findet. Schritt 3 vor 7, sonst zeigt er auf ein Repo ohne Plugin-Manifest.
