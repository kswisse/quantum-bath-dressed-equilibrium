"""Sequential, safety-guarded experiment orchestrator for Q-Box research.

Runs one case at a time in a fresh worker process, each with:
  - below-normal priority (enforced inside worker before NumPy import),
  - 2-thread numerical library cap (environment),
  - GPU disabled (CUDA_VISIBLE_DEVICES=""),
  - 60 s timeout (parent subprocess timeout),
  - >= 8 GiB available physical RAM preflight before every case,
  - one active numerical job across all processes (the worker itself takes a
    non-blocking process-wide exclusive OS lock before any numerical work).

The module-level ``threading.Lock`` below is only an in-process thread guard
for this orchestrator process.  It is not the cross-process safety mechanism.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from datetime import datetime, timezone

PACKAGE_ROOT = Path(__file__).resolve().parents[2]
SIM_DIR = Path(__file__).resolve().parent
if str(SIM_DIR) not in sys.path:
    sys.path.insert(0, str(SIM_DIR))

from resource_guard import detect_resources  # noqa: E402

GIB = 1024 ** 3
MIN_FREE_RAM_GIB = 8.0
TIMEOUT_SECONDS = 60
_WORKER_LOCK = threading.Lock()


def run_single_worker(python, worker, spec_path, out_path, log_path, env):
    """Run exactly one worker subprocess with the fixed 60 s timeout.

    The non-blocking ``threading.Lock`` stops concurrent worker launch from
    threads in this process.  Cross-process exclusion is enforced inside the
    worker by the shared OS-level lock (see ``resource_guard.ProcessLock``).
    Returns (returncode, status), where status is 'ok', 'failed', or 'timeout'.
    """
    if not _WORKER_LOCK.acquire(blocking=False):
        raise RuntimeError("another worker is already running; only one worker at a time is allowed")
    try:
        try:
            proc = subprocess.run(
                [python, str(worker), str(spec_path), str(out_path)],
                cwd=str(PACKAGE_ROOT), env=env, text=True,
                capture_output=True, timeout=TIMEOUT_SECONDS, check=False,
            )
        except subprocess.TimeoutExpired:
            log_path.write_text("TIMEOUT: case exceeded 60 s safety limit.\n", encoding="utf-8")
            return None, "timeout"
        log_path.write_text(
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}\n", encoding="utf-8"
        )
        return proc.returncode, ("ok" if proc.returncode == 0 else "failed")
    finally:
        _WORKER_LOCK.release()

BASE = dict(
    topology="chain", bath_modes=96, beta=2.0,
    eta=[0.01, 0.04, 0.08], omega0=1.0, spring=0.15,
    cutoff=6.0, nu_max=60.0, onsite_detuning=[0.0, 0.0, 0.0],
)


def make_spec(**overrides):
    spec = dict(BASE)
    spec.update(overrides)
    spec["eta"] = [float(v) for v in spec["eta"]]
    return spec


def build_cases():
    """Return ordered list of (name, group, spec)."""
    cases = []
    topologies = ("chain", "triangle")

    # Phase II: bath-discretization convergence.
    for n in (16, 32, 64, 96, 128):
        for topo in topologies:
            cases.append((f"conv_{topo}_n{n}", "convergence",
                          make_spec(topology=topo, bath_modes=n)))

    # Phase III: protocol B normalization checks at converged n=96.
    # B1: equal total edge-spring budget sum_edges kappa.
    # triangle: 3*0.15 = 0.45 -> chain kappa = 0.45/2 = 0.225.
    for topo in topologies:
        cases.append((f"topoB_trace_{topo}", "topology_B_trace",
                      make_spec(topology=topo, bath_modes=96,
                                spring=0.15 if topo == "triangle" else 0.225)))
    # B2: equal Frobenius norm of interaction stiffness:
    # ||L_chain||_F = sqrt(10), ||L_triangle||_F = sqrt(18).
    # kappa_chain * sqrt(10) = 0.15 * sqrt(18).
    for topo in topologies:
        cases.append((f"topoB_fro_{topo}", "topology_B_frobenius",
                      make_spec(topology=topo, bath_modes=96,
                                spring=0.15 if topo == "triangle" else 0.15 * (18.0 / 10.0) ** 0.5)))

    # Phase IV-A: temperature (beta = 1/T; k_B = 1).
    for beta in (0.5, 1.0, 2.0, 4.0, 8.0):
        for topo in topologies:
            cases.append((f"temp_{topo}_b{beta:g}", "temperature",
                          make_spec(topology=topo, bath_modes=96, beta=beta)))

    # Phase IV-B: bath coupling asymmetry (fixed total sum eta = 0.13).
    asym_sets = {
        "symmetric": [0.13 / 3.0, 0.13 / 3.0, 0.13 / 3.0],
        "moderate": [0.01, 0.04, 0.08],
        "strong": [0.005, 0.035, 0.09],
    }
    for label, eta in asym_sets.items():
        for topo in topologies:
            cases.append((f"asym_{label}_{topo}", "asymmetry",
                          make_spec(topology=topo, bath_modes=96, eta=eta)))

    # Phase IV-C: system-bath coupling scale s * base eta, at n=96.
    base_eta = [0.01, 0.04, 0.08]
    for s in (0.0, 0.25, 0.5, 1.0, 2.0):
        for topo in topologies:
            cases.append((f"coup_{topo}_s{s:g}", "coupling_strength",
                          make_spec(topology=topo, bath_modes=96,
                                    eta=[s * v for v in base_eta])))

    # Robustness of coupling trend under discretization refinement (n=64).
    for s in (0.5, 1.0, 2.0):
        for topo in topologies:
            cases.append((f"coup_robust_{topo}_n64_s{s:g}", "coupling_robustness_n64",
                          make_spec(topology=topo, bath_modes=64,
                                    eta=[s * v for v in base_eta])))

    # Deduplicate identical specs, keeping the first canonical name.
    unique = []
    seen = {}
    aliases = {}
    for name, group, spec in cases:
        key = json.dumps(spec, sort_keys=True)
        if key in seen:
            aliases[name] = seen[key]
            continue
        seen[key] = name
        unique.append((name, group, spec))
    return unique, aliases


def main() -> int:
    raw_dir = PACKAGE_ROOT / "data" / "raw"
    spec_dir = raw_dir / "specs"
    case_dir = raw_dir / "cases"
    log_dir = raw_dir / "logs"
    for d in (spec_dir, case_dir, log_dir):
        d.mkdir(parents=True, exist_ok=True)

    unique, aliases = build_cases()
    print(f"Q-Box research experiment run: {len(unique)} unique cases "
          f"({len(aliases)} duplicate aliases skipped).")
    print(f"Safety: CPU-only, 2 threads, below-normal priority, "
          f"{TIMEOUT_SECONDS} s timeout, >= {MIN_FREE_RAM_GIB} GiB free RAM, one job at a time.")
    started = datetime.now(timezone.utc).isoformat()
    index = []

    env = os.environ.copy()
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS", "BLIS_NUM_THREADS"):
        env[key] = "2"
    env["CUDA_VISIBLE_DEVICES"] = ""
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONPATH"] = str(PACKAGE_ROOT) + os.pathsep + env.get("PYTHONPATH", "")

    worker = PACKAGE_ROOT / "src" / "simulation" / "worker_case.py"
    python = sys.executable

    for idx, (name, group, spec) in enumerate(unique, start=1):
        # Resource preflight before every case.
        res = detect_resources(PACKAGE_ROOT)
        avail_gib = None if res.available_ram_bytes is None else res.available_ram_bytes / GIB
        if avail_gib is None or avail_gib < MIN_FREE_RAM_GIB:
            print(f"[ABORT] RAM preflight failed before {name}: available={avail_gib} GiB")
            return 5
        spec_path = spec_dir / f"{name}.json"
        out_path = case_dir / f"{name}.json"
        log_path = log_dir / f"{name}.log"
        spec_path.write_text(json.dumps(spec, indent=2), encoding="utf-8")
        t0 = time.perf_counter()
        returncode, status = run_single_worker(
            python, worker, spec_path, out_path, log_path, env
        )
        wall = time.perf_counter() - t0
        entry = {
            "name": name, "group": group, "spec": spec,
            "output": str(out_path.relative_to(PACKAGE_ROOT)) if out_path.exists() else None,
            "status": status, "returncode": returncode, "wall_seconds": wall,
            "available_ram_gib_before": avail_gib,
        }
        index.append(entry)
        print(f"[{idx:02d}/{len(unique)}] {name:32s} group={group:24s} "
              f"status={status} wall={wall:.2f}s RAM={avail_gib:.1f}GiB")
        if status != "ok":
            print(f"Stopping: {name} did not complete. Log: {log_path}")
            (raw_dir / "case_index.json").write_text(
                json.dumps({"started_utc": started, "finished_utc": None,
                            "cases": index, "aliases": aliases}, indent=2),
                encoding="utf-8")
            return 124 if status == "timeout" else 3

    (raw_dir / "case_index.json").write_text(
        json.dumps({
            "started_utc": started,
            "finished_utc": datetime.now(timezone.utc).isoformat(),
            "n_unique_cases": len(unique),
            "aliases": aliases,
            "safety": {
                "max_cpu_threads": 2, "timeout_seconds": TIMEOUT_SECONDS,
                "min_free_ram_gib": MIN_FREE_RAM_GIB, "cpu_only": True,
                "gpu_used": False, "one_process_at_a_time": True,
            },
            "cases": index,
        }, indent=2),
        encoding="utf-8",
    )
    print(f"All {len(unique)} cases completed successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
