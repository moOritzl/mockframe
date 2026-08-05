"""Composition: background, housing, shadow, glass."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from . import devices as dev_table
from .geometry import build_chassis, rot_matrix, project, face_quad, crop_camera
from .raster import rasterise
from .screen import build_front_face

# Camera distance in mm. Short distances produce strong keystoning; at 620 mm
# the top edge visibly fans out. From roughly 1100 mm it reads like a product
# photograph.
PRESETS = {
    "hero-left":  dict(yaw=-24, pitch=3, roll=-5, cam_dist=1150, focal=10000),
    "hero-right": dict(yaw=24, pitch=3, roll=5, cam_dist=1150, focal=10000),
    "flat":       dict(yaw=0, pitch=0, roll=0, cam_dist=1400, focal=12000),
    "tilt-hard":  dict(yaw=-38, pitch=4, roll=-6, cam_dist=1000, focal=8600),
}

BACKGROUNDS = {
    "light": ("#eceff1", "#c4cace"),
    "dark":  ("#12191c", "#05080a"),
    "warm":  ("#efe9e3", "#cfc4b8"),
    "none":  None,
}

# Crop rects as fractions of the projected silhouette, for `crop_camera`.
#
# Values outside 0..1 ADD air rather than cutting into the device, which is what
# makes a rect usable as a default framing and not just as a tightening tool.
# The default one holds the whole device with an even margin; framing it by
# canvas size instead left the device at 49% of the width and the rest gradient.
DEFAULT_CROP = (-0.16, -0.08, 1.16, 1.08)

# A named zoom has to show screen content worth reading. Corner and island
# framings were built and dropped: they show the chassis and almost none of the
# app, and this tool exists to present a screenshot. `--crop` covers them for
# anyone who wants one anyway.
#
# The two are halves of the device and tile it exactly: top ends where bottom
# begins. A third each was tried first and cut most headlines mid-word.
ZOOMS = {
    "top":    (-0.10, -0.06, 1.10, 0.50),
    "bottom": (-0.10, 0.50, 1.10, 1.06),
}

# Only the width is an output size: it is the default `--width`. The height is
# the nominal frame the base camera projects into before `crop_camera` measures
# the silhouette, and it cancels out of the result, so the value is arbitrary.
# Every output size now follows from a crop rect.
DEFAULT_SIZE = (1400, 1750)

# Glass texture density in px/mm at zoom 1. Already about 1:1 with the output
# at default framing, which is why a close-up has to scale it.
BASE_PPM = 9.0

# The housing is rasterised and the glass is warped, so along their shared
# border two independently antialiased edges meet and their coverage sums to
# less than 1 — the background leaks through as a dashed hairline. Growing the
# glass outward by about a pixel hides the seam under the near-black bezel.
# Expressed in output pixels, not mm, so it holds at any zoom and device.
SEAM_PX = 1.0


def _gradient(size, colors):
    """Radial ramp, hotspot fixed to the canvas rather than to the camera.

    Pinned to the canvas so the background stays framed instead of swimming
    when a zoom moves the principal point. Identical to the old behaviour at
    zoom 1, where the two coincide.
    """
    W, H = size
    cx, cy = W * 0.5, H * 0.47 * 0.85     # 0.85 was applied inside the old call
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    d = np.sqrt(((xx - cx) / W) ** 2 + ((yy - cy) / H) ** 2)
    t = np.clip(d / 0.66, 0, 1)[..., None]
    c0 = np.array([int(colors[0][i:i + 2], 16) for i in (1, 3, 5)], float)
    c1 = np.array([int(colors[1][i:i + 2], 16) for i in (1, 3, 5)], float)
    return Image.fromarray((c0 * (1 - t) + c1 * t).astype(np.uint8)).convert("RGBA")


def render(shot, out=None, device="iphone-16-pro", preset="hero-left",
           size=None, bg="light", env=None, ppm=None, ss=3,
           n=768, strict=True, zoom=None, **overrides):
    """Render one image. `shot` is a path or a PIL image.

    `zoom` is a name from ZOOMS or a raw (x0, y0, x1, y1) rect, and None means
    DEFAULT_CROP. `size` is a (width, height) pair in which either entry may be
    None: the height follows from the crop rect unless one is given explicitly,
    so an output size is never a constant.
    """
    dev = dev_table.get(device)
    cam = dict(PRESETS[preset])
    cam.update({k: v for k, v in overrides.items() if k in cam})

    W = (size[0] if size else None) or DEFAULT_SIZE[0]
    H_req = size[1] if size else None

    M = rot_matrix(cam["yaw"], cam["pitch"], cam["roll"])
    V, F, N = build_chassis(dev, n=n)
    focal = cam["focal"]

    # Every framing is a crop rect, the default one included. A rect symmetric
    # about the silhouette centres the device by construction, which is what the
    # old default branch computed by measuring the outline and translating the
    # principal point onto it. Same guarantee, one code path.
    rect = (DEFAULT_CROP if zoom is None else
            ZOOMS[zoom] if isinstance(zoom, str) else tuple(zoom))
    # The base camera only fixes where the device sits in a nominal frame.
    # crop_camera measures the rect against the silhouette, so whatever cx/cy
    # are used here cancel out of its result.
    cx, cy = W * 0.5, DEFAULT_SIZE[1] * 0.47
    P = project(V, M, cam["cam_dist"], focal, cx, cy)
    out_size, cx, cy, focal, z = crop_camera(
        P, rect, W, cx, cy, focal, aspect=(W / H_req) if H_req else None)

    # A close-up puts the device partly outside the frame, and blurring a
    # silhouette the canvas has clipped invents a straight edge. Rasterise into
    # a padded canvas and crop back. Zero padding at zoom 1, so the existing
    # path keeps its cost and its output.
    blur_r = 34.0 * z
    P = project(V, M, cam["cam_dist"], focal, cx, cy)
    over = max(-P[:, 0].min(), -P[:, 1].min(),
               P[:, 0].max() - out_size[0], P[:, 1].max() - out_size[1], 0.0)
    m = int(min(over, 3 * blur_r)) + 1 if over > 0 else 0
    rsize = (out_size[0] + 2 * m, out_size[1] + 2 * m)

    Vp = project(V, M, cam["cam_dist"], focal, cx + m, cy + m)
    body = rasterise(Vp, N @ M.T, F, rsize, dev["finish"],
                     (cx + m, cy + m, focal), env=env, ss=ss)

    colors = BACKGROUNDS[bg] if isinstance(bg, str) else bg
    canvas = (_gradient(rsize, colors) if colors
              else Image.new("RGBA", rsize, (0, 0, 0, 0)))

    # The shadow does not depend on the background. A transparent render needs
    # it in the alpha channel too, otherwise the cutout floats above whatever
    # it is composited onto.
    sil = np.array(body.getchannel("A"))
    blur = Image.fromarray((sil / 255 * 120).astype(np.uint8))
    blur = blur.filter(ImageFilter.GaussianBlur(blur_r))
    sh = Image.new("RGBA", rsize, (0, 0, 0, 0))
    sh.putalpha(blur)
    canvas.alpha_composite(sh.transform(rsize, Image.AFFINE,
                                        (1, 0, -22 * z, 0, 1, -30 * z),
                                        resample=Image.BILINEAR))
    canvas.alpha_composite(body)

    if not isinstance(shot, Image.Image):
        shot = Image.open(shot)

    span = P[:, 0].max() - P[:, 0].min()
    gi = dev_table.GLASS_INSET - SEAM_PX * (dev["w"] / span)
    quad = face_quad(dev, -dev["t"] / 2, M, cam["cam_dist"], focal,
                     cx + m, cy + m, inset=gi)
    if ppm is None:
        # Capped at what the screenshot actually carries: a texture larger than
        # the source can fill costs memory and buys nothing.
        native = shot.width / (dev["w"] - 2 * dev["bezel"])
        ppm = min(BASE_PPM * z, native)
    face = build_front_face(dev, shot, ppm, strict=strict)
    canvas.alpha_composite(warp_face(face, quad, rsize))

    if m:
        canvas = canvas.crop((m, m, m + out_size[0], m + out_size[1]))

    if out:
        # Create the target directory, the way `capture` does. Output paths
        # like marketing/hero.png are the normal case when the tool is called
        # from somebody else's project.
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        if colors is None:
            canvas.save(out)
        else:
            canvas.convert("RGB").save(out, quality=95)
    return canvas


def warp_face(face, quad, size):
    from .screen import warp
    return warp(face, quad, size)
