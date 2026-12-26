# Zenodo Release Checklist

**Status:** Release candidate preparation only. No upload has been made. No DOI has been assigned. No Zenodo record has been created.

**Title:** Bath-Dressed Equilibrium Correlations in Finite Three-Site Harmonic Networks: A Convergence, Topology-Normalization, and Validation Audit  
**Author:** Nguyen Dinh Trong Khang  
**Repository:** https://github.com/kswisse/quantum-bath-dressed-equilibrium  
**Version:** 1.0.0 release candidate (release-hardening branch)

## A. Scientific content

- [x] Finite-discretized Gaussian equilibrium Caldeira-Leggett model documented in README and manuscript.
- [x] Hamiltonian, spectral density, counterterm, bath discretization, covariance method, and observable `deltaC` documented.
- [x] Finite-bath limitations distinguished from continuum, Redfield/Lindblad, laboratory, and quantum-hardware work.
- [x] Main numerical findings and numerical tolerances documented.
- [x] Independent validation methods documented: continuum Matsubara, Gauss-Laguerre, Fock benchmark without bath, high-temperature expansion, symmetry, zero coupling, weak scaling.
- [x] Novelty position documented: bath-induced equilibrium correlations are established; contribution is a convergence, topology-normalization, and validation audit.
- [x] No claim of a new physical mechanism or unsupported priority claim.
- [x] Peer-review status stated: this research has **not** undergone peer review.
- [x] DOCX visual-layout caveat retained: DOCX layout has not been independently inspected; equations are plain-text notation.

## B. Release contents

- [x] Final manuscript PDF: `manuscript/research_paper.pdf`.
- [x] Editable manuscript DOCX: `manuscript/research_paper.docx`.
- [x] Standalone simulation source: `src/simulation/standalone_solver.py`, `model_core.py`, `worker_case.py`, `run_experiments.py`, local safety helpers.
- [x] Raw numerical datasets: `data/raw/cases/`, specs, logs, case index; archived baseline reference in `data/reference/`.
- [x] Processed numerical datasets: `data/processed/`, `results/`.
- [x] Research figures: seven PNG files in `figures/`.
- [x] Validation scripts: `src/validation/independent_validation.py`.
- [x] Literature matrix: `literature/literature_matrix.csv`.
- [x] BibTeX references: `literature/references.bib`.
- [x] Provenance matrix: `provenance_matrix.csv`.
- [x] Reproducibility documentation: `README.md`, `REPRODUCIBILITY.md`, `pyproject.toml`, `environment/requirements-lock.txt`.
- [x] Final QA report: `FINAL_QA_REPORT.md` (historical QA for the 1.0.0 content; read with the release-hardening report).
- [x] SHA-256 checksums: `environment/checksums_sha256.txt`.
- [x] Zenodo metadata draft: `ZENODO_METADATA_DRAFT.md`.
- [x] License decision brief: `LICENSE_DECISION_BRIEF.md`.

## C. Reproducibility gates

- [ ] Clean public clone has no parent Q-Box dependency.
- [ ] Project-local virtual environment installs only from `environment/requirements-lock.txt`.
- [ ] Package tests pass in the clean clone.
- [ ] 32-mode baseline matches archived baseline within the documented tolerance.
- [ ] Independent validation remains consistent.
- [ ] Primary result tables and figures regenerate from archived raw data.
- [ ] SHA-256 checksums verify on the pristine clone.
- [ ] No private paths, credentials, secrets, caches, or local-only files are present.

The unchecked gates must be completed on the release-hardening branch before any upload.

## D. Licensing gate

- [ ] Author has explicitly selected the software license.
- [ ] Author has explicitly selected the manuscript and figure license.
- [ ] Author has explicitly selected the numerical data license.
- [ ] Author has explicitly selected the documentation and metadata license.
- [ ] License files and README licensing table have been added after approval.
- [ ] Zenodo license field matches the author's choice.

No license file is present now. The licensing task remains **pending**. Public repository visibility is not a license.

## E. Zenodo upload preparation (do not run until authorized)

- [ ] Decide whether the Zenodo record type is Dataset, Software, or Publication/Preprint.
- [ ] Paste final metadata from `ZENODO_METADATA_DRAFT.md`.
- [ ] Add author affiliation only if the author confirms it.
- [ ] Add funding information only if the author confirms it.
- [ ] Add contributors only if they are verified and agree.
- [ ] Confirm related identifiers: GitHub repository URL; add a DOI only after one is actually assigned.
- [ ] Attach the release archive or connect the GitHub release.
- [ ] Confirm the license selected by the author.
- [ ] Preview the record; check title, abstract, author spelling, keywords, version, and license.
- [ ] Publish only after explicit author authorization.

## F. Explicitly excluded from this release candidate

- No Zenodo upload.
- No DOI claim or fabricated identifier.
- No GitHub Release or tag created by this checklist.
- No license file until author approval.
- No changes to the original Q-Box V1 parent application.
- No changes to archived raw simulation outputs.
- No GPU, stress, or full-grid re-run unless separately justified and authorized.
