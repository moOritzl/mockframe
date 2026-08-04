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
