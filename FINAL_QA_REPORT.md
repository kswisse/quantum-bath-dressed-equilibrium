# Final Quality Assurance Report (Historical QA record, 2026-12-26)

**Package:** QBOX_QUANTUM_RESEARCH (Q-Box Research Release Candidate 1.0.0; historical QA for the 2026-12-26 content)
**Manuscript:** "Bath-Dressed Equilibrium Correlations in Finite Three-Site Harmonic Networks: A Convergence, Topology-Normalization, and Validation Audit"
**Author:** Nguyen Dinh Trong Khang
**QA date:** 26 December 2026
**Scope:** Final QA on the completed package. No new simulations were run. No original simulation data, original Q-Box source, original tests, or archived runs were modified. Only files inside `QBOX_QUANTUM_RESEARCH/` were changed. No upload or external transfer of project data was done during QA.

**Historical overall recommendation (2026-12-26; see Current repository status below): GO for a Zenodo release (with the residual limitations listed in Section 6).**

**Post-QA release-hardening note (2026-12-27):** This report is the historical QA record for the original 1.0.0 content. A later release-hardening revision replaced the external Q-Box solver dependency with a standalone solver, added the archived baseline summary to `data/reference/`, and updated checksums and documentation. The scientific findings, caveats (DOCX layout not visually inspected; plain-text equations), and GO recommendation are unchanged.

**Post-QA technical-audit note (2026-12-27):** A later technical audit corrected the independent symplectic eigenvalue extraction in `src/validation/independent_validation.py` (the old code selected eigenvalues by array position). The corrected full continuum chain spectrum is `[0.603707264498179, 0.638442209940823, 0.663922660105030]`; the triangle spectrum is `[0.601561307817795, 0.606364916106446, 0.663469325812716]`. The reported minimum symplectic eigenvalues used in the manuscript are unchanged (0.603707 chain, 0.601561 triangle), so no reported scientific conclusion changed. The audit also added fail-closed hardware-safety enforcement (128-mode cap before allocation, input validation before NumPy/SciPy import, worker self-timeout, one-worker lock, and the same preflight for independent validation). See `FINAL_TECHNICAL_AUDIT_REPORT.md` for the audit record.

**Current repository status (2026-12-30):** PR #1 and PR #2 are merged into `main` at commit `b1b97ab9756c8f1fa2d0ba123cc6b9d9783c031a`. The mixed MIT and CC BY 4.0 licensing configuration is present. No official GitHub Release, `v1.0.0` tag, Zenodo record, or DOI exists; the package remains a 1.0.0 release candidate. A later manuscript-corrections revision (2026-12-30) corrected the verified manuscript discrepancies D1-D10 and notation issues E1-E9, typeset equations as matplotlib mathtext images, removed duplicated embedded figure captions, added DOCX heading styles and a page-number field, and updated documentation, checksums, and the deterministic Zenodo archive. The historical statements above about plain-text equations and the 2026-12-26 GO recommendation describe the earlier content. For the manuscript-corrections revision, all 19 PDF pages were inspected (15 tables, 7 figures present; no clipping, overlap, broken glyphs, or blank pages). DOCX visual inspection remains **unverified**: LibreOffice is not installed, and a safe isolated Microsoft Word COM export of a temporary copy timed out after 90 s with no PDF output; the script-started Word process was terminated (no interactive Word session existed). DOCX structure (Heading 1/2 styles, footer PAGE field, 15 tables, 7 images, non-splitting/repeating table rows) was verified from the saved XML. Release status and DOCX visual verification status are recorded in `CHANGELOG.md` and in the manuscript-corrections QA report delivered to the author.

---

## 1. Visual inspection results

### Method
- The final PDF (`manuscript/research_paper.pdf`) was rendered page by page to PNG with `pypdfium2` (scale 1.7, A4, 595.3 x 841.9 pt). All **18 pages** of the final PDF were inspected as images.
- I inspected the full page images for equations, symbols, tables, figures, captions, page breaks, margins, references and font rendering.
- The DOCX was **not** visually rendered or viewed. It is built from the same content blocks as the PDF. Its layout in Word remains unverified by visual inspection.

### Result of the final PDF inspection
- No text clipping, no overlapping text, no missing figures, no blank pages, no broken glyphs. Default fonts (DejaVu Serif/Sans, with Greek letters) render correctly.
- All 15 tables and all 7 figures are present. Each figure has an (a)/(b) or A/B1/B2 panel layout that matches its caption. All 31 references appear in two-column-free hanging-indent format across pages 17-18.
- Page breaks are clean. Some pages have moderate blank space at the bottom (page 3, 6, 9, 12) because an unbreakable table/figure block moves to the next page. This is normal float behavior, not a defect.

### Visual and layout defects found and fixed during QA
1. **Figure captions 1, 3, 4, 5, 6 and 7 described an older left/right layout** that did not match the current (a)/(b) or A/B1/B2 panels. All six captions were rewritten to match the actual panels.
2. **Figure 5:** the legend overlapped the bars. The legend was moved to the top of each panel with headroom; the figure was regenerated from the existing results CSV. Figure 5 was re-rendered and re-inspected.
3. **Equivalent Figure 7 caption error:** it said both methods agree "at the 1e-11 level or better"; the actual largest residual at `n_b = 128` is 4.27e-11. The caption now says "below 5e-11".
4. **Table 9:** the kappa value wrapped mid-number ("0.2012 4"), and headers wrapped inside words ("Topolog y", "min sympl ectic"). Kappa is now printed as 4 decimals and column widths/header text were adjusted.
5. **Table 12:** the symmetric coupling value printed as "(0.0433, 0.0433, 0.04)" because the third component used 2 decimals. All three are now printed at 4 decimals: "(0.0433, 0.0433, 0.0433)".
6. **Equations:** three long equations wrapped mid-expression. They are now split at natural breaks into centered continuation lines (Hamiltonian, K_full definition, Q/P covariance, deltaC definition).
7. **Section 2:** a missing space rendered as "Yeo and Shim [16]derive". Fixed.
8. **Section 7.1:** a long file path stretched one justified line. The path was moved to the end of the paragraph.
9. **Table 7:** the header `lambda_min(K_full)` wrapped inside the parenthesis; changed to `lambda_min K_full`.
10. **Figure 5 and Figure 1/2/3/4/6/7** were regenerated from the existing results files by `src/analysis/analyze.py` (figure-only change; no new simulation, no raw data change).

### Remaining visual limitations
- Equations are plain-text ASCII notation (`K_sys`, `nu_{i,k}`, `^T`, `deltaC`) in a serif italic font, not typeset mathematics (no stacked fractions, subscripts or Greek typesetting). They are readable, but not publication-typeset math.
- Embedded figure titles duplicate the figure captions below the figures. This is cosmetic.
- The DOCX layout (page breaks, table widths, image placement) has not been viewed. Only the PDF was visually inspected.

---

## 2. Scientific validation results

### Physics audit (source and manuscript)
- **Hamiltonian:** `H = (1/2) p^T p + (1/2) q^T K_sys q + sum_{i,k} [p_{i,k}^2/2 + (1/2) nu_{i,k}^2 (x_{i,k} - (c_{i,k}/nu_{i,k}^2) q_i)^2]`.
  This is the Caldeira-Leggett coordinate-coupled form with unit masses. The original solver `qbox/solvers/gaussian_finite_bath.py` builds the matching stiffness matrix: bath diagonal `nu^2`, cross coupling `-c`, system counterterm `sum_k c^2/nu^2` on the system diagonal. The Schur complement with respect to the bath block equals `K_sys` exactly (checked numerically: residual <= 2.22e-16, minimum Schur eigenvalue 1.0 in all cases).
- **Ohmic spectral density and quadrature:** `J(nu) = eta nu exp(-nu/cutoff)`, cutoff 6, Gauss-Legendre on `[0, nu_max]` with `nu_max = 60`, and `c_k^2 = (2/pi) J(nu_k) nu_k w_k`. The analytic infinite-cutoff counterterm is `(2/pi) eta cutoff`. The finite `nu_max` residual counterterm difference is 4.54e-5 (constant across `n_b`), consistent with the omitted Gaussian tail `exp(-60/6)`.
- **Covariance:** `Q = (1/2) K^{-1/2} coth(beta K^{1/2}/2)`, `P = (1/2) K^{1/2} coth(beta K^{1/2}/2)`, with `K` the full stiffness matrix. Correct for `H = p^2/2 + q^T K q/2` with unit masses and `hbar = 1`.
- **Symplectic convention:** `nu_j = sqrt(eig(Q^{1/2} P Q^{1/2}))`. With `hbar = k_B = 1` the uncertainty bound is `nu_j >= 1/2`; all reported minima are near 0.60 or above, and the code checks `>= 0.5 - 1e-8`. The minimum system symplectic eigenvalue is 0.603707 (chain) and 0.601561 (triangle) at `n_b = 96`; the full-stiffness minimum eigenvalue is a quadrature property (`lambda_min(K_full) = nu_1^2 ~ n_b^-4`), not a stability indicator.
- **Observable `deltaC`:** now defined explicitly in Section 4.2 as `C - C_bare` with `C = (1/2)(omega_0 Q + P/omega_0) - (1/2) I`, where `(Q, P)` are the system block of the bath-dressed covariance and `(Q_0, P_0)` are the bare-system covariance at the same beta. QA found that the previous equation omitted the `(1/2) I` term and the explicit definition; corrected in the manuscript.
- **Zero-coupling limit:** `eta = (0, 0, 0)` gives `max|deltaC| = 0.0`, `Q` and `P` equal the bare values (independent validation JSON). Passed.
- **High-temperature check:** the checked quantity is `C - C_classical` (deviation from the classical limit), not the bath-induced shift. The text and Table 15 now label it correctly. Relative error of the leading `(beta/24)(omega_0 I + A_0/omega_0)` expansion is 1.45e-5 (chain) and 1.69e-5 (triangle) at `beta = 0.001`.
- **Fock benchmark:** the code diagonalizes two coupled oscillators with **no bath** (dimension 64, `N = 8`). The Section 5.3 bullet previously said "coupled to a common finite bath"; that was incorrect and is corrected. Limits Section 9 and SCIENTIFIC_LIMITATIONS.md already described it correctly.
- **Claims check:** the manuscript states explicitly that it is not a Redfield/Lindblad time-evolution method, not a continuum-bath solver, and uses no laboratory data. No claim of continuum-bath convergence beyond the finite-discretized model plus a numerical continuum benchmark was found. `min_full_stiffness_eigenvalue` is correctly identified as the squared lowest quadrature frequency, not a system stability measure.

### Numerical re-verification (no new simulations)
- All 36 raw case JSON files were re-read: 36/36 `all_checks_passed = True`, all 11 checks pass in every case (396/396 checks), all `status = ok`, all return code 0.
- `results/sensitivity_analysis.csv` (32 rows) matches raw case observables exactly (0 mismatches); `results/convergence.csv` (10 rows) matches raw case observables exactly (0 mismatches).
- `results/independent_validation_summary.csv` (8 rows) matches `data/processed/independent_validation.json`.
- `results/baseline_reproduction.json`: 12/12 comparisons pass with `max_abs_diff = 0.0`; the archived original summary file is unmodified (mtime 2026-12-26 00:34).
- Key values independently recalculated: 96 to 128 relative changes (chain max shift 1.3324e-10, triangle max shift 1.7172e-9, chain deltaC_13 1.4925e-7, Frobenius below 1e-10 for both, symplectic below 5e-13); n_b = 128 vs continuum 4.2716e-11 (chain) and 4.2680e-11 (triangle); Gauss-Laguerre n_b = 128 vs continuum 3.242e-11 and 3.591e-11; topology percentages -0.6723% / -0.9834% / 57.72x (A), -32.1165% / -0.2808% (B1), -24.6939% / -0.5011% (B2); weak scaling 2.23% (s = 0.25 to 2) and 1.11% (s = 0.125 to 1 in the independent check).
- Several numerical/wording inconsistencies found during QA were corrected in the manuscript and supporting docs. The most important were: the `deltaC` definition, the Fock benchmark description, the high-temperature label, the convergence-limit statement (which had claimed 1e-9/1e-10 for all observables although the small chain `deltaC_13` changes at 1.5e-7 relative), the symplectic topology difference (1.8% to 2.7%, not 2% to 3%), the weak-scaling range, and the README/SCIENTIFIC_LIMITATIONS symplectic difference (2.0e-8, not 2.1e-11).

---

## 3. Data provenance results

- A complete provenance matrix is in `provenance_matrix.csv` (42 rows: 15 tables, 7 figures, 20 quantitative claims). Every row maps the manuscript item to its source file, exact CSV/JSON fields or formula, and the independent recheck result.
- Summary of trace:
  - **Tables 1-15:** Table 1 from `literature/literature_matrix.csv`; Tables 2-5 from raw specs/`data/raw/case_index.json`/results CSVs; Tables 6-13 from `results/*.csv` and `data/processed/*.csv`; Tables 14-15 from `results/independent_validation_summary.csv` and `data/processed/independent_validation.json`.
  - **Figures 1-7:** generated by `src/analysis/analyze.py` from `results/convergence.csv`, `results/topology_comparison.csv`, `results/sensitivity_analysis.csv` and `data/processed/independent_validation.json`.
  - **Every displayed quantitative claim** in the Abstract, Results, Discussion and Conclusion traces to one of these files or to a stated analytical formula.
- Rounding: values are printed with 2 to 6 significant figures using the `sci()` helper or fixed-decimal formats. Recalculations agree with displayed values at the printed precision. No rounding mismatch was found.
- No numerical claim without verifiable provenance was found after the QA corrections.

---

## 4. Reference verification results

- All 31 references were checked against the stored Crossref and OpenAlex metadata in `literature/crossref_raw.json` and `literature/openalex_raw.json`, and **live against the Crossref REST API on 26 December 2026**: **31/31 DOI lookups succeeded** and matched on title, year, volume and pages/article number. Author lists were compared with stored Crossref/OpenAlex records.
- `literature/references.bib` contains 31 entries and 31 DOIs; all `ref_id` values in `literature_matrix.csv` are present in the BibTeX file.
- One title punctuation mismatch was fixed: Henkel (2021) now uses the exact published title "Heat Transfer and Entanglement-Non-Equilibrium Correlation Spectra of Two Quantum Oscillators" in both the matrix and the BibTeX file. The reference list in the manuscript was rebuilt from the corrected CSV.
- One OpenAlex title-query log line (DOI 10.1103/PhysRevLett.89.207901, a three-qubit paper) is a false-positive query hit that is not used in the matrix or reference list. No reference in the package points to it.
- No invented reference was added. The reference list contains standard primary literature from 1963 to 2025.

---

## 5. Novelty assessment

### Closest prior work
**J. Yeo and H. Shim, "Structure of quantum mean force Gibbs states for coupled harmonic systems", Physical Review E 111, 024116 (2025), DOI 10.1103/PhysRevE.111.024116** (arXiv:2412.02074).

The abstract and publication record were re-checked. Yeo and Shim derive the exact mean-force Gibbs state for a coupled system of quantum harmonic oscillators in contact with multiple thermal baths at the same temperature. They use a path-integral method, develop a nonperturbative covariance calculation, identify a boundary-localized (skin-effect-like) exponential decay of bath-induced correlations, and examine the ultrastrong-coupling limit.

### Direct comparison with the present study

| Aspect | Yeo & Shim (2025) | Present study |
|---|---|---|
| Model | Coupled harmonic oscillators with multiple baths at the same temperature | Three-site chain or triangle of unit-mass harmonic oscillators, each site coupled to its own independent finite-discretized Ohmic bath |
| Method | Exact path-integral mean-force Gibbs state; nonperturbative covariance method | Finite-bath Gaussian equilibrium covariance from the full stiffness matrix with Gauss-Legendre discretization; audit of quadrature convergence; independent continuum Matsubara benchmark, Gauss-Laguerre discretization, and Fock check |
| Observables | Mean-force Gibbs-state covariances, spatial decay/skin effect, ultrastrong-coupling behavior | Bath-induced covariance shift `deltaC`, its pair entries, maximum and Frobenius norm; convergence with `n_b`; coupling-budget normalization; temperature, asymmetry and coupling-strength scans |
| Contribution | Analytic/nonperturbative structure of the equilibrium state and its spatial decay | Quantitative finite-bath convergence benchmark, fair chain-vs-triangle topology normalization, corrected stability diagnostic, and a deterministic reproducible package |
| What is shared | Gaussian equilibrium state of harmonic oscillators with multiple same-temperature baths | Same broad physical setting and Gaussian covariance framework |
| What is new here | — | Numerical audit and reproducible convergence/normalization benchmark; no new physical mechanism claimed |

Related work on finite-bath mean-force descriptions (Du, Wang and Ma 2025, Phys. Rev. E 111, 024139) is also acknowledged; the present work is a numerical convergence and normalization audit of a finite-site model, not a new analytic formulation.

### Assessment of claims
- The manuscript explicitly states: "The work does not claim a new physical mechanism", "The qualitative existence of bath-mediated equilibrium correlations is not new", and "what is new here is the quantitative convergence and normalization audit". These are supported by the package: the convergence scan, normalization protocols and independent checks are all present and reproducible.
- No unsupported priority claim ("first", "novel mechanism", "new effect") was found in the final manuscript text.
- Recommended wording (already adopted): keep the contribution framed as a **quantitative benchmark, normalization audit, corrected diagnostic, and reproducible pipeline** in a finite-discretized Gaussian equilibrium model; do not claim discovery of bath-induced correlations or of a topology effect beyond the tested parameter range.
- Literature coverage is limited to the 31 works audited; the novelty position does not exclude other related literature.

---

## 6. Remaining limitations

1. **Manuscript layout:** DOCX was not visually inspected (only the PDF was rendered and viewed). Equations are plain-text ASCII notation, not typeset mathematics. Some pages have moderate bottom whitespace due to unbreakable table/figure blocks.
2. **Model scope:** finite-discretized Gaussian equilibrium Caldeira-Leggett model with three sites and three independent Ohmic baths; one bare frequency (`omega_0 = 1`), one cutoff (6), one `nu_max` (60); no anharmonicity, non-Markovian dynamics, transport, or steady states; not a Redfield/Lindblad or continuum-bath solver.
3. **Finite-cutoff counterterm:** residual quadrature difference 4.54e-5 from the finite `nu_max = 60` Gaussian tail; constant across `n_b` and does not affect convergence or topology comparisons.
4. **Convergence granularity:** the small chain endpoint pair `deltaC_13` (~1.5e-6) converges more slowly in relative terms (1.49e-7 between `n_b = 96` and 128; absolute 2.2e-13). Convergence statements are now stated separately for the maximum shift, for the other off-diagonal entries, and for this pair.
5. **Temperature scan:** five points only; the peak near `beta = 4` is a grid feature.
6. **Fock benchmark:** two coupled oscillators with no bath, truncated at `N = 8` per mode; it checks covariance conventions, not finite-bath or three-site Fock physics.
7. **Independent continuum benchmark:** uses a finite Matsubara sum (200 direct terms plus analytic tails), giving a method error floor of order 1e-10 absolute in `deltaC`; Gauss-Laguerre uses the same Hamiltonian with different nodes but is not a different physical model.
8. **Evidence base:** all results are numerical on one Windows 11 machine under the stated safety limits; no laboratory data; literature audit checked bibliographic metadata, not the full text of every reference.
9. **Release status:** no Zenodo upload has been performed. Post-QA publication preparation sanitized one local absolute path in `environment/environment_info.json`, added peer-review and repository-dependency notes to `README.md` and `REPRODUCIBILITY.md`, and regenerated checksums. No simulation data, results, figures, manuscript, or QA conclusions were changed. Checksums and tests were re-run after the final edits.

---

## 7. GO / NO-GO recommendation

**GO for Zenodo release.**

Basis:
- Visual inspection of all 18 final PDF pages is complete; no clipping, overlap, unreadable labels or missing figures remain. Layout defects found in QA were fixed and the rebuilt pages were re-inspected.
- All numerical values in the manuscript trace to source files and were independently recalculated; rounding and significant figures are consistent.
- Physics, units, conventions, zero-coupling limit, symplectic bound and finite-bath limitations were checked; wording errors were corrected.
- All 31 references resolve in live Crossref and match metadata; one title punctuation issue was fixed.
- Novelty is framed honestly against the closest prior work (Yeo & Shim 2025) and no unsupported novelty claim remains.
- Package tests pass, and SHA-256 checksums are regenerated and verified after the final edits (see `environment/checksums_sha256.txt`).

Condition for the release manager: if a publisher requires typeset equations or a visually checked DOCX, do one final Word/LaTeX layout pass; this is cosmetic and does not change the scientific content.
