"""Extended evaluation of the Q-Box finite-bath Gaussian equilibrium model.

The model is a three-site harmonic network (coordinate coordinates x_i,
unit masses) coupled through position coordinates to three independent
finite-discretized Ohmic baths in the Caldeira-Leggett (counterterm-corrected)
convention.  All results are equilibrium Gaussian covariances with hbar = 1,
k_B = 1, masses = 1.

This module calls the original Q-Box solver for the core covariance so that
baseline reproduction is bit-for-bit consistent, and adds audit diagnostics
(Schur-complement stiffness, quadrature diagnostics, residuals, memory).
"""
from __future__ import annotations

import sys
import time
import platform
from pathlib import Path
from datetime import datetime, timezone

import numpy as np

THIS_FILE = Path(__file__).resolve()
PROJECT_ROOT = THIS_FILE.parents[3]
PACKAGE_ROOT = THIS_FILE.parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from qbox.solvers.gaussian_finite_bath import (  # noqa: E402
    adjacency_laplacian,
    ohmic_exp_quadrature,
    system_stiffness,
    full_stiffness,
    equilibrium_covariance,
    symplectic_eigs,
    local_annihilator_coherence,
)


def _fro(x: np.ndarray) -> float:
    return float(np.linalg.norm(x, "fro"))


def _get_peak_working_set_bytes():
    """Peak working set of this process via Windows psapi (None if unavailable)."""
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE, ctypes.POINTER(PROCESS_MEMORY_COUNTERS), wintypes.DWORD
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        handle = kernel32.GetCurrentProcess()
        ok = psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb)
        if ok:
            return int(counters.PeakWorkingSetSize)
    except Exception:
        return None
    return None


def compute_case(spec: dict) -> dict:
    """Run one finite-bath Gaussian equilibrium case with audit diagnostics."""
    topology = spec["topology"]
    n_bath = int(spec["bath_modes"])
    beta = float(spec["beta"])
    eta = tuple(float(v) for v in spec["eta"])
    omega0 = float(spec.get("omega0", 1.0))
    spring = float(spec.get("spring", 0.15))
    cutoff = float(spec.get("cutoff", 6.0))
    nu_max = float(spec.get("nu_max", 60.0))
    onsite = tuple(float(v) for v in spec.get("onsite_detuning", (0.0, 0.0, 0.0)))

    t0 = time.perf_counter()

    Ksys, Kfull, counterterms = full_stiffness(
        topology, eta, omega0, spring, cutoff, n_bath, nu_max, onsite
    )
    Qfull, Pfull, full_modes = equilibrium_covariance(Kfull, beta)
    Qs, Ps = Qfull[:3, :3], Pfull[:3, :3]
    Q0, P0, system_modes = equilibrium_covariance(Ksys, beta)
    C = local_annihilator_coherence(Qs, Ps, omega0)
    C0 = local_annihilator_coherence(Q0, P0, omega0)
    deltaC = C - C0
    sympl = np.sort(symplectic_eigs(Qs, Ps))
    min_k_full = float(np.linalg.eigvalsh(Kfull)[0])
    min_k_sys = float(np.linalg.eigvalsh(Ksys)[0])

    # Schur complement of the full stiffness with respect to the bath block.
    # Static (classical) bath integration is exactly Ksys because the
    # counterterm cancels the static bath shift; this is an audit check.
    Kss = Kfull[:3, :3]
    Ksb = Kfull[:3, 3:]
    Kbb = Kfull[3:, 3:]
    schur = Kss - Ksb @ np.linalg.solve(Kbb, Ksb.T)
    schur = 0.5 * (schur + schur.T)
    min_k_schur = float(np.linalg.eigvalsh(schur)[0])
    schur_residual = float(np.max(np.abs(schur - Ksys)))

    # Quadrature / discretization diagnostics.
    nu_min_list = []
    c2_sums = []
    ct_analytic = []
    ct_relative = []
    for i, coupling in enumerate(eta):
        if coupling == 0:
            continue
        nu, c, c2 = ohmic_exp_quadrature(coupling, cutoff, n_bath, nu_max)
        nu_min_list.append(float(nu[0]))
        c2_sums.append(float(np.sum(c2)))
        ct = float(np.sum(c2 / nu**2))
        ct_exact = float((2.0 / np.pi) * coupling * cutoff)
        ct_analytic.append(ct_exact)
        ct_relative.append(abs(ct - ct_exact) / ct_exact)
    nu_min = float(min(nu_min_list)) if nu_min_list else None

    # Observable summaries.
    off = ~np.eye(3, dtype=bool)
    deltaC_real = np.real(deltaC)
    max_offdiag = float(np.max(np.abs(deltaC_real[off])))
    fro_deltaC = _fro(deltaC_real)
    trace_deltaC = float(np.trace(deltaC_real))
    fro_Qdiff = _fro(Qs - Q0)
    fro_Pdiff = _fro(Ps - P0)
    # Symplectic eigenvalues of the bare system for comparison.
    sympl0 = np.sort(symplectic_eigs(Q0, P0))

    elapsed = time.perf_counter() - t0

    Qs_sym = float(np.max(np.abs(Qs - Qs.T)))
    Ps_sym = float(np.max(np.abs(Ps - Ps.T)))
    Qs_eigs = np.linalg.eigvalsh(Qs)
    Ps_eigs = np.linalg.eigvalsh(Ps)

    checks = {
        "positive_full_stiffness": bool(min_k_full > 0.0),
        "positive_system_stiffness": bool(min_k_sys > 0.0),
        "schur_matches_system_stiffness": bool(schur_residual < 1e-8 * max(1.0, min_k_sys)),
        "finite_covariances": bool(
            np.isfinite(Qs).all() and np.isfinite(Ps).all()
            and np.isfinite(Q0).all() and np.isfinite(P0).all()
        ),
        "symmetric_Q": bool(Qs_sym < 1e-10),
        "symmetric_P": bool(Ps_sym < 1e-10),
        "positive_covariance_Q": bool(np.min(Qs_eigs) > 0.0),
        "positive_covariance_P": bool(np.min(Ps_eigs) > 0.0),
        "gaussian_uncertainty": bool(np.min(sympl) >= 0.5 - 1e-8),
        "deltaC_real_to_machine_precision": bool(np.max(np.abs(np.imag(deltaC))) < 1e-14),
        "counterterms_positive": bool(np.all(counterterms >= -1e-15)),
    }

    def matlist(a):
        return a.tolist()

    return {
        "spec": spec,
        "topology": topology,
        "bath_modes": n_bath,
        "beta": beta,
        "eta": list(eta),
        "omega0": omega0,
        "spring": spring,
        "cutoff": cutoff,
        "nu_max": nu_max,
        "observables": {
            "min_full_stiffness_eigenvalue": min_k_full,
            "min_system_stiffness_eigenvalue": min_k_sys,
            "min_schur_complement_eigenvalue": min_k_schur,
            "max_abs_schur_minus_Ksys": schur_residual,
            "min_system_symplectic_eigenvalue": float(np.min(sympl)),
            "max_system_symplectic_eigenvalue": float(np.max(sympl)),
            "max_abs_offdiagonal_deltaC": max_offdiag,
            "deltaC_12": float(deltaC_real[0, 1]),
            "deltaC_13": float(deltaC_real[0, 2]),
            "deltaC_23": float(deltaC_real[1, 2]),
            "deltaC_diag_1": float(deltaC_real[0, 0]),
            "deltaC_diag_2": float(deltaC_real[1, 1]),
            "deltaC_diag_3": float(deltaC_real[2, 2]),
            "deltaC_frobenius_norm": fro_deltaC,
            "deltaC_trace": trace_deltaC,
            "Q_system_minus_bare_frobenius": fro_Qdiff,
            "P_system_minus_bare_frobenius": fro_Pdiff,
            "frobenius_deltaC_over_bare_Q": float(fro_deltaC / _fro(Q0)),
        },
        "diagnostics": {
            "lowest_bath_frequency": nu_min,
            "lowest_bath_frequency_squared": (nu_min**2) if nu_min is not None else None,
            "counterterms": [float(v) for v in counterterms],
            "counterterm_analytic_infinite_cutoff": ct_analytic,
            "counterterm_relative_difference": ct_relative,
            "quadrature_c2_sums": c2_sums,
            "system_modes": [float(v) for v in system_modes],
            "full_modes_min": float(np.min(full_modes)),
            "full_modes_max": float(np.max(full_modes)),
            "Q_eigenvalues": [float(v) for v in Qs_eigs],
            "P_eigenvalues": [float(v) for v in Ps_eigs],
            "symplectic_eigenvalues": [float(v) for v in sympl],
            "bare_symplectic_eigenvalues": [float(v) for v in sympl0],
            "max_imag_deltaC": float(np.max(np.abs(np.imag(deltaC)))),
            "dimension_full": int(Kfull.shape[0]),
        },
        "matrices": {
            "Ksys": matlist(Ksys),
            "Q_system": matlist(Qs),
            "P_system": matlist(Ps),
            "Q_bare": matlist(Q0),
            "P_bare": matlist(P0),
            "deltaC": matlist(deltaC_real),
            "C": matlist(np.real(C)),
            "C_bare": matlist(np.real(C0)),
        },
        "checks": checks,
        "all_checks_passed": bool(all(checks.values())),
        "elapsed_seconds_compute": elapsed,
        "peak_working_set_bytes": _get_peak_working_set_bytes(),
    }


def environment_metadata() -> dict:
    import scipy
    return {
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "created_utc": datetime.now(timezone.utc).isoformat(),
    }
