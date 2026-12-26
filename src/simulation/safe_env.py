"""Apply CPU-only, two-thread numerical-library limits before NumPy import.

This module uses only the Python standard library.
"""
from __future__ import annotations

import os

THREAD_LIMIT = "2"


def apply_safe_environment() -> None:
    """Set conservative thread and GPU limits for the current process."""
    for key in (
        "OMP_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "MKL_NUM_THREADS",
        "VECLIB_MAXIMUM_THREADS",
        "NUMEXPR_NUM_THREADS",
        "BLIS_NUM_THREADS",
    ):
        os.environ[key] = THREAD_LIMIT
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    os.environ["PYTHONNOUSERSITE"] = "1"
