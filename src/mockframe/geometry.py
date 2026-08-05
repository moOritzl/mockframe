"""Procedural housing mesh and camera projection.

The housing is a rounded rect extruded along the edge profile in
devices.EDGE_PROFILE. Normals are computed ANALYTICALLY, not averaged from
neighbouring facets. That is why no faceting shows on the side rail, and it is
why test_convergence passes.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator

from . import devices as dev_table


def rounded_rect_ring(w, h, r, n=768):
    """n points around a rounded rect, plus the exact 2D outward normal each.

    Returns (pts (n,2), normals (n,2)). The ordering is consistent across all
    rings so that neighbouring rings can be stitched into quads.
    """
    hw, hh = w / 2 - r, h / 2 - r
    per = n // 8
    pts, nrm = [], []

    def arc(cx, cy, a0, a1):
        a = np.linspace(np.radians(a0), np.radians(a1), per, endpoint=False)
        return (np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1),
                np.stack([np.cos(a), np.sin(a)], 1))

    def line(p0, p1, nvec):
        t = np.linspace(0, 1, per, endpoint=False)[:, None]
        p = np.array(p0) + (np.array(p1) - np.array(p0)) * t
        return p, np.repeat(np.array([nvec], float), per, 0)

    for seg in [line((w / 2, -hh), (w / 2, hh), (1, 0)),
                arc(hw, hh, 0, 90),
                line((hw, h / 2), (-hw, h / 2), (0, 1)),
                arc(-hw, hh, 90, 180),
                line((-w / 2, hh), (-w / 2, -hh), (-1, 0)),
                arc(-hw, -hh, 180, 270),
                line((-hw, -h / 2), (hw, -h / 2), (0, -1)),
                arc(hw, -hh, 270, 360)]:
        pts.append(seg[0])
        nrm.append(seg[1])
    return np.concatenate(pts, 0), np.concatenate(nrm, 0)


def build_chassis(dev, n=768, stations=40):
    """Mesh of the housing.

    Returns verts (V,3) in mm, faces (F,3), normals (V,3).

    The edge profile is interpolated onto `stations` stations with PCHIP.
    PCHIP rather than a spline because it does not overshoot: the flat rail
    has to stay flat.
    """
    prof = np.array(dev_table.EDGE_PROFILE, float)
    u = np.linspace(0, 1, len(prof))
    uu = np.linspace(0, 1, stations)
    d_of = PchipInterpolator(u, prof[:, 0])
    z_of = PchipInterpolator(u, prof[:, 1])
    d, zf = d_of(uu), z_of(uu)
    dd = d_of.derivative()(uu)
    dz = z_of.derivative()(uu) * dev["t"]

    # In the (radial, z) plane the outward normal is perpendicular to the
    # profile tangent. Radius grows outward while the inset grows inward,
    # hence (dz, dd) and not (dz, -dd).
    nr, nz = dz, dd
    ln = np.hypot(nr, nz)
    nr, nz = nr / ln, nz / ln

    rings, norms = [], []
    for i in range(stations):
        ring, out2d = rounded_rect_ring(dev["w"] - 2 * d[i],
                                        dev["h"] - 2 * d[i],
                                        max(dev["r"] - d[i], 0.35), n)
        rings.append(np.hstack([ring, np.full((len(ring), 1), zf[i] * dev["t"])]))
        norms.append(np.hstack([out2d * nr[i], np.full((len(out2d), 1), nz[i])]))

    V = np.concatenate(rings, 0)
    N = np.concatenate(norms, 0)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)

    R, M = stations, n
    tris = []
    for i in range(R - 1):
        a = i * M + np.arange(M)
        b = i * M + (np.arange(M) + 1) % M
        c = (i + 1) * M + np.arange(M)
        e = (i + 1) * M + (np.arange(M) + 1) % M
        tris.append(np.stack([a, b, e], 1))
        tris.append(np.stack([a, e, c], 1))
    return V, np.concatenate(tris, 0), N


def rot_matrix(yaw, pitch, roll):
    y, p, r = np.radians([yaw, pitch, roll])
    Ry = np.array([[np.cos(y), 0, np.sin(y)], [0, 1, 0], [-np.sin(y), 0, np.cos(y)]])
    Rx = np.array([[1, 0, 0], [0, np.cos(p), -np.sin(p)], [0, np.sin(p), np.cos(p)]])
    Rz = np.array([[np.cos(r), -np.sin(r), 0], [np.sin(r), np.cos(r), 0], [0, 0, 1]])
    return Rz @ Rx @ Ry


def project(P3, M, cam_dist, focal, cx, cy):
    """Pinhole camera. Returns (N,3): x_px, y_px, z_camera.

    The image y axis points down, hence the minus sign. That is exactly why
    front faces wind POSITIVELY in image space, which raster.py relies on when
    culling.
    """
    P = np.asarray(P3, float) @ M.T
    P[:, 2] += cam_dist
    return np.stack([focal * P[:, 0] / P[:, 2] + cx,
                     -focal * P[:, 1] / P[:, 2] + cy,
                     P[:, 2]], 1)


def crop_camera(P, rect, W, cx, cy, focal, aspect=None):
    """Turn a crop rect into a zoomed camera. Returns (size, cx, cy, focal, z).

    `P` is the silhouette already projected at the base camera. `rect` is
    (x0, y0, x1, y1) as fractions, and the two axes are NOT measured the same
    way: y selects a band off the full silhouette, x is measured against the
    device's extent WITHIN that band.

    Measuring x against the full bounding box looks equivalent and is not. Yaw
    and roll push the top of the phone away from the horizontal middle of the
    whole device, so a full-width band crop would leave dead space on one side
    and clip tight on the other.

    Values outside 0..1 are how a rect asks for air around the phone. With
    `aspect` (width / height) the rect grows about its centre to reach that
    ratio, so an explicit output height never stretches the image.
    """
    P = np.asarray(P, float)
    ys = P[:, 1]
    by0, bh = ys.min(), ys.max() - ys.min()
    y0, y1 = by0 + rect[1] * bh, by0 + rect[3] * bh

    band = P[(ys >= y0) & (ys <= y1)]
    if not len(band):
        raise ValueError("crop rect %r selects no part of the device" % (rect,))
    bx0 = band[:, 0].min()
    bw = band[:, 0].max() - bx0
    x0, x1 = bx0 + rect[0] * bw, bx0 + rect[2] * bw

    if x1 <= x0 or y1 <= y0:
        raise ValueError("crop rect %r is empty; x0 < x1 and y0 < y1 required"
                         % (rect,))

    if aspect:
        cw, ch = x1 - x0, y1 - y0
        if cw / ch > aspect:
            g = (cw / aspect - ch) / 2
            y0, y1 = y0 - g, y1 + g
        else:
            g = (ch * aspect - cw) / 2
            x0, x1 = x0 - g, x1 + g

    # Plain floats, not numpy scalars: these reach PIL, which type-checks the
    # blur radius against a tuple and raises on an ndarray comparison.
    z = float(W / (x1 - x0))
    return ((int(W), int(round((y1 - y0) * z))),
            float((cx - x0) * z), float((cy - y0) * z), float(focal * z), z)


def face_quad(dev, z_local, M, cam_dist, focal, cx, cy, inset=0.0):
    """The four corners of the device face at z_local, in image coordinates."""
    hw = dev["w"] / 2 - inset
    hh = dev["h"] / 2 - inset
    pts = np.array([[-hw, hh, z_local], [hw, hh, z_local],
                    [hw, -hh, z_local], [-hw, -hh, z_local]], float)
    return project(pts, M, cam_dist, focal, cx, cy)[:, :2]
