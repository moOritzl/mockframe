"""The synthetic environment map has to survive the move bit for bit.

The README promises the map is reproducible from the code. Without this test
that promise would be unbacked after moving the generator.
"""
import hashlib

import numpy as np

from mockframe import hdri_synth

# Reference taken from the generator before it moved into the package, via
# hashlib.sha256(make().tobytes()).hexdigest()
#
# It hangs on np.exp, which NumPy does not guarantee to be bit-stable across
# CPU architectures or versions. pyproject.toml pins only numpy>=1.24. If this
# test fails on different hardware, that is the first suspect, not a bug.
REFERENCE = "a6d54386356f237942cea4df4ba24fcd4a73a84efbb8ed274469cbdfa75c6c19"


def test_make_is_bit_exact():
    a = hdri_synth.make()

    assert a.shape == (512, 1024, 3)
    assert a.dtype == np.float32
    assert hashlib.sha256(a.tobytes()).hexdigest() == REFERENCE


def test_make_is_never_negative():
    """Radiance below zero does not exist, and the sampler relies on that."""
    assert hdri_synth.make().min() >= 0.0
