# Q-Box Research Release: Three-Site Harmonic Networks with Finite Discretized Baths

**Author:** Nguyen Dinh Trong Khang
**Release:** 1.0.0 (2026-12-26)
**Peer review status:** This research has not undergone peer review.
**Research question:** How do oscillator-network topology (chain vs triangle) and asymmetric bath coupling change bath-dressed equilibrium correlations in finite three-site harmonic networks, and which differences survive bath-discretization convergence and fair coupling normalization?

This repository contains the complete research release package from the Q-Box project. It is layered on top of the original Q-Box V1 solver and contains the experiment code, raw and processed data, result tables, figures, independent validation benchmarks, verified literature matrix, tests, and the manuscript (DOCX and PDF).

The original Q-Box V1 application (the `qbox/` Python package, the project-local `.venv/`, and the archived baseline run `runs/run20261226003449633600/summary.json`) is **not included** in this repository. Re-running simulations, tests, or the baseline comparison requires that application one directory level above this repository. The archived raw data, results, figures, manuscripts, and checksums can be read without it.

The model is a **finite-discretized Gaussian equilibrium Caldeira-Leggett model**. It is not a Redfield/Lindblad time-evolution solver, not a continuum-bath solver, and not a laboratory experiment. The continuum Matsubara calculation is used only as an independent numerical benchmark.

## Main findings (all computed in this package)

1. **Baseline reproduction:** the 32-mode chain and triangle results match the archived original run `runs/run20261226003449633600/summary.json` with `max_abs_diff = 0.0` (12/12 comparisons passed).
2. **Discretization convergence:** between `n_b = 16` and `32` the dominant off-diagonal covariance changes by a relative amount of about `7.3e-5`. The maximum off-diagonal shift changes by `1.9e-9` (chain) and `3.4e-9` (triangle) from `n_b = 64` to `96`, and by `1.3e-10` (chain) and `1.7e-9` (triangle) from `n_b = 96` to `128`. The small chain endpoint pair `deltaC_13` has the largest relative change (`1.5e-7`, absolute `2.2e-13`) between `96` and `128`. At `n_b = 128`, finite-bath results agree with the independent continuum Matsubara benchmark to `4.3e-11` absolute in `max|deltaC_ij|` and `2.0e-8` in the minimum symplectic eigenvalue.
3. **Stability audit:** the original `min_full_stiffness_eigenvalue` is the squared lowest bath node (`nu_1^2`, scaling as `n_b^-4`), not a system-stability indicator. The Schur-complement stiffness equals `K_sys` (minimum eigenvalue `1.0`), and the physical system symplectic eigenvalue stays above `0.5`.
4. **Topology under fair normalization:** under equal edge springs (`kappa = 0.15`), chain and triangle differ by only `-0.67%` in `max|deltaC_ij|` and `-0.98%` in `||deltaC||_F`, but the pair pattern differs strongly (`deltaC_13` is `57.7x` larger in the triangle because of the direct 1-3 edge). Under equal total edge spring (protocol B1), the chain `max|deltaC_ij|` is `32.1%` larger; under equal interaction Frobenius norm (protocol B2), it is `24.7%` larger. The Frobenius norms stay within `0.5%` in both fair-budget protocols.
5. **Temperature, asymmetry, coupling:** the bath-induced covariance shift is non-monotonic in `beta` and peaks at `beta = 4` among the tested points. At fixed total coupling, stronger asymmetry redistributes pair correlations without changing the sign of the effect. `max|deltaC_ij|` scales linearly with coupling scale `s` to within about `2.2%` over `s = 0.25-2`.
6. **Independent validation:** continuum Matsubara, alternative Gauss-Laguerre discretization, Fock-space exact diagonalization, analytic high-temperature expansion, symmetry limits, zero-coupling limit, and weak-coupling scaling all pass their checks.

## Scope and limitations

- This is a finite-discretized Gaussian equilibrium Caldeira-Leggett calculation. It is not a continuum-bath solver and not a Redfield/Lindblad time-evolution experiment.
- Only three sites, two topologies, three independent Ohmic baths at one common temperature, and the parameter grid listed in `SCIENTIFIC_LIMITATIONS.md` are covered.
- The finite cutoff `nu_max = 60` leaves a fixed counterterm offset of about `4.54e-5` relative to the infinite-cutoff value. Convergence statements apply only to the tested observables and parameter ranges.
- The DOCX layout has **not** been independently inspected visually. Mathematical equations are plain-text notation, not typeset mathematics.
- The original Q-Box V1 application and its archived baseline run are external dependencies and are not part of this repository.

See `SCIENTIFIC_LIMITATIONS.md` for the full list.

## Novelty position (short, honest version)

The existence of bath-induced equilibrium correlations and bath-mediated interactions in coupled harmonic systems is **already established** in the literature. The closest prior work is Yeo and Shim, *Phys. Rev. E* **111**, 024116 (2025), which derives exact mean-force Gibbs-state covariances for coupled harmonic systems with multiple thermal baths and a boundary skin effect. The present work does **not** claim a new physical mechanism or priority for the effect.

The defensible contribution is a **quantitative benchmark and audit**: finite-bath discretization convergence, fair topology normalization, independent cross-checks, a corrected stability diagnostic, and a deterministic reproducible release with verified references. See `SCIENTIFIC_LIMITATIONS.md` and the manuscript for details.

## Directory layout

```
quantum-bath-dressed-equilibrium/   # repository root
  manuscript/
    build_manuscript.py       # builds the DOCX and PDF from package results
    research_paper.docx
    research_paper.pdf
  src/
    simulation/
      model_core.py           # extended solver + audit diagnostics
      worker_case.py          # fail-closed single-case worker
      run_experiments.py      # sequential, safety-guarded experiment runner
    validation/
      independent_validation.py
    analysis/
      analyze.py              # tables, baseline check, figures
  data/
    raw/
      case_index.json         # 36 unique cases, aliases, safety metadata
      cases/                  # one JSON per case (matrices, checks, timings)
      specs/                  # one JSON per case specification
      logs/                   # worker stdout/stderr
      run_experiments_console.log
    processed/
      independent_validation.json
      convergence_relative_differences.csv
      topology_relative_differences.csv
  results/
    convergence.csv
    topology_comparison.csv
    sensitivity_analysis.csv
    independent_validation_summary.csv
    baseline_reproduction.json
  figures/
    fig1_convergence_deltaC.png
    fig2_convergence_stability.png
    fig3_topology_comparison.png
    fig4_temperature.png
    fig5_asymmetry.png
    fig6_coupling_strength.png
    fig7_independent_validation.png
  literature/
    literature_matrix.csv     # 31 entries, metadata verified 2026-12-25
    references.bib
    build_literature.py
    verify_crossref.py, verify_openalex.py  # metadata audit helpers
    crossref_raw.json, openalex_raw.json
  environment/
    requirements-lock.txt
    environment_info.json
    collect_environment.py
    checksums_sha256.txt
  tests/
    test_research_package.py
  README.md
  REPRODUCIBILITY.md
  SCIENTIFIC_LIMITATIONS.md
  CHANGELOG.md
```

## Requirements

- Windows 11 64-bit (the release was run on Windows 11, version 10.0.26300, AMD64).
- Python 3.12.10 in the existing project-local `.venv` at the repository root.
- Packages: numpy 2.5.5, scipy 1.18.1, matplotlib 3.11.2, python-docx 1.2.0, reportlab 5.2.0, pillow 13.0.0. Exact frozen versions are in `environment/requirements-lock.txt`.

No package was installed globally. No GPU, CUDA, registry, driver, power-plan, or administrator change was made.

## Exact commands (Windows 11, PowerShell)

The commands below are the commands used in the original layout: this package was stored as `QBOX_QUANTUM_RESEARCH/` inside a parent Q-Box V1 project root that contains `qbox/`, `.venv/`, and `runs/`. That parent application is not part of this public repository. To rerun from a clone, place this repository one level below a local Q-Box V1 checkout, or use a Python environment that has the original `qbox` package on its path.

Run from the original Q-Box V1 project root:

```powershell
Set-Location QBOX_QUANTUM_RESEARCH

# 1. Optional: regeneration of the 36 simulation cases (about 24 s total).
..\.venv\Scripts\python.exe src\simulation\run_experiments.py

# 2. Independent validation benchmarks (about 1 s).
..\.venv\Scripts\python.exe src\validation\independent_validation.py

# 3. Result tables and figures.
..\.venv\Scripts\python.exe src\analysis\analyze.py

# 4. Literature metadata check and bibliography build.
..\.venv\Scripts\python.exe literature\build_literature.py

# 5. Environment information and package lock.
..\.venv\Scripts\python.exe environment\collect_environment.py

# 6. New package tests.
..\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v

# 7. Rebuild the manuscript (DOCX and PDF).
..\.venv\Scripts\python.exe manuscript\build_manuscript.py
```

To run the original Q-Box solver tests (from the repository root):

```powershell
Set-Location ..
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
```

Git Bash equivalent for the simulation step:

```bash
cd QBOX_QUANTUM_RESEARCH
OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 CUDA_VISIBLE_DEVICES= \
  ../.venv/Scripts/python.exe src/simulation/run_experiments.py
```

## Safety limits used for the experiments

- CPU only; `CUDA_VISIBLE_DEVICES` set to empty; no GPU use.
- Maximum 2 numerical threads (`OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS` and related variables set to `2`).
- Below-normal process priority set inside each worker before NumPy is imported.
- At least 8.0 GiB available physical RAM checked before every case (observed range 18.99-19.03 GiB).
- One simulation worker process at a time; 60 s timeout per case.
- At most 128 bath modes per reservoir (the largest case is 128).
- All output written inside `QBOX_QUANTUM_RESEARCH/`; the original `runs/`, `examples/`, `qbox/`, and `tests/` files were not modified.

Observed budget for the completed run: 36/36 cases with `status = ok`, all 11 internal checks passed in every case, total wall time 23.85 s, maximum single-case wall time 0.705 s, maximum in-process compute time 0.0536 s, maximum peak working set 62.4 MiB.

## What is original vs. new

- **Original Q-Box V1 (unchanged):** `qbox/solvers/gaussian_finite_bath.py`, `qbox/worker.py`, `qbox/cli.py`, `qbox/core/`, original tests, original runs.
- **New in this package:** audit diagnostics, safety-guarded experiments, independent validation, result tables, figures, literature audit, tests, documents, manuscript.

See `REPRODUCIBILITY.md` for step-by-step verification, `SCIENTIFIC_LIMITATIONS.md` for scope limits, and `CHANGELOG.md` for the change history.
