"""`--bg none` has to produce a cutout somebody can actually composite.

The shadow used to sit inside the `if colors:` branch, so choosing a
transparent background silently dropped it too. The two are unrelated: a
cutout without a contact shadow floats above whatever it is placed on.
"""
import numpy as np
import pytest
from PIL import Image

from mockframe import devices as dev_table
from mockframe.cli import main
from mockframe.scene import render

SMALL = ["--width", "120", "--height", "150", "--supersample", "1"]

# The device projects to a fixed ~678x1357 px, so a small frame is entirely
# covered by it and has no background left to be transparent. Anything
# asserting about background pixels has to render at the real default framing.
FULL = ["--supersample", "1"]


@pytest.fixture
def shot(tmp_path):
    w, h = dev_table.DEVICES["iphone-16-pro"]["screen"]
    p = tmp_path / "app.png"
    Image.new("RGB", (w, h), (20, 90, 160)).save(p)
    return p


def alpha(img):
    return np.array(img.getchannel("A"))


def test_transparent_render_carries_the_shadow(shot, tmp_path):
    out = tmp_path / "cut.png"

    main(["render", str(shot), "--auto-device", "--bg", "none",
          "-o", str(out)] + FULL)

    a = alpha(Image.open(out))
    assert (a == 255).any(), "nothing opaque: the device is missing"
    assert (a == 0).any(), "nothing transparent: the background was filled in"

    # A hard-edged cutout has partial alpha only on the antialiased outline,
    # which is a fraction of a percent. The blurred shadow covers far more.
    partial = ((a > 0) & (a < 255)).mean()
    assert partial > 0.05, \
        "only %.4f of pixels are partially transparent, so the shadow is " \
        "missing from the alpha channel" % partial


def test_opaque_backgrounds_stay_opaque(shot, tmp_path):
    """Hoisting the shadow must not punch holes in a normal render."""
    out = tmp_path / "hero.png"

    main(["render", str(shot), "--auto-device", "--bg", "light",
          "-o", str(out)] + SMALL)

    im = Image.open(out)
    assert im.mode == "RGB"


def test_python_api_keeps_alpha_without_the_string(shot, tmp_path):
    """render(bg=None) used to be flattened, because the check was bg == 'none'."""
    out = tmp_path / "api.png"

    render(Image.open(shot), out, device="iphone-16-pro", bg=None,
           ss=1, n=192)

    assert Image.open(out).mode == "RGBA"
    assert (alpha(Image.open(out)) == 0).any()


def test_transparent_into_a_jpeg_aborts(shot, tmp_path):
    """JPEG cannot store alpha, and compositing onto black silently is worse."""
    out = tmp_path / "cut.jpg"

    with pytest.raises(SystemExit) as e:
        main(["render", str(shot), "--auto-device", "--bg", "none",
              "-o", str(out)] + SMALL)

    assert "png" in str(e.value).lower()
    assert not out.exists()
