# License Decision Brief

**Status:** APPROVED BY THE AUTHOR AND IMPLEMENTED (2026-12-28, branch `license-setup`, now merged into `main` at `b1b97ab9756c8f1fa2d0ba123cc6b9d9783c031a`). The mixed licensing configuration below is active. Root `LICENSE` (MIT, software paths only) and `LICENSE-CC-BY-4.0.md` (CC BY 4.0, research materials) are present. No official GitHub Release, `v1.0.0` tag, Zenodo record, or DOI exists; Zenodo publication remains pending and requires separate explicit authorization.

**Repository:** https://github.com/kswisse/quantum-bath-dressed-equilibrium  
**Author:** Nguyen Dinh Trong Khang  
**Date:** 2026-12-27 (decision brief); 2026-12-28 (approval recorded)

Public repository visibility is **not** a license. The licenses below are an explicit grant from the author. The software and the research materials use different licenses, and third-party material is excluded.

## 1. What is being licensed

The release contains several kinds of material that can be licensed separately:

1. **Software:** Python source in `src/`, `tests/`, `manuscript/build_manuscript.py`, `literature/*.py`, and `environment/*.py`.
2. **Manuscript:** `manuscript/research_paper.pdf` and `manuscript/research_paper.docx`, including text, tables, and compiled layout.
3. **Figures:** the seven PNG files in `figures/` and the figure-generation code.
4. **Numerical data and results:** `data/raw/`, `data/processed/`, `data/reference/`, `results/`, `provenance_matrix.csv`, and the literature metadata files.
5. **Documentation:** `README.md`, `REPRODUCIBILITY.md`, `SCIENTIFIC_LIMITATIONS.md`, `CHANGELOG.md`, `FINAL_QA_REPORT.md`, and the Zenodo files.

A coherent release can use different licenses for these categories. The author should confirm ownership of all files before applying any license.

## 2. Software license options

| Option | Attribution | Reuse and modification | Patent terms | Main obligations | Notes |
|---|---|---|---|---|---|
| **MIT License** | Must keep copyright and permission notice | Broad reuse, modification, redistribution, and commercial use allowed | No express patent grant | Include copyright and license text in copies | Short and simple; common for research code |
| **Apache License 2.0** | Must keep notices and state significant changes | Broad reuse, modification, redistribution, and commercial use allowed | Express patent grant with termination terms | Include license, retain notices, include `NOTICE` file if one exists, state changes | Longer text; useful when explicit patent protection matters |
| **BSD 3-Clause** | Must keep copyright notice and list of conditions | Broad reuse, modification, redistribution, and commercial use allowed | No express patent grant | Include copyright and license text; do not use author names for endorsement | Simple; includes a no-endorsement clause |

### Software comparison

- **MIT** is the simplest permissive choice. It permits reuse and modification, requires attribution, and has no express patent clause. It is a common default for small scientific code.
- **Apache 2.0** is also permissive but adds an express patent license, a patent-termination clause, and more detailed notice and change-statement requirements. It is a good fit if the author wants stronger patent language or if the work may later include contributions from multiple institutions.
- **BSD 3-Clause** is permissive and close to MIT, with an explicit no-endorsement clause. It has no express patent grant.

No software patent is known or claimed for this project. The choice is therefore mainly about simplicity versus explicit patent language.

## 3. Manuscript and research-data license options

| Option | Commercial reuse | Attribution | Modification | Suitability |
|---|---|---|---|---|
| **CC BY 4.0** | Allowed | Required; changes must be indicated | Allowed | Good for the manuscript, figures, and supporting documentation |
| **CC BY-NC 4.0** | Not allowed | Required | Allowed for noncommercial use | Restricts commercial reuse; can make data reuse and combined distribution awkward |
| **CC0 1.0** | Allowed | Not required | Allowed | Good for numerical datasets and metadata where maximum reuse is desired |

### Manuscript and data comparison

- **CC BY 4.0** gives broad reuse, including commercial and text-and-data-mining use, provided credit is given and changes are indicated. It fits the PDF/DOCX manuscript and the figures. It also covers database rights where applicable.
- **CC BY-NC 4.0** adds a noncommercial restriction. This can block use in commercial research, teaching, or industry, and it can conflict with the practical goal of open reproducibility. It is not recommended here unless the author specifically wants to prohibit commercial reuse.
- **CC0 1.0** is a public-domain-style dedication. It allows reuse without attribution. It is a strong choice for numerical datasets and metadata if the goal is maximum reuse and low friction. Scholarly credit should still be requested through a citation note, even though CC0 does not require it.
- **CC0 1.0 is not recommended for the manuscript itself** if the author wants to require attribution and preserve scholarly credit. CC BY 4.0 is a better fit for the paper.

## 4. Existing attribution and third-party obligations

- **Original Q-Box V1 application:** no `LICENSE`, `COPYING`, or `NOTICE` file was found in the original local Q-Box V1 project during this audit. The public release does not include that application. The new standalone solver in `src/simulation/standalone_solver.py` was written as a clean implementation of the documented equations and does not copy the parent solver source. The author should confirm ownership of the original Q-Box V1 code and any separate terms before reusing or publishing that application elsewhere.
- **Archived baseline data:** `data/reference/archived_baseline_summary.json` is the author's archived Q-Box V1 output. It is included unmodified with its hash in `data/reference/README.md`.
- **Python dependencies:** the release does not redistribute the dependencies. A clean install fetches them from PyPI under their own licenses:

| Package | Version | License metadata found in the tested environment | Obligation when redistributing |
|---|---:|---|---|
| numpy | 2.5.5 | `BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0` (bundled components) | Keep notices if redistributed |
| scipy | 1.18.1 | BSD-3-Clause; bundled OpenBLAS/LAPACK under BSD-3-Clause terms | Keep notices if redistributed |
| matplotlib | 3.11.2 | PSF-based license (Matplotlib license) | Keep notices if redistributed |
| pillow | 13.0.0 | MIT-CMU | Keep notices if redistributed |
| python-docx | 1.2.0 | MIT | Keep notices if redistributed |
| reportlab | 5.2.0 | BSD-style ReportLab license | Keep notices if redistributed |
| contourpy | 1.4.0 | BSD-3-Clause | Keep notices if redistributed |
| cycler | 0.12.1 | BSD-3-Clause | Keep notices if redistributed |
| fonttools | 4.69.1 | MIT | Keep notices if redistributed |
| kiwisolver | 1.5.1 | BSD-3-Clause | Keep notices if redistributed |
| lxml | 6.2.1 | BSD-3-Clause | Keep notices if redistributed |
| packaging | 26.4 | `Apache-2.0 OR BSD-2-Clause` | Keep notices if redistributed |
| pyparsing | 3.3.4 | MIT | Keep notices if redistributed |
| python-dateutil | 4.0.0 | BSD-3-Clause | Keep notices if redistributed |
| typing_extensions | 4.16.0 | PSF-2.0 | Keep notices if redistributed |
| tzdata | 2026.6 | Apache-2.0 | Keep notices if redistributed |
| charset-normalizer | 3.5.3 | MIT | Keep notices if redistributed |

The dependency licenses do not force the author's own code, manuscript, or data to use a particular license. If the author later publishes a bundled archive or container that includes dependency binaries, keep the dependency notices and license texts.

- **Figures:** all seven figures were generated from the author's result data with Matplotlib. No third-party images are included.
- **Literature metadata:** `literature/crossref_raw.json`, `openalex_raw.json`, `literature_matrix.csv`, and `references.bib` store bibliographic facts and metadata from Crossref/OpenAlex and the cited works. The cited papers remain under their own rights. The release does not redistribute their full texts.
- **Code and text generated for this project:** the author should confirm that all code and text are their own work. No third-party source code was copied into the standalone solver.

## 5. Approved configuration (implemented 2026-12-28)

The author approved the following mixed configuration. It replaces the earlier recommendation (which suggested CC0 1.0 for data).

1. **Software — MIT License (`LICENSE`):** applies only to `src/**/*.py`, `tests/**/*.py`, `environment/*.py`, `literature/*.py`, `manuscript/build_manuscript.py`, and `pyproject.toml`. The license text includes an explicit scope statement limited to these paths.
2. **Research materials — CC BY 4.0 (`LICENSE-CC-BY-4.0.md`):** applies to `manuscript/research_paper.pdf`, `manuscript/research_paper.docx`, `figures/`, `data/raw/`, `data/processed/`, `data/reference/`, `results/`, `provenance_matrix.csv`, original project and release documentation, environment metadata and dependency lock documentation, and repository configuration files. The file links to the official legal code: https://creativecommons.org/licenses/by/4.0/legalcode.
3. **Third-party bibliographic source material — excluded:** `literature/crossref_raw.json`, `literature/openalex_raw.json`, `literature/literature_matrix.csv`, `literature/references.bib`, and `literature/openalex_verify.log`. Crossref/OpenAlex provider terms and third-party rights remain unaffected. The project does not claim ownership of cited works or third-party metadata.
4. **Dependencies:** NumPy, SciPy, Matplotlib, python-docx, reportlab, pillow, and related packages keep their own licenses and notices. They are not relicensed.

Files created:

```text
LICENSE                         # MIT text, software paths only
LICENSE-CC-BY-4.0.md            # CC BY 4.0 scope for research materials
README.md                       # mixed-license scope map (section "Licensing")
```

The README licensing table is the authoritative path-level scope map. No single license is applied to all files. No `.zenodo.json` is added because it could incorrectly assign one license to the whole mixed-license repository; the eventual Zenodo record must declare both MIT and CC BY 4.0.

## 6. Author decision record

Approved by the author for this repository on 2026-12-28:

- [x] Ownership or permission confirmed for the code, text, figures, data, and metadata in this repository, except excluded third-party material.
- [x] Software license selected: **MIT License** (scope limited to the listed software paths).
- [x] Manuscript and figure license selected: **CC BY 4.0**.
- [x] Numerical data and result tables license selected: **CC BY 4.0**.
- [x] Documentation, environment metadata, and dependency lock documentation license selected: **CC BY 4.0**.
- [x] Third-party bibliographic source material explicitly excluded.
- [x] Authorized creation of `LICENSE`, `LICENSE-CC-BY-4.0.md`, and the README licensing table.

The repository licensing task is **complete**. Zenodo publication, DOI assignment, and any GitHub Release or tag remain **pending** and require separate explicit authorization.
