# Zenodo Release Checklist

**Status:** Repository licensing is **complete** (2026-12-28: MIT for software paths, CC BY 4.0 for research materials). PR #1 and PR #2 are merged into `main` at commit `b1b97ab9756c8f1fa2d0ba123cc6b9d9783c031a` (2026-12-30). Zenodo publication is still **pending**: no upload has been made, no DOI has been assigned, no Zenodo record has been created, and no official GitHub Release or `v1.0.0` tag exists.

**Title:** Bath-Dressed Equilibrium Correlations in Finite Three-Site Harmonic Networks: A Convergence, Topology-Normalization, and Validation Audit  
**Author:** Nguyen Dinh Trong Khang  
**Repository:** https://github.com/kswisse/quantum-bath-dressed-equilibrium  
**Version:** 1.0.0 release candidate (manuscript-corrections revision, 2026-12-30)

## A. Scientific content

- [x] Finite-discretized Gaussian equilibrium Caldeira-Leggett model documented in README and manuscript.
- [x] Hamiltonian, spectral density, counterterm, bath discretization, covariance method, and observable `deltaC` documented.
- [x] Finite-bath limitations distinguished from continuum, Redfield/Lindblad, laboratory, and quantum-hardware work.
- [x] Main numerical findings and numerical tolerances documented.
- [x] Independent validation methods documented: continuum Matsubara, Gauss-Laguerre, Fock benchmark without bath, high-temperature expansion, symmetry, zero coupling, weak scaling.
- [x] Novelty position documented: bath-induced equilibrium correlations are established; contribution is a convergence, topology-normalization, and validation audit.
- [x] No claim of a new physical mechanism or unsupported priority claim.
- [x] Peer-review status stated: this research has **not** undergone peer review.
- [x] DOCX visual-layout caveat retained (current status recorded in `CHANGELOG.md` and the author-facing QA report); equations are typeset as matplotlib mathtext images in both DOCX and PDF.

## B. Release contents

- [x] Final manuscript PDF: `manuscript/research_paper.pdf`.
- [x] Editable manuscript DOCX: `manuscript/research_paper.docx`.
- [x] Standalone simulation source: `src/simulation/standalone_solver.py`, `model_core.py`, `worker_case.py`, `run_experiments.py`, local safety helpers.
- [x] Raw numerical datasets: `data/raw/cases/`, specs, logs, case index; archived baseline reference in `data/reference/`.
- [x] Processed numerical datasets: `data/processed/`, `results/`.
- [x] Research figures: seven PNG files in `figures/`.
- [x] Validation scripts: `src/validation/independent_validation.py`.
- [x] Literature audit scripts (MIT): `literature/build_literature.py`, `literature/verify_crossref.py`, `literature/verify_openalex.py`.
- [x] Provenance matrix: `provenance_matrix.csv`.
- [x] Reproducibility documentation: `README.md`, `REPRODUCIBILITY.md`, `pyproject.toml`, `environment/requirements-lock.txt`, `environment/environment_info.json`, `environment/collect_environment.py`, `.gitignore`, `.gitattributes`.
- [x] Final QA report: `FINAL_QA_REPORT.md` (historical QA for the 1.0.0 content).
- [x] Technical audit report: `FINAL_TECHNICAL_AUDIT_REPORT.md` (symplectic correction, hardware safety, cross-process lock).
- [x] SHA-256 checksums: `environment/checksums_sha256.txt` (repository-wide manifest for the complete GitHub repository; it does not independently verify the reduced Zenodo archive).
- [x] Zenodo package builder: `environment/build_zenodo_package.py` (GitHub-only release engineering utility; strict static file-level allowlist of 163 files; deterministic ZIP; standard library only; rejects new unapproved files in package directories).
- [x] Zenodo package tests: `tests/test_zenodo_package.py` (GitHub-only release engineering test; it imports the packaging tool, so it is not in the Zenodo archive). The archived research test suite is `tests/test_research_package.py`.
- [x] Zenodo metadata draft: `ZENODO_METADATA_DRAFT.md`.
- [x] Third-party literature files excluded from the Zenodo package and kept in GitHub only: `literature/crossref_raw.json`, `literature/openalex_raw.json`, `literature/literature_matrix.csv`, `literature/references.bib`, `literature/openalex_verify.log`. These files are not covered by either project license. Do not include them in the Zenodo archive (see section E).
- [x] License decision brief: `LICENSE_DECISION_BRIEF.md` (records the approved configuration).
- [x] Software license: `LICENSE` (MIT, limited to the listed software paths).
- [x] Research-material license: `LICENSE-CC-BY-4.0.md` (CC BY 4.0, links to the official legal code).
- [x] Mixed-license scope map in `README.md`.

## C. Reproducibility gates

### Historical clean-clone verifications (before the technical audit)

- Isolated clone of commit `e1bbdad3ad9fe70d77386f0d74f2057db6df1ac9` on Windows 11 with Python 3.12.10 and a new repository-local virtual environment: no parent Q-Box dependency; lock-file-only install; 9/9 package tests; exact 32-mode baseline (`max_abs_diff = 0.0`, 12/12); independent validation arrays consistent; tables and figures regenerated byte-identically; 164 checksums verified (`CHECKSUMS_OK`); no private paths, credentials, or caches.
- Public clone of commit `16e1b7c6cc6b2181c0821f32ca0a154bdd5a7e0e`: fresh repository-local virtual environment, 9/9 package tests, baseline 12/12 with `max_abs_diff = 0.0`, validation arrays consistent, tables and figures byte-identical, 164 checksums verified.

These logs apply only to those historical commits. They do not cover the technical-audit changes below.

### Technical-audit verification (2026-12-27)

- [x] Package tests pass locally under the safety preflight (25/25 tests: 20 numerical/safety-audit tests plus 5 cross-process lock tests).
- [x] Corrected independent symplectic eigenvalue extraction regenerated in `data/processed/independent_validation.json`; all three continuum eigenvalues match the canonical method and regression targets; reported minimum values are unchanged.
- [x] Safety-boundary tests pass: 128 accepted; 129 rejected before allocation; invalid types and parameters rejected; low RAM and priority failures refused; in-process one-worker lock; 60 s timeout active; no GPU; thread limits applied before NumPy import.
- [x] Cross-process exclusive lock tests pass on Windows 11: a second process is refused immediately; a normal exit and an abnormal exit both release the OS lock; the lock file remains present and unlocked; direct worker and independent validation invocations refuse with exit code 7 and do not import NumPy/SciPy when another process holds the lock.
- [x] SHA-256 checksums regenerated and verified on the working tree.
- [x] Fresh public-clone installation and acceptance test at commit `72f02d62c0cd410695699480b6c6532ba3c0459c` (2026-12-27): no parent Q-Box directory; new repository-local `.venv`; install only from `environment/requirements-lock.txt`; 25/25 package tests passed (including 32-mode baseline `max_abs_diff = 0.0` and all cross-process lock tests); independent validation exit 0 with identical numerical arrays (only `created_utc` and `runtime_seconds` changed); 165 checksums verified (`CHECKSUMS_OK`); `.runtime/numerical_job.lock` present and ignored.

The technical-audit and cross-process-lock verification is recorded in `FINAL_TECHNICAL_AUDIT_REPORT.md` (inside the repository). No Zenodo upload has been made.

## D. Licensing gate

### Repository licensing: COMPLETE (2026-12-28)

- [x] Author has explicitly selected the software license: MIT License.
- [x] Author has explicitly selected the manuscript and figure license: CC BY 4.0.
- [x] Author has explicitly selected the numerical data and results license: CC BY 4.0.
- [x] Author has explicitly selected the documentation, environment metadata, and dependency lock documentation license: CC BY 4.0.
- [x] Third-party bibliographic source material excluded (`literature/crossref_raw.json`, `literature/openalex_raw.json`, `literature/literature_matrix.csv`, `literature/references.bib`, `literature/openalex_verify.log`).
- [x] `LICENSE`, `LICENSE-CC-BY-4.0.md`, and the README mixed-license scope map have been added.
- [x] Third-party dependencies keep their own licenses and notices; no relicensing.

### Zenodo record licensing: PENDING

- [ ] Declare both MIT and CC BY 4.0 in the Zenodo licenses and rights information (Zenodo supports mixed-license deposits): https://help.zenodo.org/docs/deposit/describe-records/licenses/.
- [ ] State the path-level scope in the record description or README licensing table.
- [ ] Do not add a `.zenodo.json` that assigns a single license to the whole repository.
- [ ] Do not claim ownership of cited works or third-party metadata.

## E. Zenodo upload preparation (do not run until authorized)

- [ ] Decide whether the Zenodo record type is Dataset, Software, or Publication/Preprint.
- [ ] Paste final metadata from `ZENODO_METADATA_DRAFT.md`.
- [ ] Add author affiliation only if the author confirms it.
- [ ] Add funding information only if the author confirms it.
- [ ] Add contributors only if they are verified and agree.
- [ ] Confirm related identifiers: GitHub repository URL; add a DOI only after one is actually assigned.
- [ ] Build the archive outside the repository: `python environment/build_zenodo_package.py --build /path/outside/repo/qbox-zenodo.zip`. Confirm it reports 163 source files plus `ZENODO_PACKAGE_SHA256SUMS.txt`. Package creation does not upload or publish to Zenodo.
- [ ] Run `python environment/build_zenodo_package.py --verify /path/outside/repo/qbox-zenodo.zip` and confirm `VERIFY_OK`. The archive-specific manifest `ZENODO_PACKAGE_SHA256SUMS.txt` must be at the ZIP root and must verify after extraction; the repository-wide `environment/checksums_sha256.txt` does not verify the reduced archive.
- [ ] Confirm two repeated builds are byte-identical.
- [ ] Attach the release archive or connect the GitHub release.
- [ ] Verify that none of the five excluded third-party files (`literature/crossref_raw.json`, `literature/openalex_raw.json`, `literature/literature_matrix.csv`, `literature/references.bib`, `literature/openalex_verify.log`) is in the Zenodo archive. List the archive contents and confirm that only the three `literature/*.py` scripts are present from `literature/`. Do not upload the whole `literature/` directory.
- [ ] Declare both license entries (MIT and CC BY 4.0) in the Zenodo record; do not use one license for all files.
- [ ] Preview the record; check title, abstract, author spelling, keywords, version, and both licenses.
- [ ] Publish only after explicit author authorization.

## F. Explicitly excluded from this release candidate

- No Zenodo upload.
- No DOI claim or fabricated identifier.
- No GitHub Release or tag created by this checklist.
- No changes to the original Q-Box V1 parent application.
- No changes to archived raw simulation outputs.
- No GPU, stress, or full-grid re-run unless separately justified and authorized.
