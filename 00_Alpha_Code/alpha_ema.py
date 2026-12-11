#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Alpha (α) in the PLSF exponential moving average (EMA) baseline.

Paper: Eq. (3)

    ē_base,t = α · e_t + (1 − α) · ē_base,t−1

Published value used in all experiments:

    α = 0.10

The same update is used in the production code at
``modules/email_security/engine/scanners/psycho_linguistic_profiler.py``.
"""
from __future__ import annotations

import numpy as np

#: EMA smoothing coefficient used in the chapter.
ALPHA: float = 0.10


def update_baseline(
    baseline: np.ndarray,
    new_embedding: np.ndarray,
    alpha: float = ALPHA,
) -> np.ndarray:
    """Return ``alpha * new_embedding + (1 - alpha) * baseline``.

    Parameters
    ----------
    baseline:
        The previous sender baseline vector ``ē_base,t−1``.
    new_embedding:
        The current email embedding ``e_t``.
    alpha:
        Smoothing coefficient in ``(0, 1]``. The chapter uses ``0.10``.

    Returns
    -------
    numpy.ndarray
        The updated baseline ``ē_base,t``.
    """
    if not 0.0 < alpha <= 1.0:
        raise ValueError("alpha must be in (0, 1]")

    baseline = np.asarray(baseline, dtype=np.float64)
    new_embedding = np.asarray(new_embedding, dtype=np.float64)

    if baseline.shape != new_embedding.shape:
        raise ValueError("baseline and new_embedding must have the same shape")

    return alpha * new_embedding + (1.0 - alpha) * baseline


if __name__ == "__main__":
    # Minimal example with a 384-dimensional embedding (all-MiniLM-L6-v2).
    rng = np.random.default_rng(42)
    baseline = rng.normal(size=384)
    new_embedding = rng.normal(size=384)

    updated = update_baseline(baseline, new_embedding)

    print(f"alpha         = {ALPHA}")
    print(f"baseline norm = {np.linalg.norm(baseline):.6f}")
    print(f"new norm      = {np.linalg.norm(new_embedding):.6f}")
    print(f"updated norm  = {np.linalg.norm(updated):.6f}")
    assert np.allclose(updated, ALPHA * new_embedding + (1.0 - ALPHA) * baseline)
    print("OK")
