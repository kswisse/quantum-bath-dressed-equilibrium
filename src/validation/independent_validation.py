"""Independent validation calculations for the Q-Box Gaussian equilibrium model.

This module does NOT call the finite-bath Gauss-Legendre solver for its main benchmarks:
  1. Continuum-bath Gaussian covariance via a Matsubara (imaginary-frequency)
     sum with the exact Ohmic self-energy of the Caldeira-Leggett bath.
  2. Alternative finite-bath discretization using Gauss-Laguerre quadrature
     on [0, infinity) (shares no node/weight code with the Gauss-Legendre
     [0, nu_max] discretization of the original solver).
  3. Small-system Fock-space exact diagonalization benchmark (two coupled
     oscillators, no bath) to check Gaussian covariance conventions.
  4. Analytical limits: zero bath coupling, high-temperature (classical)
     limit, weak-coupling scaling, and exact permutation symmetries.

All calculations use hbar = 1, k_B = 1, unit masses.
"""
from __future__ import annotations

import json
import os
import sys
import threading
import time
from pathlib import Path
from datetime import datetime, timezone

PACKAGE_ROOT = Path(__file__).resolve().parents[2]
SIM_DIR = PACKAGE_ROOT / "src" / "simulation"
if str(SIM_DIR) not in sys.path:
    sys.path.insert(0, str(SIM_DIR))

VALIDATION_TIMEOUT_SECONDS = 60
GIB = 1024 ** 3
MIN_FREE_RAM_GIB = 8.0
_SAFETY_WATCHDOG = None
# Cross-process exclusive lock handle, held for the whole validation process.
# The lock is shared with the simulation worker entry point.
_PROCESS_LOCK = None


def _safety_preflight() -> int:
    """Apply the conservative policy before NumPy/SciPy are imported.

    Uses only standard-library helpers.  Returns 0 on success, or an exit code
    (4: priority, 5: RAM, 124: timeout) on failure.
    """
    global _SAFETY_WATCHDOG
    from resource_guard import detect_resources, set_below_normal_priority
    from safe_env import apply_safe_environment

    if not set_below_normal_priority():
        print("REFUSED: could not lower process priority to below-normal.", file=sys.stderr)
        return 4
    resources = detect_resources(PACKAGE_ROOT)
    if resources.available_ram_bytes is None:
        print("REFUSED: available physical RAM could not be measured.", file=sys.stderr)
        return 5
    available_gib = resources.available_ram_bytes / GIB
    if available_gib < MIN_FREE_RAM_GIB:
        print(
            f"REFUSED: only {available_gib:.2f} GiB RAM available (< {MIN_FREE_RAM_GIB} GiB).",
            file=sys.stderr,
        )
        return 5
    apply_safe_environment()

    def _expire():
        print(
            f"TIMEOUT: validation exceeded {VALIDATION_TIMEOUT_SECONDS} s safety limit.",
            file=sys.stderr,
            flush=True,
        )
        os._exit(124)

    timer = threading.Timer(VALIDATION_TIMEOUT_SECONDS, _expire)
    timer.daemon = True
    timer.start()
    _SAFETY_WATCHDOG = timer
    return 0


if __name__ == "__main__":
    from resource_guard import (
        PROCESS_LOCK_BUSY_EXIT_CODE,
        ProcessLockBusy,
        acquire_process_lock,
    )

    # Cross-process exclusive lock: fail closed before the safety preflight
    # and before any NumPy/SciPy import if another numerical process owns it.
    try:
        _PROCESS_LOCK = acquire_process_lock()
    except ProcessLockBusy as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        raise SystemExit(PROCESS_LOCK_BUSY_EXIT_CODE)
    _preflight_rc = _safety_preflight()
    if _preflight_rc != 0:
        _PROCESS_LOCK.release()
        _PROCESS_LOCK = None
        raise SystemExit(_preflight_rc)

import numpy as np  # noqa: E402
from numpy.polynomial.legendre import leggauss  # noqa: E402
from numpy.polynomial.laguerre import laggauss  # noqa: E402
from scipy.linalg import eigh, expm  # noqa: E402
from scipy.special import sici  # noqa: E402

from standalone_solver import (  # noqa: E402
    full_stiffness,
    equilibrium_covariance,
    local_annihilator_coherence,
)


# ---------------------------------------------------------------------------
# Independent linear algebra / covariance helpers
# ---------------------------------------------------------------------------
def laplacian_independent(topology: str) -> np.ndarray:
    edges = {
        "chain": [(0, 1), (1, 2)],
        "triangle": [(0, 1), (1, 2), (0, 2)],
    }[topology]
    L = np.zeros((3, 3))
    for i, j in edges:
        L[i, i] += 1.0
        L[j, j] += 1.0
        L[i, j] -= 1.0
        L[j, i] -= 1.0
    return L


def ksys_independent(topology, omega0=1.0, spring=0.15):
    return omega0**2 * np.eye(3) + spring * laplacian_independent(topology)


def covariance_from_stiffness(K: np.ndarray, beta: float):
    """Equilibrium Gaussian covariance of H = 1/2 p^2 + 1/2 x^T K x.

    Uses scipy.linalg.eigh (different driver from the original 'evd') and
    formulas Q = U diag(coth(beta*w/2)/(2w)) U^T,
           P = U diag(coth(beta*w/2)*w/2) U^T.
    """
    w2, U = eigh(K, driver="evr")
    if np.min(w2) <= 0:
        raise ValueError("stiffness not positive definite")
    w = np.sqrt(w2)
    q = 0.5 / np.tanh(0.5 * beta * w) / w
    p = 0.5 / np.tanh(0.5 * beta * w) * w
    return (U * q) @ U.T, (U * p) @ U.T, w


def symplectic_eigenvalues_independent(Q, P, imag_tol=1e-10, real_tol=1e-10):
    """Symplectic eigenvalues via eigenvalues of i*Omega*Sigma (no sqrt trick).

    For an n-mode covariance Sigma = diag(Q, P), the eigenvalues of
    i*Omega*Sigma occur in pairs (+nu, -nu) with real positive nu.  This
    routine verifies that the imaginary residuals are below
    ``imag_tol * max(1, max|eigenvalue|)``, extracts all positive real
    eigenvalues by value (never by array position), verifies that there are
    exactly n positive and n negative eigenvalues, and returns the positive
    eigenvalues sorted in ascending order.  It raises ValueError if the
    spectrum violates these expectations.
    """
    Q = np.asarray(Q, dtype=float)
    P = np.asarray(P, dtype=float)
    if Q.ndim != 2 or Q.shape[0] != Q.shape[1]:
        raise ValueError("Q must be a square matrix")
    if P.shape != Q.shape:
        raise ValueError("P must have the same square shape as Q")
    n = Q.shape[0]
    Sigma = np.block([[Q, np.zeros((n, n))], [np.zeros((n, n)), P]])
    Omega = np.block([[np.zeros((n, n)), np.eye(n)], [-np.eye(n), np.zeros((n, n))]])
    M = 1j * Omega @ Sigma
    ev = np.linalg.eigvals(M)
    if ev.shape != (2 * n,):
        raise ValueError(f"expected {2 * n} eigenvalues, got {ev.shape}")
    scale = max(1.0, float(np.max(np.abs(ev))))
    imag_residual = float(np.max(np.abs(np.imag(ev))))
    if imag_residual > imag_tol * scale:
        raise ValueError(
            f"spectrum of i*Omega*Sigma has non-negligible imaginary residual "
            f"{imag_residual:.3e} (tolerance {imag_tol * scale:.3e})"
        )
    real = np.real(ev)
    positive = real[real > real_tol * scale]
    negative = real[real < -real_tol * scale]
    if positive.size + negative.size != ev.size:
        raise ValueError(
            "spectrum contains eigenvalues too close to zero: "
            f"min|real(ev)|={float(np.min(np.abs(real))):.3e}"
        )
    if positive.size != n or negative.size != n:
        raise ValueError(
            f"expected exactly {n} positive and {n} negative symplectic "
            f"eigenvalues for {n} modes; got {positive.size} positive and "
            f"{negative.size} negative"
        )
    return np.sort(positive)


def local_C_independent(Q, P, omega_ref=1.0):
    return 0.5 * (omega_ref * Q + P / omega_ref) - 0.5 * np.eye(Q.shape[0])


# ---------------------------------------------------------------------------
# 1. Continuum Matsubara solver
# ---------------------------------------------------------------------------
def ohmic_self_energy_continuum(omega, eta, cutoff):
    """Counterterm-corrected continuum Ohmic self-energy in frequency space.

    Sigma_i(omega) = (2/pi) eta_i omega^2 int_0^inf e^{-nu/cutoff}/(nu^2+omega^2) dnu
                   = (2/pi) eta_i omega * J(omega/cutoff),
    J(c) = sin(c) Ci(c) + cos(c) (pi/2 - Si(c)).
    """
    eta = np.asarray(eta, dtype=float)
    if omega == 0.0:
        return np.zeros(3)
    c = omega / cutoff
    Si, Ci = sici(c)
    J = np.sin(c) * Ci + np.cos(c) * (0.5 * np.pi - Si)
    return (2.0 / np.pi) * eta * omega * J


def continuum_covariance(topology="chain", beta=2.0, eta=(0.01, 0.04, 0.08),
                         omega0=1.0, spring=0.15, cutoff=6.0,
                         n_terms=400, tail_cut=200):
    """System covariance for the infinite (continuum) Ohmic bath.

    Q = (1/beta) sum_n G(omega_n)
    P = (1/beta) sum_n [ I - omega_n^2 G(omega_n) ]
    with omega_n = 2 pi n / beta, G(w) = [Ksys + diag Sigma(w)]^{-1}.
    Sums are accumulated directly up to n_terms and completed with the
    asymptotic 1/omega^2 and 1/omega^4 tails from n_terms+1 to infinity.
    """
    Ksys = ksys_independent(topology, omega0, spring)
    eta = np.asarray(eta, dtype=float)
    ct = (2.0 / np.pi) * eta * cutoff
    A0 = Ksys + np.diag(ct)
    B2 = np.diag((4.0 / np.pi) * eta * cutoff**3)
    # G(w) = (w^2 I + A0 - B2/w^2 + ...)^-1
    # Q summand = G = I/w^2 - A0/w^4 + (A0^2 + B2)/w^6 + O(w^-8)
    # P summand = I - w^2 G = A0/w^2 - (A0^2 + B2)/w^4 + O(w^-6)
    G0 = np.linalg.inv(Ksys)  # n=0
    sumQ = G0.copy()
    sumP = np.eye(3)  # n=0 contribution to P summand = I
    n_finite = int(tail_cut)
    # Use direct evaluation up to n_finite, then asymptotic tail to n_terms.
    for n in range(1, n_finite + 1):
        w = 2.0 * np.pi * n / beta
        sig = ohmic_self_energy_continuum(w, eta, cutoff)
        G = np.linalg.inv(w**2 * np.eye(3) + Ksys + np.diag(sig))
        sumQ += 2.0 * G
        sumP += 2.0 * (np.eye(3) - (w**2) * G)
    # Asymptotic tail n_finite+1 ... infinity (analytic zeta sums).
    # sum_{n=a}^inf n^{-2k} = zeta(2k) - sum_{n=1}^{a-1} n^{-2k}
    from math import pi

    def tail_sum(a, k):
        # sum_{n=a}^\infty n^{-2k}
        zeta2 = np.pi**2 / 6.0
        zeta4 = np.pi**4 / 90.0
        zeta6 = np.pi**6 / 945.0
        zmap = {1: zeta2, 2: zeta4, 3: zeta6}
        return zmap[k] - float(np.sum(1.0 / np.arange(1, a, dtype=float) ** (2 * k)))

    fac = (beta / (2.0 * np.pi))
    S2 = fac**2 * tail_sum(n_finite + 1, 1)
    S4 = fac**4 * tail_sum(n_finite + 1, 2)
    S6 = fac**6 * tail_sum(n_finite + 1, 3)
    # Q summand tail: I/w^2 - A0/w^4 + (A0^2+B2)/w^6
    sumQ += 2.0 * (np.eye(3) * S2 - A0 * S4 + (A0 @ A0 + B2) * S6)
    # P summand tail: A0/w^2 - (A0^2+B2)/w^4
    sumP += 2.0 * (A0 * S2 - (A0 @ A0 + B2) * S4)
    Q = sumQ / beta
    P = sumP / beta
    return Q, P, Ksys


# ---------------------------------------------------------------------------
# 2. Independent Gauss-Laguerre finite-bath discretization
# ---------------------------------------------------------------------------
def laguerre_bath(eta, cutoff, n_bath):
    """Discretize J(nu) = eta nu exp(-nu/cutoff) on [0, infinity).

    int_0^inf dnu (2/pi) J(nu) nu f(nu)
      = (2/pi) eta cutoff^3 int_0^inf dx e^{-x} x^2 f(cutoff*x)
      ~ sum_k c2_k f(nu_k),  c2_k = (2/pi) eta cutoff^3 w_k x_k^2.
    """
    x, w = laggauss(n_bath)
    nu = cutoff * x
    c2 = (2.0 / np.pi) * eta * cutoff**3 * w * x**2
    return nu, np.sqrt(c2), c2


def laguerre_covariance(topology="chain", beta=2.0, eta=(0.01, 0.04, 0.08),
                        omega0=1.0, spring=0.15, cutoff=6.0, n_bath=64):
    Ksys = ksys_independent(topology, omega0, spring)
    total = 3 + 3 * n_bath
    K = np.zeros((total, total))
    K[:3, :3] = Ksys
    start = 3
    for i, e in enumerate(eta):
        inds = np.arange(start, start + n_bath)
        if e == 0:
            K[inds, inds] = 1.0
        else:
            nu, c, c2 = laguerre_bath(float(e), cutoff, n_bath)
            K[inds, inds] = nu**2
            K[i, i] += float(np.sum(c2 / nu**2))
            K[i, inds] = -c
            K[inds, i] = -c
        start += n_bath
    Qf, Pf, _ = covariance_from_stiffness(K, beta)
    Q0, P0, _ = covariance_from_stiffness(Ksys, beta)
    return Qf[:3, :3], Pf[:3, :3], Q0, P0, K


# ---------------------------------------------------------------------------
# 3. Fock-space benchmark for two coupled oscillators (no bath)
# ---------------------------------------------------------------------------
def fock_benchmark(N=8, beta=2.0, omega0=1.0, spring=0.15):
    """Exact diagonalization of two coupled oscillators in a truncated Fock basis.

    H = omega0 (a1^+ a1 + a2^+ a2 + 1) + (spring/2) (x1 - x2)^2
    With x_i = (a_i + a_i^+)/sqrt(2 omega0).
    Compare Q_ij = <x_i x_j> and P_ij = <p_i p_j> with the Gaussian formula.
    """
    a = np.diag(np.sqrt(np.arange(1, N)), 1)  # annihilation in truncated basis
    x1 = np.kron((a + a.T) / np.sqrt(2.0 * omega0), np.eye(N))
    x2 = np.kron(np.eye(N), (a + a.T) / np.sqrt(2.0 * omega0))
    # p = -i sqrt(omega0/2) (a - a^+)
    p1 = np.kron(-1j * np.sqrt(omega0 / 2.0) * (a - a.T), np.eye(N))
    p2 = np.kron(np.eye(N), -1j * np.sqrt(omega0 / 2.0) * (a - a.T))
    H = omega0 * (np.kron(a.T @ a, np.eye(N)) + np.kron(np.eye(N), a.T @ a) + np.eye(N * N))
    H = H + 0.5 * spring * (x1 - x2) @ (x1 - x2)
    H = 0.5 * (H + H.T)
    evals, evecs = np.linalg.eigh(H)
    evals = evals - evals[0]
    weights = np.exp(-beta * evals)
    weights /= np.sum(weights)
    rho = (evecs * weights) @ evecs.conj().T
    Xs = [x1, x2]
    Ps = [p1, p2]
    Q = np.array([[np.trace(rho @ Xs[i] @ Xs[j]).real for j in range(2)] for i in range(2)])
    P = np.array([[np.trace(rho @ Ps[i] @ Ps[j]).real for j in range(2)] for i in range(2)])
    # Gaussian reference (2-site chain).
    L = np.array([[1, -1], [-1, 1]], dtype=float)
    K = omega0**2 * np.eye(2) + spring * L
    w2, U = eigh(K)
    w = np.sqrt(w2)
    qv = 0.5 / np.tanh(0.5 * beta * w) / w
    pv = 0.5 / np.tanh(0.5 * beta * w) * w
    Qg = (U * qv) @ U.T
    Pg = (U * pv) @ U.T
    return {
        "N_basis": N, "fock_dimension": N * N,
        "Q_fock": Q.tolist(), "P_fock": P.tolist(),
        "Q_gaussian": Qg.tolist(), "P_gaussian": Pg.tolist(),
        "max_abs_Q_diff": float(np.max(np.abs(Q - Qg))),
        "max_abs_P_diff": float(np.max(np.abs(P - Pg))),
        "truncation_high_level_population": float(weights[-1]),
    }


# ---------------------------------------------------------------------------
# 4. Analytical limits and symmetry checks
# ---------------------------------------------------------------------------
def high_temperature_limit(topology="chain", eta=(0.01, 0.04, 0.08),
                           omega0=1.0, spring=0.15, cutoff=6.0, n_bath=96,
                           beta=1e-3):
    """Classical limit: Q_s -> (1/beta) Ksys^{-1}, P_s -> (1/beta) I,
    so deltaC -> 0.  Check with the finite-bath solver."""
    Ksys, K, _ = full_stiffness(topology, eta, omega0, spring, cutoff, n_bath, 60.0)
    Qf, Pf, _ = equilibrium_covariance(K, beta)
    Qs, Ps = Qf[:3, :3], Pf[:3, :3]
    Q_cl = np.linalg.inv(Ksys) / beta
    P_cl = np.eye(3) / beta
    deltaC = local_C_independent(Qs, Ps, omega0) - local_C_independent(Q_cl, P_cl, omega0)
    # Leading high-temperature quantum correction (derived in the manuscript):
    # deltaC ~ (beta/24) * [ omega0*I + (Ksys + diag(ct))/omega0 ]
    ct = (2.0 / np.pi) * np.asarray(eta) * cutoff
    A0 = Ksys + np.diag(ct)
    deltaC_analytic = (beta / 24.0) * (omega0 * np.eye(3) + A0 / omega0)
    return {
        "beta": beta,
        "max_abs_Q_minus_classical": float(np.max(np.abs(Qs - Q_cl))),
        "max_abs_P_minus_classical": float(np.max(np.abs(Ps - P_cl))),
        "max_abs_deltaC": float(np.max(np.abs(deltaC))),
        "deltaC": deltaC.tolist(),
        "deltaC_analytic_leading": deltaC_analytic.tolist(),
        "max_abs_deltaC_analytic_error": float(np.max(np.abs(deltaC - deltaC_analytic))),
        "max_abs_deltaC_analytic_relative_error": float(
            np.max(np.abs(deltaC - deltaC_analytic)) / np.max(np.abs(deltaC))
        ),
    }


def symmetry_checks(n_bath=96, beta=2.0, omega0=1.0, spring=0.15, cutoff=6.0):
    out = {}
    # Chain with eta = (a, b, a) must satisfy deltaC_12 = deltaC_23.
    eta_sym = (0.04, 0.04, 0.04)
    for topo in ("chain", "triangle"):
        Ksys, K, _ = full_stiffness(topo, eta_sym, omega0, spring, cutoff, n_bath, 60.0)
        Qf, Pf, _ = equilibrium_covariance(K, beta)
        Q0, P0, _ = equilibrium_covariance(Ksys, beta)
        d = np.real(local_annihilator_coherence(Qf[:3, :3], Pf[:3, :3], omega0)
                    - local_annihilator_coherence(Q0, P0, omega0))
        out[f"{topo}_symmetric_eta"] = {
            "deltaC_12": float(d[0, 1]), "deltaC_13": float(d[0, 2]),
            "deltaC_23": float(d[1, 2]),
            "max_pair_difference": float(max(abs(d[0, 1] - d[1, 2]),
                                             abs(d[0, 1] - d[0, 2]),
                                             abs(d[1, 2] - d[0, 2]))) if topo == "triangle"
            else float(abs(d[0, 1] - d[1, 2])),
        }
    # Chain with eta = (0.01, 0.04, 0.08): sites 1 and 3 are not equivalent;
    # swapping eta_1 <-> eta_3 must swap deltaC_12 <-> deltaC_23.
    eta_a = (0.01, 0.04, 0.08)
    eta_b = (0.08, 0.04, 0.01)
    vals = []
    for eta in (eta_a, eta_b):
        Ksys, K, _ = full_stiffness("chain", eta, omega0, spring, cutoff, n_bath, 60.0)
        Qf, Pf, _ = equilibrium_covariance(K, beta)
        Q0, P0, _ = equilibrium_covariance(Ksys, beta)
        vals.append(np.real(local_annihilator_coherence(Qf[:3, :3], Pf[:3, :3], omega0)
                            - local_annihilator_coherence(Q0, P0, omega0)))
    out["chain_eta_swap"] = {
        "deltaC_12_original": float(vals[0][0, 1]),
        "deltaC_12_swapped": float(vals[1][0, 1]),
        "deltaC_23_original": float(vals[0][1, 2]),
        "deltaC_23_swapped": float(vals[1][1, 2]),
        "swap_residual_12_23": float(abs(vals[0][0, 1] - vals[1][1, 2])),
        "swap_residual_13_same": float(abs(vals[0][0, 2] - vals[1][0, 2])),
    }
    return out


def zero_coupling_limit(n_bath=64, beta=2.0, omega0=1.0, spring=0.15, cutoff=6.0):
    out = {}
    for topo in ("chain", "triangle"):
        Ksys, K, _ = full_stiffness(topo, (0.0, 0.0, 0.0), omega0, spring, cutoff, n_bath, 60.0)
        Qf, Pf, _ = equilibrium_covariance(K, beta)
        Q0, P0, _ = equilibrium_covariance(Ksys, beta)
        d = np.real(local_annihilator_coherence(Qf[:3, :3], Pf[:3, :3], omega0)
                    - local_annihilator_coherence(Q0, P0, omega0))
        out[topo] = {
            "max_abs_Q_diff": float(np.max(np.abs(Qf[:3, :3] - Q0))),
            "max_abs_P_diff": float(np.max(np.abs(Pf[:3, :3] - P0))),
            "max_abs_deltaC": float(np.max(np.abs(d))),
        }
    return out


def run_all():
    t0 = time.perf_counter()
    out = {"created_utc": datetime.now(timezone.utc).isoformat()}
    base = dict(beta=2.0, eta=(0.01, 0.04, 0.08), omega0=1.0, spring=0.15, cutoff=6.0)

    # Continuum Matsubara reference.
    cont = {}
    for topo in ("chain", "triangle"):
        Qc, Pc, Ksys = continuum_covariance(topo, **base)
        Q0, P0, _ = covariance_from_stiffness(Ksys, base["beta"])
        dC = local_C_independent(Qc, Pc, base["omega0"]) - local_C_independent(Q0, P0, base["omega0"])
        sym = symplectic_eigenvalues_independent(Qc, Pc)
        cont[topo] = {
            "Q": Qc.tolist(), "P": Pc.tolist(), "deltaC": dC.tolist(),
            "deltaC_12": float(dC[0, 1]), "deltaC_13": float(dC[0, 2]),
            "deltaC_23": float(dC[1, 2]),
            "max_abs_offdiagonal_deltaC": float(np.max(np.abs(dC[~np.eye(3, dtype=bool)]))),
            "min_symplectic_eigenvalue": float(np.min(sym)),
            "symplectic_eigenvalues": sym.tolist(),
        }
    out["continuum_matsubara"] = cont

    # Alternative Gauss-Laguerre finite-bath discretizations.
    lag = {}
    for n in (32, 64, 128):
        for topo in ("chain", "triangle"):
            Ql, Pl, Q0, P0, _ = laguerre_covariance(topo, n_bath=n, **base)
            dC = local_C_independent(Ql, Pl, base["omega0"]) - local_C_independent(Q0, P0, base["omega0"])
            sym = symplectic_eigenvalues_independent(Ql, Pl)
            lag[f"{topo}_n{n}"] = {
                "deltaC_12": float(dC[0, 1]), "deltaC_13": float(dC[0, 2]),
                "deltaC_23": float(dC[1, 2]),
                "max_abs_offdiagonal_deltaC": float(np.max(np.abs(dC[~np.eye(3, dtype=bool)]))),
                "min_symplectic_eigenvalue": float(np.min(sym)),
                "deltaC": dC.tolist(),
            }
    out["gauss_laguerre_finite_bath"] = lag

    # Fock-space benchmark.
    out["fock_benchmark"] = fock_benchmark(N=8, beta=2.0, omega0=1.0, spring=0.15)

    # Analytical limits and symmetries.
    out["high_temperature_limit"] = {
        topo: high_temperature_limit(topo, n_bath=96) for topo in ("chain", "triangle")
    }
    out["high_temperature_limit_beta_1e-2"] = {
        topo: high_temperature_limit(topo, n_bath=96, beta=1e-2) for topo in ("chain", "triangle")
    }
    out["symmetry_checks"] = symmetry_checks(n_bath=96)
    out["zero_coupling_limit"] = zero_coupling_limit(n_bath=64)

    # Weak-coupling scaling of deltaC with scale s (n=128).
    weak = []
    for s in (0.0, 0.125, 0.25, 0.5, 1.0):
        eta = tuple(s * v for v in (0.01, 0.04, 0.08))
        Ql, Pl, Q0, P0, _ = laguerre_covariance("chain", n_bath=96, beta=2.0, eta=eta,
                                                 omega0=1.0, spring=0.15, cutoff=6.0)
        dC = local_C_independent(Ql, Pl, 1.0) - local_C_independent(Q0, P0, 1.0)
        weak.append({
            "scale_s": s, "deltaC_23": float(dC[1, 2]),
            "max_abs_offdiagonal_deltaC": float(np.max(np.abs(dC[~np.eye(3, dtype=bool)]))),
            "ratio_to_s": (float(np.max(np.abs(dC[~np.eye(3, dtype=bool)]))) / s) if s > 0 else None,
            "ratio_to_s2": (float(np.max(np.abs(dC[~np.eye(3, dtype=bool)]))) / s**2) if s > 0 else None,
        })
    out["weak_coupling_scaling_chain_laguerre_n96"] = weak

    # Independent vs original finite-bath comparison at converged n=96.
    out["runtime_seconds"] = time.perf_counter() - t0
    return out


def main() -> int:
    try:
        out = run_all()
        out_dir = PACKAGE_ROOT / "data" / "processed"
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / "independent_validation.json"
        path.write_text(json.dumps(out, indent=2), encoding="utf-8")
        print(f"Independent validation written to {path} ({out['runtime_seconds']:.2f} s)")
        return 0
    finally:
        if _SAFETY_WATCHDOG is not None:
            _SAFETY_WATCHDOG.cancel()
        # Release the process-wide lock only after the JSON is written and the
        # validation process is about to exit.
        if _PROCESS_LOCK is not None:
            _PROCESS_LOCK.release()


if __name__ == "__main__":
    raise SystemExit(main())
