"""Collect environment metadata and the package lock for the research release."""
from __future__ import annotations

import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKAGE_ROOT = HERE.parents[0]
VENV_CANDIDATES = (
    PACKAGE_ROOT / ".venv" / "Scripts" / "python.exe",
    PACKAGE_ROOT / ".venv" / "bin" / "python",
)
VENV_PY = next((p for p in VENV_CANDIDATES if p.exists()), None)


def main():
    py = str(VENV_PY) if VENV_PY is not None else sys.executable
    try:
        py_label = str(Path(py).resolve().relative_to(PACKAGE_ROOT.resolve())).replace("\\", "/")
    except ValueError:
        py_label = Path(py).name
    freeze = subprocess.run([py, "-m", "pip", "freeze"], capture_output=True, text=True, check=True).stdout
    (HERE / "requirements-lock.txt").write_text(
        "# Project-local virtual environment lock (pip freeze)\n"
        "# Created: " + datetime.now(timezone.utc).isoformat() + "\n" + freeze,
        encoding="utf-8",
    )
    import importlib.metadata as md
    import numpy
    import scipy
    import matplotlib
    import docx
    import reportlab

    def ver(name):
        try:
            return md.version(name)
        except Exception:
            return None

    info = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "operating_system": platform.platform(),
        "system": platform.system(),
        "release": platform.release(),
        "version": platform.version(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "python": sys.version,
        "python_executable_used": py_label,
        "packages": {
            "numpy": numpy.__version__,
            "scipy": scipy.__version__,
            "matplotlib": matplotlib.__version__,
            "python-docx": ver("python-docx"),
            "reportlab": reportlab.Version,
            "pillow": ver("pillow"),
        },
        "hardware_safety_limits_used_for_experiments": {
            "cpu_only": True,
            "max_cpu_threads": 2,
            "timeout_seconds_per_simulation": 60,
            "minimum_free_ram_gib_before_simulation": 8.0,
            "max_bath_modes_per_reservoir": 128,
            "process_priority": "below_normal",
            "one_simulation_process_at_a_time": True,
            "gpu_used": False,
        },
        "note": "The 8 GiB RAM threshold, 2-thread cap, 60 s timeout, CPU-only policy, one-worker policy, 128-mode cap, and cross-process exclusive numerical-job lock are enforced by the standalone research runner, worker, validation entry point and solver.",
    }
    (HERE / "environment_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print("Wrote requirements-lock.txt and environment_info.json")


if __name__ == "__main__":
    main()
