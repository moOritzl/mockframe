"""Komposition: Hintergrund, Gehaeuse, Schatten, Glas."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from . import devices as dev_table
from .geometry import build_chassis, rot_matrix, project, face_quad
from .raster import rasterise
from .screen import build_front_face

# Kameradistanz in mm. Kurze Distanzen erzeugen starke Trapezverzerrung; bei
# 620 mm faechert die Oberkante sichtbar auf. Ab etwa 1100 mm sieht es wie
# ein Produktfoto aus.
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


def _gradient(size, cx, cy, colors):
    W, H = size
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    d = np.sqrt(((xx - cx) / W) ** 2 + ((yy - cy * 0.85) / H) ** 2)
    t = np.clip(d / 0.66, 0, 1)[..., None]
    c0 = np.array([int(colors[0][i:i + 2], 16) for i in (1, 3, 5)], float)
    c1 = np.array([int(colors[1][i:i + 2], 16) for i in (1, 3, 5)], float)
    return Image.fromarray((c0 * (1 - t) + c1 * t).astype(np.uint8)).convert("RGBA")


def render(shot, out=None, device="iphone-16-pro", preset="hero-left",
           size=(1400, 1750), bg="light", env=None, ppm=9.0, ss=3,
           n=768, strict=True, **overrides):
    """Rendert ein Bild. `shot` ist ein Pfad oder ein PIL-Image."""
    dev = dev_table.get(device)
    cam = dict(PRESETS[preset])
    cam.update({k: v for k, v in overrides.items() if k in cam})

    W, H = size
    cx, cy = W * 0.5, H * 0.47
    M = rot_matrix(cam["yaw"], cam["pitch"], cam["roll"])

    V, F, N = build_chassis(dev, n=n)
    Vp = project(V, M, cam["cam_dist"], cam["focal"], cx, cy)
    body = rasterise(Vp, N @ M.T, F, size, dev["finish"],
                     (cx, cy, cam["focal"]), env=env, ss=ss)

    colors = BACKGROUNDS[bg] if isinstance(bg, str) else bg
    canvas = (_gradient(size, cx, cy, colors) if colors
              else Image.new("RGBA", size, (0, 0, 0, 0)))

    if colors:
        sil = np.array(body.getchannel("A"))
        blur = Image.fromarray((sil / 255 * 120).astype(np.uint8))
        blur = blur.filter(ImageFilter.GaussianBlur(34))
        sh = Image.new("RGBA", size, (0, 0, 0, 0))
        sh.putalpha(blur)
        canvas.alpha_composite(sh.transform(size, Image.AFFINE,
                                            (1, 0, -22, 0, 1, -30),
                                            resample=Image.BILINEAR))
    canvas.alpha_composite(body)

    if not isinstance(shot, Image.Image):
        shot = Image.open(shot)
    gi = dev_table.GLASS_INSET
    quad = face_quad(dev, -dev["t"] / 2, M, cam["cam_dist"], cam["focal"],
                     cx, cy, inset=gi)
    face = build_front_face(dev, shot, ppm, strict=strict)
    canvas.alpha_composite(warp_face(face, quad, size))

    if out:
        # Zielordner anlegen wie `capture` es tut. Ausgabepfade wie
        # marketing/hero.png sind der Normalfall, wenn das Werkzeug aus einem
        # fremden Projekt heraus aufgerufen wird.
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        if str(out).lower().endswith(".png") and bg == "none":
            canvas.save(out)
        else:
            canvas.convert("RGB").save(out, quality=95)
    return canvas


def warp_face(face, quad, size):
    from .screen import warp
    return warp(face, quad, size)
