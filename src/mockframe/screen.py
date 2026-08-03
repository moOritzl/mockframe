"""Screenshot auf die Glasebene legen.

Die Glasebene wird bewusst NICHT mitrasterisiert, sondern separat per
Vier-Punkt-Perspektivwarp komponiert. Sie ist planar, deshalb ist der Warp
exakt und schaerfer als eine Texturinterpolation ueber Dreiecke.
"""
import numpy as np
from PIL import Image, ImageDraw

from . import devices as dev_table


class AspectMismatch(ValueError):
    pass


def check_aspect(dev, shot_size, tolerance=0.02):
    """Wirft, wenn der Screenshot nicht zum Geraet passt.

    Stilles Strecken ist der schlimmste Fehlermodus: das Ergebnis sieht
    fast richtig aus, und Statusleisten-Text verraet es erst spaet.
    """
    want = dev["screen"][0] / dev["screen"][1]
    got = shot_size[0] / shot_size[1]
    if abs(want - got) / want > tolerance:
        hits = dev_table.match_by_resolution(shot_size)
        hint = (" Passt exakt zu: %s." % ", ".join(hits)) if hits else ""
        raise AspectMismatch(
            "Screenshot %dx%d (Verhaeltnis %.4f) passt nicht zu %s "
            "(erwartet %.4f).%s"
            % (shot_size[0], shot_size[1], got, dev["label"], want, hint))


def rounded_mask(size, radius, ss=4):
    w, h = size
    m = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * ss - 1, h * ss - 1],
                                        radius=radius * ss, fill=255)
    return m.resize((w, h), Image.LANCZOS)


def find_coeffs(dst, src):
    A, B = [], []
    for (xd, yd), (xs, ys) in zip(dst, src):
        A.append([xd, yd, 1, 0, 0, 0, -xs * xd, -xs * yd])
        A.append([0, 0, 0, xd, yd, 1, -ys * xd, -ys * yd])
        B += [xs, ys]
    return np.linalg.solve(np.array(A, float), np.array(B, float))


def warp(img, quad, canvas):
    src = [(0, 0), (img.width, 0), (img.width, img.height), (0, img.height)]
    c = find_coeffs([tuple(p) for p in quad], src)
    return img.transform(canvas, Image.PERSPECTIVE, c,
                         resample=Image.BICUBIC, fillcolor=(0, 0, 0, 0))


def build_front_face(dev, shot, ppm, sheen=True, strict=True):
    """Flache Frontflaeche im Geraetekoordinatensystem, spaeter gewarpt."""
    if strict:
        check_aspect(dev, shot.size)

    gi = dev_table.GLASS_INSET
    gw, gh = dev["w"] - 2 * gi, dev["h"] - 2 * gi
    W, H = int(round(gw * ppm)), int(round(gh * ppm))

    face = Image.new("RGBA", (W, H), (6, 6, 8, 255))
    face.putalpha(rounded_mask((W, H), (dev["r"] - gi) * ppm))

    ins = dev["bezel"] - gi
    sw, sh = int(round((gw - 2 * ins) * ppm)), int(round((gh - 2 * ins) * ppm))
    s = shot.convert("RGB").resize((sw, sh), Image.LANCZOS).convert("RGBA")
    s.putalpha(rounded_mask((sw, sh), max(dev["r"] - dev["bezel"], 1) * ppm))
    face.alpha_composite(s, (int(round(ins * ppm)), int(round(ins * ppm))))

    if sheen:
        yy, xx = np.mgrid[0:H, 0:W].astype(float)
        t = (xx / W) * 0.75 + (yy / H) * 0.25
        band = (np.exp(-((t - 0.26) / 0.11) ** 2) * 0.13
                + np.exp(-((t - 0.58) / 0.045) ** 2) * 0.06)
        a = np.clip(band, 0, 1) * 255 * (np.array(face.getchannel("A"), float) / 255)
        face.alpha_composite(Image.fromarray(
            np.dstack([np.full((H, W), 255, np.uint8)] * 3 + [a.astype(np.uint8)]),
            "RGBA"))
    return face
