"""Stilles Strecken ist der schlimmste Fehlermodus: das Ergebnis sieht fast
richtig aus. Deshalb muss der Mismatch hart fehlschlagen."""
import pytest
from PIL import Image

from mockframe import devices as dev_table
from mockframe.screen import check_aspect, build_front_face, AspectMismatch


def test_matching_shot_passes():
    check_aspect(dev_table.get("iphone-16-pro"), (1206, 2622))


def test_wrong_aspect_raises():
    with pytest.raises(AspectMismatch):
        check_aspect(dev_table.get("iphone-16-pro"), (750, 1334))


def test_error_message_is_actionable():
    """Die Meldung muss Groesse, Verhaeltnis und Zielgeraet nennen."""
    with pytest.raises(AspectMismatch) as e:
        check_aspect(dev_table.get("iphone-16-pro"), (750, 1334))
    msg = str(e.value)
    assert "750x1334" in msg and "iPhone 16 Pro" in msg


def test_error_suggests_a_matching_device(monkeypatch):
    """Passt die Aufloesung exakt zu einem anderen Geraet, wird es genannt.

    Alle aktuellen Eintraege sind 19.5:9, deshalb braucht es hier ein
    kuenstliches 4:3-Geraet.
    """
    fake = dict(dev_table.DEVICES["iphone-16-pro"])
    fake.update(screen=(1536, 2048), label="Fake Pad")
    monkeypatch.setitem(dev_table.DEVICES, "fake-pad", fake)
    with pytest.raises(AspectMismatch) as e:
        check_aspect(dev_table.get("iphone-16-pro"), (1536, 2048))
    assert "fake-pad" in str(e.value)


def test_allow_stretch_bypasses_the_guard():
    dev = dev_table.get("iphone-16-pro")
    shot = Image.new("RGB", (750, 1334), (10, 40, 40))
    with pytest.raises(AspectMismatch):
        build_front_face(dev, shot, 4.0, strict=True)
    assert build_front_face(dev, shot, 4.0, strict=False) is not None
