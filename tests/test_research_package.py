"""Tests for the Q-Box research package (audit, reproduction, validation)."""
from __future__ import annotations

import csv
import json
import sys
import unittest
from pathlib import Path

import numpy as np

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
SIM_DIR = PACKAGE_ROOT / "src" / "simulation"
if str(SIM_DIR) not in sys.path:
    sys.path.insert(0, str(SIM_DIR))

import model_core  # noqa: E402
import standalone_solver  # noqa: E402

BASE = dict(topology="chain", bath_modes=12, beta=2.0, eta=[0.01, 0.04, 0.08],
            omega0=1.0, spring=0.15, cutoff=6.0, nu_max=60.0,
            onsite_detuning=[0.0, 0.0, 0.0])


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
