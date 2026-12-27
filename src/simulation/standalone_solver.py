"""Standalone finite-bath Gaussian equilibrium solver.

This module implements the documented model directly from the manuscript:

    H = (1/2) p^T p + (1/2) q^T K_sys q
        + sum_{i,k} [ p_{i,k}^2 / 2
                      + (1/2) nu_{i,k}^2 (x_{i,k} - (c_{i,k}/nu_{i,k}^2) q_i)^2 ]

with hbar = k_B = masses = 1.  Each site is coupled to its own independent
Ohmic bath with spectral density J(nu) = eta * nu * exp(-nu / cutoff).  The
bath is finite and discretized by Gauss-Legendre quadrature on [0, nu_max].
The calculation is an equilibrium Gaussian covariance calculation.  It is not
a Redfield/Lindblad time-evolution solver and not a continuum-bath solver.

No external Q-Box application is imported.  This is a clean standalone
implementation of the same equations, used to validate against the archived
32-mode baseline data in data/reference/archived_baseline_summary.json.
"""
from __future__ import annotations

import math

import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy.linalg import eigh

from resource_guard import MAX_BATH_MODES_PER_RESERVOIR, validate_case_spec


def _require_bath_modes(n_bath) -> int:
    """Reject non-integer, boolean, and out-of-range bath-mode counts."""
    if type(n_bath) is not int:
        raise ValueError(
            f"bath_modes must be an integer, not {type(n_bath).__name__}: {n_bath!r}"
        )
    if n_bath < 1 or n_bath > MAX_BATH_MODES_PER_RESERVOIR:
        raise ValueError(
            f"bath_modes must be between 1 and {MAX_BATH_MODES_PER_RESERVOIR}; got {n_bath}"
        )
    return n_bath


def _finite_positive(value, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number; got {value!r}")
    result = float(value)
    if not math.isfinite(result) or result <= 0.0:
        raise ValueError(f"{name} must be finite and positive; got {value!r}")
    return result


def adjacency_laplacian(topology: str) -> np.ndarray:
    """Return the graph Laplacian for the three-site chain or triangle."""
    if topology == "chain":
        edges = ((0, 1), (1, 2))
    elif topology == "triangle":
        edges = ((0, 1), (1, 2), (0, 2))
    else:
        raise ValueError("topology must be 'chain' or 'triangle'")
    adjacency = np.zeros((3, 3), dtype=float)
    for i, j in edges:
        adjacency[i, j] = 1.0
        adjacency[j, i] = 1.0
    return np.diag(adjacency.sum(axis=1)) - adjacency


def system_stiffness(topology: str, omega0: float = 1.0, spring: float = 0.15,
                     onsite_detuning=(0.0, 0.0, 0.0)) -> np.ndarray:
    """Bare three-site stiffness matrix K_sys."""
    omega0 = _finite_positive(omega0, "omega0")
    if (
        isinstance(spring, bool)
        or not isinstance(spring, (int, float))
        or not math.isfinite(float(spring))
        or float(spring) < 0.0
    ):
        raise ValueError(f"spring must be finite and nonnegative; got {spring!r}")
    if not isinstance(onsite_detuning, (list, tuple)) or len(onsite_detuning) != 3:
        raise ValueError("onsite_detuning must contain exactly three values")
    for value in onsite_detuning:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
            raise ValueError(f"onsite_detuning values must be finite; got {value!r}")
    detuning = np.asarray(onsite_detuning, dtype=float)
    frequencies = omega0 + detuning
    if np.any(frequencies <= 0.0):
        raise ValueError("all bare oscillator frequencies must be positive")
    return np.diag(frequencies ** 2) + float(spring) * adjacency_laplacian(topology)


def ohmic_exp_quadrature(eta: float, cutoff: float, n_bath: int, nu_max: float):
    """Discretize J(nu) = eta*nu*exp(-nu/cutoff) with Gauss-Legendre nodes.

    Returns nodes nu, couplings c = sqrt(c2), and c2 = (2/pi) J(nu) nu w.
    """
    n_bath = _require_bath_modes(n_bath)
    if isinstance(eta, bool) or not isinstance(eta, (int, float)) or not math.isfinite(float(eta)) or float(eta) < 0.0:
        raise ValueError(f"eta must be finite and nonnegative; got {eta!r}")
    cutoff = _finite_positive(cutoff, "cutoff")
    nu_max = _finite_positive(nu_max, "nu_max")
    nodes, weights = leggauss(n_bath)
    nu = 0.5 * nu_max * (nodes + 1.0)
    quadrature_weights = 0.5 * nu_max * weights
    spectral_density = eta * nu * np.exp(-nu / cutoff)
    c2 = (2.0 / np.pi) * spectral_density * nu * quadrature_weights
    return nu, np.sqrt(c2), c2


def full_stiffness(topology="chain", eta=(0.01, 0.04, 0.08), omega0=1.0,
                   spring=0.15, cutoff=6.0, n_bath=32, nu_max=60.0,
                   onsite_detuning=(0.0, 0.0, 0.0)):
    """Build K_sys, the full system-plus-bath stiffness K, and counterterms."""
    # Validate everything before any full-matrix allocation.
    n_bath = _require_bath_modes(n_bath)
    validate_case_spec({
        "topology": topology,
        "bath_modes": n_bath,
        "beta": 1.0,
        "eta": eta,
        "omega0": omega0,
        "spring": spring,
        "cutoff": cutoff,
        "nu_max": nu_max,
        "onsite_detuning": onsite_detuning,
    })
    couplings = np.asarray(eta, dtype=float)
    Ksys = system_stiffness(topology, omega0, spring, onsite_detuning)
    dim = 3 + 3 * n_bath
    K = np.zeros((dim, dim), dtype=float)
    K[:3, :3] = Ksys
    counterterms = np.zeros(3, dtype=float)
    offset = 3
    for site, coupling in enumerate(couplings):
        idx = np.arange(offset, offset + n_bath)
        if coupling == 0.0:
            # Uncoupled dummy modes with unit stiffness leave the system block unchanged.
            K[idx, idx] = 1.0
        else:
            nu, c, c2 = ohmic_exp_quadrature(float(coupling), cutoff, n_bath, nu_max)
            K[idx, idx] = nu ** 2
            counterterms[site] = np.sum(c2 / nu ** 2)
            K[site, site] += counterterms[site]
            K[site, idx] = -c
            K[idx, site] = -c
        offset += n_bath
    return Ksys, K, counterterms


def equilibrium_covariance(K: np.ndarray, beta: float):
    """Return equilibrium Gaussian (Q, P) covariances and normal frequencies."""
    if isinstance(beta, bool) or not isinstance(beta, (int, float)) or not math.isfinite(float(beta)) or float(beta) <= 0.0:
        raise ValueError(f"beta must be finite and positive; got {beta!r}")
    eigenvalues, eigenvectors = eigh(K, check_finite=True, driver="evd")
    if eigenvalues[0] <= 0.0:
        raise ValueError(
            f"full stiffness matrix is not positive definite; min eigenvalue={eigenvalues[0]}"
        )
    omega = np.sqrt(eigenvalues)
    x = 0.5 * beta * omega
    coth = 1.0 / np.tanh(x)
    q_var = 0.5 * coth / omega
    p_var = 0.5 * coth * omega
    Q = (eigenvectors * q_var) @ eigenvectors.T
    P = (eigenvectors * p_var) @ eigenvectors.T
    return Q, P, omega


def symplectic_eigs(Q: np.ndarray, P: np.ndarray) -> np.ndarray:
    """Symplectic eigenvalues from eig(Q^{1/2} P Q^{1/2})."""
    eigenvalues, eigenvectors = eigh(Q, check_finite=True)
    if eigenvalues[0] <= 0.0:
        raise ValueError("Q covariance is not positive definite")
    Q_half = (eigenvectors * np.sqrt(eigenvalues)) @ eigenvectors.T
    M = Q_half @ P @ Q_half
    return np.sqrt(np.maximum(eigh(M, eigvals_only=True, check_finite=True), 0.0))


def local_annihilator_coherence(Q, P, omega_ref=1.0):
    """Local-annihilator coherence matrix C = (1/2)(omega_ref Q + P/omega_ref) - I/2."""
    C = 0.5 * (omega_ref * Q + P / omega_ref) - 0.5 * np.eye(Q.shape[0])
    return C.astype(complex)
