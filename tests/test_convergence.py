"""The most important test in the repo.

With correct barycentric interpolation and analytic normals the image must NOT
depend on the triangle count. If it does, something in raster.py or
geometry.py is wrong.

This test exists because a wrong weight-to-vertex mapping in raster.py would
otherwise have gone unnoticed for weeks: it was plainly visible in the image,
yet metrics such as high-frequency energy dropped only from 2.93 to 2.47. The
convergence test fails unambiguously.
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

    # Compare fully covered pixels only. Along the silhouette the two images
    # legitimately differ, because the contour resolves more finely.
    # The mesh has no cap faces: only the edge band is geometry, the front is
    # covered by the glass later. So what gets compared is the rail.
    interior = (alo > 250) & (ahi > 250)
    assert interior.sum() > 4000, "not enough area to compare"

    diff = np.abs(lo - hi)[interior]
    assert diff.mean() < 0.10, (
        "shading depends on the tessellation (mean deviation %.3f out of "
        "255). Suspects: weight-to-vertex mapping in raster.py, or averaged "
        "instead of analytic normals in geometry.py." % diff.mean())


def test_normals_are_unit_and_outward():
    dev = dev_table.get("iphone-16-pro")
    V, F, N = build_chassis(dev, n=256)
    assert np.allclose(np.linalg.norm(N, axis=1), 1.0, atol=1e-6)

    # On the flat rail the normal points radially outward.
    i = int(np.argmax(V[:, 0]))
    assert N[i][0] > 0.95, "normal at the +x edge does not point outward"

    j = int(np.argmin(V[:, 2]))       # frontmost station
    assert N[j][2] < 0, "normal at the front edge points backwards"


@pytest.mark.parametrize("n", [256, 512])
def test_mesh_is_closed_enough(n):
    dev = dev_table.get("iphone-16-pro")
    V, F, N = build_chassis(dev, n=n)
    assert len(F) == 2 * n * (40 - 1)
    assert F.max() < len(V)
