"""Haelt Skill und Plugin-Manifest gegen den Code konsistent.

Der Skill wird auf fremden Rechnern ausgefuehrt. Fehler darin fallen lokal
per Definition nicht auf, weil lokal alles existiert. Deshalb Tests.
"""
import json
import re
import tomllib
from pathlib import Path

from mockframe.scene import PRESETS, BACKGROUNDS

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "mockframe" / "SKILL.md"
PLUGIN = ROOT / ".claude-plugin" / "plugin.json"
PYPROJECT = ROOT / "pyproject.toml"


def _text():
    return SKILL.read_text(encoding="utf-8")


def _abschnitt(text, ueberschrift):
    """Inhalt zwischen einer ##-Ueberschrift und der naechsten.

    Kennt keine Code-Fences: eine mit `## ` beginnende Zeile innerhalb
    eines ```-Blocks wuerde den Abschnitt vorzeitig beenden. Fuer diese
    Datei unkritisch, beim Erweitern beachten.
    """
    m = re.search(r"^## %s\n(.*?)(?=^## |\Z)" % re.escape(ueberschrift),
                  text, re.M | re.S)
    assert m, "Abschnitt '%s' fehlt in der SKILL.md" % ueberschrift
    return m.group(1)


def _codezeilen(text):
    """Nur Zeilen innerhalb von ```-Bloecken. Prosa ruft nichts auf."""
    zeilen, drin = [], False
    for z in text.splitlines():
        if z.lstrip().startswith("```"):
            drin = not drin
            continue
        if drin:
            zeilen.append(z)
    return zeilen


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
    abschnitt = _abschnitt(_text(), "Preset waehlen")
    fehlend = [k for k in list(PRESETS) + list(BACKGROUNDS)
               if "`%s`" % k not in abschnitt]
    assert not fehlend, (
        "Nicht im Abschnitt 'Preset waehlen' dokumentiert: %s. Eine "
        "Erwaehnung anderswo im Text erklaert dem Agenten nichts." % fehlend)


def test_presetabschnitt_nennt_nichts_erfundenes():
    """Die Gegenrichtung: kein Name im Abschnitt, den der Code nicht kennt."""
    bekannt = set(PRESETS) | set(BACKGROUNDS)
    genannt = set(re.findall(r"`([a-z][a-z-]*)`",
                             _abschnitt(_text(), "Preset waehlen")))
    unbekannt = sorted(genannt - bekannt)
    assert not unbekannt, (
        "Im Abschnitt 'Preset waehlen' genannt, aber im Code nicht "
        "vorhanden: %s. Der Abschnitt ist eine reine Vokabelliste. "
        "Kleingeschriebene Begriffe in Backticks liest dieser Test als "
        "Preset- oder Hintergrundnamen; alles andere gehoert in einen "
        "anderen Abschnitt. Flags mit fuehrendem Strich sind ausgenommen."
        % unbekannt)


def test_skill_ruft_ueber_uvx():
    """Genau ein Aufrufweg. Ein nackter Aufruf waere ein zweiter.

    Geprueft werden nur Codezeilen. In Prosa steht der Name des Werkzeugs
    haeufig am Zeilenanfang, ohne dass dort etwas aufgerufen wird.
    """
    text = _text()
    assert "uvx mockframe" in text
    for zeile in _codezeilen(text):
        for treffer in re.finditer(r"\bmockframe\b", zeile):
            davor = zeile[:treffer.start()].rstrip()
            assert davor.endswith("uvx"), (
                "Aufruf ohne uvx in einer Codezeile der SKILL.md: %r. Auf "
                "fremden Rechnern liegt mockframe nicht im PATH."
                % zeile.strip())


def test_plugin_manifest_ist_vollstaendig():
    """Die Plugin-Version zaehlt unabhaengig von der Version in pyproject.

    Sie steigt, wenn sich der Text der SKILL.md aendert, nicht wenn das Paket
    ein Release bekommt. Dass beide gerade 0.1.0 sind, ist Zufall.
    """
    d = json.loads(PLUGIN.read_text(encoding="utf-8"))

    assert d["name"] == "mockframe"
    # Dreiteilig ist Projektregel, keine Vorgabe von Claude Code: das laedt
    # jede nichtleere Zeichenkette. Ein Suffix wie 0.1.0rc1 wuerde die
    # Reihenfolge zweier Plugin-Versionen mehrdeutig machen.
    assert re.match(r"^\d+\.\d+\.\d+$", d["version"]), \
        "Version muss dreiteilig sein (Projektregel)"
    assert d["description"].strip()
    assert d["license"] == "MIT"


def test_manifest_zeigt_auf_das_richtige_repo():
    """Ein Tippfehler hier zerlegt jede Installation, ohne lokal aufzufallen."""
    d = json.loads(PLUGIN.read_text(encoding="utf-8"))
    erwartet = "https://github.com/moOritzl/mockframe"

    assert d["homepage"] == erwartet
    assert d["repository"] == erwartet


def test_paketname_und_kommando_passen_zum_skill():
    """Ein umbenanntes Paket macht jedes `uvx mockframe` im Skill falsch.

    Der Skill nennt das Kommando als Zeichenkette. Wird `[project] name` oder
    der Eintrag in `[project.scripts]` geaendert, faellt das nirgends auf:
    lokal laeuft weiter die editierbare Installation, und der Skill zeigt auf
    ein Paket, das es unter dem Namen nicht mehr gibt.
    """
    pp = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))
    name = pp["project"]["name"]

    assert name == json.loads(PLUGIN.read_text(encoding="utf-8"))["name"], \
        "Paketname und Plugin-Name laufen auseinander"
    assert name in pp["project"]["scripts"], \
        "Das Paket definiert kein Kommando mit seinem eigenen Namen"
    assert "uvx %s" % name in _text(), \
        "Die SKILL.md ruft ein anderes Kommando als das Paket bereitstellt"
