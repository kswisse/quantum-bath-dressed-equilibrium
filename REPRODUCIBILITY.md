# Reproducibility Guide

**Release:** QBOX_QUANTUM_RESEARCH 1.0.0 release candidate (manuscript-corrections revision)
**Author:** Nguyen Dinh Trong Khang
**Original release date:** 2026-12-26
**Current revision date:** 2026-12-30

All calculations in this package are deterministic. There are no random seeds, no Monte Carlo steps, and no external data downloads for the scientific results.

**No external application dependency:** this repository contains its own standalone solver (`src/simulation/standalone_solver.py`), local safety helpers, and the archived 32-mode baseline summary (`data/reference/archived_baseline_summary.json`). A clean clone can run the tests, baseline comparison, validation benchmarks, and analysis without the original Q-Box V1 parent directory.

## 1. Environment

The release was produced and tested on:

- Operating system: Windows 11, version 10.0.26300 (AMD64).
- Processor: AMD64 Family 25 Model 117 Stepping 2, AuthenticAMD.
- Python: 3.12.10 (64-bit).
- numpy 2.5.5, scipy 1.18.1, matplotlib 3.11.2, python-docx 1.2.0, reportlab 5.2.0, pillow 13.0.0.

`pyproject.toml` records the direct pinned dependencies and requires Python `>=3.12,<3.13`. `environment/requirements-lock.txt` is the exact frozen package list for the tested environment. Linux and WSL were not tested for this release.

No package is installed globally. The commands below create a repository-local `.venv`.

## 2. Clean-clone installation

Windows 11 PowerShell, from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r environment\requirements-lock.txt
```

Linux/WSL equivalent (not tested for this release):

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r environment/requirements-lock.txt
```

No CUDA installation, GPU driver, system package, or administrator privileges are needed.

## 3. Reproduction sequence

Set the CPU-only and two-thread limits in the current Windows PowerShell session:

```powershell
$env:OMP_NUM_THREADS="2"
$env:OPENBLAS_NUM_THREADS="2"
$env:MKL_NUM_THREADS="2"
$env:VECLIB_MAXIMUM_THREADS="2"
$env:NUMEXPR_NUM_THREADS="2"
$env:BLIS_NUM_THREADS="2"
$env:CUDA_VISIBLE_DEVICES=""
```

Run from the repository root:

```powershell
# 1. Package tests (25 tests, including exact 32-mode baseline comparison and safety boundaries).
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v

# 2. Independent validation benchmarks (about 1 s).
.\.venv\Scripts\python.exe src\validation\independent_validation.py

# 3. Result tables, baseline comparison, and figures.
.\.venv\Scripts\python.exe src\analysis\analyze.py

# 4. Optional: literature metadata check and bibliography build.
.\.venv\Scripts\python.exe literature\build_literature.py

# 5. Optional: refresh environment information and lock file.
.\.venv\Scripts\python.exe environment\collect_environment.py

# 6. Optional: regenerate all 36 simulation cases (about 24 s).
.\.venv\Scripts\python.exe src\simulation\run_experiments.py

# 7. Optional: rebuild the manuscript DOCX and PDF.
.\.venv\Scripts\python.exe manuscript\build_manuscript.py
```

Expected behavior:

1. The package tests run 25 tests; all must pass. The baseline test checks the standalone solver at 32 modes against the archived summary with tolerance `1e-12 + 1e-9 * |old|`. Safety tests cover the 128-mode boundary, invalid inputs, RAM and priority refusals, the in-process orchestrator thread lock, the cross-process exclusive OS lock for workers and independent validation, refusal before NumPy/SciPy import, the 60 s timeout, no GPU use, and thread limits before NumPy import. The lock tests use small standard-library-only helper processes with bounded execution time.
2. `independent_validation.py` applies priority, RAM, thread, GPU, and timeout preflight before importing NumPy/SciPy, then writes `data/processed/independent_validation.json`. The numerical arrays are deterministic with the two-thread limit. The `created_utc` and `runtime_seconds` fields change on every run. Symplectic eigenvalues are extracted from `i Omega Sigma` by value and cross-checked against `sqrt(Q) P sqrt(Q)` for all three modes.
3. `analyze.py` writes `results/*.csv`, `results/baseline_reproduction.json`, `data/processed/*.csv`, and the seven figures in `figures/`. With the two-thread limit it reproduces the archived CSV values and PNG figures byte-for-byte in the tested environment. The optional flag `analyze.py --figures-only` regenerates only the seven figures from existing result CSV/JSON files and does not rewrite any scientific data.
4. `build_literature.py` checks the stored Crossref/OpenAlex records and rebuilds `literature/literature_matrix.csv` and `literature/references.bib`.
5. `collect_environment.py` refreshes `environment/requirements-lock.txt` and `environment/environment_info.json`. The lock file can pick up a newer pip-created timestamp.
6. `run_experiments.py` writes 36 unique case files, 36 specs, 36 logs, and `data/raw/case_index.json`. It exits with code 0 and prints `All 36 cases completed successfully.` The 46 listed experiment entries contain 10 exact duplicate aliases, which are recorded in `case_index.json` and not re-run. Timings, RAM values, and log timestamps change in a new run.
7. `build_manuscript.py` reads the CSV/JSON result files and figures, then writes `manuscript/research_paper.docx` and `manuscript/research_paper.pdf`. Equations are rendered as numbered matplotlib mathtext images (no system LaTeX install is needed). DOCX/PDF metadata timestamps change, so their checksums change. The reference list and Table 1 are compiled from the GitHub-only `literature/literature_matrix.csv`, which is excluded from the Zenodo archive.

The full 36-case grid is optional. The tests plus the baseline comparison are the smallest acceptance check.

## 4. Reference run and observed values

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

- Source: `data/reference/archived_baseline_summary.json` (unmodified copy of the archived 32-mode Q-Box V1 summary).
- 12 observable comparisons (6 per topology), tolerance `1e-12 + 1e-9 * |old|`.
- Result: `all_passed = true`, `max_abs_diff = 0.0`.

Independent continuum symplectic spectra (all three modes; minimum values unchanged):

- Chain: `[0.603707264498179, 0.638442209940823, 0.663922660105030]`.
- Triangle: `[0.601561307817795, 0.606364916106446, 0.663469325812716]`.

Smallest numerical changes between `n_b = 96` and `n_b = 128` (from `data/processed/convergence_relative_differences.csv`):

- Chain: `max|deltaC_ij|` relative change `1.33e-10`; `deltaC_12` `1.22e-9`; `deltaC_13` `1.49e-7` (absolute change about `2.2e-13`); `nu_min` `4.88e-13`.
- Triangle: `max|deltaC_ij|` relative change `1.72e-9`; `deltaC_12` `2.40e-9`; `deltaC_13` `1.83e-9`; `nu_min` `3.48e-13`.

## 5. Baseline reproduction method

`src/simulation/standalone_solver.py` is a clean, self-contained implementation of the documented Caldeira-Leggett Hamiltonian and Gaussian covariance equations. It uses Gauss-Legendre bath discretization, the counterterm-corrected stiffness matrix, eigendecomposition of `K_full`, and the same `deltaC` definition as the archived baseline. `src/simulation/model_core.py` adds audit diagnostics around the standalone solver.

The archived summary is stored in `data/reference/archived_baseline_summary.json`. Its SHA-256 hash matches the original archived file. The standalone solver reproduces all 32-mode baseline observables with absolute difference `0.0`. The comparison keys are:

- `min_full_stiffness_eigenvalue`
- `min_system_symplectic_eigenvalue`
- `max_abs_offdiagonal_deltaC` (archived key: `max_abs_bath_induced_offdiagonal_deltaC`)
- `deltaC_12` (archived key: `deltaC_12_real`)
- `deltaC_13` (archived key: `deltaC_13_real`)
- `deltaC_23` (archived key: `deltaC_23_real`)

The original Q-Box V1 application was not modified. It is not needed to run this repository.

## 6. Data flow

```text
data/reference/archived_baseline_summary.json
        |
src/simulation/standalone_solver.py <--- src/simulation/resource_guard.py, safe_env.py
        |
        v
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

No result table or figure is edited by hand. Every number in the manuscript tables is read from the result CSV/JSON files at build time.

## 7. Verification of files and integrity

`environment/checksums_sha256.txt` lists SHA-256 checksums for the source files, data, results, figures, literature files, documents, and manuscript files in this package. Verify on a pristine clone from Git Bash:

```bash
sha256sum -c environment/checksums_sha256.txt --quiet && echo CHECKSUMS_OK
```

PowerShell single-file example:

```powershell
Get-FileHash -Algorithm SHA256 results\convergence.csv
```

`.gitattributes` sets `* -text` so Git does not convert line endings. This keeps the checksums valid on Windows and Linux checkouts.

Checksums of regenerated PNG/DOCX/PDF files can change if library versions or metadata timestamps change. Re-running `run_experiments.py` changes timing and log files. Re-running `independent_validation.py` changes its timestamp and runtime fields. The scientific numerical arrays and result CSV tables should match under the pinned two-thread environment.

## 8. Tests

- Package tests: `tests/test_research_package.py` (25 tests). They check local solver presence, internal checks, symplectic floor and direct-versus-canonical extraction, counterterm tail, zero coupling, bath-swap symmetry, exact 32-mode baseline reproduction, result tables and validation files, figure existence, and safety boundaries (128 accepted, 129 rejected before allocation, invalid types and parameters rejected, low-RAM and priority refusals, in-process worker lock, cross-process exclusive lock held by another process, lock release after normal exit and after a crash, lock file kept after release, worker and independent validation refusal without NumPy/SciPy import, 60 s timeout, no GPU, and thread limits before NumPy import).
- The tests run small cases (`n_b = 4, 12, 32` and the 128-mode boundary) and do not run the full 36-case grid.

## 9. Known numerical and methodological limits

See `SCIENTIFIC_LIMITATIONS.md`. The most important reproducibility notes:

- Use at most two numerical threads for exact agreement. With default BLAS threading, last-digit differences around `1e-10` can appear in the Gauss-Laguerre validation values.
- The 8 GiB RAM threshold, two-thread cap, 60 s timeout (orchestrator plus worker watchdog), CPU-only policy, one-worker policy, and 128-mode cap are enforced by the research runner, worker, and solver. The independent validation script applies the same preflight before numerical imports. The one-worker policy uses an in-process `threading.Lock` in the orchestrator and a non-blocking cross-process exclusive OS lock shared by worker and validation entry points on `.runtime/numerical_job.lock` (Windows `msvcrt` byte-range lock; POSIX `fcntl.flock`). Exit code 7 means another process owns the lock. Only Windows 11 was tested; the POSIX path is implemented but untested.
- The finite-bath discretization uses Gauss-Legendre nodes on `[0, nu_max]` with `nu_max = 60`. The counterterm tail beyond `nu_max` gives a fixed `4.54e-5` relative difference from the infinite-cutoff analytic value for all `n_b`; this is a model truncation common to every case.
- The continuum Matsubara benchmark has its own truncation and tail treatment; at `n_b = 128` the finite-bath and continuum results differ by about `4.3e-11` absolute in the dominant off-diagonal covariance. This bounds the numerical method error at roughly the `1e-10` level for the tested parameters.
- The manuscript PDF is generated directly with reportlab (not by converting the DOCX), from the same content blocks and package result files. The DOCX and PDF therefore contain the same text, tables, and figures. Equations are typeset as matplotlib mathtext images in both files. The DOCX layout remains visually unverified in this revision (see `FINAL_QA_REPORT.md`).
