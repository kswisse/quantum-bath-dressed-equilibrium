# Q-Box Research Release: Three-Site Harmonic Networks with Finite Discretized Baths

**Author:** Nguyen Dinh Trong Khang
**Release:** 1.0.0 release candidate (2026-12-26; manuscript-corrections revision, 2026-12-30)
**Repository status (2026-12-30):** Pull requests #1 and #2 are merged into `main` at commit `b1b97ab9756c8f1fa2d0ba123cc6b9d9783c031a`. No official GitHub Release, `v1.0.0` tag, Zenodo record, or DOI exists; this package is a 1.0.0 release candidate.
**Peer review status:** This research has not undergone peer review.  
**Hardware-safety update (2026-12-27):** Numerical entry points now share a non-blocking cross-process exclusive OS lock, so two independent Python processes cannot run numerical jobs through the package entry points at the same time. Verified on Windows 11 only; the POSIX path is implemented but untested. The lock does not constrain unrelated programs or code that bypasses the package entry points.
**Research question:** How do oscillator-network topology (chain vs triangle) and asymmetric bath coupling change bath-dressed equilibrium correlations in finite three-site harmonic networks, and which differences survive bath-discretization convergence and fair coupling normalization?

This repository is the self-contained research release package from the Q-Box project. It contains a standalone implementation of the finite-bath Gaussian equilibrium solver, the experiment and safety code, raw and processed data, result tables, figures, independent validation benchmarks, verified literature matrix, tests, and the manuscript in DOCX and PDF.

No parent Q-Box application, private local file, absolute local path, external baseline file, or pre-existing virtual environment is required to install, test, and run this repository.

The model is a **finite-discretized Gaussian equilibrium Caldeira-Leggett model**. It is not a Redfield/Lindblad time-evolution solver, not a continuum-bath solver, not a laboratory experiment, and not a quantum-hardware experiment. The continuum Matsubara calculation is used only as an independent numerical benchmark.

## Model and numerical method

Three unit-mass harmonic sites form either an open chain with edges (1, 2) and (2, 3) or a closed triangle with edges (1, 2), (2, 3), and (1, 3). The Hamiltonian in units `hbar = k_B = masses = 1` is

```text
H = (1/2) p^T p + (1/2) q^T K_sys q
    + sum_{i,k} [ p_{i,k}^2 / 2
                  + (1/2) nu_{i,k}^2 (x_{i,k} - (c_{i,k}/nu_{i,k}^2) q_i)^2 ].
```

- **Bare system:** `k_sys = diag(omega_i^2) + kappa L`, with `L` the graph Laplacian, `omega_i = omega_0 + onsite_detuning_i`, equal edge spring `kappa`, and `omega_0 = 1.0` in the reported cases.
- **Bath spectral density:** Ohmic with exponential cutoff, `J(nu) = eta_i * nu * exp(-nu / cutoff)`, with three independent baths. The baseline is `eta = (0.01, 0.04, 0.08)`, `cutoff = 6.0`, and `nu_max = 60.0`.
- **Finite discretization:** each bath uses `n_b` Gauss-Legendre nodes on `[0, nu_max]`, with coupling weights `c_{i,k}^2 = (2/pi) J(nu_{i,k}) nu_{i,k} w_k` for site `i` and mode `k`. The convergence scan uses `n_b = 16, 32, 64, 96, 128`.
- **Counterterm:** each site receives `sum_k c_{i,k}^2 / nu_{i,k}^2` on its diagonal, matching the Caldeira-Leggett coordinate-coupled convention. The finite cutoff leaves a fixed relative difference of about `4.54e-5` from the infinite-cutoff analytic value `(2/pi) eta cutoff`.
- **Equilibrium covariance:** the full stiffness matrix `K_full` is diagonalized. With the symmetrized definitions `Q_ij = (1/2)<q_i q_j + q_j q_i>` and `P_ij = (1/2)<p_i p_j + p_j p_i>`, the Gaussian covariance blocks are `Q_ij = (1/2)[K_full^{-1/2} coth(beta K_full^{1/2}/2)]_ij` and `P_ij = (1/2)[K_full^{1/2} coth(beta K_full^{1/2}/2)]_ij`. The system covariance is the upper-left `3 x 3` block.
- **Observable:** `deltaC = C - C_bare`, where `C_ij = <a_i† a_j> = (1/2)(omega_0 Q_ij + P_ij/omega_0) - (1/2) delta_ij` is the normal-ordered local-annihilator coherence matrix and `C_bare` uses the bare-system covariance. In this real quadratic model the symmetrized position-momentum cross covariance vanishes, so this simplified form is exact. Reported quantities are the three off-diagonal entries, their maximum absolute value, the Frobenius norm, and the minimum system symplectic eigenvalue.
- **Stability diagnostics:** positive definiteness of `K_sys`, the Schur complement of `K_full` with respect to the bath block (`K_S = K_sys`), positive eigenvalues of `Q` and `P`, and symplectic eigenvalues at or above `1/2`. Symplectic eigenvalues are defined from `i Omega Sigma` with `Omega = [[0, I], [-I, 0]]` and `Sigma = diag(Q, P)`. The archived quantity `min_full_stiffness_eigenvalue` is dominated by the squared lowest bath frequency (`lambda_min(K_full)/nu_1^2` approaches 1 as `n_b` grows), not a system-stability measure.

## Main findings (all computed in this package)

1. **Baseline reproduction:** the standalone 32-mode chain and triangle solver matches the archived baseline summary `data/reference/archived_baseline_summary.json` with `max_abs_diff = 0.0` (12/12 comparisons passed, tolerance `1e-12 + 1e-9 * |old|`).
2. **Discretization convergence:** between `n_b = 16` and `32` the dominant off-diagonal covariance changes by a relative amount of about `7.3e-5`. The maximum off-diagonal shift changes by `1.9e-9` (chain) and `3.4e-9` (triangle) from `n_b = 64` to `96`, and by `1.3e-10` (chain) and `1.7e-9` (triangle) from `n_b = 96` to `128`. The small chain endpoint pair `deltaC_13` has the largest relative change (`1.5e-7`, absolute `2.2e-13`) between `96` and `128`. At `n_b = 128`, finite-bath results agree with the independent continuum Matsubara benchmark to `4.3e-11` absolute in `max|deltaC_ij|` and `2.0e-8` in the minimum symplectic eigenvalue.
3. **Stability audit:** the archived `min_full_stiffness_eigenvalue` is dominated by the squared lowest bath node (`nu_1^2`, scaling as `n_b^-4`), not a system-stability indicator; the ratio `lambda_min(K_full)/nu_1^2` rises from `0.9627` (chain) and `0.9664` (triangle) at `n_b = 16` to `0.9994` for both at `n_b = 128`. The Schur-complement stiffness equals `K_sys` (minimum eigenvalue `1.0`), and the physical system symplectic eigenvalue stays above `0.5`.
4. **Topology under fair normalization:** under equal edge springs (`kappa = 0.15`), chain and triangle differ by only `-0.67%` in `max|deltaC_ij|` and `-0.98%` in `||deltaC||_F`, but the pair pattern differs strongly (`deltaC_13` is `57.7x` larger in the triangle because of the direct 1-3 edge). Under equal total edge spring (protocol B1), the chain `max|deltaC_ij|` is `32.1%` larger; under equal interaction Frobenius norm (protocol B2), it is `24.7%` larger. The Frobenius norms stay within `0.5%` in both fair-budget protocols.
5. **Temperature, asymmetry, coupling:** the bath-induced covariance shift is non-monotonic in `beta` and peaks at `beta = 4` among the tested points. At fixed total coupling, stronger asymmetry redistributes pair correlations without changing the sign of the effect. `max|deltaC_ij|` scales linearly with coupling scale `s` to within about `2.2%` over `s = 0.25-2`.
6. **Independent validation:** continuum Matsubara, alternative Gauss-Laguerre discretization, Fock-space exact diagonalization, analytic high-temperature expansion, symmetry limits, zero-coupling limit, and weak-coupling scaling all pass their checks.

## Validation and tolerances

- **Archived baseline:** all 12 observables (6 per topology) agree with the archived 32-mode summary with absolute difference `0.0`.
- **Continuum Matsubara benchmark:** exact Ohmic self-energy, finite Matsubara sum plus analytic tail; at `n_b = 128` the difference is about `4.3e-11` in `max|deltaC_ij|` and `2.0e-8` in the minimum symplectic eigenvalue.
- **Independent symplectic spectrum:** symplectic eigenvalues are extracted from the eigenvalues of `i Omega Sigma` by value, with imaginary-residual and mode-count checks, and cross-checked against the canonical `sqrt(Q) P sqrt(Q)` method for all three modes. The continuum chain spectrum is `[0.603707264, 0.638442210, 0.663922660]` and the triangle spectrum is `[0.601561308, 0.606364916, 0.663469326]`.
- **Gauss-Laguerre bath:** alternative finite-bath quadrature on `[0, infinity)` with `n_b = 32, 64, 128`; at `n_b = 128` it agrees with the continuum benchmark at the `1e-10` level.
- **Fock benchmark:** two coupled oscillators with **no bath**, truncated at `N = 8` states per mode (dimension 64); checks covariance conventions at the `1e-5` level, not finite-bath or three-site Fock physics.
- **Analytic limits:** high-temperature expansion, zero-coupling limit, bath-swap symmetry, and weak-coupling scaling.
- **Internal case checks:** 11 checks per case, including positive stiffness, Schur-complement equality, finite and symmetric covariances, positive `Q` and `P`, symplectic floor, real `deltaC`, and nonnegative counterterms. All 36 archived cases pass all 396 checks.
- **Package tests:** 25 unit tests cover local solver presence, internal checks, symplectic floor and extraction cross-checks, counterterm tail, zero coupling, bath-swap symmetry, exact 32-mode baseline reproduction, result tables and validation, figures, and safety boundaries (128-mode cap, invalid inputs, RAM and priority refusals, in-process worker lock, cross-process exclusive lock for workers and independent validation, refusal before NumPy/SciPy import, 60 s timeout, no GPU, and thread limits before NumPy import).

## Scope and limitations

- This is a finite-discretized Gaussian equilibrium Caldeira-Leggett calculation. It is not a continuum-bath solver and not a Redfield/Lindblad time-evolution experiment. It computes no dynamics, transport, steady states, or thermodynamic work.
- Only three sites, two topologies, three independent Ohmic baths at one common temperature, and the parameter grid in `SCIENTIFIC_LIMITATIONS.md` are covered.
- The finite cutoff `nu_max = 60` leaves a fixed counterterm offset of about `4.54e-5` relative to the infinite-cutoff value. Convergence statements apply only to the tested observables and parameter ranges.
- The DOCX layout has **not** been independently inspected visually in this revision. Mathematical equations are typeset as matplotlib mathtext images in both the DOCX and PDF; see `FINAL_QA_REPORT.md` for the historical plain-text-equation note.
- Table 1 is a narrative summary of the cited primary works. The detailed literature matrix and BibTeX database are GitHub-only and are not included in the Zenodo archive (third-party bibliographic material).
- This research has **not undergone peer review**.
- The study does **not** claim a new physical mechanism or priority. See the novelty position below.

See `SCIENTIFIC_LIMITATIONS.md` for the full list.

## Novelty position (short, honest version)

The existence of bath-induced equilibrium correlations and bath-mediated interactions in coupled harmonic systems is **already established** in the literature. The closest prior work is Yeo and Shim, *Phys. Rev. E* **111**, 024116 (2025), which derives exact mean-force Gibbs-state covariances for coupled harmonic systems with multiple thermal baths and a boundary skin effect. The present work does **not** claim a new physical mechanism or priority for the effect.

The defensible contribution is a **quantitative benchmark and audit**: finite-bath discretization convergence, fair topology normalization, independent cross-checks, a corrected stability diagnostic, a standalone reproducible solver, and verified references. See `SCIENTIFIC_LIMITATIONS.md` and the manuscript for details.

## Licensing

This repository uses a **mixed licensing configuration** approved by the author. Different licenses apply to different paths. The license files do not apply one license to all files.

| Path or material | License | Notes |
|---|---|---|
| `src/**/*.py`, `tests/**/*.py`, `environment/*.py`, `literature/*.py`, `manuscript/build_manuscript.py`, `pyproject.toml` | **MIT** (`LICENSE`) | Software source, tests, build scripts, and project metadata. |
| `manuscript/research_paper.pdf`, `manuscript/research_paper.docx` | **CC BY 4.0** (`LICENSE-CC-BY-4.0.md`) | Manuscript text, tables, and compiled layout. |
| `figures/` | **CC BY 4.0** | Seven figures generated from the package results. |
| `data/raw/`, `data/processed/`, `data/reference/` | **CC BY 4.0** | Raw cases, specs, logs, processed data, and archived baseline reference. |
| `results/`, `provenance_matrix.csv` | **CC BY 4.0** | Result tables, baseline reproduction output, and provenance map. |
| `README.md`, `REPRODUCIBILITY.md`, `SCIENTIFIC_LIMITATIONS.md`, `CHANGELOG.md`, `FINAL_QA_REPORT.md`, `FINAL_TECHNICAL_AUDIT_REPORT.md`, `LICENSE_DECISION_BRIEF.md`, `ZENODO_RELEASE_CHECKLIST.md`, `ZENODO_METADATA_DRAFT.md` | **CC BY 4.0** | Original project and release documentation. |
| `environment/requirements-lock.txt`, `environment/environment_info.json`, `environment/checksums_sha256.txt` | **CC BY 4.0** | Environment metadata, dependency lock record, and checksum list. |
| `.gitignore`, `.gitattributes` | **CC BY 4.0** | Repository configuration files. |
| `literature/crossref_raw.json`, `literature/openalex_raw.json`, `literature/literature_matrix.csv`, `literature/references.bib`, `literature/openalex_verify.log` | **Excluded (third-party material)** | Bibliographic metadata and records from Crossref, OpenAlex, and cited works. Provider terms and third-party rights remain unaffected. No ownership of cited works or third-party metadata is claimed. |
| Third-party Python dependencies | **Their own licenses** | NumPy, SciPy, Matplotlib, python-docx, reportlab, pillow, and related packages are not relicensed. Keep their notices if you redistribute them. |

The official CC BY 4.0 legal code is at https://creativecommons.org/licenses/by/4.0/legalcode. The MIT text and its explicit software-only scope are in `LICENSE`. Credit for CC BY 4.0 material: Nguyen Dinh Trong Khang, with a link to the license and an indication of changes.

## Directory layout

```text
quantum-bath-dressed-equilibrium/   # repository root
  pyproject.toml              # project metadata and pinned direct dependencies
  LICENSE                     # MIT text, software paths only
  LICENSE-CC-BY-4.0.md        # CC BY 4.0 scope for research materials
  README.md
  REPRODUCIBILITY.md
  SCIENTIFIC_LIMITATIONS.md
  CHANGELOG.md
  LICENSE_DECISION_BRIEF.md   # approved licensing configuration record
  ZENODO_RELEASE_CHECKLIST.md
  ZENODO_METADATA_DRAFT.md
  FINAL_QA_REPORT.md          # historical QA report for release 1.0.0
  FINAL_TECHNICAL_AUDIT_REPORT.md  # technical audit and cross-process lock record
  provenance_matrix.csv
  manuscript/
    build_manuscript.py       # builds the DOCX and PDF from package results
    research_paper.docx
    research_paper.pdf
  src/
    simulation/
      standalone_solver.py    # self-contained Gauss-Legendre Gaussian solver
      resource_guard.py       # read-only RAM/disk/CPU checks and priority control
      safe_env.py             # CPU-only, two-thread environment limits
      model_core.py           # solver wrapper plus audit diagnostics
      worker_case.py          # fail-closed single-case worker
      run_experiments.py      # sequential, safety-guarded experiment runner
    validation/
      independent_validation.py
    analysis/
      analyze.py              # tables, baseline check, figures
  data/
    reference/
      archived_baseline_summary.json  # unmodified archived 32-mode baseline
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
    build_zenodo_package.py    # strict file-level allowlist Zenodo package builder
  tests/
    test_research_package.py
    test_zenodo_package.py     # GitHub-only packaging tests (not in the Zenodo archive)
```

The Zenodo package builder `environment/build_zenodo_package.py` uses a **strict file-level allowlist** of 163 package files. It does not include files recursively by directory. A new file in a package directory is rejected until it is reviewed and added to the static allowlist. The five third-party literature files remain in GitHub but are excluded from the package. The packaging-tool implementation `environment/build_zenodo_package.py` and its tests `tests/test_zenodo_package.py` also remain in GitHub only. They are release engineering utilities, not part of the research archive. See `ZENODO_METADATA_DRAFT.md` for the commands (`--list`, `--build`, `--verify`) and the difference between the repository-wide manifest and the archive-specific manifest.

## Requirements

- **Tested environment:** Windows 11 64-bit (version 10.0.26300, AMD64), Python 3.12.10, and the exact package versions in `environment/requirements-lock.txt`.
- **Direct dependencies:** numpy 2.5.5, scipy 1.18.1, matplotlib 3.11.2, python-docx 1.2.0, reportlab 5.2.0, pillow 13.0.0.
- **Python version:** `pyproject.toml` requires Python 3.12 (`>=3.12,<3.13`).
- **Linux/WSL:** the commands are expected to work, but this release was not tested on Linux or WSL. Treat it as untested.

No global Python packages, GPU drivers, CUDA runtime, or system-level dependencies are needed.

## Clean-clone installation (Windows 11)

Run from the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r environment\requirements-lock.txt
```

This installs only into the repository-local `.venv` and uses the pinned lock file. No administrator privileges are needed.

Optional Linux/WSL installation (not tested for this release):

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r environment/requirements-lock.txt
```

## Reproduction commands (from repository root)

Set the CPU-only and two-thread limits in the current PowerShell session first:

```powershell
$env:OMP_NUM_THREADS="2"
$env:OPENBLAS_NUM_THREADS="2"
$env:MKL_NUM_THREADS="2"
$env:VECLIB_MAXIMUM_THREADS="2"
$env:NUMEXPR_NUM_THREADS="2"
$env:BLIS_NUM_THREADS="2"
$env:CUDA_VISIBLE_DEVICES=""

# 1. Run the package tests, including the exact 32-mode baseline comparison.
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v

# 2. Re-run independent validation benchmarks (about 1 s).
.\.venv\Scripts\python.exe src\validation\independent_validation.py

# 3. Regenerate result tables and figures from the archived raw data.
.\.venv\Scripts\python.exe src\analysis\analyze.py

# 4. Optional: regenerate all 36 simulation cases (about 24 s).
#    This rewrites raw JSON timing data and logs, so checksums of those files change.
.\.venv\Scripts\python.exe src\simulation\run_experiments.py

# 5. Optional: rebuild the manuscript DOCX and PDF.
.\.venv\Scripts\python.exe manuscript\build_manuscript.py
```

Verify the pristine release checksums from Git Bash before regenerating files:

```bash
sha256sum -c environment/checksums_sha256.txt --quiet && echo CHECKSUMS_OK
```

The full grid run is optional. The tests and baseline comparison are the smallest acceptance check. Use two threads for exact agreement: with default BLAS threading, the last few digits of some quadrature results can differ.

## Safety limits used for the experiments

- CPU only; `CUDA_VISIBLE_DEVICES` set to empty; no GPU use.
- Maximum 2 numerical threads (`OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, `MKL_NUM_THREADS` and related variables set to `2`).
- Below-normal process priority set inside each worker before NumPy is imported; the independent validation script applies the same preflight.
- At least 8.0 GiB available physical RAM checked before every case and before independent validation (observed range for the archived run: 18.99-19.03 GiB).
- One numerical job at a time. Two distinct mechanisms are used:
  - **In-process thread synchronization:** `run_experiments.py` keeps a non-blocking `threading.Lock` so one orchestrator process cannot launch two workers at once.
  - **Cross-process exclusive locking:** the actual worker entry point (`worker_case.py`) and the independent validation entry point (`independent_validation.py`) acquire the same non-blocking OS-level exclusive lock on `.runtime/numerical_job.lock` before any numerical work or NumPy/SciPy import. On Windows the lock is an exclusive byte-range lock through `msvcrt`; on POSIX it is `fcntl.flock`. If another process owns the lock, the new process refuses with exit code 7. The lock file is kept and never deleted. The operating system releases the lock when the process exits or crashes. Only Windows 11 has been tested; POSIX is implemented but untested.
- 60 s timeout per case in the orchestrator, plus a 60 s worker self-timeout watchdog.
- At most 128 bath modes per reservoir, enforced in the worker and solver before allocating the stiffness matrix; non-integer, boolean, out-of-range, and non-finite parameters are refused.
- No stress tests, GPU work, overclocking, undervolting, administrator privileges, driver/BIOS/registry/power-plan changes, background services, or automatic startup tasks.
- Files are written only inside the repository. The archived raw run is preserved.

Observed budget for the archived 36-case run: 36/36 cases with `status = ok`, all 11 internal checks passed in every case, total worker wall time 23.85 s (total wall window 23.88 s), maximum single-case wall time 0.705 s, maximum in-process compute time 0.0536 s, maximum peak working set 62.4 MiB.

## What is original vs. new

- **Original Q-Box V1 formulation and archived baseline:** the finite-bath Gaussian equilibrium model and the archived 32-mode summary in `data/reference/archived_baseline_summary.json`. The original Q-Box V1 application itself is not included in this repository.
- **New in this package:** a clean standalone solver (`src/simulation/standalone_solver.py`) that implements the documented equations without an external dependency, local safety helpers, audit diagnostics, safety-guarded experiments, independent validation, result tables, figures, literature audit, tests, documents, and the manuscript.

The standalone solver reproduces the archived baseline exactly (absolute difference `0.0` on all 12 observables), which validates the implementation against the original run.

See `REPRODUCIBILITY.md` for step-by-step verification, `SCIENTIFIC_LIMITATIONS.md` for scope limits, `CHANGELOG.md` for the change history, and `LICENSE_DECISION_BRIEF.md` for the approved licensing configuration.
