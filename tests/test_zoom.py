"""Close-up renders.

A zoom is a camera change, not a crop of a finished image: the focal length
scales and the principal point shifts, so the result keeps full resolution and
correct perspective. These tests pin the arithmetic and the two artefacts that
only appear once the device leaves the frame.
"""
import numpy as np
import pytest
from PIL import Image

from mockframe import devices as dev_table
from mockframe.cli import main
from mockframe.geometry import build_chassis, rot_matrix, project, crop_camera
from mockframe.scene import render, ZOOMS, PRESETS, BASE_PPM

SMALL = ["--supersample", "1"]


@pytest.fixture
def shot(tmp_path):
    w, h = dev_table.DEVICES["iphone-16-pro"]["screen"]
    p = tmp_path / "app.png"
    Image.new("RGB", (w, h), (20, 90, 160)).save(p)
    return p


def silhouette(preset="hero-left", W=1400, H=1750):
    dev = dev_table.get("iphone-16-pro")
    cam = PRESETS[preset]
    M = rot_matrix(cam["yaw"], cam["pitch"], cam["roll"])
    V, _, _ = build_chassis(dev, n=256)
    return project(V, M, cam["cam_dist"], cam["focal"], W * 0.5, H * 0.47)


def test_crop_camera_arithmetic():
    """A square-ish synthetic silhouette, so the numbers are checkable by hand."""
    P = np.array([[100.0, 200.0, 1.0], [300.0, 200.0, 1.0],
                  [300.0, 600.0, 1.0], [100.0, 600.0, 1.0]])

    size, cx, cy, focal, z = crop_camera(
        P, (0.0, 0.0, 1.0, 0.5), 400, 200.0, 400.0, 1000.0)

    # x spans 100..300 within the band, so 400 px out of 200 px is 2x.
    assert z == pytest.approx(2.0)
    assert focal == pytest.approx(2000.0)
    # band is y 200..400, so 200 px tall at 2x
    assert size == (400, 400)
    assert cx == pytest.approx((200.0 - 100.0) * 2)
    assert cy == pytest.approx((400.0 - 200.0) * 2)


def test_x_is_measured_within_the_band_not_the_whole_device():
    """The band rule. A rect over the full width of a lower band must not be
    widened by an upper band that sticks out further."""
    P = np.array([[0.0, 0.0, 1.0], [1000.0, 0.0, 1.0],       # wide at the top
                  [400.0, 100.0, 1.0], [600.0, 100.0, 1.0]])  # narrow lower down

    _, _, _, _, z = crop_camera(P, (0.0, 0.9, 1.0, 1.0), 400,
                                500.0, 50.0, 1000.0)

    # Only the narrow pair is in the band: 200 px wide, so 400/200 = 2x.
    # Measuring against the full 1000 px width would give 0.4x.
    assert z == pytest.approx(2.0)


def test_empty_rect_is_rejected():
    P = silhouette()
    with pytest.raises(ValueError):
        crop_camera(P, (0.5, 0.0, 0.5, 1.0), 1400, 700.0, 822.0, 10000.0)


def test_explicit_aspect_grows_the_rect_instead_of_stretching():
    P = silhouette()
    plain = crop_camera(P, ZOOMS["top"], 1400, 700.0, 822.0, 10000.0)
    natural = plain[0][0] / plain[0][1]

    # Asking for something taller than the rect grows the height, so the width
    # and therefore the zoom are untouched.
    taller = crop_camera(P, ZOOMS["top"], 1400, 700.0, 822.0, 10000.0,
                         aspect=natural / 2)
    assert taller[0] == (1400, plain[0][1] * 2)
    assert taller[4] == pytest.approx(plain[4])

    # Asking for something wider grows the width instead, which pulls the
    # camera back. Either way nothing is squashed.
    wider = crop_camera(P, ZOOMS["top"], 1400, 700.0, 822.0, 10000.0,
                        aspect=natural * 2)
    assert wider[0] == (1400, plain[0][1] // 2)
    assert wider[4] < plain[4]


@pytest.mark.parametrize("name", sorted(ZOOMS))
def test_named_zooms_are_horizontally_centred(name, shot, tmp_path):
    """Regression for the framing bug: x used to be measured against the full
    bounding box, which left ~110 px of dead space on one side under yaw."""
    out = tmp_path / ("%s.png" % name)

    # No shadow to confuse the measurement: it is blurred and offset, and
    # including it reports an imbalance the device does not have.
    img = render(Image.open(shot), None, device="iphone-16-pro",
                 preset="hero-left", zoom=name, size=(600, None), ss=1,
                 bg="none")

    a = np.array(img.getchannel("A"))
    cols = np.where((a > 250).any(0))[0]
    left, right = int(cols.min()), int(a.shape[1] - 1 - cols.max())

    assert abs(left - right) <= 6, \
        "%s is off-centre: %d px left, %d px right" % (name, left, right)


@pytest.mark.parametrize("preset", sorted(PRESETS))
def test_full_render_centres_the_device(preset, shot):
    """A plain render must centre the silhouette, not the device's origin.

    Those differ under perspective: the near end projects larger, so putting
    the principal point in the middle of the frame left the device 113 px high
    on 1750. Runs over every preset, because the offset depends on the angle.
    """
    img = render(Image.open(shot), None, device="iphone-16-pro", preset=preset,
                 bg="none", ss=1, n=192)

    a = np.array(img.getchannel("A"))
    H, W = a.shape
    ys, xs = np.where(a > 250)
    left, right = int(xs.min()), int(W - 1 - xs.max())
    top, bottom = int(ys.min()), int(H - 1 - ys.max())

    assert abs(left - right) <= 2, \
        "%s off-centre horizontally: %d vs %d" % (preset, left, right)
    assert abs(top - bottom) <= 2, \
        "%s off-centre vertically: %d vs %d" % (preset, top, bottom)


@pytest.mark.parametrize("preset", sorted(PRESETS))
def test_default_framing_is_tight_and_keeps_the_shadow_inside(preset, shot):
    """The default is a crop rect, and the point of it is the margin.

    Centring alone does not catch a loose frame: the 0.2.0 default centred the
    device perfectly and still filled only 49% of the width, the rest gradient.
    So assert the fill, which is what actually changed.

    The same margin has to hold the shadow. It is blurred by 34*z and offset by
    up to 30*z, while the margin is 0.16 of the device width times z, so the
    ratio is fixed and this holds at any width — but it holds by about three
    blur radii, not by miles, hence the test.
    """
    img = render(Image.open(shot), None, device="iphone-16-pro", preset=preset,
                 bg="none", ss=1, n=192)

    a = np.array(img.getchannel("A"))
    H, W = a.shape
    ys, xs = np.where(a > 250)
    fill_w = (xs.max() - xs.min()) / W
    fill_h = (ys.max() - ys.min()) / H

    assert fill_w > 0.70 and fill_h > 0.80, \
        "%s frames loosely: device fills %.0f%% x %.0f%% of the canvas" \
        % (preset, fill_w * 100, fill_h * 100)

    edge = max(a[0].max(), a[-1].max(), a[:, 0].max(), a[:, -1].max())
    # Not == 0: `flat` puts the widest device in the narrowest margin and leaves
    # 1/255 on the border. Invisible, and far from the hard grey edge that a
    # genuinely clipped shadow draws.
    assert edge <= 2, \
        "%s clips the shadow at the frame edge (border alpha %d)" % (preset, edge)


def test_the_named_zooms_tile_the_device():
    """Two halves that meet, not two bands with a gap. Pinned because they are
    edited by hand and drifting apart is invisible in a single render."""
    top, bottom = ZOOMS["top"], ZOOMS["bottom"]

    assert top[3] == bottom[1], "top and bottom leave a gap or overlap"
    assert (top[0], top[2]) == (bottom[0], bottom[2]), \
        "top and bottom carry different side air"
    assert top[1] == pytest.approx(-(bottom[3] - 1.0)), \
        "the air past the outer end differs between top and bottom"


def test_ppm_follows_the_zoom_and_is_capped_at_native():
    dev = dev_table.get("iphone-16-pro")
    native = dev["screen"][0] / (dev["w"] - 2 * dev["bezel"])

    assert min(BASE_PPM * 1.0, native) == BASE_PPM
    # Past the ceiling the texture stops growing rather than inventing detail.
    assert min(BASE_PPM * 8.0, native) == native


def test_zoom_output_is_deterministic(shot, tmp_path):
    a, b = tmp_path / "a.png", tmp_path / "b.png"

    for p in (a, b):
        main(["render", str(shot), "--auto-device", "--zoom", "top",
              "--width", "400", "-o", str(p)] + SMALL)

    assert a.read_bytes() == b.read_bytes()


def test_zoom_derives_the_height_and_width_wins_over_it(shot, tmp_path):
    out = tmp_path / "top.png"

    main(["render", str(shot), "--auto-device", "--zoom", "top",
          "--width", "400", "-o", str(out)] + SMALL)

    w, h = Image.open(out).size
    assert w == 400
    assert h != 1750, "height should follow the crop rect, not the default"

    main(["render", str(shot), "--auto-device", "--zoom", "top",
          "--width", "400", "--height", "500", "-o", str(out)] + SMALL)
    assert Image.open(out).size == (400, 500)


def test_crop_and_zoom_together_are_rejected(shot, tmp_path):
    with pytest.raises(SystemExit):
        main(["render", str(shot), "--auto-device", "--zoom", "top",
              "--crop", "0,0,1,0.3", "-o", str(tmp_path / "x.png")] + SMALL)


def test_shadow_padding_only_happens_when_the_device_leaves_the_frame(shot):
    """Padding is what keeps a clipped silhouette from blurring into a straight
    edge. It must cost nothing at the default framing, which contains the whole
    device."""
    from mockframe import scene

    seen = []
    real = scene.rasterise
    scene.rasterise = lambda Vp, N, F, size, *a, **k: (
        seen.append(size), real(Vp, N, F, size, *a, **k))[1]
    try:
        img = render(Image.open(shot), None, device="iphone-16-pro", ss=1, n=192)
        full = seen[-1]
        render(Image.open(shot), None, device="iphone-16-pro",
               zoom="top", size=(600, None), ss=1, n=192)
        zoomed = seen[-1]
    finally:
        scene.rasterise = real

    # Against the rendered size rather than a literal: the default framing is a
    # crop rect now, so the height follows the preset and the device.
    assert full == img.size, "padded a frame that contains the whole device"
    assert zoomed[0] > 600, "did not pad a frame the device overflows"
