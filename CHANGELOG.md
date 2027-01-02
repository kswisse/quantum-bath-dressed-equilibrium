# Changelog

All dates are UTC. This changelog covers the new research package only; the original Q-Box V1 files were not modified.

## [Unreleased] - 2026-12-30 (manuscript-corrections-v1 branch)

### Changed: manuscript corrections and release-candidate QA

- Corrected the verified manuscript discrepancies D1-D10: convergence ratio of `lambda_min(K_full)/nu_1^2` now states the actual finite-`n_b` ratios and convergence toward 1; coupling-scaling percentages and `n_b = 64` robustness differences now match `results/sensitivity_analysis.csv`; symmetric-coupling text now distinguishes the triangle's full permutation symmetry from the chain's reflection symmetry; the `n_b = 128` off-diagonal residual bound is corrected to `2.40e-9`; Fock-space results are referenced to Table 15; reference [5] (Ford, Lewis and O'Connell 1988) is now cited; the GitHub-only literature matrix and Table 1 provenance are stated explicitly; the in-process thread lock and cross-process OS lock are described accurately, including refusal exit code 7, Windows 11 testing, untested POSIX path, and lock scope; and the package is labelled a 1.0.0 release candidate.
- Applied mathematical and notation corrections E1-E9: symmetrized definitions of `Q_ij` and `P_ij`; distinct symbols for the full thermal stiffness (`K_full`), Schur-complement static stiffness (`K_S`), coupling block (`V`), counterterm (`Lambda_i`), covariance (`Sigma`), and symplectic form (`Omega`); explicit derivation of `C_ij = <a_i† a_j>` with the equilibrium cross-covariance assumption; eigenbasis statement for the `QP` product; removal of inconsistent D1/D2 labels; and unambiguous `c_{i,k}^2` notation in Table 2.
- Typeset equations as numbered matplotlib mathtext images in both DOCX and PDF (no system LaTeX install); added Eq. labels and in-text equation references.
- Removed the duplicated full captions embedded in the seven figure PNGs by editing `src/analysis/analyze.py`; regenerated figures from existing result files only with `analyze.py --figures-only`. No numerical solver was run.
- Improved DOCX structure: built-in Heading 1/2 styles, footer page-number field, non-splitting table rows with repeated header rows, and kept figure captions; retained A4 page size and margins.
- Synchronized `README.md`, `SCIENTIFIC_LIMITATIONS.md`, `REPRODUCIBILITY.md`, `FINAL_QA_REPORT.md`, `FINAL_TECHNICAL_AUDIT_REPORT.md`, `ZENODO_METADATA_DRAFT.md`, `ZENODO_RELEASE_CHECKLIST.md`, `LICENSE_DECISION_BRIEF.md`, and `provenance_matrix.csv` with current repository status (PR #1 and PR #2 merged at `b1b97ab9756c8f1fa2d0ba123cc6b9d9783c031a`; no official Release, tag, Zenodo record, or DOI).
- Rebuilt `manuscript/research_paper.docx` and `manuscript/research_paper.pdf`; regenerated repository SHA-256 checksums; verified the deterministic Zenodo package twice for byte-identical output. No raw case data and no processed numerical result values were changed.
- PDF visual QA: all 19 pages inspected; 15 tables and 7 figures present; no clipping, overlap, broken glyphs, or blank pages. DOCX visual QA remains **unverified**: LibreOffice is absent, and a safe isolated Microsoft Word COM export of a temporary copy (`ExportAsFixedFormat`, `Visible=false`, `DisplayAlerts=0`) timed out after 90 s with no PDF output; the script-started Word process was terminated and no interactive Word session existed. DOCX structure (Heading 1/2 styles, footer PAGE field, 15 tables, 7 images, non-splitting/repeating table rows) was verified from the saved XML.

## [Unreleased] - 2026-12-28 (license-setup branch; historical record)

### Added: author-approved mixed licensing configuration

- Added root `LICENSE` with the complete MIT License and an explicit scope statement limited to the software paths: `src/**/*.py`, `tests/**/*.py`, `environment/*.py`, `literature/*.py`, `manuscript/build_manuscript.py`, and `pyproject.toml`.
- Added `LICENSE-CC-BY-4.0.md` for the research materials: `manuscript/research_paper.pdf`, `manuscript/research_paper.docx`, `figures/`, `data/raw/`, `data/processed/`, `data/reference/`, `results/`, `provenance_matrix.csv`, project and release documentation, environment metadata and dependency lock documentation, and repository configuration files. It links to the official legal code at https://creativecommons.org/licenses/by/4.0/legalcode.
- Explicitly excluded third-party bibliographic source material: `literature/crossref_raw.json`, `literature/openalex_raw.json`, `literature/literature_matrix.csv`, `literature/references.bib`, and `literature/openalex_verify.log`. Provider terms and third-party rights remain unaffected; no ownership of cited works or third-party metadata is claimed.
- Added a mixed-license scope map to `README.md`, updated `LICENSE_DECISION_BRIEF.md` to record the approved configuration, updated `ZENODO_METADATA_DRAFT.md` and `ZENODO_RELEASE_CHECKLIST.md` for a mixed MIT + CC BY 4.0 Zenodo deposit, and updated the `pyproject.toml` license comment. No single-license `.zenodo.json` was added.
- Third-party dependencies keep their own licenses and notices. No dependency was relicensed. No numerical simulation was rerun; scientific data, figures, and manuscripts were not modified. Checksums were regenerated.
- Repository licensing is complete. Zenodo publication, DOI assignment, and any GitHub Release or tag remain pending.

## [Unreleased] - 2026-12-27 (release-hardening branch; historical record)

### Added: self-contained reproducibility

- Added `src/simulation/standalone_solver.py`, a clean standalone implementation of the documented finite-bath Gaussian equilibrium equations. It does not import the external Q-Box V1 application.
- Added local safety helpers `src/simulation/resource_guard.py` and `src/simulation/safe_env.py`, plus `src/simulation/standalone_solver.py`, so simulations and tests do not need the parent Q-Box directory.
- Added `data/reference/archived_baseline_summary.json` (unmodified archived 32-mode summary) and `data/reference/README.md` with its SHA-256 hash and provenance.
- Added `pyproject.toml` with pinned direct dependencies and Python requirement `>=3.12,<3.13`.
- Added `LICENSE_DECISION_BRIEF.md`, `ZENODO_RELEASE_CHECKLIST.md`, and `ZENODO_METADATA_DRAFT.md`. No license was selected and no Zenodo upload was made.

### Changed

- `src/simulation/model_core.py`, `run_experiments.py`, `worker_case.py`, `src/validation/independent_validation.py`, `src/analysis/analyze.py`, `tests/test_research_package.py`, and `environment/collect_environment.py` now use repository-local modules and `data/reference/archived_baseline_summary.json` instead of the parent Q-Box application.
- Baseline comparison now records `data/reference/archived_baseline_summary.json` as its source. No numerical baseline values changed.
- Package tests increased from 8 to 9 with a local-solver presence test. All 9 tests pass.
- `README.md`, `REPRODUCIBILITY.md`, `SCIENTIFIC_LIMITATIONS.md`, and manuscript text now describe the standalone solver, clean-clone install, tested and untested environments, model details, validation tolerances, and limitations. Manuscript DOCX/PDF rebuilt.
- SHA-256 checksums regenerated after the final release-hardening edits.

### Fixed: technical audit

- Corrected `symplectic_eigenvalues_independent()` in `src/validation/independent_validation.py` to extract positive eigenvalues by value, verify the imaginary residual and exactly `n` positive/negative eigenvalues, and raise on invalid spectra instead of selecting array positions. The corrected continuum chain spectrum is `[0.603707264498179, 0.638442209940823, 0.663922660105030]`; the triangle spectrum is `[0.601561307817795, 0.606364916106446, 0.663469325812716]`. The reported minimum symplectic eigenvalues are unchanged.
- Added `MAX_BATH_MODES_PER_RESERVOIR = 128` and standard-library specification validation in `src/simulation/resource_guard.py`. The worker and solver reject non-integer, boolean, out-of-range, and non-finite inputs before NumPy/SciPy import or stiffness-matrix allocation.
- Added a 60 s worker self-timeout watchdog in `worker_case.py`; the orchestrator keeps its 60 s subprocess timeout and now holds a non-blocking lock so only one worker runs at a time.
- Added the same priority, RAM, thread, GPU, and timeout preflight to the executable `independent_validation.py` entry point before numerical imports.
- Package tests increased from 9 to 20 with numerical cross-checks and safety-boundary tests.
- Regenerated `data/processed/independent_validation.json` (corrected chain spectrum, timestamp/runtime fields), updated documentation and manuscript text, rebuilt DOCX/PDF, and regenerated checksums. No scientific conclusion changed.

### Fixed: cross-process exclusive execution lock (final safety hardening)

- Added `ProcessLock`, `ProcessLockBusy`, `acquire_process_lock`, `PROCESS_LOCK_PATH`, and `PROCESS_LOCK_BUSY_EXIT_CODE = 7` in `src/simulation/resource_guard.py`, using only the Python standard library. Windows uses a non-blocking exclusive byte-range lock through `msvcrt.locking(..., LK_NBLCK, 1)`; POSIX uses `fcntl.flock(..., LOCK_EX | LOCK_NB)`. The lock file is `.runtime/numerical_job.lock`, added to `.gitignore`. The handle stays open for the whole job, the OS lock is released in a `finally` block, the OS releases it automatically on crash, and the lock file is never deleted.
- `src/simulation/worker_case.py` now acquires the shared lock before validation, priority/RAM checks, or NumPy/SciPy import, and returns exit code 7 on lock contention. The previous `threading.Lock` in `run_experiments.py` remains only as an in-process thread guard; it is no longer the process-wide safety mechanism.
- `src/validation/independent_validation.py` now acquires the same lock before its safety preflight and before NumPy/SciPy import, and holds it until the validation JSON is written and the process exits. Lock contention returns exit code 7.
- Package tests increased from 20 to 25 with bounded, standard-library-only cross-process lock tests: exclusivity across processes, immediate refusal, release after normal exit, release after an abnormal exit, lock file kept after release, worker refusal without NumPy/SciPy import, independent validation refusal without NumPy/SciPy import, and the existing same-process orchestrator test.
- Added `FINAL_TECHNICAL_AUDIT_REPORT.md` to the repository and updated `README.md`, `REPRODUCIBILITY.md`, `SCIENTIFIC_LIMITATIONS.md`, and `ZENODO_RELEASE_CHECKLIST.md`. Regenerated checksums. No raw data, result table, figure, or scientific conclusion changed. Verified on Windows 11; the POSIX lock path is implemented but untested.

### Preserved

- Raw case JSONs, specs, logs, result tables, and figures are unchanged. Apart from the technical-audit correction to the full continuum chain symplectic spectrum in `data/processed/independent_validation.json` (minimum values unchanged), the validation numerical arrays are unchanged; only `created_utc` and `runtime_seconds` change on rerun.
- The standalone solver matches all 12 archived 32-mode baseline observables with absolute difference `0.0`.
- No license file was added in the release-hardening revision; licensing was applied later on branch `license-setup` (now merged into `main`; see above).

## [1.0.0] - 2026-12-26

### Added: simulation and audit

- `src/simulation/model_core.py`: extended finite-bath Gaussian equilibrium solver. Calls the original Q-Box solver for the core covariance and adds Schur-complement stiffness, quadrature/counterterm diagnostics, matrix outputs, 11 internal consistency checks, and Windows peak-working-set measurement.
- `src/simulation/worker_case.py`: fail-closed single-case worker. Sets below-normal priority before importing NumPy/SciPy, requires at least 8.0 GiB available physical RAM, disables CUDA, and writes one JSON result per case.
- `src/simulation/run_experiments.py`: sequential runner. Enforces 2 numerical threads, 60 s timeout per case, one worker at a time, and deduplicates identical specifications. Built 46 experiment entries; ran 36 unique cases and recorded 10 duplicate aliases.
- 36 raw case JSON files, 36 specs, 36 logs, and `data/raw/case_index.json` (all statuses `ok`; all checks passed).

### Added: validation

- `src/validation/independent_validation.py`: continuum-bath Matsubara covariance with exact Ohmic self-energy, alternative Gauss-Laguerre finite-bath discretization (`n_b = 32, 64, 128`), Fock-space two-oscillator benchmark (`N = 8`), high-temperature analytic expansion, symmetry checks, zero-coupling limit, and weak-coupling scaling.
- Fixed the continuum Matsubara self-energy to include the `omega^2 I` term; after this fix the finite-bath and continuum results agree at the `1e-10` level.

### Added: analysis and results

- `src/analysis/analyze.py`: builds result tables, baseline comparison, relative-difference tables, and figures 1-7.
- `results/convergence.csv`, `results/topology_comparison.csv`, `results/sensitivity_analysis.csv`, `results/independent_validation_summary.csv`, `results/baseline_reproduction.json`.
- `data/processed/independent_validation.json`, `convergence_relative_differences.csv`, `topology_relative_differences.csv`.
- Fixed CSV field union when writing relative-difference tables so columns are not dropped across rows.
- Baseline reproduction against `runs/run20261226003449633600/summary.json`: 12/12 comparisons passed, `max_abs_diff = 0.0`.
- Added `min_schur_complement_eigenvalue` (= 1.0) and `min_system_stiffness_eigenvalue` (= 1.0) diagnostics after the audit showed that the original `min_full_stiffness_eigenvalue` is the squared lowest bath node (`nu_1^2`, scaling as `n_b^-4`), not a system stability indicator.

### Added: literature audit

- `literature/literature_matrix.csv`: 31 references with verified authors, year, title, venue, volume, pages/article, DOI, model, bath, method, finding, relation to the present study, novelty overlap, and verification source.
- `literature/references.bib`: matching BibTeX database.
- `literature/verify_crossref.py`, `literature/verify_openalex.py`, `literature/build_literature.py`, and raw metadata caches (`crossref_raw.json`, `openalex_raw.json`). Crossref lookups hit HTTP 429 rate limits for 19 DOIs and 4 title queries; these were resolved through OpenAlex. All 29 DOIs plus 4 title-query results resolved.
- Novelty audit conclusion: Yeo and Shim, *Phys. Rev. E* **111**, 024116 (2025), is the closest prior art and already derives equilibrium mean-force covariances for coupled harmonic systems with multiple baths. The present release claims no new physical effect.

### Added: environment and documentation

- `environment/requirements-lock.txt` (pip freeze of the project-local `.venv`), `environment/environment_info.json`, `environment/collect_environment.py`, and `environment/checksums_sha256.txt`.
- `README.md`, `REPRODUCIBILITY.md`, `SCIENTIFIC_LIMITATIONS.md`, `CHANGELOG.md`.
- `tests/test_research_package.py`: 8 audit/reproduction/validation tests. Original Q-Box tests (4 tests) still pass.

### Added: manuscript

- `manuscript/build_manuscript.py`: builds the DOCX and PDF from the package result files, with 7 figures and 15 tables.
- `manuscript/research_paper.docx` and `manuscript/research_paper.pdf`: full manuscript with title, abstract, keywords, introduction, literature review, theoretical model, mathematical formulation, numerical methods, computational experiments, results, discussion, limitations, conclusion, data/code availability, and references. Author: Nguyen Dinh Trong Khang.

### Safety and preservation

- No GPU/CUDA use, no administrator access, no registry/power/driver/BIOS changes, no stress tests, no persistent background jobs, no external upload of project data.
- No original source, test, run, example, or config file was edited. The original `config.json` remains at its 4 GiB RAM threshold; the new runner enforces the stricter 8 GiB threshold without changing the original config.
