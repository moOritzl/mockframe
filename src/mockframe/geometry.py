"""Prozedurales Gehaeuse-Mesh und Kameraprojektion.

Das Gehaeuse ist ein Rounded Rect, extrudiert entlang des Kantenprofils aus
devices.EDGE_PROFILE. Normalen werden ANALYTISCH berechnet, nicht ueber
Nachbarfacetten gemittelt. Das ist der Grund, warum keine Facettenspuren auf
der Seitenschiene auftreten, und es ist der Grund, warum test_convergence
gruen ist.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator

from . import devices as dev_table


def rounded_rect_ring(w, h, r, n=768):
    """n Punkte um ein Rounded Rect plus die exakte 2D-Aussennormale je Punkt.

    Rueckgabe: (pts (n,2), normals (n,2)). Reihenfolge ist konsistent ueber
    alle Ringe, damit sich benachbarte Ringe zu Quads vernaehen lassen.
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
    """Mesh des Gehaeuses.

    Rueckgabe: verts (V,3) in mm, faces (F,3), normals (V,3).

    Das Kantenprofil wird per PCHIP auf `stations` Stuetzstellen interpoliert.
    PCHIP statt Spline, weil es nicht ueberschwingt: die flache Schiene soll
    flach bleiben.
    """
    prof = np.array(dev_table.EDGE_PROFILE, float)
    u = np.linspace(0, 1, len(prof))
    uu = np.linspace(0, 1, stations)
    d_of = PchipInterpolator(u, prof[:, 0])
    z_of = PchipInterpolator(u, prof[:, 1])
    d, zf = d_of(uu), z_of(uu)
    dd = d_of.derivative()(uu)
    dz = z_of.derivative()(uu) * dev["t"]

    # Aussennormale in der (radial, z)-Ebene steht senkrecht auf der
    # Profiltangente. Radial waechst nach aussen, der Einzug nach innen,
    # daher (dz, dd) und nicht (dz, -dd).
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
    """Lochkamera. Rueckgabe (N,3): x_px, y_px, z_kamera.

    Die Bild-y-Achse zeigt nach unten, deshalb das Minus. Genau daher winden
    Vorderflaechen im Bildraum POSITIV, was raster.py beim Culling annimmt.
    """
    P = np.asarray(P3, float) @ M.T
    P[:, 2] += cam_dist
    return np.stack([focal * P[:, 0] / P[:, 2] + cx,
                     -focal * P[:, 1] / P[:, 2] + cy,
                     P[:, 2]], 1)


def face_quad(dev, z_local, M, cam_dist, focal, cx, cy, inset=0.0):
    """Die vier Ecken der Geraeteflaeche auf Hoehe z_local, als Bildkoordinaten."""
    hw = dev["w"] / 2 - inset
    hh = dev["h"] / 2 - inset
    pts = np.array([[-hw, hh, z_local], [hw, hh, z_local],
                    [hw, -hh, z_local], [-hw, -hh, z_local]], float)
    return project(pts, M, cam_dist, focal, cx, cy)[:, :2]
