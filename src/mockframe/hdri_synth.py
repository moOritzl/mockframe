"""Generate a synthetic equirect map.

Purpose: exercise the sampling path in shading.HDRIEnvironment without needing
a real file. For product shots use a real studio HDRI from Poly Haven (CC0),
that is where the actual quality jump is.

It lives in the package rather than in a tools/ directory because `uvx` puts no
repo on disk. Whatever the skill has to be able to call must ship with the
install.

    mockframe hdri-synth studio.npy
    mockframe render shot.png --hdri studio.npy
"""
import numpy as np


def make(w=1024, h=512):
    v, u = np.mgrid[0:h, 0:w].astype(float)
    theta = v / h * np.pi          # 0 at the top, pi at the bottom
    phi = (u / w - 0.5) * 2 * np.pi

    env = np.full((h, w), 0.06)

    # Large softbox, up and to the left
    env += 3.2 * np.exp(-(((theta - 0.55) / 0.30) ** 2
                          + ((phi + 1.15) / 0.55) ** 2))
    # Narrow strip on the right, gives the rail its second highlight
    env += 1.4 * np.exp(-(((theta - 0.95) / 0.55) ** 2
                          + ((phi - 1.45) / 0.16) ** 2))
    # Bright floor, damped
    env += 0.35 * np.clip((theta - np.pi / 2) / (np.pi / 2), 0, 1) ** 1.5
    # A little structure, so the reflection does not look like a formula
    rng = np.random.default_rng(7)
    noise = rng.normal(0, 1, (h // 16, w // 16))
    noise = np.kron(noise, np.ones((16, 16)))[:h, :w]
    env *= 1.0 + 0.10 * noise

    rgb = np.dstack([env * 1.00, env * 0.995, env * 0.985])
    return np.clip(rgb, 0, None).astype(np.float32)
