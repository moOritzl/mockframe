"""Stretching silently is the worst failure mode: the result looks almost
right. That is why a mismatch has to fail hard."""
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
    """The message has to name the size, the ratio and the target device."""
    with pytest.raises(AspectMismatch) as e:
        check_aspect(dev_table.get("iphone-16-pro"), (750, 1334))
    msg = str(e.value)
    assert "750x1334" in msg and "iPhone 16 Pro" in msg


def test_error_suggests_a_matching_device(monkeypatch):
    """If the resolution matches another device exactly, name it.

    Every current entry is 19.5:9, so this needs an artificial 4:3 device.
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
