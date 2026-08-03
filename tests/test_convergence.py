"""Der wichtigste Test im Repo.

Bei korrekter barycentrischer Interpolation und analytischen Normalen darf
das Bild NICHT von der Dreieckszahl abhaengen. Weicht es ab, stimmt etwas an
raster.py oder geometry.py nicht.

Dieser Test wurde geschrieben, nachdem eine falsche Gewicht-zu-Vertex-
Zuordnung in raster.py wochenlang unbemerkt geblieben waere: sie war im Bild
deutlich sichtbar, aber Metriken wie Hochfrequenzenergie fielen nur von 2.93
auf 2.47. Der Konvergenztest faellt dagegen eindeutig durch.
"""
import numpy as np
import pytest

from mockframe import devices as dev_table
from mockframe.geometry import build_chassis, rot_matrix, project
from mockframe.raster import rasterise

SIZE = (700, 875)
CAM = dict(yaw=-24, pitch=3, roll=-5, cam_dist=1150, focal=5000)


def _render_body(n):
    dev = dev_table.get("iphone-16-pro")
    cx, cy = SIZE[0] * 0.5, SIZE[1] * 0.47
    M = rot_matrix(CAM["yaw"], CAM["pitch"], CAM["roll"])
    V, F, N = build_chassis(dev, n=n)
    Vp = project(V, M, CAM["cam_dist"], CAM["focal"], cx, cy)
    img = rasterise(Vp, N @ M.T, F, SIZE, dev["finish"],
                    (cx, cy, CAM["focal"]), ss=2)
    return (np.asarray(img.convert("RGB"), float).mean(2),
            np.asarray(img.getchannel("A"), float))


def test_shading_is_tessellation_independent():
    lo, alo = _render_body(256)
    hi, ahi = _render_body(1024)

    # Nur voll abgedeckte Pixel vergleichen. An der Silhouette unterscheiden
    # sich die Bilder legitim, weil die Kontur feiner aufgeloest wird.
    # Das Mesh hat keine Deckflaechen: nur das Kantenband ist Geometrie, die
    # Vorderseite deckt spaeter das Glas ab. Verglichen wird also die Schiene.
    interior = (alo > 250) & (ahi > 250)
    assert interior.sum() > 4000, "zu wenig Flaeche zum Vergleichen"

    diff = np.abs(lo - hi)[interior]
    assert diff.mean() < 0.10, (
        "Shading haengt von der Tessellierung ab (mittlere Abweichung %.3f "
        "von 255). Verdacht: Gewicht-zu-Vertex-Zuordnung in raster.py oder "
        "gemittelte statt analytische Normalen in geometry.py." % diff.mean())


def test_normals_are_unit_and_outward():
    dev = dev_table.get("iphone-16-pro")
    V, F, N = build_chassis(dev, n=256)
    assert np.allclose(np.linalg.norm(N, axis=1), 1.0, atol=1e-6)

    # Auf der flachen Schiene zeigt die Normale radial nach aussen.
    i = int(np.argmax(V[:, 0]))
    assert N[i][0] > 0.95, "Normale am +x-Rand zeigt nicht nach aussen"

    j = int(np.argmin(V[:, 2]))       # vorderste Station
    assert N[j][2] < 0, "Normale an der Vorderkante zeigt nach hinten"


@pytest.mark.parametrize("n", [256, 512])
def test_mesh_is_closed_enough(n):
    dev = dev_table.get("iphone-16-pro")
    V, F, N = build_chassis(dev, n=n)
    assert len(F) == 2 * n * (40 - 1)
    assert F.max() < len(V)
