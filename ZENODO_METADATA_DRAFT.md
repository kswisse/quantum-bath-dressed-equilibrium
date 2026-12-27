# Zenodo Metadata Draft

**Status:** DRAFT ONLY. No Zenodo upload, no record, no DOI. The license is pending author selection. Do not publish this draft as a record without explicit authorization.

## Core metadata

**Title:**  
Bath-Dressed Equilibrium Correlations in Finite Three-Site Harmonic Networks: A Convergence, Topology-Normalization, and Validation Audit

**Creator:**  
Nguyen Dinh Trong Khang

**Affiliation:**  
Not provided. Do not invent an affiliation. Add only if the author confirms one.

**Publication date:**  
2026-12-26 (research release date). Upload date to be set when a record is created.

**Resource type:**  
Recommended: Dataset (includes manuscript, code, data, figures, and documentation). Alternative: Software, if the author wants the code and reproducibility package to be the primary object. Publication/Preprint is also possible if the author wants the manuscript to be the primary object.

**Version:**  
1.0.0 release candidate (release-hardening revision)

**Language:**  
English

**Repository:**  
https://github.com/kswisse/quantum-bath-dressed-equilibrium

**DOI:**  
Not assigned. Do not fabricate a DOI.

## Description / abstract

This release contains a reproducible computational study of bath-dressed equilibrium correlations in finite three-site harmonic oscillator networks. Three unit-mass sites form either an open chain or a closed triangle. Each site is coupled to its own independent finite-discretized Ohmic bath with an exponential cutoff. The model is a finite-bath Gaussian equilibrium Caldeira-Leggett calculation with Gauss-Legendre bath discretization, the standard counterterm, and a standalone solver implemented directly from the documented Hamiltonian. It is not a continuum-bath solver, not a Redfield/Lindblad time-evolution calculation, not a laboratory experiment, and not a quantum-hardware experiment.

The study quantifies discretization convergence for bath modes from 16 to 128 and compares the chain and triangle under three coupling-normalization protocols. It also audits a stability diagnostic from an earlier Q-Box run, finding that the reported smallest full-stiffness eigenvalue is the squared lowest bath quadrature frequency rather than a system-stability measure. The standalone implementation reproduces the archived 32-mode baseline with zero absolute difference across 12 comparison observables.

Independent checks use a continuum Matsubara sum, an alternative Gauss-Laguerre bath discretization, a two-oscillator Fock benchmark without a bath, a high-temperature expansion, symmetry limits, the zero-coupling limit, and weak-coupling scaling. The release includes the manuscript in PDF and DOCX, source code, 36 raw cases, processed data, result tables, seven figures, a 31-entry literature matrix, BibTeX references, provenance matrix, tests, and SHA-256 checksums. Fixed safety limits are enforced: CPU only, at most two numerical threads, below-normal process priority, at least 8 GiB available RAM before computation, at most 128 bath modes per reservoir, one numerical job at a time (including a cross-process exclusive lock shared by worker and validation entry points), and a 60 s timeout.

The existence of bath-induced equilibrium correlations in coupled harmonic systems is already established in prior literature. This work does not claim a new physical mechanism or priority. Its contribution is a quantitative finite-bath convergence, topology-normalization, and numerical-validation audit within the investigated model and parameter range.

This research has **not undergone peer review**. The DOCX layout has not been independently inspected visually, and mathematical equations are plain-text notation.

## Keywords

open quantum systems; Caldeira-Leggett model; Gaussian equilibrium states; finite-discretized bath; harmonic oscillator networks; bath-mediated correlations; discretization convergence; topology normalization; numerical validation; reproducibility

## Contributors

No additional contributors are verified for this release. Do not add names without confirmation.

## Funding information

No funding information is documented in the package. Do not invent funding, grants, or institutional support. Add only if the author provides verified details.

## Related identifiers

- GitHub source repository: https://github.com/kswisse/quantum-bath-dressed-equilibrium
- Archived baseline reference: `data/reference/archived_baseline_summary.json` (part of this release)
- Closest prior work: J. Yeo and H. Shim, "Structure of quantum mean force Gibbs states for coupled harmonic systems", Physical Review E 111, 024116 (2025), DOI 10.1103/PhysRevE.111.024116 (bibliographic relation only; not a co-created record)

No Zenodo DOI exists yet. Add a DOI only after Zenodo assigns one.

## License options (pending author decision)

The author has not selected a license. Public GitHub visibility is not a license.

Suggested coherent configuration from `LICENSE_DECISION_BRIEF.md`:

- Software: MIT License (or Apache 2.0 for an express patent grant).
- Manuscript and figures: CC BY 4.0.
- Numerical data and result tables: CC0 1.0 (or CC BY 4.0 if attribution is required for data).
- Documentation and metadata: CC BY 4.0.

Zenodo requires a license selection before publication. For a mixed package, choose the record license that matches the author's decision and explain the path-level licenses in the description or a README licensing table. Do not set a license field until the author confirms.

## Citation draft (no DOI yet)

Nguyen Dinh Trong Khang. (2026). *Bath-Dressed Equilibrium Correlations in Finite Three-Site Harmonic Networks: A Convergence, Topology-Normalization, and Validation Audit* (Version 1.0.0 release candidate) [Data set/Software]. GitHub. https://github.com/kswisse/quantum-bath-dressed-equilibrium

Replace the bracketed type with the final Zenodo resource type. Add the assigned DOI only after publication.

## Files intended for the Zenodo record

- `manuscript/research_paper.pdf`
- `manuscript/research_paper.docx`
- `src/` (standalone simulation, validation, and analysis source)
- `data/raw/`, `data/processed/`, `data/reference/`
- `results/`
- `figures/`
- `literature/`
- `provenance_matrix.csv`
- `README.md`, `REPRODUCIBILITY.md`, `SCIENTIFIC_LIMITATIONS.md`, `CHANGELOG.md`
- `FINAL_QA_REPORT.md`, `LICENSE_DECISION_BRIEF.md`, `ZENODO_RELEASE_CHECKLIST.md`
- `environment/requirements-lock.txt`, `environment/environment_info.json`, `environment/checksums_sha256.txt`
- `tests/`
- `pyproject.toml`

A release archive should preserve the repository layout and the `.gitattributes` byte-preservation rule so the checksums remain valid.

## Pre-upload checks

- Confirm the license selection with the author.
- Confirm the final version label and release date.
- Confirm the resource type.
- Confirm the author affiliation and any funding, or leave them blank.
- Confirm no DOI is claimed before assignment.
- Run the clean-clone release checks in `ZENODO_RELEASE_CHECKLIST.md`.
