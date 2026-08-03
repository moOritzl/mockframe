"""Material und Umgebungsbeleuchtung.

Zwei austauschbare Umgebungen mit identischer Schnittstelle:

  AnalyticStudio  - Gausskeulen, keine Datei noetig, Standard.
  HDRIEnvironment - samplet eine Equirect-Map. Das ist der groesste
                    Qualitaetssprung pro Zeile Code, siehe PROJEKT.md.

Beide implementieren `sample(R)`, wobei R (...,3) normierte Reflexionsvektoren
im Kameraraum sind, und liefern (...,3) lineare Radianz.
"""
import numpy as np


class AnalyticStudio:
    """Softbox links, Fill rechts, obere Leiste, Bodenaufheller.

    Sieht sauber aus, aber glatt: eine Formel hat keine Struktur, deshalb
    wirkt die Reflexion leblos. Fuer echte Produktbilder HDRIEnvironment
    nehmen.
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
    """Equirect-Map, bilinear gesamplet.

    Erwartet ein Array (H, W, 3) in linearer Radianz. Laden:

        HDRIEnvironment.from_npy("studio.npy")     # float32, linear
        HDRIEnvironment.from_image("studio.png")   # LDR, wird de-gammat

    Fuer echtes HDR .exr oder .hdr `pip install imageio` und
    imageio.imread selbst aufrufen, dann `HDRIEnvironment(array)`.
    Poly Haven liefert Studio-Maps unter CC0.

    Konvention: u laeuft von -pi bis +pi um die y-Achse, v von oben (+y)
    nach unten. Wer eine Map gespiegelt sieht, dreht `yaw`.
    """

    name = "hdri"

    def __init__(self, array, yaw=0.0, intensity=1.0):
        self.map = np.asarray(array, np.float32)
        if self.map.ndim != 3 or self.map.shape[2] < 3:
            raise ValueError("Equirect-Map muss (H, W, 3) sein, ist %r"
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
        return cls(a ** 2.2, **kw)   # sRGB -> linear, grob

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
    """N: Normalen (...,3). V: Blickrichtung Oberflaeche->Kamera, normiert.

    Kein PBR, sondern ein Spiegel mit Fresnel-Gewichtung. Fuer eine polierte
    Titankante ist das nah genug; fuer matte Materialien braeuchte es eine
    vorgefilterte Map pro Rauheitsstufe.
    """
    env = env or AnalyticStudio()
    ndv = np.clip((N * V).sum(-1, keepdims=True), 0, 1)
    R = 2 * ndv * N - V
    R = R / np.maximum(np.linalg.norm(R, axis=-1, keepdims=True), 1e-9)

    radiance = env.sample(R)
    fres = 0.04 + 0.96 * (1 - ndv) ** 4
    lit = radiance * (0.62 + 0.38 * fres)
    return np.clip(lit * np.asarray(base, float), 0, 1)
