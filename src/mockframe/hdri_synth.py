"""Erzeugt eine synthetische Equirect-Map.

Zweck: den Sampling-Pfad in shading.HDRIEnvironment belegen, ohne eine echte
Datei zu brauchen. Fuer Produktbilder eine echte Studio-HDRI von Poly Haven
(CC0) nehmen, das ist der eigentliche Qualitaetssprung.

Liegt im Paket und nicht in tools/, weil `uvx` kein Repo auf die Platte legt.
Was der Skill aufrufen koennen muss, muss mitinstalliert werden.

    mockframe hdri-synth studio.npy
    mockframe render shot.png --hdri studio.npy
"""
import numpy as np


def make(w=1024, h=512):
    v, u = np.mgrid[0:h, 0:w].astype(float)
    theta = v / h * np.pi          # 0 oben, pi unten
    phi = (u / w - 0.5) * 2 * np.pi

    env = np.full((h, w), 0.06)

    # Grosse Softbox schraeg oben links
    env += 3.2 * np.exp(-(((theta - 0.55) / 0.30) ** 2
                          + ((phi + 1.15) / 0.55) ** 2))
    # Schmaler Streifen rechts, gibt der Schiene die zweite Kante
    env += 1.4 * np.exp(-(((theta - 0.95) / 0.55) ** 2
                          + ((phi - 1.45) / 0.16) ** 2))
    # Heller Boden, gedaempft
    env += 0.35 * np.clip((theta - np.pi / 2) / (np.pi / 2), 0, 1) ** 1.5
    # Etwas Struktur, damit die Reflexion nicht wie eine Formel aussieht
    rng = np.random.default_rng(7)
    noise = rng.normal(0, 1, (h // 16, w // 16))
    noise = np.kron(noise, np.ones((16, 16)))[:h, :w]
    env *= 1.0 + 0.10 * noise

    rgb = np.dstack([env * 1.00, env * 0.995, env * 0.985])
    return np.clip(rgb, 0, None).astype(np.float32)
