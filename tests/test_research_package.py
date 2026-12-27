"""Tests for the Q-Box research package (audit, reproduction, validation)."""
from __future__ import annotations

import csv
import builtins
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
SIM_DIR = PACKAGE_ROOT / "src" / "simulation"
VAL_DIR = PACKAGE_ROOT / "src" / "validation"
for _path in (SIM_DIR, VAL_DIR):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import independent_validation  # noqa: E402
import model_core  # noqa: E402
import resource_guard  # noqa: E402
import run_experiments  # noqa: E402
import standalone_solver  # noqa: E402
import worker_case  # noqa: E402

SYMPLECTIC_TARGETS = {
    "chain": [0.603707264498179, 0.638442209940823, 0.663922660105030],
    "triangle": [0.601561307817795, 0.606364916106446, 0.663469325812716],
}
THREAD_VARS = (
    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS", "BLIS_NUM_THREADS",
)

BASE = dict(topology="chain", bath_modes=12, beta=2.0, eta=[0.01, 0.04, 0.08],
            omega0=1.0, spring=0.15, cutoff=6.0, nu_max=60.0,
            onsite_detuning=[0.0, 0.0, 0.0])

# Standard-library-only helper processes for cross-process lock tests.
# Each helper is bounded by a 20 s self-timer and uses no numerical libraries.
_LOCK_HOLD_SCRIPT = (
    "import os, sys, threading\n"
    f"sys.path.insert(0, {str(SIM_DIR)!r})\n"
    "from resource_guard import acquire_process_lock\n"
    "timer = threading.Timer(20, lambda: os._exit(99))\n"
    "timer.daemon = True\n"
    "timer.start()\n"
    "lock = acquire_process_lock()\n"
    "print('LOCKED', flush=True)\n"
    "sys.stdin.readline()\n"
    "lock.release()\n"
    "print('RELEASED', flush=True)\n"
)

_LOCK_TRY_SCRIPT = (
    "import sys\n"
    f"sys.path.insert(0, {str(SIM_DIR)!r})\n"
    "from resource_guard import ProcessLockBusy, acquire_process_lock\n"
    "try:\n"
    "    lock = acquire_process_lock()\n"
    "except ProcessLockBusy:\n"
    "    print('BUSY')\n"
    "else:\n"
    "    lock.release()\n"
    "    print('ACQUIRED')\n"
)


def _guarded_run_script(target: Path, argv: list[str]) -> str:
    """Return a helper that fails if NumPy/SciPy is imported, then runs target."""
    return (
        "import builtins, runpy, sys\n"
        "original_import = builtins.__import__\n"
        "def guard(name, *args, **kwargs):\n"
        "    if name == 'numpy' or name.startswith('scipy'):\n"
        "        raise AssertionError('numerical import attempted: ' + name)\n"
        "    return original_import(name, *args, **kwargs)\n"
        "builtins.__import__ = guard\n"
        f"sys.path.insert(0, {str(SIM_DIR)!r})\n"
        f"sys.argv = {argv!r}\n"
        f"runpy.run_path({str(target)!r}, run_name='__main__')\n"
    )


def run(**overrides):
    spec = dict(BASE)
    spec.update(overrides)
    return model_core.compute_case(spec)


class ResearchPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chain = run()
        cls.triangle = run(topology="triangle")

    def test_all_internal_checks_pass(self):
        for d in (self.chain, self.triangle):
            self.assertTrue(d["all_checks_passed"], msg=d["checks"])
            self.assertGreater(d["observables"]["min_schur_complement_eigenvalue"], 0.999999)
            self.assertLess(d["observables"]["max_abs_schur_minus_Ksys"], 1e-12)
            self.assertLess(d["diagnostics"]["max_imag_deltaC"], 1e-14)

    def test_symplectic_floor_and_positive_stiffness(self):
        for d in (self.chain, self.triangle):
            self.assertGreaterEqual(d["observables"]["min_system_symplectic_eigenvalue"], 0.5)
            self.assertGreater(d["observables"]["min_system_stiffness_eigenvalue"], 0.0)

    def test_counterterm_matches_infinite_cutoff_analytic(self):
        rel = self.chain["diagnostics"]["counterterm_relative_difference"]
        self.assertTrue(rel)
        self.assertTrue(all(abs(v - 4.539992976e-5) < 1e-9 for v in rel))

    def test_zero_coupling_gives_zero_delta(self):
        d = run(eta=[0.0, 0.0, 0.0])
        self.assertTrue(d["all_checks_passed"])
        self.assertEqual(d["observables"]["max_abs_offdiagonal_deltaC"], 0.0)
        self.assertEqual(d["observables"]["deltaC_frobenius_norm"], 0.0)
        self.assertTrue(np.allclose(d["matrices"]["Q_system"], d["matrices"]["Q_bare"], atol=1e-14))

    def test_end_bath_swap_maps_pair_correlations(self):
        swapped = run(eta=[0.08, 0.04, 0.01])
        o, s = self.chain["observables"], swapped["observables"]
        self.assertAlmostEqual(o["deltaC_23"], s["deltaC_12"], delta=1e-12)
        self.assertAlmostEqual(o["deltaC_12"], s["deltaC_23"], delta=1e-12)

    def test_standalone_solver_is_local(self):
        solver_path = Path(standalone_solver.__file__).resolve()
        self.assertTrue(str(solver_path).startswith(str(PACKAGE_ROOT.resolve())))
        self.assertEqual(solver_path.name, "standalone_solver.py")
        self.assertTrue((PACKAGE_ROOT / "data" / "reference" / "archived_baseline_summary.json").exists())

    def test_baseline_32_mode_reproduction(self):
        orig_path = PACKAGE_ROOT / "data" / "reference" / "archived_baseline_summary.json"
        orig = {r["topology"]: r for r in json.loads(orig_path.read_text(encoding="utf-8"))["results"]}
        pairs = {
            "min_full_stiffness_eigenvalue": "min_full_stiffness_eigenvalue",
            "min_system_symplectic_eigenvalue": "min_system_symplectic_eigenvalue",
            "max_abs_offdiagonal_deltaC": "max_abs_bath_induced_offdiagonal_deltaC",
            "deltaC_12": "deltaC_12_real",
            "deltaC_13": "deltaC_13_real",
            "deltaC_23": "deltaC_23_real",
        }
        for topo in ("chain", "triangle"):
            d = run(topology=topo, bath_modes=32)
            for new_key, old_key in pairs.items():
                self.assertAlmostEqual(d["observables"][new_key], orig[topo][old_key], delta=1e-12)

    def test_result_tables_and_validation(self):
        res = PACKAGE_ROOT / "results"
        with (res / "convergence.csv").open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 10)
        self.assertTrue(all(r["all_checks_passed"] == "True" for r in rows))
        with (PACKAGE_ROOT / "data" / "processed" / "convergence_relative_differences.csv").open(encoding="utf-8") as f:
            rel = [r for r in csv.DictReader(f) if r["previous_bath_modes"] == "96"]
        self.assertEqual(len(rel), 2)
        for r in rel:
            self.assertLess(float(r["rel_diff_max_abs_offdiagonal_deltaC"]), 1e-8)
            self.assertLess(float(r["rel_diff_min_system_symplectic_eigenvalue"]), 1e-10)

        with (res / "topology_comparison.csv").open(encoding="utf-8") as f:
            topo = list(csv.DictReader(f))
        self.assertEqual(len(topo), 6)
        with (res / "sensitivity_analysis.csv").open(encoding="utf-8") as f:
            sens = list(csv.DictReader(f))
        self.assertEqual(len(sens), 32)
        self.assertTrue(all(r["all_checks_passed"] == "True" for r in sens))

        base = json.loads((res / "baseline_reproduction.json").read_text(encoding="utf-8"))
        self.assertTrue(base["all_passed"])
        self.assertEqual(base["max_abs_diff"], 0.0)

        val = json.loads((PACKAGE_ROOT / "data" / "processed" / "independent_validation.json").read_text(encoding="utf-8"))
        for topo in ("chain", "triangle"):
            self.assertEqual(len(val["continuum_matsubara"][topo]["symplectic_eigenvalues"]), 3)
            np.testing.assert_allclose(
                val["continuum_matsubara"][topo]["symplectic_eigenvalues"],
                SYMPLECTIC_TARGETS[topo], rtol=1e-9, atol=1e-9,
            )
        self.assertLess(val["fock_benchmark"]["max_abs_Q_diff"], 1e-5)
        self.assertLess(val["fock_benchmark"]["max_abs_P_diff"], 1e-5)
        self.assertLess(val["fock_benchmark"]["truncation_high_level_population"], 1e-10)
        self.assertEqual(val["zero_coupling_limit"]["chain"]["max_abs_deltaC"], 0.0)
        for topo in ("chain", "triangle"):
            self.assertLess(val["symmetry_checks"][f"{topo}_symmetric_eta"]["max_pair_difference"], 1e-10)
            ht = val["high_temperature_limit"][topo]
            self.assertLess(ht["max_abs_deltaC_analytic_relative_error"], 1e-4)
            n128 = val["gauss_laguerre_finite_bath"][f"{topo}_n128"]
            cont = val["continuum_matsubara"][topo]
            self.assertLess(abs(n128["max_abs_offdiagonal_deltaC"] - cont["max_abs_offdiagonal_deltaC"]), 1e-9)

    def test_symplectic_direct_matches_canonical_all_modes(self):
        for topo in ("chain", "triangle"):
            Q, P, _ = independent_validation.continuum_covariance(topo)
            direct = independent_validation.symplectic_eigenvalues_independent(Q, P)
            w2, U = np.linalg.eigh(Q)
            Q_half = (U * np.sqrt(w2)) @ U.T
            canonical = np.sort(np.sqrt(np.linalg.eigvalsh(Q_half @ P @ Q_half)))
            self.assertEqual(direct.shape, (3,))
            np.testing.assert_allclose(direct, canonical, rtol=1e-10, atol=1e-10)
            np.testing.assert_allclose(direct, SYMPLECTIC_TARGETS[topo], rtol=1e-9, atol=1e-9)

    def test_symplectic_rejects_invalid_spectrum(self):
        Q = np.diag([1.0, 1.0, 1.0])
        P = np.diag([0.0, 1.0, 1.0])
        with self.assertRaises(ValueError):
            independent_validation.symplectic_eigenvalues_independent(Q, P)
        with self.assertRaises(ValueError):
            independent_validation.symplectic_eigenvalues_independent(np.eye(2), np.eye(3))

    def test_bath_modes_128_accepted(self):
        spec = dict(BASE, bath_modes=128)
        result = model_core.compute_case(spec)
        self.assertTrue(result["all_checks_passed"])
        self.assertEqual(result["diagnostics"]["dimension_full"], 3 + 3 * 128)

    def test_bath_modes_129_rejected_before_allocation(self):
        with self.assertRaises(ValueError):
            resource_guard.validate_case_spec(dict(BASE, bath_modes=129))
        with mock.patch.object(standalone_solver.np, "zeros",
                               side_effect=AssertionError("matrix allocation attempted")):
            with self.assertRaises(ValueError):
                standalone_solver.full_stiffness(
                    "chain", BASE["eta"], BASE["omega0"], BASE["spring"],
                    BASE["cutoff"], 129, BASE["nu_max"], BASE["onsite_detuning"],
                )

    def test_invalid_bath_mode_types_and_parameters_rejected(self):
        for bad in (True, False, 12.0, "12", None, 0, -1, 129, 1.5):
            with self.subTest(bad=bad), self.assertRaises((TypeError, ValueError)):
                resource_guard.validate_case_spec(dict(BASE, bath_modes=bad))
        for key, bad in (
            ("beta", float("nan")), ("beta", 0.0), ("omega0", float("inf")),
            ("spring", -1.0), ("cutoff", float("nan")), ("nu_max", 0.0),
        ):
            with self.subTest(key=key, bad=bad), self.assertRaises(ValueError):
                resource_guard.validate_case_spec(dict(BASE, **{key: bad}))
        with self.assertRaises(ValueError):
            resource_guard.validate_case_spec(dict(BASE, eta=[0.01, float("nan"), 0.08]))
        with self.assertRaises(ValueError):
            resource_guard.validate_case_spec(dict(BASE, onsite_detuning=[-1.0, 0.0, 0.0]))

    def test_worker_refuses_invalid_spec_before_numpy_import(self):
        original_import = builtins.__import__

        def guarded_import(name, *args, **kwargs):
            if name == "numpy" or name.startswith("scipy"):
                raise AssertionError(f"numerical import attempted before spec refusal: {name}")
            return original_import(name, *args, **kwargs)

        with tempfile.TemporaryDirectory() as td:
            spec_path = Path(td) / "spec.json"
            out_path = Path(td) / "out.json"
            spec_path.write_text(json.dumps(dict(BASE, bath_modes=129)), encoding="utf-8")
            with mock.patch.object(sys, "argv", ["worker_case.py", str(spec_path), str(out_path)]), \
                    mock.patch("builtins.__import__", side_effect=guarded_import):
                rc = worker_case.main()
            self.assertEqual(rc, 6)
            self.assertFalse(out_path.exists())

    def test_worker_refuses_low_ram(self):
        with tempfile.TemporaryDirectory() as td:
            spec_path = Path(td) / "spec.json"
            out_path = Path(td) / "out.json"
            spec_path.write_text(json.dumps(BASE), encoding="utf-8")
            low = resource_guard.SystemResources(
                total_ram_bytes=16 * resource_guard.GIB,
                available_ram_bytes=int(4 * resource_guard.GIB),
                cpu_count=8, free_disk_bytes=resource_guard.GIB,
            )
            with mock.patch.object(sys, "argv", ["worker_case.py", str(spec_path), str(out_path)]), \
                    mock.patch.object(resource_guard, "set_below_normal_priority", return_value=True), \
                    mock.patch.object(resource_guard, "detect_resources", return_value=low):
                rc = worker_case.main()
            self.assertEqual(rc, 5)
            self.assertFalse(out_path.exists())

    def test_worker_refuses_when_priority_cannot_be_lowered(self):
        with tempfile.TemporaryDirectory() as td:
            spec_path = Path(td) / "spec.json"
            out_path = Path(td) / "out.json"
            spec_path.write_text(json.dumps(BASE), encoding="utf-8")
            with mock.patch.object(sys, "argv", ["worker_case.py", str(spec_path), str(out_path)]), \
                    mock.patch.object(resource_guard, "set_below_normal_priority", return_value=False):
                rc = worker_case.main()
            self.assertEqual(rc, 4)
            self.assertFalse(out_path.exists())

    def test_orchestrator_runs_only_one_worker_at_a_time(self):
        with run_experiments._WORKER_LOCK:
            with self.assertRaises(RuntimeError):
                run_experiments.run_single_worker(
                    sys.executable, "worker.py", "spec.json", "out.json",
                    Path("log.txt"), {},
                )

    def test_worker_timeout_is_60s_and_active(self):
        self.assertEqual(run_experiments.TIMEOUT_SECONDS, 60)
        self.assertEqual(worker_case.WORKER_TIMEOUT_SECONDS, 60)
        completed = mock.Mock(returncode=0, stdout="", stderr="")
        with tempfile.TemporaryDirectory() as td:
            log_path = Path(td) / "worker.log"
            with mock.patch("run_experiments.subprocess.run", return_value=completed) as mocked:
                rc, status = run_experiments.run_single_worker(
                    sys.executable, "worker.py", "spec.json", "out.json", log_path, {},
                )
            self.assertEqual((rc, status), (0, "ok"))
            self.assertEqual(mocked.call_args.kwargs["timeout"], 60)
            with mock.patch("run_experiments.subprocess.run",
                            side_effect=run_experiments.subprocess.TimeoutExpired(cmd="worker", timeout=60)):
                rc, status = run_experiments.run_single_worker(
                    sys.executable, "worker.py", "spec.json", "out.json", log_path, {},
                )
            self.assertEqual((rc, status), (None, "timeout"))
        script = (
            f"import sys,time; sys.path.insert(0, {str(SIM_DIR)!r}); "
            "import worker_case; worker_case._start_watchdog(0.2); time.sleep(5)"
        )
        t0 = time.perf_counter()
        proc = subprocess.run([sys.executable, "-c", script], capture_output=True,
                              text=True, timeout=10)
        elapsed = time.perf_counter() - t0
        self.assertEqual(proc.returncode, 124)
        self.assertLess(elapsed, 5.0)

    def test_worker_thread_and_gpu_limits_before_numpy_import(self):
        captured = {}
        original_import = builtins.__import__

        def recording_import(name, *args, **kwargs):
            if (name == "numpy" or name.startswith("scipy")) and name not in captured:
                captured[name] = {k: os.environ.get(k) for k in THREAD_VARS + ("CUDA_VISIBLE_DEVICES",)}
            return original_import(name, *args, **kwargs)

        with tempfile.TemporaryDirectory() as td:
            spec_path = Path(td) / "spec.json"
            out_path = Path(td) / "out.json"
            spec_path.write_text(json.dumps(dict(BASE, bath_modes=4)), encoding="utf-8")
            enough = resource_guard.SystemResources(
                total_ram_bytes=16 * resource_guard.GIB,
                available_ram_bytes=12 * resource_guard.GIB,
                cpu_count=8, free_disk_bytes=resource_guard.GIB,
            )
            with mock.patch.dict(os.environ, {}, clear=False), \
                    mock.patch.object(sys, "argv", ["worker_case.py", str(spec_path), str(out_path)]), \
                    mock.patch.object(resource_guard, "set_below_normal_priority", return_value=True), \
                    mock.patch.object(resource_guard, "detect_resources", return_value=enough), \
                    mock.patch("builtins.__import__", side_effect=recording_import):
                rc = worker_case.main()
            self.assertEqual(rc, 0)
            data = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(data["safety"]["cuda_visible_devices"], "")
            self.assertFalse(data["safety"]["gpu_used"])
            self.assertEqual(data["safety"]["worker_timeout_seconds"], 60)
            self.assertEqual(data["safety"]["max_bath_modes_per_reservoir"], 128)
            for var in THREAD_VARS:
                self.assertEqual(data["safety"]["thread_environment"][var], "2")
            self.assertIn("numpy", captured)
            for name, env in captured.items():
                for var in THREAD_VARS:
                    self.assertEqual(env[var], "2", msg=f"{name}: {var}")
                self.assertEqual(env["CUDA_VISIBLE_DEVICES"], "", msg=name)

    def _start_lock_holder(self):
        proc = subprocess.Popen(
            [sys.executable, "-c", _LOCK_HOLD_SCRIPT],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True,
        )
        self.assertEqual(proc.stdout.readline().strip(), "LOCKED")
        return proc

    def _stop_lock_holder(self, proc, normal=True):
        try:
            if normal:
                rest, _ = proc.communicate(input="\n", timeout=10)
                self.assertIn("RELEASED", rest)
                self.assertEqual(proc.returncode, 0)
            else:
                proc.kill()
                proc.communicate(timeout=10)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=10)

    def _attempt_lock(self):
        t0 = time.perf_counter()
        proc = subprocess.run(
            [sys.executable, "-c", _LOCK_TRY_SCRIPT],
            capture_output=True, text=True, timeout=15,
        )
        return proc, time.perf_counter() - t0

    def test_process_lock_is_exclusive_across_processes(self):
        holder = self._start_lock_holder()
        try:
            proc, elapsed = self._attempt_lock()
        finally:
            self._stop_lock_holder(holder, normal=True)
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertEqual(proc.stdout.strip(), "BUSY")
        self.assertLess(elapsed, 5.0)
        self.assertTrue(resource_guard.PROCESS_LOCK_PATH.exists())

    def test_process_lock_released_and_file_kept_after_normal_exit(self):
        holder = self._start_lock_holder()
        self._stop_lock_holder(holder, normal=True)
        self.assertTrue(resource_guard.PROCESS_LOCK_PATH.exists())
        proc, elapsed = self._attempt_lock()
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertEqual(proc.stdout.strip(), "ACQUIRED")
        self.assertLess(elapsed, 5.0)

    def test_process_lock_released_after_abnormal_exit(self):
        holder = self._start_lock_holder()
        self._stop_lock_holder(holder, normal=False)
        self.assertTrue(resource_guard.PROCESS_LOCK_PATH.exists())
        proc, elapsed = self._attempt_lock()
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertEqual(proc.stdout.strip(), "ACQUIRED")
        self.assertLess(elapsed, 5.0)

    def test_worker_refuses_when_process_lock_is_held(self):
        with tempfile.TemporaryDirectory() as td:
            spec_path = Path(td) / "spec.json"
            out_path = Path(td) / "out.json"
            spec_path.write_text(json.dumps(dict(BASE, bath_modes=4)), encoding="utf-8")
            target = PACKAGE_ROOT / "src" / "simulation" / "worker_case.py"
            script = _guarded_run_script(target, [str(target), str(spec_path), str(out_path)])
            holder = self._start_lock_holder()
            try:
                t0 = time.perf_counter()
                proc = subprocess.run(
                    [sys.executable, "-c", script], capture_output=True,
                    text=True, timeout=15,
                )
                elapsed = time.perf_counter() - t0
            finally:
                self._stop_lock_holder(holder, normal=True)
            self.assertEqual(
                proc.returncode, resource_guard.PROCESS_LOCK_BUSY_EXIT_CODE, msg=proc.stderr
            )
            self.assertIn("REFUSED", proc.stderr)
            self.assertNotIn("numerical import attempted", proc.stderr)
            self.assertLess(elapsed, 10.0)
            self.assertFalse(out_path.exists())

    def test_independent_validation_refuses_when_process_lock_is_held(self):
        target = PACKAGE_ROOT / "src" / "validation" / "independent_validation.py"
        script = _guarded_run_script(target, [str(target)])
        holder = self._start_lock_holder()
        try:
            t0 = time.perf_counter()
            proc = subprocess.run(
                [sys.executable, "-c", script], capture_output=True,
                text=True, timeout=15,
            )
            elapsed = time.perf_counter() - t0
        finally:
            self._stop_lock_holder(holder, normal=True)
        self.assertEqual(
            proc.returncode, resource_guard.PROCESS_LOCK_BUSY_EXIT_CODE, msg=proc.stderr
        )
        self.assertIn("REFUSED", proc.stderr)
        self.assertNotIn("numerical import attempted", proc.stderr)
        self.assertNotIn("Independent validation written", proc.stdout)
        self.assertLess(elapsed, 10.0)

    def test_figures_exist(self):
        for i, name in enumerate([
            "fig1_convergence_deltaC.png", "fig2_convergence_stability.png",
            "fig3_topology_comparison.png", "fig4_temperature.png",
            "fig5_asymmetry.png", "fig6_coupling_strength.png",
            "fig7_independent_validation.png",
        ], start=1):
            p = PACKAGE_ROOT / "figures" / name
            self.assertTrue(p.exists(), msg=name)
            self.assertGreater(p.stat().st_size, 10_000, msg=name)


if __name__ == "__main__":
    unittest.main()
