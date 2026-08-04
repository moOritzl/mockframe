# mockframe-Distribution Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** mockframe für fremde Projekte benutzbar machen — Runtime über `uvx` aus PyPI, Skill über ein Claude-Code-Plugin, ohne dass im Projekt des Nutzers etwas außer dem gerenderten Bild landet.

**Architecture:** Zwei Repos mit getrennten Rollen. `moOritzl/mockframe` trägt Code, Skill (`skills/mockframe/SKILL.md`) und Plugin-Manifest (`.claude-plugin/plugin.json`). Ein neues Repo `moOritzl/claude-plugins` trägt nur `.claude-plugin/marketplace.json` und verweist auf das erste. Dadurch steht die Version an genau einer Stelle. Der Skill ruft kompromisslos `uvx mockframe …`, ohne Versionspin.

**Tech Stack:** Python 3.11+, numpy, Pillow, scipy, pytest. Verteilung über PyPI und Claude-Code-Plugins.

**Spec:** [2026-08-04-mockframe-distribution-design.md](../specs/2026-08-04-mockframe-distribution-design.md)

---

## Dateistruktur

| Datei | Verantwortung |
|---|---|
| `src/mockframe/hdri_synth.py` | Erzeugt die synthetische Equirect-Map. Neu, Inhalt aus `tools/make_synthetic_hdri.py`. Importiert nur numpy. |
| `src/mockframe/cli.py` | Unverändert plus Unterkommando `hdri-synth`. |
| `skills/mockframe/SKILL.md` | Der Skill. Ersetzt `skill/SKILL.md`, ohne maschinenspezifische Pfade. |
| `.claude-plugin/plugin.json` | Plugin-Manifest. Version zählt unabhängig von der Paketversion. |
| `tests/test_plugin.py` | Neu. Hält Skill und Manifest gegen den Code konsistent. |
| `tests/test_hdri_synth.py` | Neu. Bitgleichheit der erzeugten Map. |
| `tests/test_cli.py` | Vorhanden, wird um `hdri-synth` erweitert. |
| `README.md` | Installationsabschnitt umgebaut: Benutzen vor Entwickeln. |
| `tools/` | Entfällt. |
| `skill/` | Entfällt. |

**Vorbedingung:** Es liegen uncommittete Änderungen an `README.md`, `skill/SKILL.md`, `src/mockframe/cli.py` und `tests/test_cli.py` vor. Die Änderungen an `cli.py` (`out.parent.mkdir`) und `tests/test_cli.py` bleiben und werden in Task 2 mitcommittet. Die Änderung an `skill/SKILL.md` fügt die Symlink-Reparatur hinzu und wird in Task 4 vollständig verworfen.

---

### Task 1: hdri_synth ins Paket holen

**Files:**
- Create: `src/mockframe/hdri_synth.py`
- Test: `tests/test_hdri_synth.py`

- [ ] **Step 1: Write the failing test**

Create `tests/test_hdri_synth.py`:

```python
"""Die synthetische Environment-Map muss den Umzug bitgleich ueberleben.

Die README sagt zu, dass die Map aus dem Code reproduzierbar ist. Ohne
diesen Test waere die Zusage nach dem Verschieben unbelegt.
"""
import hashlib

import numpy as np

from mockframe import hdri_synth

# Referenz aus tools/make_synthetic_hdri.py vor dem Umzug, ermittelt mit
# hashlib.sha256(make().tobytes()).hexdigest()
REFERENZ = "a6d54386356f237942cea4df4ba24fcd4a73a84efbb8ed274469cbdfa75c6c19"


def test_make_ist_bitgleich_reproduzierbar():
    a = hdri_synth.make()

    assert a.shape == (512, 1024, 3)
    assert a.dtype == np.float32
    assert hashlib.sha256(a.tobytes()).hexdigest() == REFERENZ


def test_make_ist_nicht_negativ():
    """Radianz unter null gibt es nicht, und der Sampler rechnet damit."""
    assert hdri_synth.make().min() >= 0.0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/pytest tests/test_hdri_synth.py -v`
Expected: FAIL — `ImportError: cannot import name 'hdri_synth' from 'mockframe'`

- [ ] **Step 3: Write the implementation**

Create `src/mockframe/hdri_synth.py`. Der Inhalt von `make()` wird
unverändert aus `tools/make_synthetic_hdri.py` übernommen — jede Änderung
an den Zahlen bricht den Hash-Test:

```python
"""Erzeugt eine synthetische Equirect-Map.

Zweck: den Sampling-Pfad in shading.HDRIEnvironment belegen, ohne eine echte
Datei zu brauchen. Fuer Produktbilder eine echte Studio-HDRI von Poly Haven
(CC0) nehmen, das ist der eigentliche Qualitaetssprung.

Liegt im Paket und nicht in tools/, weil `uvx` kein Repo auf die Platte legt.
Was der Skill aufrufen koennen muss, muss mitinstalliert werden.

    mockframe hdri-synth studio.npy
    mockframe render shot.png --hdri studio.npy
"""
import numpy as np


def make(w=1024, h=512):
    v, u = np.mgrid[0:h, 0:w].astype(float)
    theta = v / h * np.pi          # 0 oben, pi unten
    phi = (u / w - 0.5) * 2 * np.pi

    env = np.full((h, w), 0.06)

    # Grosse Softbox schraeg oben links
    env += 3.2 * np.exp(-(((theta - 0.55) / 0.30) ** 2
                          + ((phi + 1.15) / 0.55) ** 2))
    # Schmaler Streifen rechts, gibt der Schiene die zweite Kante
    env += 1.4 * np.exp(-(((theta - 0.95) / 0.55) ** 2
                          + ((phi - 1.45) / 0.16) ** 2))
    # Heller Boden, gedaempft
    env += 0.35 * np.clip((theta - np.pi / 2) / (np.pi / 2), 0, 1) ** 1.5
    # Etwas Struktur, damit die Reflexion nicht wie eine Formel aussieht
    rng = np.random.default_rng(7)
    noise = rng.normal(0, 1, (h // 16, w // 16))
    noise = np.kron(noise, np.ones((16, 16)))[:h, :w]
    env *= 1.0 + 0.10 * noise

    rgb = np.dstack([env * 1.00, env * 0.995, env * 0.985])
    return np.clip(rgb, 0, None).astype(np.float32)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv/bin/pytest tests/test_hdri_synth.py -v`
Expected: PASS, 2 passed

Schlägt der Hash-Test fehl, wurde beim Kopieren eine Zahl verändert. Nicht
den Referenzwert anpassen — das Original in `tools/make_synthetic_hdri.py`
Zeile für Zeile vergleichen.

- [ ] **Step 5: Commit**

```bash
git add src/mockframe/hdri_synth.py tests/test_hdri_synth.py
git commit -m "hdri_synth vom Skript ins Paket, mit Hash-Test"
```

---

### Task 2: Unterkommando hdri-synth, tools/ entfernen

**Files:**
- Modify: `src/mockframe/cli.py`
- Modify: `tests/test_cli.py`
- Delete: `tools/make_synthetic_hdri.py`

- [ ] **Step 1: Write the failing test**

An `tests/test_cli.py` anhängen:

```python
def test_hdri_synth_schreibt_npy(tmp_path):
    """Der Skill ruft das ueber uvx, also muss es im Paket liegen."""
    import numpy as np

    out = tmp_path / "maps" / "studio.npy"

    main(["hdri-synth", str(out)])

    assert out.is_file()
    assert np.load(out).shape == (512, 1024, 3)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/pytest tests/test_cli.py::test_hdri_synth_schreibt_npy -v`
Expected: FAIL — `SystemExit: 2`, argparse meldet `invalid choice: 'hdri-synth'`

- [ ] **Step 3: Write the implementation**

In `src/mockframe/cli.py` den Import ergänzen (nach `from . import devices as dev_table`):

```python
from . import hdri_synth
```

Die Kommandofunktion nach `cmd_devices` einfügen:

```python
def cmd_hdri_synth(args):
    import numpy as np

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.save(out, hdri_synth.make())
    print(out)
```

Den Parser in `main()` nach dem `devices`-Block registrieren:

```python
    hs = sub.add_parser("hdri-synth",
                        help="synthetische Equirect-Map als .npy erzeugen")
    hs.add_argument("out", nargs="?", default="studio.npy")
    hs.set_defaults(func=cmd_hdri_synth)
```

Den Modul-Docstring oben in `cli.py` um eine Zeile erweitern:

```python
    mockframe hdri-synth studio.npy
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_cli.py -v`
Expected: PASS, 3 passed

- [ ] **Step 5: tools/ entfernen und committen**

`np.save` hängt `.npy` an, wenn die Endung fehlt. Der Test gibt sie an, das
ist der Normalfall.

```bash
git rm -r tools/
git add src/mockframe/cli.py tests/test_cli.py
git commit -m "hdri-synth als Unterkommando, tools/ entfaellt

Unter uvx existiert kein Repo auf der Platte. Ein Skill, der auf tools/
zeigt, ist auf jedem fremden Rechner ein toter Pfad."
```

---

### Task 3: Zusicherungen für den Skill schreiben (rot)

Dieser Task erzeugt bewusst fehlschlagende Tests. Sie werden in Task 4 grün.

**Files:**
- Create: `tests/test_plugin.py`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_plugin.py`:

```python
"""Haelt Skill und Plugin-Manifest gegen den Code konsistent.

Der Skill wird auf fremden Rechnern ausgefuehrt. Fehler darin fallen lokal
per Definition nicht auf, weil lokal alles existiert. Deshalb Tests.
"""
import re
from pathlib import Path

from mockframe.scene import PRESETS, BACKGROUNDS

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "mockframe" / "SKILL.md"


def _text():
    return SKILL.read_text(encoding="utf-8")


def _abschnitt(text, ueberschrift):
    """Inhalt zwischen einer ##-Ueberschrift und der naechsten."""
    m = re.search(r"^## %s\n(.*?)(?=^## |\Z)" % re.escape(ueberschrift),
                  text, re.M | re.S)
    assert m, "Abschnitt '%s' fehlt in der SKILL.md" % ueberschrift
    return m.group(1)


def test_frontmatter_vollstaendig():
    m = re.match(r"^---\n(.*?)\n---\n", _text(), re.S)
    assert m, "SKILL.md hat kein Frontmatter"
    fm = m.group(1)
    assert re.search(r"^name: *mockframe *$", fm, re.M), \
        "name fehlt oder heisst nicht mockframe"
    assert re.search(r"^description: *\S", fm, re.M), "description fehlt"


def test_keine_maschinenspezifischen_pfade():
    """Regressionstest fuer genau den Fehler, den dieses Vorhaben behebt."""
    text = _text()
    treffer = [p for p in ("/Users/", "~/", "PycharmProjects") if p in text]
    assert not treffer, (
        "Maschinenspezifischer Pfad in der SKILL.md: %s. Der Skill laeuft "
        "auf fremden Rechnern, dort existiert er nicht." % treffer)


def test_jedes_preset_ist_dokumentiert():
    text = _text()
    fehlend = [k for k in list(PRESETS) + list(BACKGROUNDS)
               if "`%s`" % k not in text]
    assert not fehlend, (
        "Nicht in der SKILL.md dokumentiert: %s. Der Agent kann nur "
        "anbieten, was dort steht." % fehlend)


def test_presetabschnitt_nennt_nichts_erfundenes():
    """Die Gegenrichtung: kein Name im Abschnitt, den der Code nicht kennt."""
    bekannt = set(PRESETS) | set(BACKGROUNDS)
    genannt = set(re.findall(r"`([a-z][a-z-]*)`",
                             _abschnitt(_text(), "Preset waehlen")))
    unbekannt = sorted(genannt - bekannt)
    assert not unbekannt, (
        "In der SKILL.md genannt, aber im Code nicht vorhanden: %s"
        % unbekannt)


def test_skill_ruft_ueber_uvx():
    """Genau ein Aufrufweg. Ein nackter Aufruf waere ein zweiter."""
    text = _text()
    assert "uvx mockframe" in text
    for zeile in text.splitlines():
        nackt = re.match(r"^\s*mockframe ", zeile)
        assert not nackt, (
            "Aufruf ohne uvx in der SKILL.md: %r. Auf fremden Rechnern "
            "liegt mockframe nicht im PATH." % zeile.strip())
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_plugin.py -v`
Expected: alle sechs FAIL mit `FileNotFoundError` auf `skills/mockframe/SKILL.md`

- [ ] **Step 3: Commit**

Rote Tests werden committet, damit Task 4 einen belegten Ausgangspunkt hat.

```bash
git add tests/test_plugin.py
git commit -m "Zusicherungen fuer den Skill, noch rot"
```

---

### Task 4: SKILL.md umziehen und neu schreiben (grün)

**Files:**
- Create: `skills/mockframe/SKILL.md`
- Delete: `skill/SKILL.md`

- [ ] **Step 1: Verzeichnis anlegen und Datei verschieben**

```bash
mkdir -p skills/mockframe && git mv skill/SKILL.md skills/mockframe/SKILL.md
```

- [ ] **Step 2: Run tests to see which assertion still fails**

Run: `.venv/bin/pytest tests/test_plugin.py -v`
Expected: `test_frontmatter_vollstaendig`, `test_jedes_preset_ist_dokumentiert`
und `test_presetabschnitt_nennt_nichts_erfundenes` PASS;
`test_keine_maschinenspezifischen_pfade` und `test_skill_ruft_ueber_uvx` FAIL.

Der Fehlschlag ist der Beleg: die alte SKILL.md beschreibt einen bestimmten
Rechner.

- [ ] **Step 3: SKILL.md vollständig ersetzen**

`skills/mockframe/SKILL.md` bekommt exakt diesen Inhalt:

````markdown
---
name: mockframe
description: Rendert aus einem App-Screenshot ein perspektivisches Geraetemockup als Produktbild. Nutze diesen Skill, wenn jemand ein Hero-Bild, Produktbild, Mockup oder Store-Bild fuer eine iOS-App will, einen Screenshot "in ein iPhone" setzen moechte, nach App-Screenshots im Geraeterahmen fragt, oder Screens direkt aus dem iOS-Simulator aufnehmen und rendern lassen will. NICHT fuer App-Store-Slides mit Headline und Farbverlauf, dafuer gibt es fertige Werkzeuge, und NICHT fuer allgemeines 3D-Rendering.
---

# Geraetemockup

Ruft die CLI auf. Rechne nichts selbst nach, baue keine HTML-Nachbildung eines
iPhones, und generiere kein Bild mit einem Bildmodell. Das Werkzeug ist
deterministisch, das Ergebnis reproduzierbar.

## Ablauf

1. Screenshot-Pfad besorgen. Jeder PNG-Pfad funktioniert. Liegt keiner vor und
   der Nutzer ist auf macOS mit Xcode und laufendem Simulator, `capture`
   anbieten.
2. `uvx mockframe render <shot> --auto-device` aufrufen. `--auto-device`
   leitet das Geraet aus der Aufloesung ab und ist fast immer richtig.
3. Ausgabepfad zurueckmelden.

```bash
uvx mockframe devices
uvx mockframe render shot.png --auto-device --preset hero-left --bg light -o hero.png
uvx mockframe capture --screens today,history --render
```

Ausgabepfade sind relativ zum aktuellen Arbeitsverzeichnis. Das Bild landet im
Projekt des Nutzers, und uvx legt dort sonst nichts ab.

## Erster Aufruf

uvx laedt mockframe beim ersten Mal aus PyPI, mit numpy, Pillow und scipy
zusammen rund 60 MB. Das dauert zehn bis dreissig Sekunden und ist danach
gecached. Sag es vorher an, sonst wirkt der Aufruf wie ein Haenger.

Fehlt uv, nenne dem Nutzer den Befehl und hoere auf. Installiere es nicht
selbst: auf macOS `brew install uv`, sonst die Anleitung auf docs.astral.sh/uv.

## Preset waehlen

`hero-left` ist der Standard und passt fuer Website-Header und Blogbilder.
`hero-right` spiegelt das, sinnvoll wenn im Layout links Text steht.
`flat` ist frontal, fuer Dokumentation und Changelogs.
`tilt-hard` ist ein staerkerer Winkel, wirkt dynamischer und zeigt mehr
Seitenschiene, verzerrt den Screeninhalt aber sichtbar. Nicht nehmen, wenn im
Screenshot Text gelesen werden soll.

Hintergruende: `light`, `dark`, `warm`, `none`. Bei `none` kommt PNG mit
Transparenz, gut zum Weiterverarbeiten.

## Seitenverhaeltnis

Passt der Screenshot nicht zum Geraet, bricht das Werkzeug ab. Das ist
Absicht. Ein gestrecktes Rendering sieht fast richtig aus, und der Fehler
faellt oft erst auf, wenn das Bild schon veroeffentlicht ist.

Bei einem Abbruch: erst `--auto-device` versuchen, dann pruefen, ob der
Screenshot wirklich vom behaupteten Geraet stammt. `--allow-stretch` gibt es,
ist aber selten die richtige Antwort. Wenn du es vorschlaegst, sag dazu, dass
das Bild dadurch verzerrt wird.

## HDRI

Ohne `--hdri` wird eine analytische Studioumgebung benutzt. Die ist sauber,
aber die Reflexion auf der Metallschiene wirkt glatt. Liegt eine Equirect-Map
im Projekt, mit `--hdri pfad.npy` nehmen, das sieht deutlich besser aus.

Ist keine da und der Nutzer will bessere Qualitaet: auf Poly Haven hinweisen
(CC0). Als Zwischenloesung erzeugt das Werkzeug selbst eine synthetische Map:

```bash
uvx mockframe hdri-synth studio.npy
```

Sag dazu, dass die synthetische Map die Schiene kontrastreicher, aber auch
haerter macht. Sie ist nicht automatisch die schoenere Wahl.

## Mehrere Screens

Nacheinander rendern, gleiches Preset und gleicher Hintergrund fuer alle,
sonst wirkt der Satz zusammengewuerfelt. Ein Bild dauert einige Sekunden,
also bei mehr als fuenf Screens vorher ansagen, wie lange es dauert.

## Was dieser Skill nicht macht

Keine Headlines, keine Farbverlaufskacheln, keine Store-Slide-Reihenfolge.
Fragt jemand nach kompletten App-Store-Screenshots mit Text, sag, dass dieses
Werkzeug die Geraeterenderings liefert und die Slides woanders zusammengebaut
werden.
````

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_plugin.py -v`
Expected: PASS, 6 passed

- [ ] **Step 5: Länge gegen die alte Fassung prüfen**

Die SKILL.md wird bei jedem Treffer vollständig in den Kontext geladen. Die
Spec setzt als Grenze: nicht länger als die bisherige Fassung.

```bash
git show HEAD~1:skill/SKILL.md | wc -l && wc -l < skills/mockframe/SKILL.md
```

Expected: 97 für die alte, 89 für die neue Fassung. Ist die neue länger,
kürzen statt durchwinken.

- [ ] **Step 6: Leeres Verzeichnis prüfen und committen**

```bash
test -d skill && rmdir skill; git status --short
```

```bash
git add -A skills/ skill/
git commit -m "SKILL.md nach skills/mockframe/, ohne Pfade dieses Rechners

Der Skill zeigte auf ~/PycharmProjects, auf einen Symlink in ~/.local/bin
und auf tools/. Nichts davon existiert auf dem Rechner des Nutzers. Aufruf
laeuft jetzt kompromisslos ueber uvx: ein Weg, ein Fehlermodus."
```

---

### Task 5: Plugin-Manifest

**Files:**
- Create: `.claude-plugin/plugin.json`
- Modify: `tests/test_plugin.py`

- [ ] **Step 1: Write the failing test**

An `tests/test_plugin.py` anhängen. Den Import oben in der Datei ergänzen:

```python
import json
```

Und unter die vorhandene `SKILL`-Konstante:

```python
PLUGIN = ROOT / ".claude-plugin" / "plugin.json"
```

Dann der Test:

```python
def test_plugin_manifest_ist_vollstaendig():
    d = json.loads(PLUGIN.read_text(encoding="utf-8"))

    assert d["name"] == "mockframe"
    assert re.match(r"^\d+\.\d+\.\d+$", d["version"]), \
        "Version muss dreiteilig sein, Claude Code cached danach"
    assert d["description"].strip()
    assert d["license"] == "MIT"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/pytest tests/test_plugin.py::test_plugin_manifest_ist_vollstaendig -v`
Expected: FAIL — `FileNotFoundError: … .claude-plugin/plugin.json`

- [ ] **Step 3: Write the implementation**

Create `.claude-plugin/plugin.json`:

```json
{
  "name": "mockframe",
  "description": "Rendert aus einem App-Screenshot ein perspektivisches Geraetemockup als Produktbild. Prozedurale Gehaeusegeometrie aus Millimeterangaben, eigener Z-Buffer-Rasterizer, keine gekauften 3D-Modelle.",
  "version": "0.1.0",
  "author": { "name": "Moritz Lenhard" },
  "license": "MIT",
  "homepage": "https://github.com/moOritzl/mockframe",
  "repository": "https://github.com/moOritzl/mockframe",
  "keywords": ["mockup", "screenshot", "ios", "renderer", "produktbild"]
}
```

Kein `skills`-Schlüssel: Claude Code findet `skills/mockframe/SKILL.md`
automatisch. Die Version zählt **unabhängig** von der Paketversion in
`pyproject.toml` und wird nur erhöht, wenn sich der Text der SKILL.md ändert.

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/pytest tests/test_plugin.py -v`
Expected: PASS, 7 passed

- [ ] **Step 5: Commit**

```bash
git add .claude-plugin/plugin.json tests/test_plugin.py
git commit -m "Plugin-Manifest, Version unabhaengig von der Paketversion"
```

---

### Task 6: README für fremde Leser umbauen

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Abschnitt „Installation" durch „Benutzen" ersetzen**

Der bisherige Abschnitt beginnt mit `## Installation` und endet vor
`## Kommandos`. Er wird vollständig ersetzt durch:

````markdown
## Benutzen

Mit Claude Code — einmalig, danach genügt „mach mir ein Hero-Bild":

```bash
/plugin marketplace add moOritzl/claude-plugins
```

```bash
/plugin install mockframe@moritzlenhard
```

Ohne Claude Code, oder mit einem anderen Agenten:

```bash
uvx mockframe render shot.png --auto-device -o hero.png
```

`uvx` lädt das Paket beim ersten Aufruf und legt im Projekt nichts ab. Ohne uv:
`brew install uv` auf macOS, sonst die [Anleitung von
Astral](https://docs.astral.sh/uv/getting-started/installation/).

Das Unterkommando `capture` braucht zusätzlich macOS mit Xcode, alles andere
läuft plattformunabhängig.

## Entwicklung

Python 3.11 oder neuer. Alles landet in einer venv im Projektordner, nichts im
System-Python.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

`-e` installiert editierbar, Änderungen an `src/mockframe/` wirken sofort.
`[dev]` zieht pytest mit; ohne den Zusatz kommen nur die
Laufzeitabhängigkeiten numpy, Pillow und scipy.

Der Skill ruft bewusst immer `uvx mockframe`, also die veröffentlichte
Version. Beim Entwickeln deshalb `.venv/bin/mockframe ...` direkt aufrufen.
````

- [ ] **Step 2: Kommandoliste um hdri-synth ergänzen**

Im Abschnitt `## Kommandos` den Block ersetzen durch:

```bash
mockframe devices                                  # Tabelle mit Quellenangabe
mockframe render shot.png --device iphone-16-pro --preset hero-left
mockframe render shot.png --auto-device --bg dark
mockframe hdri-synth studio.npy                    # synthetische Environment-Map
mockframe capture --screens today,history --render   # nur macOS
```

- [ ] **Step 3: HDRI-Abschnitt auf das Unterkommando umstellen**

Den Zweizeiler im Abschnitt `## HDRI` ersetzen:

```bash
mockframe hdri-synth studio.npy
mockframe render shot.png --hdri studio.npy
```

Und den Satz darunter anpassen, der noch vom Skript spricht:

```markdown
Environment Maps sind nicht eingecheckt, `*.npy` ist ignoriert. Die
synthetische ist 6 MB groß und aus dem Code bitgleich reproduzierbar; ein
Test hält den Hash fest.
```

- [ ] **Step 4: Prüfen, dass kein Verweis auf tools/ übrig ist**

Run: `grep -rn "tools/" README.md ARCHITECTURE.md PROJEKT.md CHANGELOG.md`
Expected: keine Ausgabe. Findet sich etwas, dieselbe Ersetzung dort vornehmen.

- [ ] **Step 5: Commit**

```bash
git add README.md
git commit -m "README: Benutzen vor Entwickeln

Der Installationsabschnitt beschrieb die Entwickler-venv an der Stelle, an
der ein fremder Leser wissen will, wie er das Werkzeug benutzt."
```

---

### Task 7: Gesamtlauf und CHANGELOG

**Files:**
- Modify: `CHANGELOG.md`

- [ ] **Step 1: Vollständigen Testlauf ausführen**

Run: `.venv/bin/pytest -q`
Expected: alle Tests grün, mindestens 30 passed

Schlägt etwas fehl, hier stoppen und beheben, bevor es weitergeht. Ein
Release aus einem roten Baum ist auf PyPI nicht rücknehmbar.

- [ ] **Step 2: Installation im sauberen Zustand prüfen**

Run: `.venv/bin/python -c "from mockframe import hdri_synth; print(hdri_synth.make().shape)"`
Expected: `(512, 1024, 3)`

Run: `.venv/bin/mockframe hdri-synth /tmp/probe.npy && ls -l /tmp/probe.npy`
Expected: Pfad wird ausgegeben, Datei existiert, rund 6 MB

- [ ] **Step 3: CHANGELOG ergänzen**

`CHANGELOG.md` trägt in Zeile 3 die Überschrift
`## 0.1.0 (unveroeffentlicht)`. Der Zusatz stimmt nach Task 8 nicht mehr.
Die Zeile wird zu:

```markdown
## 0.1.0
```

Und direkt unter die Zeile „Erster Stand. Prototyp aus der Chat-Session in
Module zerlegt, Tests dazu." kommt ein neuer Absatz:

```markdown
Verteilung über PyPI und ein Claude-Code-Plugin. Der Skill ruft
`uvx mockframe`, im Projekt des Nutzers landet nur das gerenderte Bild.
`mockframe hdri-synth` ersetzt `tools/make_synthetic_hdri.py`, weil unter
uvx kein Repo auf der Platte liegt.
```

- [ ] **Step 4: Commit**

```bash
git add CHANGELOG.md
git commit -m "CHANGELOG fuer die Verteilung"
```

---

### Task 8: PyPI-Release — von Moritz auszuführen

**Dieser Task wird nicht von einem Agenten ausgeführt.** Ein Release auf PyPI
ist nicht rücknehmbar: eine hochgeladene Version bleibt belegt, auch nach dem
Löschen. Der ausführende Agent legt hier den Plan vor und übergibt.

Ebenfalls nicht vom Agenten: das Eintragen des PyPI-Tokens. Zugangsdaten
gehören in `~/.pypirc` oder in die Umgebung, gesetzt von Moritz.

- [ ] **Step 1: Bauen**

```bash
.venv/bin/pip install build twine
```

```bash
.venv/bin/python -m build
```

Expected: `dist/mockframe-0.1.0.tar.gz` und `dist/mockframe-0.1.0-py3-none-any.whl`

- [ ] **Step 2: Paketinhalt prüfen, bevor es hochgeht**

Geprüft wird das Wheel, nicht das sdist — das Wheel ist, was `uvx`
installiert.

```bash
.venv/bin/python -m zipfile -l dist/mockframe-0.1.0-py3-none-any.whl | grep hdri_synth
```

Expected: eine Zeile `mockframe/hdri_synth.py`. Fehlt sie, ist `hdri-synth`
im veröffentlichten Paket nicht vorhanden und der Skill zeigt erneut ins
Leere — derselbe Fehler wie vorher, nur an anderer Stelle.

- [ ] **Step 3: Metadaten prüfen**

```bash
.venv/bin/twine check dist/*
```

Expected: `PASSED` für beide Dateien

- [ ] **Step 4: Hochladen**

```bash
.venv/bin/twine upload dist/*
```

- [ ] **Step 5: Gegenprobe aus der Ferne**

Aus einem beliebigen anderen Verzeichnis, nicht aus dem Repo:

```bash
cd /tmp && uvx mockframe devices
```

Expected: Gerätetabelle. Das ist der erste Beleg, dass der Weg funktioniert,
den der Skill benutzt.

- [ ] **Step 6: Tag setzen**

```bash
git tag -a v0.1.0 -m "mockframe 0.1.0 auf PyPI" && git push --tags
```

---

### Task 9: Marketplace im Repo moOritzl/claude-plugins

Erst ausführen, wenn Task 5 gepusht ist. Ein Eintrag, der auf ein Repo ohne
`.claude-plugin/plugin.json` zeigt, produziert bei jedem Installationsversuch
einen Fehler.

**Files:**
- Create: `.claude-plugin/marketplace.json` im Repo `moOritzl/claude-plugins`

- [ ] **Step 1: Repo klonen**

```bash
git clone https://github.com/moOritzl/claude-plugins.git /tmp/claude-plugins
```

- [ ] **Step 2: Manifest anlegen**

`/tmp/claude-plugins/.claude-plugin/marketplace.json`:

```json
{
  "$schema": "https://anthropic.com/claude-code/marketplace.schema.json",
  "name": "moritzlenhard",
  "description": "Werkzeuge von Moritz Lenhard für Claude Code",
  "owner": { "name": "Moritz Lenhard" },
  "plugins": [
    {
      "name": "mockframe",
      "description": "Perspektivische Gerätemockups aus App-Screenshots. Prozedurale Gehäusegeometrie, eigener Rasterizer, keine gekauften 3D-Modelle.",
      "source": { "source": "github", "repo": "moOritzl/mockframe" },
      "homepage": "https://github.com/moOritzl/mockframe",
      "license": "MIT",
      "keywords": ["mockup", "screenshot", "ios", "produktbild"]
    }
  ]
}
```

- [ ] **Step 3: JSON validieren**

```bash
.venv/bin/python -m json.tool /tmp/claude-plugins/.claude-plugin/marketplace.json > /dev/null && echo ok
```

Expected: `ok`

- [ ] **Step 4: Committen und pushen**

```bash
cd /tmp/claude-plugins && git add .claude-plugin/marketplace.json && git commit -m "Marketplace mit mockframe" && git push
```

---

### Task 10: Installation von Hand durchspielen

Die Manifest-Struktur ist gegen drei installierte Plugins geprüft, der
Installationsvorgang selbst nicht. `/plugin` öffnet einen interaktiven Dialog
und wird von Moritz bedient.

- [ ] **Step 1: Marketplace hinzufügen**

```bash
/plugin marketplace add moOritzl/claude-plugins
```

Expected: Marketplace `moritzlenhard` erscheint mit einem Plugin.

- [ ] **Step 2: Plugin installieren**

```bash
/plugin install mockframe@moritzlenhard
```

- [ ] **Step 3: Prüfen, ob unpinned dem Default-Branch folgt**

Eine Kleinigkeit an `skills/mockframe/SKILL.md` im mockframe-Repo ändern,
`plugin.json` auf `0.1.1` heben, pushen. Dann `/plugin update mockframe`
und nachsehen, ob die Änderung ankommt:

```bash
grep -rn "0.1.1" ~/.claude/plugins/cache/moritzlenhard/mockframe/*/.claude-plugin/plugin.json
```

Kommt sie nicht an, im Marketplace-Eintrag `"ref": "v0.1.1"` ergänzen und bei
jedem Plugin-Release mitziehen. Das Ergebnis gehört in die README, damit die
Aussage „Nutzer bekommen Verbesserungen automatisch" belegt ist statt
behauptet.

- [ ] **Step 4: Aus einem fremden Projekt rendern**

In einem Verzeichnis, das nichts mit mockframe zu tun hat, in einer frischen
Claude-Code-Sitzung: einen iPhone-Screenshot bereitlegen und „mach mir daraus
ein Hero-Bild" sagen.

Expected: Der Agent ruft `uvx mockframe render … --auto-device`, das Bild
liegt im Projektordner, sonst ist dort nichts dazugekommen.

```bash
git status --short
```

Expected: nur das erzeugte PNG, kein `.venv`, kein geklontes Repo.

- [ ] **Step 5: Branch zusammenführen**

Ist der Durchlauf sauber, den Branch `spec/distribution` nach `main` bringen.
Vorher der vollständige Testlauf:

```bash
.venv/bin/pytest -q
```

---

## Was dieser Plan nicht enthält

Release-Automation über GitHub Actions. Das Härten der Erste-Minute-Erfahrung
(Fehlermeldung beim Aspect-Abbruch, Abdeckung von `--auto-device`). Das
Ablösen von scipy, das für einen einzigen `PchipInterpolator` rund 40 der 60
MB Kaltstart verursacht. Ein `/mockframe`-Slash-Kommando.

Alle vier sind verteidigbar und alle vier sind eigene Vorhaben.
