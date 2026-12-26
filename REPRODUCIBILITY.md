# Reproducibility Guide

**Release:** QBOX_QUANTUM_RESEARCH 1.0.0
**Author:** Nguyen Dinh Trong Khang
**Date:** 2026-12-26

All calculations in this package are deterministic. There are no random seeds, no Monte Carlo steps, and no external data downloads for the scientific results.

**External dependency:** the commands in this guide assume the original Q-Box V1 layout, where this package is stored as `QBOX_QUANTUM_RESEARCH/` inside a parent project that contains `qbox/`, `.venv/`, and the archived baseline `runs/run20261226003449633600/summary.json`. The parent Q-Box V1 application is not included in this public repository. Re-running the simulations or tests requires it one directory level above the package; the archived data, results, figures, manuscripts, and checksums can be inspected without it.

## 1. Environment

The package was produced on the following system (recorded in `environment/environment_info.json`):

- Operating system: Windows 11, version 10.0.26300 (AMD64).
- Processor: AMD64 Family 25 Model 117 Stepping 2, AuthenticAMD.
- Python: 3.12.10 (64-bit), in the repository-root `.venv`.
- numpy 2.5.5, scipy 1.18.1, matplotlib 3.11.2, python-docx 1.2.0, reportlab 5.2.0, pillow 13.0.0.

Exact frozen package versions are in `environment/requirements-lock.txt`. The package was already present in the project-local `.venv`; the research additions (matplotlib, python-docx, reportlab) were installed only into that `.venv`.

## 2. One-command verification sequence

From the original Q-Box V1 project root in Windows 11 PowerShell:

```powershell
Set-Location QBOX_QUANTUM_RESEARCH
..\.venv\Scripts\python.exe src\simulation\run_experiments.py
..\.venv\Scripts\python.exe src\validation\independent_validation.py
..\.venv\Scripts\python.exe src\analysis\analyze.py
..\.venv\Scripts\python.exe literature\build_literature.py
..\.venv\Scripts\python.exe environment\collect_environment.py
..\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
..\.venv\Scripts\python.exe manuscript\build_manuscript.py
```

Expected behavior:

1. `run_experiments.py` writes 36 unique case files, 36 specs, 36 logs, and `data/raw/case_index.json`. It exits with code 0 and prints `All 36 cases completed successfully.` The 46 listed experiment entries contain 10 exact duplicate aliases, which are recorded in `case_index.json` and not re-run.
2. `independent_validation.py` writes `data/processed/independent_validation.json` and exits with code 0.
3. `analyze.py` writes `results/*.csv`, `results/baseline_reproduction.json`, `data/processed/*.csv`, and the seven figures in `figures/`.
4. `build_literature.py` verifies that every DOI in the matrix has a resolved Crossref/OpenAlex record and writes `literature/literature_matrix.csv` and `literature/references.bib`.
5. `collect_environment.py` refreshes `environment/requirements-lock.txt` and `environment/environment_info.json`.
6. The new package test suite runs 8 tests; all must pass. The original Q-Box tests are run separately from the repository root (`4 tests`, all pass).
7. `build_manuscript.py` reads the CSV/JSON result files and figures, then writes `manuscript/research_paper.docx` and `manuscript/research_paper.pdf`.

## 3. Reference run and observed values

Reference run recorded in `data/raw/case_index.json`:

- Start (UTC): 2026-12-25T18:07:54.178914+00:00
- Finish (UTC): 2026-12-25T18:08:18.055021+00:00
- Unique cases: 36; all statuses `ok`.
- Total worker wall time: 23.85 s; maximum single-case wall time: 0.705 s; maximum in-process compute time: 0.0536 s.
- Available RAM before cases: 18.99-19.03 GiB (threshold 8.0 GiB).
- Maximum peak working set: 62.4 MiB.
- All 11 internal checks passed in all 36 cases.

Key deterministic reference values (at `n_b = 96`, `beta = 2`, `kappa = 0.15`, `eta = (0.01, 0.04, 0.08)`):

| Quantity | Chain | Triangle |
|---|---:|---:|
| `deltaC_12` | 4.812600385e-5 | 4.890928179e-5 |
| `deltaC_13` | 1.496926512e-6 | 8.640252072e-5 |
| `deltaC_23` | 1.152976222e-4 | 1.145224502e-4 |
| `max_abs_offdiagonal_deltaC` | 1.152976222e-4 | 1.145224502e-4 |
| `deltaC_frobenius_norm` | 1.380156193e-2 | 1.366583433e-2 |
| `min_system_symplectic_eigenvalue` | 0.6037072443 | 0.6015612965 |

Baseline reproduction (`results/baseline_reproduction.json`):

- Source: original archived run `runs/run20261226003449633600/summary.json`.
- 12 observable comparisons (6 per topology), tolerance `1e-12 + 1e-9 * |old|`.
- Result: `all_passed = true`, `max_abs_diff = 0.0`.

Smallest numerical changes between `n_b = 96` and `n_b = 128` (from `data/processed/convergence_relative_differences.csv`):

- Chain: `max|deltaC_ij|` relative change `1.33e-10`; `deltaC_12` `1.22e-9`; `deltaC_13` `1.49e-7` (absolute change about `2.2e-13`); `nu_min` `4.88e-13`.
- Triangle: `max|deltaC_ij|` relative change `1.72e-9`; `deltaC_12` `2.40e-9`; `deltaC_13` `1.83e-9`; `nu_min` `3.48e-13`.

## 4. Baseline reproduction method

The new package imports the original solver (`qbox.solvers.gaussian_finite_bath`) for the core Gaussian covariance calculation, then adds diagnostic quantities around it. This makes the 32-mode baseline bit-for-bit consistent with the archived original run. The comparison keys are:

- `min_full_stiffness_eigenvalue`
- `min_system_symplectic_eigenvalue`
- `max_abs_offdiagonal_deltaC` (original key: `max_abs_bath_induced_offdiagonal_deltaC`)
- `deltaC_12` (original key: `deltaC_12_real`)
- `deltaC_13` (original key: `deltaC_13_real`)
- `deltaC_23` (original key: `deltaC_23_real`)

The original `qbox/` source, original `tests/`, original `runs/`, and original `examples/` were not edited. No backup of original source files was needed because no original source file was modified.

## 5. Data flow

```
src/simulation/worker_case.py  (one case, safety checks, calls model_core)
        |
        v
data/raw/specs/*.json + data/raw/cases/*.json + data/raw/logs/*.log
        |
        +--> src/analysis/analyze.py ---> results/*.csv, figures/*.png
        |
src/validation/independent_validation.py ---> data/processed/independent_validation.json
        |
        v
manuscript/build_manuscript.py ---> manuscript/research_paper.docx / .pdf
```

No result table or figure was edited by hand. Every number in the manuscript tables is read from the result CSV/JSON files at build time.

## 6. Verification of files and integrity

`environment/checksums_sha256.txt` lists SHA-256 checksums for the source files, data, results, figures, literature files, documents, and manuscript files in this package. From the package root, verify with PowerShell:

```powershell
Get-FileHash -Algorithm SHA256 results\convergence.csv
```

or from Git Bash:

```bash
sha256sum results/convergence.csv
```

To verify all checksums at once from the package root:

```bash
sha256sum -c environment/checksums_sha256.txt --quiet && echo CHECKSUMS_OK
```

Checksums of regenerated PNG/DOCX/PDF files can change if library versions or metadata timestamps change; the numerical CSV/JSON results must match exactly under the pinned environment.

## 7. Tests

- Original Q-Box tests: `tests/test_gaussian_solver.py` (4 tests). Run from the repository root with `.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v`.
- New package tests: `QBOX_QUANTUM_RESEARCH/tests/test_research_package.py` (8 tests). They check the Schur complement, physicality, counterterm tail, zero coupling, bath-swap symmetry, exact 32-mode baseline reproduction, result tables/validation files, and figure existence.

## 8. Known numerical and methodological limits

See `SCIENTIFIC_LIMITATIONS.md`. The most important reproducibility notes:

- The 8 GiB RAM threshold is enforced by the new research runner; the original `config.json` remains at 4 GiB and was not edited.
- The finite-bath discretization uses Gauss-Legendre nodes on `[0, nu_max]` with `nu_max = 60`. The counterterm tail beyond `nu_max` gives a fixed `4.54e-5` relative difference from the infinite-cutoff analytic value for all `n_b`; this is a model truncation common to every case.
- The continuum Matsubara benchmark has its own truncation and tail treatment; at `n_b = 128` the finite-bath and continuum results differ by about `4.3e-11` absolute in the dominant off-diagonal covariance. This bounds the numerical method error at roughly the `1e-10` level for the tested parameters.
- The manuscript PDF is generated directly with reportlab (not by converting the DOCX), from the same content blocks and package result files. The DOCX and PDF therefore contain the same text, tables, and figures.
