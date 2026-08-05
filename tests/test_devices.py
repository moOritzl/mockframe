"""Sanity of the device table. Cheap, and it catches typos."""
import pytest
from mockframe import devices as dev_table


@pytest.mark.parametrize("key", sorted(dev_table.DEVICES))
def test_entry_is_plausible(key):
    d = dev_table.DEVICES[key]
    assert 55 < d["w"] < 90, "implausible width"
    assert 120 < d["h"] < 180, "implausible height"
    assert 6 < d["t"] < 12, "implausible thickness"
    assert d["w"] < d["h"], "portrait orientation expected"
    assert d["bezel"] < d["r"], "bezel must be smaller than the corner radius"
    assert d["r"] * 2 < d["w"], "corner radius exceeds half the width"
    assert d.get("source"), "source missing: where do r and bezel come from?"


@pytest.mark.parametrize("key", sorted(dev_table.DEVICES))
def test_screen_aspect_matches_physical(key):
    """Native resolution and the display area have to agree."""
    d = dev_table.DEVICES[key]
    px = d["screen"][0] / d["screen"][1]
    mm = (d["w"] - 2 * d["bezel"]) / (d["h"] - 2 * d["bezel"])
    assert abs(px - mm) / px < 0.05, (
        "%s: pixel ratio %.4f vs. physical %.4f" % (key, px, mm))


def test_resolution_lookup():
    assert "iphone-16-pro" in dev_table.match_by_resolution((1206, 2622))
    assert dev_table.match_by_resolution((100, 100)) == []


def test_unknown_device_raises():
    with pytest.raises(KeyError):
        dev_table.get("nokia-3310")
