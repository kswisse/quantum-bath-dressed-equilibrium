# Scientific Limitations

**Package:** QBOX_QUANTUM_RESEARCH 1.0.0 release candidate (manuscript-corrections revision)
**Author:** Nguyen Dinh Trong Khang
**Date:** 2026-12-26; release-hardening note 2026-12-27; manuscript-corrections note 2026-12-30

This document lists what the present study does **not** establish. It is a companion to the Limitations section of the manuscript.

## 1. Model class

- The calculation is an **equilibrium Gaussian calculation** for a finite-discretized Caldeira-Leggett Hamiltonian. It is not a Redfield, Lindblad, or other time-evolution master-equation calculation.
- It does not simulate dynamics, relaxation, thermalization, or nonequilibrium steady states. No energy current, entropy production, or fluctuation theorem is computed.
- It is not a continuum-bath solver. The continuum Matsubara calculation is an independent numerical benchmark for the same equilibrium covariance only.
- The bath is a set of independent harmonic oscillators with Ohmic exponential-cutoff spectral density `J(nu) = eta * nu * exp(-nu / 6)`, truncated at `nu_max = 60` and discretized with Gauss-Legendre quadrature. Other spectral densities, non-Ohmic baths, structured baths, and non-Gaussian baths are outside scope.
- All three baths are at the **same temperature**. Temperature bias, heat flow, and nonequilibrium mean-force states are not studied.
- Units are fixed to `hbar = k_B = masses = 1`; all reported covariances are dimensionless in these units.

## 2. Network scope

- Only three sites and only two topologies are studied: a nearest-neighbor chain (edges 1-2, 2-3) and a triangle (edges 1-2, 2-3, 1-3), both with equal edge spring `kappa` per edge.
- Onsite frequency is `omega0 = 1.0` with zero onsite detuning. Disordered onsites, negative springs, longer chains, rings with more sites, and other graphs are not covered.
- The "triangle vs chain" comparison is a comparison of two specific 3x3 stiffness matrices, not of topology classes in general.
- Bath coupling is diagonal in the site basis and purely position-position. Momentum coupling, cross-site baths, and common baths are not studied.

## 3. Observables

- The primary observable is the bath-induced shift of the local quadrature covariance combination `deltaC = C - C_bare`, where `C_ij = <a_i† a_j> = (1/2)(omega0 Q_ij + P_ij/omega0) - (1/2) delta_ij` is the normal-ordered local-annihilator coherence matrix. The simplified algebraic form is exact in this real quadratic model because the symmetrized position-momentum cross covariance vanishes. It is not an entanglement measure, discord, mutual information, or thermodynamic work.
- The minimum symplectic eigenvalue is reported as a Gaussian-physicality indicator (`nu_min >= 1/2`), not as an entanglement witness.
- No higher moments, full counting statistics, or multi-time correlations are computed.

## 4. Parameter coverage

- Baseline: `beta = 2`, `eta = (0.01, 0.04, 0.08)`, total coupling `sum eta = 0.13`, `kappa = 0.15`, `n_b = 96` (or 128 for convergence endpoint).
- Temperature is sampled at only five values `beta in {0.5, 1, 2, 4, 8}`. The non-monotonic maximum observed at `beta = 4` is a statement about the tested grid, not a claim about the exact peak location or mechanism.
- Bath asymmetry is sampled with only three sets (symmetric, moderate, strong) at fixed `sum eta = 0.13`. A different total coupling or a different distribution of the same total can change the pattern.
- Coupling scaling uses `s in {0, 0.25, 0.5, 1, 2}` with shape fixed to `(0.01, 0.04, 0.08)`. The statement that scaling is linear to about `2.2%` is limited to this range and shape.
- The `n_b = 64` robustness check covers only `s in {0.5, 1, 2}`.
- No finite-size scaling in number of sites, no continuum-limit extrapolation, and no parameter-region phase diagram are provided.

## 5. Discretization and numerical error

- Gauss-Legendre convergence is demonstrated for the tested observables and parameter sets at `n_b = 16, 32, 64, 96, 128`. Convergence at `n_b = 128` does not prove convergence for other spectral densities, temperatures, or coupling strengths.
- The counterterm differs from its infinite-cutoff analytic value `(2/pi) eta cutoff` by `4.54e-5` relative for every `n_b`, because the quadrature stops at `nu_max = 60` (`exp(-10) = 4.54e-5`). This is a fixed truncation of the model, not a quadrature error that vanishes with `n_b`. It is common to all cases and does not affect the reported convergence trends, but it is a systematic model offset.
- The continuum Matsubara benchmark itself uses a finite number of terms plus an asymptotic tail; the residual difference between finite-bath and continuum results at `n_b = 128` is about `4.3e-11` absolute in `max|deltaC_ij|` and `2.0e-8` in `nu_min`. This is interpreted as a numerical method error floor of order `1e-10` for the tested parameters.
- The Gauss-Laguerre cross-check uses the same physical Hamiltonian and spectral density but different nodes/weights and an unbounded integration domain; agreement at `n_b = 128` is at the `1e-10` absolute level. It is not a fully independent physical model.
- The independent validation extracts symplectic eigenvalues from `i Omega Sigma` by value, with imaginary-residual and mode-count checks, and cross-checks all three eigenvalues against the canonical `sqrt(Q) P sqrt(Q)` method. The reported minimum symplectic eigenvalues are unchanged by this correction.
- The Fock-space benchmark is a two-oscillator, no-bath truncation with `N = 8` states per mode (dimension 64). It checks covariance conventions at the `1e-6` level, not the many-body bath physics.
- The high-temperature analytic expression is a leading-order `O(beta)` expansion for the covariance shift relative to the classical covariance. Its relative error at `beta = 0.01` is about `2.3e-5`; higher-order terms are not derived or checked here.
- There is no statistical or Monte Carlo error; all results are deterministic. The only errors are floating-point roundoff, quadrature/discretization error, truncation of `nu_max`, and truncation of the continuum Matsubara sum.

## 6. Novelty and literature

- The physical effect of bath-induced equilibrium correlations and bath-mediated interactions in coupled harmonic systems is **not new**. Yeo and Shim (Phys. Rev. E 111, 024116, 2025) give an exact nonperturbative derivation of mean-force Gibbs-state covariances for coupled harmonic systems with multiple thermal baths and identify boundary skin-effect decay. Du, Wang, and Ma (Phys. Rev. E 111, 024139, 2025) treat finite-bath mean-force descriptions. Hilt, Thomas, and Lutz (2011), Campisi, Talkner, and Hanggi (2009), Rivas (2020), Timofeev and Trushechkin (2022), and Burke, Nakerst, and Haque (2024) establish the Hamiltonian-of-mean-force framework and its expansions.
- This work does **not** claim priority for the underlying effect, a new exact analytic solution, or a new thermodynamic identity. Its contribution is a finite-bath discretization convergence audit, a fair normalization comparison of two three-site topologies, an independent benchmark set, a clarified stability diagnostic, a standalone implementation, and a reproducible release.
- The literature review is a targeted audit of 31 references, not a systematic PRISMA-style review. Metadata (authors, title, year, venue, volume, pages/article, DOI) were verified on 2026-12-25 via Crossref and OpenAlex. Full texts were not systematically re-derived; statements about their content rely on titles/abstracts and standard knowledge of the field. Some relevant papers may have been missed.
- The manuscript labels benchmark expansions as established or standard where applicable. Any forward-looking statement in the Discussion/Conclusion is identified as a suggestion for future work, not as a result.

## 7. What would change the conclusions

- A different coupling normalization (for example matching the spectral norm of the interaction, matching the smallest nonzero system eigenvalue, or matching the total energy) could change the sign or size of the chain-vs-triangle difference in `max|deltaC_ij|`; only three protocols are tested.
- A different bath temperature, cutoff, or asymmetry set could change the non-monotonic temperature trend and the pair-correlation ratios.
- A true continuum or larger finite bath with a different quadrature could shift absolute values at the `1e-5` level through the `nu_max` truncation. The reported convergence ranking and topology ratios are robust within the tested numerical floor, but not proven beyond it.
- Including onsite detuning or disordered springs could break the mirror symmetry used in the checks and change the pair pattern.

## 8. Hardware and process scope

- The safety envelope was Windows 11, CPU-only, 2 threads, below-normal priority, 60 s timeout per case (orchestrator timeout plus worker self-timeout), at least 8 GiB free RAM, one numerical job at a time, and at most 128 bath modes per reservoir. The 128-mode cap and input validation are enforced by the worker and solver before NumPy/SciPy import or stiffness-matrix allocation, and the independent validation script applies the same preflight. In-process thread synchronization (`threading.Lock` in the orchestrator) is separate from the cross-process exclusive lock: worker and independent validation entry points take a non-blocking OS-level file lock on `.runtime/numerical_job.lock` (Windows `msvcrt` byte-range lock; POSIX `fcntl.flock`) and refuse with exit code 7 if another process owns it. Only Windows 11 was tested; the POSIX lock path was not tested. File locks cannot stop a process that deliberately bypasses the package entry points, and they do not limit other unrelated programs on the computer. The study does not assess performance on other hardware, nor does it test stress, thermal, or long-duration behavior.
- The "no GPU" choice is part of the protocol; the calculation is small enough that GPU acceleration is unnecessary for the stated scope.
- The repository contains a clean standalone solver and an archived baseline reference. It does not include or depend on the original Q-Box V1 application. The standalone solver reproduces all 12 archived 32-mode comparison observables with zero absolute difference under the documented tolerance.
