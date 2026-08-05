"""Software rasteriser with a z-buffer. No GPU required.

CAREFUL: the prototype's most expensive bug lived here.

w0 is the edge function for the edge v0->v1 and therefore the weight of v2,
NOT of v1. The mapping is:

    w1 -> v0        w2 -> v1        w0 -> v2

A mapping rotated by one position looks plausible at a glance, but it gives
every triangle a normal gradient pointing the wrong way. That shows up as a
ladder pattern along the tessellation grid. High-frequency energy metrics
barely register it; tests/test_convergence.py does.
"""
import numpy as np
from PIL import Image

from .shading import shade_metal


def rasterise(V_img, N_cam, F, size, base, cam, env=None, ss=3):
    """V_img: (V,3) as x_px, y_px, z_camera. cam: (cx, cy, focal) in output px.

    Returns an RGBA image of `size`, alpha taken from coverage.
    """
    W, H = size[0] * ss, size[1] * ss
    cx, cy, focal = cam[0] * ss, cam[1] * ss, cam[2] * ss

    zbuf = np.full((H, W), np.inf)
    col = np.zeros((H, W, 3), np.float32)
    hit = np.zeros((H, W), bool)

    P = np.asarray(V_img, float).copy()
    P[:, :2] *= ss
    tri, nrm = P[F], N_cam[F]

    # Backface culling in image space. Positive, because geometry.project
    # mirrors the image y axis.
    a = tri[:, 1, :2] - tri[:, 0, :2]
    b = tri[:, 2, :2] - tri[:, 0, :2]
    area = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
    keep = area > 0
    tri, nrm, area = tri[keep], nrm[keep], area[keep]

    for k in range(len(tri)):
        t, nn = tri[k], nrm[k]
        x0 = max(int(np.floor(t[:, 0].min())), 0)
        x1 = min(int(np.ceil(t[:, 0].max())) + 1, W)
        y0 = max(int(np.floor(t[:, 1].min())), 0)
        y1 = min(int(np.ceil(t[:, 1].max())) + 1, H)
        if x1 <= x0 or y1 <= y0:
            continue

        yy, xx = np.mgrid[y0:y1, x0:x1]
        px, py = xx + 0.5, yy + 0.5
        d = area[k]
        w0 = ((t[1, 0] - t[0, 0]) * (py - t[0, 1])
              - (t[1, 1] - t[0, 1]) * (px - t[0, 0])) / d
        w1 = ((t[2, 0] - t[1, 0]) * (py - t[1, 1])
              - (t[2, 1] - t[1, 1]) * (px - t[1, 0])) / d
        w2 = 1.0 - w0 - w1
        inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        if not inside.any():
            continue

        z = w1 * t[0, 2] + w2 * t[1, 2] + w0 * t[2, 2]
        sub = zbuf[y0:y1, x0:x1]
        upd = inside & (z < sub)
        if not upd.any():
            continue

        n = (w1[..., None] * nn[0] + w2[..., None] * nn[1] + w0[..., None] * nn[2])
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)

        # A real view ray per pixel. A constant (0,0,-1) would be wrong at
        # any finite focal length, and the narrow rail is sensitive to it.
        vd = np.stack([-(px - cx) / focal, (py - cy) / focal,
                       -np.ones_like(px)], -1)
        vd /= np.linalg.norm(vd, axis=-1, keepdims=True)

        c = shade_metal(n, vd, base, env)
        sub[upd] = z[upd]
        col[y0:y1, x0:x1][upd] = c[upd]
        hit[y0:y1, x0:x1][upd] = True

    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8))
    img = img.resize(size, Image.LANCZOS).convert("RGBA")
    img.putalpha(Image.fromarray((hit * 255).astype(np.uint8)).resize(size, Image.LANCZOS))
    return img
