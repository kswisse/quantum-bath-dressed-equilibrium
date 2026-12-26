"""One-case worker.  Enforces hardware safety before importing NumPy/SciPy.

Usage: python worker_case.py <spec.json> <out.json>

Fail-closed checks:
  1. Below-normal process priority is applied first; exit 4 on failure.
  2. At least 8 GiB physical RAM must be available; exit 5 on failure.
  3. The caller enforces the 60 s subprocess timeout and the 2-thread cap.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from datetime import datetime, timezone

MIN_FREE_RAM_GIB = 8.0
GIB = 1024 ** 3

PACKAGE_ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: worker_case.py <spec.json> <out.json>", file=sys.stderr)
        return 2
    spec_path = Path(sys.argv[1])
    out_path = Path(sys.argv[2])
    spec = json.loads(spec_path.read_text(encoding="utf-8"))

    # Priority is set before numerical libraries are imported.
    from qbox.core.resource_guard import set_below_normal_priority, detect_resources
    priority_ok = set_below_normal_priority()
    if not priority_ok:
        print("REFUSED: could not lower process priority to below-normal.", file=sys.stderr)
        return 4

    resources = detect_resources(PROJECT_ROOT)
    if resources.available_ram_bytes is None:
        print("REFUSED: available physical RAM could not be measured.", file=sys.stderr)
        return 5
    available_gib = resources.available_ram_bytes / GIB
    if available_gib < MIN_FREE_RAM_GIB:
        print(f"REFUSED: only {available_gib:.2f} GiB RAM available (< {MIN_FREE_RAM_GIB} GiB).", file=sys.stderr)
        return 5

    import numpy as np  # noqa: F401
    from qbox.core.safe_env import apply_safe_environment
    apply_safe_environment()

    from model_core import compute_case, environment_metadata

    result = compute_case(spec)
    result["environment"] = environment_metadata()
    result["safety"] = {
        "priority_lowered_below_normal": True,
        "available_ram_gib_at_start": available_gib,
        "min_free_ram_threshold_gib": MIN_FREE_RAM_GIB,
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


if __name__ == "__main__":
    raise SystemExit(main())
