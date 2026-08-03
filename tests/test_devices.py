"""Plausibilitaet der Geraetetabelle. Billig und faengt Tippfehler."""
import pytest
from mockframe import devices as dev_table


@pytest.mark.parametrize("key", sorted(dev_table.DEVICES))
def test_entry_is_plausible(key):
    d = dev_table.DEVICES[key]
    assert 55 < d["w"] < 90, "Breite unplausibel"
    assert 120 < d["h"] < 180, "Hoehe unplausibel"
    assert 6 < d["t"] < 12, "Dicke unplausibel"
    assert d["w"] < d["h"], "Hochformat erwartet"
    assert d["bezel"] < d["r"], "Bezel muss kleiner als der Eckradius sein"
    assert d["r"] * 2 < d["w"], "Eckradius groesser als die halbe Breite"
    assert d.get("source"), "Quelle fehlt: woher stammen r und bezel?"


@pytest.mark.parametrize("key", sorted(dev_table.DEVICES))
def test_screen_aspect_matches_physical(key):
    """Native Aufloesung und die Displayflaeche muessen zusammenpassen."""
    d = dev_table.DEVICES[key]
    px = d["screen"][0] / d["screen"][1]
    mm = (d["w"] - 2 * d["bezel"]) / (d["h"] - 2 * d["bezel"])
    assert abs(px - mm) / px < 0.05, (
        "%s: Pixelverhaeltnis %.4f vs. physisch %.4f" % (key, px, mm))


def test_resolution_lookup():
    assert "iphone-16-pro" in dev_table.match_by_resolution((1206, 2622))
    assert dev_table.match_by_resolution((100, 100)) == []


def test_unknown_device_raises():
    with pytest.raises(KeyError):
        dev_table.get("nokia-3310")
