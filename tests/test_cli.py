"""CLI behaviour that only shows up outside the project folder.

The skill calls `mockframe` from the user's own project, not from the
mockframe repo. Output paths then point into subfolders that do not exist yet.
That must not produce a traceback.
"""
import pytest
from PIL import Image

from mockframe import devices as dev_table
from mockframe.cli import main

SMALL = ["--width", "120", "--height", "150", "--supersample", "1"]


@pytest.fixture
def shot(tmp_path):
    w, h = dev_table.DEVICES["iphone-16-pro"]["screen"]
    p = tmp_path / "app.png"
    Image.new("RGB", (w, h), (20, 90, 160)).save(p)
    return p


def test_creates_missing_output_directory(shot, tmp_path):
    out = tmp_path / "marketing" / "images" / "hero.png"
    assert not out.parent.exists()

    main(["render", str(shot), "--auto-device", "-o", str(out)] + SMALL)

    assert out.is_file(), "output missing even though the run succeeded"
    assert Image.open(out).size == (120, 150)


def test_aspect_mismatch_exits_without_writing(shot, tmp_path):
    """The abort must not leave half a file behind."""
    wide = tmp_path / "wide.png"
    Image.new("RGB", (1920, 1080), (30, 30, 30)).save(wide)
    out = tmp_path / "out" / "hero.png"

    with pytest.raises(SystemExit) as e:
        main(["render", str(wide), "--device", "iphone-16-pro",
              "-o", str(out)] + SMALL)

    assert e.value.code != 0
    assert not out.exists()
    assert not out.parent.exists(), \
        "the abort left an empty directory behind"


def test_hdri_synth_writes_npy(tmp_path):
    """The skill calls this through uvx, so it has to ship in the package."""
    import numpy as np

    out = tmp_path / "maps" / "studio.npy"

    main(["hdri-synth", str(out)])

    assert out.is_file()
    assert np.load(out).shape == (512, 1024, 3)
