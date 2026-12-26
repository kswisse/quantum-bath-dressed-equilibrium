# Changelog

All dates are UTC. This changelog covers the new research package only; the original Q-Box V1 files were not modified.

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
