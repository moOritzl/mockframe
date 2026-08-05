"""Die synthetische Environment-Map muss den Umzug bitgleich ueberleben.

Die README sagt zu, dass die Map aus dem Code reproduzierbar ist. Ohne
diesen Test waere die Zusage nach dem Verschieben unbelegt.
"""
import hashlib

import numpy as np

from mockframe import hdri_synth

# Referenz aus tools/make_synthetic_hdri.py vor dem Umzug, ermittelt mit
# hashlib.sha256(make().tobytes()).hexdigest()
#
# Haengt an np.exp, das NumPy nicht bitstabil ueber CPU-Architekturen oder
# Versionen zusichert. pyproject.toml pinnt nur numpy>=1.24. Schlaegt dieser
# Test auf anderer Hardware fehl, ist das der erste Verdacht, nicht ein Bug.
REFERENZ = "a6d54386356f237942cea4df4ba24fcd4a73a84efbb8ed274469cbdfa75c6c19"


def test_make_ist_bitgleich_reproduzierbar():
    a = hdri_synth.make()

    assert a.shape == (512, 1024, 3)
    assert a.dtype == np.float32
    assert hashlib.sha256(a.tobytes()).hexdigest() == REFERENZ


def test_make_ist_nicht_negativ():
    """Radianz unter null gibt es nicht, und der Sampler rechnet damit."""
    assert hdri_synth.make().min() >= 0.0
