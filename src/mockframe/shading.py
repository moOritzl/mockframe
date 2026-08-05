"""Material and environment lighting.

Two interchangeable environments behind one interface:

  AnalyticStudio  - Gaussian lobes, no file needed, the default.
  HDRIEnvironment - samples an equirect map. This is the largest jump in
                    quality per line of code in the project.

Both implement `sample(R)`, where R is (...,3) normalised reflection vectors in
camera space, and both return (...,3) linear radiance.
"""
import numpy as np


class AnalyticStudio:
    """Softbox left, fill right, a top strip, and a floor bounce.

    Clean but smooth: a formula has no structure, so the reflection looks
    lifeless. Use HDRIEnvironment for real product shots.
    """

    name = "analytic-studio"

    def sample(self, R):
        rx, ry = R[..., 0:1], R[..., 1:2]
        e = np.full(rx.shape, 0.13)
        e = e + 0.68 * np.clip((ry + 0.30) / 0.75, 0, 1) ** 0.9
        e = e + 0.90 * np.exp(-((rx + 0.82) / 0.34) ** 2)
        e = e + 0.50 * np.exp(-((rx - 0.84) / 0.26) ** 2)
        e = e + 0.45 * np.exp(-((ry - 0.58) / 0.20) ** 2)
        e = e + 0.10 * np.clip(-ry, 0, 1) ** 2
        return np.repeat(e, 3, axis=-1)


class HDRIEnvironment:
    """Equirect map, sampled bilinearly.

    Expects an (H, W, 3) array of linear radiance. Loading:

        HDRIEnvironment.from_npy("studio.npy")     # float32, linear
        HDRIEnvironment.from_image("studio.png")   # LDR, de-gamma'd

    For true HDR .exr or .hdr, `pip install imageio`, call imageio.imread
    yourself and pass the array to `HDRIEnvironment(array)`. Poly Haven
    publishes studio maps under CC0.

    Convention: u runs from -pi to +pi around the y axis, v from the top (+y)
    downward. If a map comes out mirrored, turn `yaw`.
    """

    name = "hdri"

    def __init__(self, array, yaw=0.0, intensity=1.0):
        self.map = np.asarray(array, np.float32)
        if self.map.ndim != 3 or self.map.shape[2] < 3:
            raise ValueError("equirect map must be (H, W, 3), got %r"
                             % (self.map.shape,))
        self.map = self.map[:, :, :3]
        self.yaw = float(yaw)
        self.intensity = float(intensity)

    @classmethod
    def from_npy(cls, path, **kw):
        return cls(np.load(path), **kw)

    @classmethod
    def from_image(cls, path, **kw):
        from PIL import Image
        a = np.asarray(Image.open(path).convert("RGB"), np.float32) / 255.0
        return cls(a ** 2.2, **kw)   # sRGB -> linear, roughly

    def sample(self, R):
        x, y, z = R[..., 0], R[..., 1], R[..., 2]
        u = (np.arctan2(z, x) + self.yaw) / (2 * np.pi) + 0.5
        v = np.arccos(np.clip(y, -1, 1)) / np.pi
        H, W = self.map.shape[:2]
        fx = (u % 1.0) * (W - 1)
        fy = np.clip(v, 0, 1) * (H - 1)
        x0 = np.floor(fx).astype(np.int32)
        y0 = np.floor(fy).astype(np.int32)
        x1 = (x0 + 1) % W
        y1 = np.minimum(y0 + 1, H - 1)
        tx = (fx - x0)[..., None]
        ty = (fy - y0)[..., None]
        m = self.map
        top = m[y0, x0] * (1 - tx) + m[y0, x1] * tx
        bot = m[y1, x0] * (1 - tx) + m[y1, x1] * tx
        return (top * (1 - ty) + bot * ty) * self.intensity


def shade_metal(N, V, base, env=None):
    """N: normals (...,3). V: surface->camera direction, normalised.

    Not PBR, but a mirror with Fresnel weighting. Close enough for a polished
    titanium edge; matte materials would need a prefiltered map per roughness
    level.
    """
    env = env or AnalyticStudio()
    ndv = np.clip((N * V).sum(-1, keepdims=True), 0, 1)
    R = 2 * ndv * N - V
    R = R / np.maximum(np.linalg.norm(R, axis=-1, keepdims=True), 1e-9)

    radiance = env.sample(R)
    fres = 0.04 + 0.96 * (1 - ndv) ** 4
    lit = radiance * (0.62 + 0.38 * fres)
    return np.clip(lit * np.asarray(base, float), 0, 1)
