# FINAL TECHNICAL AUDIT REPORT — RELEASE-HARDENING PR #1 (HISTORICAL RECORD, 2026-12-27)

**Date:** 2026-12-27  
**Repository:** https://github.com/kswisse/quantum-bath-dressed-equilibrium  
**Branch:** `release-hardening` (historical)  
**Pull request:** #1 → `main` (historical status on 2026-12-27: open; now merged — see Current repository status)  
**Previous HEAD:** `cf56c56478f7c9e7ed8d5b4a27d3627458098659`  
**Final tested commit SHA (cross-process hardening):** `72f02d62c0cd410695699480b6c6532ba3c0459c` (fresh public-clone acceptance tested; see Section 9).  
**Verified platform:** Windows 11 64-bit, Python 3.12.10. POSIX is implemented but untested.

## Current repository status (2026-12-30)

- PR #1 (`release-hardening`) and PR #2 (`license-setup`) are **merged** into `main`. The current `main` merge commit is `b1b97ab9756c8f1fa2d0ba123cc6b9d9783c031a`.
- The mixed licensing configuration is present and active (MIT for the listed software paths; CC BY 4.0 for research materials; third-party literature files excluded).
- No official GitHub Release, `v1.0.0` tag, Zenodo record, or DOI is confirmed. The package is a 1.0.0 release candidate.
- All "OPEN", "not merged", and "pending review/approval" statements below are historical statements from 2026-12-27/28 and are superseded by this current-status section.
- A later manuscript-corrections revision (2026-12-30) corrected the manuscript findings, typeset equations with matplotlib mathtext, removed duplicated figure captions, and updated the manuscript and documentation. See `CHANGELOG.md` and `FINAL_QA_REPORT.md` for the current manuscript QA status.

At the time of this historical record (2026-12-27), no merge had been performed. No Zenodo upload, DOI, or release/tag was created in the release-hardening work. Repository licensing was applied later in commit `affae2771b5aea3ea17467b0337cfbfb90d5d355` on branch `license-setup` (PR #2, later merged into `main`); see Section 11.

---

## 1. Defects found and corrected

### 1.1 Earlier technical audit (commit `cf56c56`)

1. **Wrong symplectic eigenvalue extraction in independent validation.** `src/validation/independent_validation.py` selected eigenvalues of `i Ω Σ` by array position. For the chain, this returned a duplicate `0.663922660...` and missed the true middle eigenvalue `0.638442209...`.
2. **No spectrum validation.** The old routine did not check imaginary residuals or the number of positive/negative eigenvalues.
3. **Unsafe specification handling before numerical import.** `bath_modes` was not validated for type or cap before importing NumPy/SciPy.
4. **No solver-side 128-mode cap.**
5. **Timeout depended only on the caller.**
6. **Independent validation had no safety preflight before NumPy/SciPy import.**
7. **No explicit one-worker guard in the orchestrator.**
8. **Documentation drift** between historical clone commits and current verification.

### 1.2 Final safety hardening (this revision)

9. **In-process lock only.** The one-worker guard was a `threading.Lock` in `run_experiments.py`. A `threading.Lock` only coordinates threads inside one Python process. Two independent Python processes (two orchestrators, direct worker launches, or a worker plus independent validation) could run numerical jobs at the same time. This was the remaining cross-process concurrency vulnerability.

---

## 2. Corrected process-wide lock design

Implemented in `src/simulation/resource_guard.py` with the Python standard library only:

- `ProcessLockBusy(RuntimeError)`: raised when another process owns the lock.
- `ProcessLock`: non-blocking exclusive lock on one byte of a repository-local lock file.
- `acquire_process_lock()`: convenience function that raises `ProcessLockBusy` on contention.
- `RUNTIME_DIR = <repo>/.runtime`, `PROCESS_LOCK_PATH = <repo>/.runtime/numerical_job.lock`.
- `PROCESS_LOCK_BUSY_EXIT_CODE = 7`.

Platform-specific implementation:

| Platform | Mechanism | Behavior |
|---|---|---|
| Windows (`os.name == "nt"`) | `msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)` on byte 0 | Exclusive byte-range lock; immediate `OSError` if locked; unlock with `LK_UNLCK`. **Tested on Windows 11.** |
| POSIX (other) | `fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)` | Exclusive advisory lock; `BlockingIOError`/`EACCES`/`EAGAIN` becomes `ProcessLockBusy`; unlock with `LOCK_UN`. **Implemented but not tested.** |

Required properties and how they are met:

1. Windows uses `msvcrt`; POSIX uses `fcntl.flock`.
2. Acquisition is non-blocking (`LK_NBLCK`, `LOCK_NB`).
3. A second owner is refused immediately with a clear `REFUSED:` message and exit code 7.
4. The open file handle stays open for the whole numerical job.
5. The OS lock is released in a `finally` block on normal and exceptional exits.
6. Process termination or a crash releases the OS lock automatically (tested with a killed process).
7. The lock file is never deleted, to avoid delete/recreate races.
8. The lock lives under the repository-local, git-ignored `.runtime/` directory. `.runtime/` was added to `.gitignore`.

### 2.1 Entry-point integration

- **Worker (`src/simulation/worker_case.py`):** acquires the shared lock in `main()` before reading the specification, input validation, priority/RAM checks, or NumPy/SciPy import. On `ProcessLockBusy` it prints `REFUSED: ...` and returns exit code 7 without importing NumPy/SciPy, without allocating matrices, and without starting numerical work. The lock is released in an outer `finally`. Worker safety metadata records the lock mechanism and file.
- **Independent validation (`src/validation/independent_validation.py`):** when executed as a script (`__name__ == "__main__"`), it acquires the same lock before `_safety_preflight()` and before NumPy/SciPy import. It holds the lock through all calculations and JSON writing, releasing it in `main()`'s `finally` just before process exit. On contention it exits 7 without calculations.
- **Orchestrator (`src/simulation/run_experiments.py`):** keeps sequential execution and the 60 s subprocess timeout. The `threading.Lock` remains only as an **in-process thread guard**. Cross-process exclusion is enforced inside each worker subprocess by the OS lock, so two orchestrator processes cannot run workers simultaneously (the second worker is refused). The parent does not take the OS lock, so there is no parent/child deadlock.

**Explicit distinction:** in-process thread synchronization = `threading.Lock` in the orchestrator (one process, multiple threads). Cross-process exclusive locking = `ProcessLock` OS file lock shared by all worker and validation processes.

---

## 3. Earlier numerical correction and effect on conclusions

### Continuum chain spectrum

Old (position-based selection): `[0.6037072644981791, 0.6639226601050305, 0.6639226601050312]`

Corrected (by-value extraction, cross-checked against `sqrt(Q) P sqrt(Q)`): `[0.6037072644981792, 0.638442209940823, 0.6639226601050312]`

### Continuum triangle spectrum

Old: `[0.6015613078177949, 0.6063649161064457, 0.6634693258127164]`

Corrected: `[0.6015613078177949, 0.6063649161064453, 0.6634693258127158]`

**No reported scientific conclusion changed.** The reported minimum symplectic eigenvalues (`0.603707...` chain, `0.601561...` triangle) are unchanged. No raw case, result CSV, figure, or baseline value changed. The baseline test still matches all 12 archived 32-mode observables with `max_abs_diff = 0.0`.

---

## 4. Hardware-safety verification

| Requirement | Enforcement and verification |
|---|---|
| CPU only / GPU off | `CUDA_VISIBLE_DEVICES=""` set before NumPy import; worker safety metadata records `gpu_used = False` |
| Max 2 numerical threads | Six thread environment variables set to `"2"` before NumPy/SciPy import; test captures values at import time |
| Below-normal priority | Applied in worker and independent validation before numerical imports; refusal exit 4 when lowering fails |
| >= 8 GiB available RAM | Checked before computation in worker, orchestrator, and independent validation; refusal exit 5 at 4 GiB |
| Max 128 bath modes per reservoir | `MAX_BATH_MODES_PER_RESERVOIR = 128`; enforced in worker and solver before matrix allocation |
| One numerical job at a time | In-process `threading.Lock` in orchestrator **and** non-blocking cross-process OS lock shared by worker and validation; exit 7 on contention |
| 60 s subprocess timeout | Orchestrator `subprocess.run(..., timeout=60)` retained |
| 60 s worker self-timeout | `_start_watchdog(60)` uses `os._exit(124)`; bounded subprocess test passes |
| No admin/system changes | No system, registry, driver, BIOS, or global package changes |
| Independent validation preflight | Priority, RAM, safe environment, 60 s watchdog, and the shared OS lock applied before NumPy/SciPy import |
| Invalid inputs refused before allocation | Non-integer, boolean, out-of-range, and non-finite inputs rejected; test proves 129 rejection occurs before `np.zeros` |

Current guarded run preflight observed `20.89 GiB` available RAM for tests and `20.91 GiB` for independent validation, two threads, CUDA disabled, below-normal priority, and a free process lock.

---

## 5. Cross-process lock test results (Windows 11)

New bounded tests use small standard-library-only helper processes (20 s self-timer, no numerical libraries, no large allocations). All pass:

| Test | Result |
|---|---|
| Process A holds lock; Process B attempts acquire and is refused immediately (`BUSY`, < 5 s) | Pass |
| Process A exits normally; another process acquires (`ACQUIRED`) | Pass |
| Process A is killed (abnormal exit); another process acquires (`ACQUIRED`) | Pass |
| Lock file remains present and unlocked after normal termination | Pass |
| Direct worker invocation refused when another process holds lock: exit 7, `REFUSED`, no output file, no NumPy/SciPy import | Pass |
| Independent validation invocation refused when another process holds lock: exit 7, `REFUSED`, no validation written, no NumPy/SciPy import | Pass |
| Existing same-process orchestrator concurrency test still passes | Pass |

Refusal before NumPy/SciPy import is enforced in the tests by an import guard in the helper process that raises if `numpy` or `scipy` is imported.

---

## 6. Verification results

- **Package tests:** `25/25` passed (`OK`, runtime `1.918 s`) under the guarded safety runner.
- **Independent validation:** completed in `0.75 s`, exit 0; corrected spectra written; only `created_utc` and `runtime_seconds` change on rerun.
- **Baseline reproduction:** part of the test suite; `max_abs_diff = 0.0`, 12/12 observables.
- **Checksums:** regenerated after all edits and verified with `sha256sum -c environment/checksums_sha256.txt --quiet` → `CHECKSUMS_OK`.
- **Full 36-case production grid:** not rerun, per instruction. Raw case files, specs, logs, result tables, and figures are unchanged.
- **DOCX/PDF manuscript:** not rebuilt in this revision; no manuscript text was changed and the prior inspection caveat remains.

---

## 7. Remaining limitations

- **Platform coverage:** the cross-process lock and all safety tests were executed on Windows 11 only. The POSIX `fcntl.flock` branch is implemented but has not been run on Linux or macOS.
- **Lock scope:** the OS lock prevents concurrent execution through the package entry points (`worker_case.py`, `independent_validation.py`). It cannot stop code that deliberately bypasses these entry points or code that does not use the package. It does not limit unrelated programs on the computer.
- **Advisory POSIX locks:** `fcntl.flock` is advisory and coordinates only processes that take the same lock. No claim is made that it constrains other software.
- **No zero-hardware-risk claim:** the enforced safeguards are the listed preflights, caps, timeouts, and the exclusive lock. They reduce risk; they do not eliminate all hardware or operating-system risk.
- **License:** no license file was chosen or added in the release-hardening revision. The later `license-setup` change (commit `affae2771b5aea3ea17467b0337cfbfb90d5d355`, PR #2) applies MIT to the listed software paths and CC BY 4.0 to the research materials; third-party literature files remain excluded. See Section 11.
- **No Zenodo upload / DOI / release / tag:** at the historical date of this record (2026-12-27), these awaited review/approval of PR #2 and explicit upload authorization. PR #2 is now merged; publication still requires separate explicit authorization and release-candidate QA.
- **Scientific scope unchanged:** finite-discretized Gaussian equilibrium Caldeira-Leggett audit only; not continuum-bath, Redfield/Lindblad, laboratory, or quantum-hardware work. Peer review has not occurred. At the historical date of this record the DOCX layout was visually unverified and equations were plain-text notation; a later manuscript-corrections revision (2026-12-30) typeset the equations. The DOCX visual status for the current manuscript is recorded in the current `FINAL_QA_REPORT.md`/`CHANGELOG.md` notes.

---

## 8. Files changed in the cross-process hardening commit

| File | Change |
|---|---|
| `src/simulation/resource_guard.py` | Added `ProcessLock`, `ProcessLockBusy`, `acquire_process_lock`, lock path constants, lock-busy exit code |
| `src/simulation/worker_case.py` | Acquires shared lock first; exit 7 on contention; releases in `finally`; records lock metadata |
| `src/validation/independent_validation.py` | Acquires same lock before preflight/imports; holds until JSON written; releases at exit; exit 7 on contention |
| `src/simulation/run_experiments.py` | Clarified that `threading.Lock` is in-process only; cross-process lock is in the worker |
| `.gitignore` | Added `.runtime/` |
| `tests/test_research_package.py` | Added 5 bounded cross-process lock tests; total 20 → 25 |
| `FINAL_TECHNICAL_AUDIT_REPORT.md` | Added to repository with this record |
| `README.md`, `REPRODUCIBILITY.md`, `SCIENTIFIC_LIMITATIONS.md`, `ZENODO_RELEASE_CHECKLIST.md`, `ZENODO_METADATA_DRAFT.md`, `CHANGELOG.md` | Document the lock, tests, and limitations |
| `environment/collect_environment.py`, `environment/environment_info.json` | Note updated to include the cross-process lock |
| `data/processed/independent_validation.json` | Regenerated timestamp/runtime; numerical arrays unchanged |
| `environment/checksums_sha256.txt` | Regenerated after edits |

---

## 9. Final tested commit

```text
Cross-process hardening commit (fresh public-clone acceptance tested):
  72f02d62c0cd410695699480b6c6532ba3c0459c
Previous audit commit:
  cf56c56478f7c9e7ed8d5b4a27d3627458098659
```

### Fresh public-clone acceptance test at `72f02d6`

- Cloned the public `release-hardening` branch of https://github.com/kswisse/quantum-bath-dressed-equilibrium into a fresh temporary directory. No parent Q-Box directory exists in that location; the clone directory is the only child of the temporary directory.
- Created a new repository-local `.venv` and installed only from `environment/requirements-lock.txt` (pip install succeeded; no global install).
- Guarded preflight observed `20.19 GiB` available RAM, two threads, GPU disabled, below-normal priority, and a free process lock.
- **Package tests:** `25/25` passed (`OK`, runtime `1.600 s`), including the 32-mode baseline reproduction (`max_abs_diff = 0.0`, 12/12) and all cross-process lock tests.
- **Independent validation:** exit 0, runtime `0.75 s`; the only changes to `data/processed/independent_validation.json` were `created_utc` and `runtime_seconds`; numerical arrays were identical.
- **Checksums:** `CHECKSUMS_OK` before validation (165 entries) and `CHECKSUMS_OK` again after restoring the regenerated JSON.
- **Process lock file:** `.runtime/numerical_job.lock` exists after tests and is ignored by Git (`git status` clean).
- A documentation-only follow-up commit on top of `72f02d6` records this result and updates checksums; code and tests are unchanged from `72f02d6`.

**Historical status (2026-12-27):** branch `release-hardening` was pushed to origin and PR #1 was open and unmerged at that date. PR #1 and PR #2 are now merged into `main` at `b1b97ab9756c8f1fa2d0ba123cc6b9d9783c031a`.

---

## 10. GO / NO-GO recommendation for merging PR #1 (historical, 2026-12-27)

**Historical GO/NO-GO (2026-12-27; superseded by Current repository status):** at that date, this record recommended GO for merging PR #1 from a technical standpoint, provided the pushed commit passes the fresh public-clone acceptance test recorded in the PR description. The numerical-validation defect is fixed, all required hardware-safety limits are enforced and tested, multiple independent processes cannot execute package numerical jobs concurrently, worker and independent validation share the same process-wide lock, documentation is consistent, checksums verify, and no reported scientific conclusion changed.

**Historical NO-GO for Zenodo publication at that date.** Repository licensing was completed on the `license-setup` branch (PR #2, now merged), but explicit upload authorization is still required. The Zenodo record must declare both MIT and CC BY 4.0. No Zenodo upload, DOI, GitHub Release, or `v1.0.0` tag exists as of 2026-12-30.

---

## 11. Licensing configuration (historical follow-up, branch `license-setup`, now merged)

**Licensing commit:** `affae2771b5aea3ea17467b0337cfbfb90d5d355` ("Apply author-approved mixed licensing configuration")

- Added root `LICENSE` with the complete MIT License and explicit scope limited to `src/**/*.py`, `tests/**/*.py`, `environment/*.py`, `literature/*.py`, `manuscript/build_manuscript.py`, and `pyproject.toml`.
- Added `LICENSE-CC-BY-4.0.md` for `manuscript/research_paper.pdf`, `manuscript/research_paper.docx`, `figures/`, `data/raw/`, `data/processed/`, `data/reference/`, `results/`, `provenance_matrix.csv`, project and release documentation, environment metadata and dependency lock documentation, and repository configuration. It links to https://creativecommons.org/licenses/by/4.0/legalcode.
- Excluded third-party bibliographic material: `literature/crossref_raw.json`, `literature/openalex_raw.json`, `literature/literature_matrix.csv`, `literature/references.bib`, and `literature/openalex_verify.log`. Provider terms and third-party rights remain unaffected; no ownership of cited works or third-party metadata is claimed.
- Third-party dependencies keep their own licenses and notices; no dependency was relicensed.
- Updated `README.md` (mixed-license scope map), `LICENSE_DECISION_BRIEF.md` (approved configuration record), `ZENODO_METADATA_DRAFT.md` and `ZENODO_RELEASE_CHECKLIST.md` (both licenses required for the Zenodo record; publication still pending), `CHANGELOG.md`, and the `pyproject.toml` license comment.
- No `.zenodo.json` was added. No numerical simulation was rerun. Scientific data, figures, and manuscripts were not modified. Checksums were regenerated and verified.
- **Historical status (2026-12-28):** PR #2 (`license-setup` → `main`) was open and unmerged at that date. PR #2 is now merged into `main` at `b1b97ab9756c8f1fa2d0ba123cc6b9d9783c031a`. Zenodo publication, DOI assignment, and any GitHub Release or tag remain pending as of 2026-12-30.
