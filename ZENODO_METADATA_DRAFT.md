# Zenodo Metadata Draft

**Status:** DRAFT ONLY. No Zenodo upload, no record, no DOI. Repository licensing is complete (MIT for software paths, CC BY 4.0 for research materials). Zenodo publication is still pending explicit authorization. Do not publish this draft as a record without explicit authorization.

**Repository status (2026-12-30):** PR #1 and PR #2 are merged into `main` at commit `b1b97ab9756c8f1fa2d0ba123cc6b9d9783c031a`. No official GitHub Release or `v1.0.0` tag exists. This is a 1.0.0 release candidate.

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
1.0.0 release candidate (manuscript-corrections revision, 2026-12-30)

**Language:**  
English

**Repository:**  
https://github.com/kswisse/quantum-bath-dressed-equilibrium

**DOI:**  
Not assigned. Do not fabricate a DOI.

## Description / abstract

This release contains a reproducible computational study of bath-dressed equilibrium correlations in finite three-site harmonic oscillator networks. Three unit-mass sites form either an open chain or a closed triangle. Each site is coupled to its own independent finite-discretized Ohmic bath with an exponential cutoff. The model is a finite-bath Gaussian equilibrium Caldeira-Leggett calculation with Gauss-Legendre bath discretization, the standard counterterm, and a standalone solver implemented directly from the documented Hamiltonian. It is not a continuum-bath solver, not a Redfield/Lindblad time-evolution calculation, not a laboratory experiment, and not a quantum-hardware experiment.

The study quantifies discretization convergence for bath modes from 16 to 128 and compares the chain and triangle under three coupling-normalization protocols. It also audits a stability diagnostic from an earlier Q-Box run, finding that the reported smallest full-stiffness eigenvalue is the squared lowest bath quadrature frequency rather than a system-stability measure. The standalone implementation reproduces the archived 32-mode baseline with zero absolute difference across 12 comparison observables.

Independent checks use a continuum Matsubara sum, an alternative Gauss-Laguerre bath discretization, a two-oscillator Fock benchmark without a bath, a high-temperature expansion, symmetry limits, the zero-coupling limit, and weak-coupling scaling. The release includes the manuscript in PDF and DOCX, source code, 36 raw cases, processed data, result tables, seven figures, provenance matrix, tests, and SHA-256 checksums. A 31-entry literature matrix and BibTeX references remain in the GitHub repository as third-party bibliographic material; they are excluded from this Zenodo package and from the project licenses. Fixed safety limits are enforced: CPU only, at most two numerical threads, below-normal process priority, at least 8 GiB available RAM before computation, at most 128 bath modes per reservoir, one numerical job at a time (including a cross-process exclusive lock shared by worker and validation entry points), and a 60 s timeout.

The existence of bath-induced equilibrium correlations in coupled harmonic systems is already established in prior literature. This work does not claim a new physical mechanism or priority. Its contribution is a quantitative finite-bath convergence, topology-normalization, and numerical-validation audit within the investigated model and parameter range.

This research has **not undergone peer review**. Mathematical equations are typeset as matplotlib mathtext images in both the DOCX and PDF. The DOCX layout visual-inspection status for the current revision is recorded in `CHANGELOG.md` and the author-facing QA report.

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

## Licenses and rights (approved mixed configuration)

The repository uses a mixed-license configuration, approved by the author on 2026-12-28. The eventual Zenodo record must declare **both** licenses under its licenses and rights information. Do not apply a single license to all files.

| Material | License |
|---|---|
| Software: `src/**/*.py`, `tests/**/*.py`, `environment/*.py`, `literature/*.py`, `manuscript/build_manuscript.py`, `pyproject.toml` | **MIT** (`LICENSE`) |
| Manuscript (`manuscript/research_paper.pdf`, `manuscript/research_paper.docx`), `figures/`, `data/raw/`, `data/processed/`, `data/reference/`, `results/`, `provenance_matrix.csv`, project and release documentation, environment metadata and dependency lock documentation | **CC BY 4.0** (`LICENSE-CC-BY-4.0.md`; legal code: https://creativecommons.org/licenses/by/4.0/legalcode) |
| `literature/crossref_raw.json`, `literature/openalex_raw.json`, `literature/literature_matrix.csv`, `literature/references.bib`, `literature/openalex_verify.log` | **Excluded third-party bibliographic material**; provider terms and third-party rights remain unaffected |
| Third-party Python dependencies | Their own licenses and notices; not relicensed by this repository |

Zenodo supports mixed-license deposits. Add both MIT and CC BY 4.0 to the record's license fields and state the path-level scope in the description or in the README licensing table. Reference: https://help.zenodo.org/docs/deposit/describe-records/licenses/

No `.zenodo.json` is included in the repository. A single-license `.zenodo.json` would incorrectly assign one license to the whole mixed-license package.

## Citation draft (no DOI yet)

Nguyen Dinh Trong Khang. (2026). *Bath-Dressed Equilibrium Correlations in Finite Three-Site Harmonic Networks: A Convergence, Topology-Normalization, and Validation Audit* (Version 1.0.0 release candidate) [Data set/Software]. GitHub. https://github.com/kswisse/quantum-bath-dressed-equilibrium

Replace the bracketed type with the final Zenodo resource type. Add the assigned DOI only after publication.

## Files intended for the Zenodo record

- `manuscript/research_paper.pdf`
- `manuscript/research_paper.docx`
- `manuscript/build_manuscript.py`
- `src/` (standalone simulation, validation, and analysis source)
- `tests/test_research_package.py` (archived research test suite only; the packaging-tool tests are GitHub-only)
- `pyproject.toml`
- `data/raw/`, `data/processed/`, `data/reference/`
- `results/`
- `figures/`
- `literature/build_literature.py`, `literature/verify_crossref.py`, `literature/verify_openalex.py` (MIT-licensed literature audit scripts only)
- `provenance_matrix.csv`
- `README.md`, `REPRODUCIBILITY.md`, `SCIENTIFIC_LIMITATIONS.md`, `CHANGELOG.md`
- `LICENSE`, `LICENSE-CC-BY-4.0.md`
- `FINAL_QA_REPORT.md`, `FINAL_TECHNICAL_AUDIT_REPORT.md`, `LICENSE_DECISION_BRIEF.md`, `ZENODO_RELEASE_CHECKLIST.md`, `ZENODO_METADATA_DRAFT.md`
- `environment/requirements-lock.txt`, `environment/environment_info.json`, `environment/checksums_sha256.txt`, `environment/collect_environment.py`
- `.gitignore`, `.gitattributes`

All files in this list are covered by one of the two project licenses in the table above: the software paths are MIT, and the research materials and documentation are CC BY 4.0.

The exact 163-file package allowlist is stored in `environment/build_zenodo_package.py` as the static `ALLOWED_FILES` list. The builder does not include files recursively by directory. A new file in a package directory causes the build to fail until it is reviewed and added to that static list.

### Files excluded from the Zenodo package

The following five third-party bibliographic files stay in the GitHub repository. They are **not** part of the intended Zenodo package. The package must not include them, must not claim ownership of them, and must not apply either project license to them.

1. `literature/crossref_raw.json`
2. `literature/openalex_raw.json`
3. `literature/literature_matrix.csv`
4. `literature/references.bib`
5. `literature/openalex_verify.log`

Their provider terms and third-party rights remain unaffected. Do not upload the whole `literature/` directory; include only the three `.py` scripts listed above.

The release archive also contains `ZENODO_PACKAGE_SHA256SUMS.txt` at its root. This manifest is generated from the actual archive contents. It is not a repository file and is not listed above.

### Files kept in GitHub only (packaging tools)

The packaging-tool implementation `environment/build_zenodo_package.py` and its tests `tests/test_zenodo_package.py` stay in the GitHub repository and are not added to the archive. They are release engineering utilities, not part of the research archive. The archived test suite (`tests/test_research_package.py`) is self-contained and does not import the packaging tool.

A release archive should preserve the repository layout and the `.gitattributes` byte-preservation rule so the checksums remain valid.

## Package build and verification

Use the strict file-level allowlist builder `environment/build_zenodo_package.py` (MIT-licensed). It uses the Python standard library only. Building the archive does not upload or publish anything to Zenodo. The archive contains exactly the 163 allowlisted source files plus the root manifest `ZENODO_PACKAGE_SHA256SUMS.txt`. The packaging-tool implementation and its tests remain GitHub-only.

- List the exact files that would enter the archive:  
  `python environment/build_zenodo_package.py --list`
- Build the deterministic ZIP at a path outside the repository:  
  `python environment/build_zenodo_package.py --build /path/outside/repo/qbox-zenodo.zip`
- Verify the archive allowlist, the five exclusions, and the archive manifest:  
  `python environment/build_zenodo_package.py --verify /path/outside/repo/qbox-zenodo.zip`
- Show usage: `python environment/build_zenodo_package.py --help`

The builder fails closed when a required file is missing, a symlink is found, an excluded or unapproved file is found, a new file appears in a package directory without being added to the static allowlist, a checksum fails, or the output path is inside the source repository. Repeated builds produce byte-identical archives with fixed timestamps, sorted entries, and normalized permissions.

### Two checksum manifests

- `environment/checksums_sha256.txt` (repository-wide) verifies the complete GitHub repository, including the five third-party literature files. Keep it unchanged as a repository manifest. It cannot independently verify the reduced Zenodo archive.
- `ZENODO_PACKAGE_SHA256SUMS.txt` (archive-specific) is inside the ZIP at its root. It verifies only the files in the Zenodo archive. After extraction, run `sha256sum -c ZENODO_PACKAGE_SHA256SUMS.txt` from the extracted root.

## Pre-upload checks

- Do not treat package creation as publication: the builder only writes a local ZIP file.
- Declare both MIT and CC BY 4.0 in the Zenodo licenses and rights information, with the path-level scope.
- Build the archive with `environment/build_zenodo_package.py --build` to a path outside the repository, then run `--verify` on that archive and confirm `VERIFY_OK`.
- Verify that none of the five excluded third-party files (`literature/crossref_raw.json`, `literature/openalex_raw.json`, `literature/literature_matrix.csv`, `literature/references.bib`, `literature/openalex_verify.log`) is in the archive before upload.
- Keep excluded third-party literature material under its own provider terms; do not claim ownership of cited works or third-party metadata.
- Confirm the final version label and release date.
- Confirm the resource type.
- Confirm the author affiliation and any funding, or leave them blank.
- Confirm no DOI is claimed before assignment.
- Run the clean-clone release checks in `ZENODO_RELEASE_CHECKLIST.md`.
