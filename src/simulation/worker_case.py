"""One-case worker.  Enforces hardware safety before importing NumPy/SciPy.

Usage: python worker_case.py <spec.json> <out.json>

Fail-closed checks, in order:
  1. The specification is validated with the standard library only; exit 6
     on invalid input (before NumPy/SciPy import or matrix allocation).
  2. Below-normal process priority is applied; exit 4 on failure.
  3. At least 8 GiB physical RAM must be available; exit 5 on failure.
  4. CPU-only, two-thread limits are applied before NumPy/SciPy import.
  5. A worker self-timeout of 60 s is active (exit 124 on expiry), in
     addition to the orchestrator subprocess timeout.
"""
from __future__ import annotations

import json
import os
import sys
import threading
from pathlib import Path
from datetime import datetime, timezone

MIN_FREE_RAM_GIB = 8.0
GIB = 1024 ** 3
WORKER_TIMEOUT_SECONDS = 60

PACKAGE_ROOT = Path(__file__).resolve().parents[2]


def _start_watchdog(timeout_seconds: float = WORKER_TIMEOUT_SECONDS):
    """Start a daemon timer that terminates the worker on timeout (exit 124)."""
    def _expire():
        print(
            f"TIMEOUT: worker exceeded {timeout_seconds:g} s safety limit.",
            file=sys.stderr,
            flush=True,
        )
        os._exit(124)

    timer = threading.Timer(timeout_seconds, _expire)
    timer.daemon = True
    timer.start()
    return timer


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: worker_case.py <spec.json> <out.json>", file=sys.stderr)
        return 2
    spec_path = Path(sys.argv[1])
    out_path = Path(sys.argv[2])
    spec = json.loads(spec_path.read_text(encoding="utf-8"))

    # Standard-library validation happens before resource checks and before
    # NumPy/SciPy are imported or any large array is allocated.
    from resource_guard import (
        MAX_BATH_MODES_PER_RESERVOIR,
        detect_resources,
        set_below_normal_priority,
        validate_case_spec,
    )
    try:
        validate_case_spec(spec)
    except (TypeError, ValueError) as exc:
        print(f"REFUSED: invalid specification: {exc}", file=sys.stderr)
        return 6

    priority_ok = set_below_normal_priority()
    if not priority_ok:
        print("REFUSED: could not lower process priority to below-normal.", file=sys.stderr)
        return 4

    resources = detect_resources(PACKAGE_ROOT)
    if resources.available_ram_bytes is None:
        print("REFUSED: available physical RAM could not be measured.", file=sys.stderr)
        return 5
    available_gib = resources.available_ram_bytes / GIB
    if available_gib < MIN_FREE_RAM_GIB:
        print(f"REFUSED: only {available_gib:.2f} GiB RAM available (< {MIN_FREE_RAM_GIB} GiB).", file=sys.stderr)
        return 5

    # Apply CPU-only and two-thread limits before NumPy/SciPy are imported.
    from safe_env import apply_safe_environment
    apply_safe_environment()

    watchdog = _start_watchdog(WORKER_TIMEOUT_SECONDS)
    try:
        import numpy as np  # noqa: F401

        from model_core import compute_case, environment_metadata

        result = compute_case(spec)
        result["environment"] = environment_metadata()
        result["safety"] = {
            "priority_lowered_below_normal": True,
            "available_ram_gib_at_start": available_gib,
            "min_free_ram_threshold_gib": MIN_FREE_RAM_GIB,
            "max_bath_modes_per_reservoir": MAX_BATH_MODES_PER_RESERVOIR,
            "worker_timeout_seconds": WORKER_TIMEOUT_SECONDS,
            "thread_environment": {
                k: os.environ.get(k)
                for k in (
                    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                    "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS", "BLIS_NUM_THREADS",
                )
            },
            "cuda_visible_devices": os.environ.get("CUDA_VISIBLE_DEVICES"),
            "gpu_used": False,
        }
        result["created_utc"] = datetime.now(timezone.utc).isoformat()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        if not result["all_checks_passed"]:
            print("CHECK FAILURE:", {k: v for k, v in result["checks"].items() if not v}, file=sys.stderr)
            return 3
        return 0
    finally:
        watchdog.cancel()


if __name__ == "__main__":
    raise SystemExit(main())
