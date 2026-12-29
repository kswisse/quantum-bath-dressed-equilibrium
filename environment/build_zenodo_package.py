"""Build and verify the deterministic allowlist-based Zenodo release ZIP.

This tool is part of the MIT-licensed software in this repository. It only
reads source repository files. It writes the archive to a user-specified path
outside the source repository. It does not upload anything to Zenodo and does
not publish a release.

The package manifest ``ZENODO_PACKAGE_SHA256SUMS.txt`` describes only the
files inside the generated ZIP. It is separate from the repository-wide
manifest ``environment/checksums_sha256.txt``, which describes the complete
GitHub repository.

The package uses a strict, static file-level allowlist. A new file in a package
directory is not included automatically; it causes the build to fail until it
is reviewed and added to the allowlist.

The packaging-tool implementation (this file) and its tests
(``tests/test_zenodo_package.py``) stay in GitHub only. They are release
engineering utilities, not part of the research archive.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import stat
import sys
import zipfile
from pathlib import Path, PurePosixPath

REPO_ROOT = Path(__file__).resolve().parents[1]

MANIFEST_NAME = "ZENODO_PACKAGE_SHA256SUMS.txt"
FIXED_ZIP_DATETIME = (2026, 12, 26, 0, 0, 0)
FILE_MODE = stat.S_IFREG | 0o644

# Static file-level allowlist (163 files). The source of truth is
# ZENODO_METADATA_DRAFT.md. Do not generate this list from the filesystem.
ALLOWED_FILES = (
    # Repository root: configuration, documentation, licensing, metadata
    ".gitattributes",
    ".gitignore",
    "CHANGELOG.md",
    "FINAL_QA_REPORT.md",
    "FINAL_TECHNICAL_AUDIT_REPORT.md",
    "LICENSE",
    "LICENSE-CC-BY-4.0.md",
    "LICENSE_DECISION_BRIEF.md",
    "README.md",
    "REPRODUCIBILITY.md",
    "SCIENTIFIC_LIMITATIONS.md",
    "ZENODO_METADATA_DRAFT.md",
    "ZENODO_RELEASE_CHECKLIST.md",
    "provenance_matrix.csv",
    "pyproject.toml",
    # Processed data
    "data/processed/convergence_relative_differences.csv",
    "data/processed/independent_validation.json",
    "data/processed/topology_relative_differences.csv",
    # Raw data: case index
    "data/raw/case_index.json",
    # Raw data: cases
    "data/raw/cases/.keep",
    "data/raw/cases/asym_strong_chain.json",
    "data/raw/cases/asym_strong_triangle.json",
    "data/raw/cases/asym_symmetric_chain.json",
    "data/raw/cases/asym_symmetric_triangle.json",
    "data/raw/cases/conv_chain_n128.json",
    "data/raw/cases/conv_chain_n16.json",
    "data/raw/cases/conv_chain_n32.json",
    "data/raw/cases/conv_chain_n64.json",
    "data/raw/cases/conv_chain_n96.json",
    "data/raw/cases/conv_triangle_n128.json",
    "data/raw/cases/conv_triangle_n16.json",
    "data/raw/cases/conv_triangle_n32.json",
    "data/raw/cases/conv_triangle_n64.json",
    "data/raw/cases/conv_triangle_n96.json",
    "data/raw/cases/coup_chain_s0.25.json",
    "data/raw/cases/coup_chain_s0.5.json",
    "data/raw/cases/coup_chain_s0.json",
    "data/raw/cases/coup_chain_s2.json",
    "data/raw/cases/coup_robust_chain_n64_s0.5.json",
    "data/raw/cases/coup_robust_chain_n64_s2.json",
    "data/raw/cases/coup_robust_triangle_n64_s0.5.json",
    "data/raw/cases/coup_robust_triangle_n64_s2.json",
    "data/raw/cases/coup_triangle_s0.25.json",
    "data/raw/cases/coup_triangle_s0.5.json",
    "data/raw/cases/coup_triangle_s0.json",
    "data/raw/cases/coup_triangle_s2.json",
    "data/raw/cases/temp_chain_b0.5.json",
    "data/raw/cases/temp_chain_b1.json",
    "data/raw/cases/temp_chain_b4.json",
    "data/raw/cases/temp_chain_b8.json",
    "data/raw/cases/temp_triangle_b0.5.json",
    "data/raw/cases/temp_triangle_b1.json",
    "data/raw/cases/temp_triangle_b4.json",
    "data/raw/cases/temp_triangle_b8.json",
    "data/raw/cases/topoB_fro_chain.json",
    "data/raw/cases/topoB_trace_chain.json",
    # Raw data: logs
    "data/raw/logs/asym_strong_chain.log",
    "data/raw/logs/asym_strong_triangle.log",
    "data/raw/logs/asym_symmetric_chain.log",
    "data/raw/logs/asym_symmetric_triangle.log",
    "data/raw/logs/conv_chain_n128.log",
    "data/raw/logs/conv_chain_n16.log",
    "data/raw/logs/conv_chain_n32.log",
    "data/raw/logs/conv_chain_n64.log",
    "data/raw/logs/conv_chain_n96.log",
    "data/raw/logs/conv_triangle_n128.log",
    "data/raw/logs/conv_triangle_n16.log",
    "data/raw/logs/conv_triangle_n32.log",
    "data/raw/logs/conv_triangle_n64.log",
    "data/raw/logs/conv_triangle_n96.log",
    "data/raw/logs/coup_chain_s0.25.log",
    "data/raw/logs/coup_chain_s0.5.log",
    "data/raw/logs/coup_chain_s0.log",
    "data/raw/logs/coup_chain_s2.log",
    "data/raw/logs/coup_robust_chain_n64_s0.5.log",
    "data/raw/logs/coup_robust_chain_n64_s2.log",
    "data/raw/logs/coup_robust_triangle_n64_s0.5.log",
    "data/raw/logs/coup_robust_triangle_n64_s2.log",
    "data/raw/logs/coup_triangle_s0.25.log",
    "data/raw/logs/coup_triangle_s0.5.log",
    "data/raw/logs/coup_triangle_s0.log",
    "data/raw/logs/coup_triangle_s2.log",
    "data/raw/logs/temp_chain_b0.5.log",
    "data/raw/logs/temp_chain_b1.log",
    "data/raw/logs/temp_chain_b4.log",
    "data/raw/logs/temp_chain_b8.log",
    "data/raw/logs/temp_triangle_b0.5.log",
    "data/raw/logs/temp_triangle_b1.log",
    "data/raw/logs/temp_triangle_b4.log",
    "data/raw/logs/temp_triangle_b8.log",
    "data/raw/logs/topoB_fro_chain.log",
    "data/raw/logs/topoB_trace_chain.log",
    "data/raw/run_experiments_console.log",
    # Raw data: specs
    "data/raw/specs/asym_strong_chain.json",
    "data/raw/specs/asym_strong_triangle.json",
    "data/raw/specs/asym_symmetric_chain.json",
    "data/raw/specs/asym_symmetric_triangle.json",
    "data/raw/specs/conv_chain_n128.json",
    "data/raw/specs/conv_chain_n16.json",
    "data/raw/specs/conv_chain_n32.json",
    "data/raw/specs/conv_chain_n64.json",
    "data/raw/specs/conv_chain_n96.json",
    "data/raw/specs/conv_triangle_n128.json",
    "data/raw/specs/conv_triangle_n16.json",
    "data/raw/specs/conv_triangle_n32.json",
    "data/raw/specs/conv_triangle_n64.json",
    "data/raw/specs/conv_triangle_n96.json",
    "data/raw/specs/coup_chain_s0.25.json",
    "data/raw/specs/coup_chain_s0.5.json",
    "data/raw/specs/coup_chain_s0.json",
    "data/raw/specs/coup_chain_s2.json",
    "data/raw/specs/coup_robust_chain_n64_s0.5.json",
    "data/raw/specs/coup_robust_chain_n64_s2.json",
    "data/raw/specs/coup_robust_triangle_n64_s0.5.json",
    "data/raw/specs/coup_robust_triangle_n64_s2.json",
    "data/raw/specs/coup_triangle_s0.25.json",
    "data/raw/specs/coup_triangle_s0.5.json",
    "data/raw/specs/coup_triangle_s0.json",
    "data/raw/specs/coup_triangle_s2.json",
    "data/raw/specs/temp_chain_b0.5.json",
    "data/raw/specs/temp_chain_b1.json",
    "data/raw/specs/temp_chain_b4.json",
    "data/raw/specs/temp_chain_b8.json",
    "data/raw/specs/temp_triangle_b0.5.json",
    "data/raw/specs/temp_triangle_b1.json",
    "data/raw/specs/temp_triangle_b4.json",
    "data/raw/specs/temp_triangle_b8.json",
    "data/raw/specs/topoB_fro_chain.json",
    "data/raw/specs/topoB_trace_chain.json",
    # Reference data
    "data/reference/README.md",
    "data/reference/archived_baseline_summary.json",
    # Environment metadata
    "environment/checksums_sha256.txt",
    "environment/collect_environment.py",
    "environment/environment_info.json",
    "environment/requirements-lock.txt",
    # Figures
    "figures/.keep",
    "figures/fig1_convergence_deltaC.png",
    "figures/fig2_convergence_stability.png",
    "figures/fig3_topology_comparison.png",
    "figures/fig4_temperature.png",
    "figures/fig5_asymmetry.png",
    "figures/fig6_coupling_strength.png",
    "figures/fig7_independent_validation.png",
    # Literature audit scripts (the only approved literature files)
    "literature/build_literature.py",
    "literature/verify_crossref.py",
    "literature/verify_openalex.py",
    # Manuscript
    "manuscript/build_manuscript.py",
    "manuscript/research_paper.docx",
    "manuscript/research_paper.pdf",
    # Results
    "results/baseline_reproduction.json",
    "results/convergence.csv",
    "results/independent_validation_summary.csv",
    "results/sensitivity_analysis.csv",
    "results/topology_comparison.csv",
    # Source code
    "src/analysis/analyze.py",
    "src/simulation/model_core.py",
    "src/simulation/resource_guard.py",
    "src/simulation/run_experiments.py",
    "src/simulation/safe_env.py",
    "src/simulation/standalone_solver.py",
    "src/simulation/worker_case.py",
    "src/validation/independent_validation.py",
    # Tests (the archived research test suite only)
    "tests/test_research_package.py",
)

# Directory trees that are checked for unapproved files. Nothing is included
# from these trees unless it is in ALLOWED_FILES above.
PACKAGE_DIRECTORIES = (
    "manuscript",
    "src",
    "tests",
    "data/raw",
    "data/processed",
    "data/reference",
    "results",
    "figures",
    "literature",
)

# Third-party bibliographic files. They stay in GitHub and never enter the ZIP.
EXCLUDED_FILES = (
    "literature/crossref_raw.json",
    "literature/openalex_raw.json",
    "literature/literature_matrix.csv",
    "literature/references.bib",
    "literature/openalex_verify.log",
)

# Packaging-tool implementation and tests. They stay in GitHub only and never
# enter the ZIP. They are release engineering utilities, not research content.
GITHUB_ONLY_FILES = (
    "environment/build_zenodo_package.py",
    "tests/test_zenodo_package.py",
)

# Standard generated or local-only directory names are not package contents.
IGNORED_DIR_NAMES = frozenset({
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".runtime",
    ".venv",
    "venv",
    ".mypy_cache",
    ".tox",
    ".eggs",
})

_HEX_MANIFEST_RE = re.compile(r"^([0-9a-f]{64})  (.+)$")


class PackagingError(RuntimeError):
    """Raised when the package cannot be built or verified safely."""


def _validate_arcname(name: str) -> str:
    """Validate a POSIX relative archive path. Reject traversal and absolute paths."""
    if not isinstance(name, str) or not name:
        raise PackagingError("Invalid empty archive path")
    if "\x00" in name or "\\" in name:
        raise PackagingError(f"Invalid path separator or null byte in path: {name!r}")
    if name.startswith("/") or re.match(r"^[A-Za-z]:", name):
        raise PackagingError(f"Absolute archive path rejected: {name!r}")
    parts = name.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise PackagingError(f"Path traversal or non-normalized path rejected: {name!r}")
    if PurePosixPath(name).as_posix() != name:
        raise PackagingError(f"Non-normalized archive path rejected: {name!r}")
    return name


def _assert_no_symlinks_or_escape(root: Path, rel: str) -> Path:
    """Check every path component under root. Reject symlinks and escapes."""
    _validate_arcname(rel)
    path = root
    for part in PurePosixPath(rel).parts:
        path = path / part
        if path.is_symlink():
            raise PackagingError(f"Symlink rejected: {rel}")
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError as exc:
        raise PackagingError(f"Path escapes the repository root: {rel}") from exc
    return path


def collect_package_files(repo_root: str | Path | None = None) -> list[str]:
    """Return the exact sorted allowlist and reject missing or unapproved files."""
    root = Path(REPO_ROOT if repo_root is None else repo_root).resolve()
    if not root.is_dir():
        raise PackagingError(f"Repository root does not exist or is not a directory: {root}")

    if len(set(ALLOWED_FILES)) != len(ALLOWED_FILES):
        raise PackagingError("Duplicate paths in the static package allowlist")
    allowed = set(ALLOWED_FILES)
    excluded = set(EXCLUDED_FILES)
    github_only = set(GITHUB_ONLY_FILES)
    if allowed & excluded:
        raise PackagingError(
            "Excluded third-party files must not be in the package allowlist: "
            + ", ".join(sorted(allowed & excluded))
        )
    if allowed & github_only:
        raise PackagingError(
            "GitHub-only packaging-tool files must not be in the package allowlist: "
            + ", ".join(sorted(allowed & github_only))
        )

    missing: list[str] = []
    for rel in ALLOWED_FILES:
        _validate_arcname(rel)
        path = _assert_no_symlinks_or_escape(root, rel)
        if not path.exists():
            missing.append(rel)
            continue
        if not path.is_file():
            raise PackagingError(f"Required package path is not a regular file: {rel}")

    if missing:
        raise PackagingError(
            "Missing required package files: " + ", ".join(sorted(missing))
        )

    # Fail closed: every file in a package directory must be allowlisted or a
    # known, tolerated third-party exclusion under literature/.
    for directory in PACKAGE_DIRECTORIES:
        _validate_arcname(directory)
        dir_path = _assert_no_symlinks_or_escape(root, directory)
        if not dir_path.exists():
            raise PackagingError(f"Missing required package directory: {directory}")
        if not dir_path.is_dir():
            raise PackagingError(f"Required package path is not a directory: {directory}")

        for walk_root, dirnames, filenames in os.walk(dir_path, followlinks=False):
            current = Path(walk_root)
            kept_dirs: list[str] = []
            for dirname in sorted(dirnames):
                sub = current / dirname
                rel_dir = sub.relative_to(root).as_posix()
                if sub.is_symlink():
                    raise PackagingError(f"Symlink directory rejected: {rel_dir}")
                if dirname in IGNORED_DIR_NAMES:
                    continue
                if dirname.startswith("."):
                    raise PackagingError(
                        f"Unexpected hidden directory in package directory: {rel_dir}"
                    )
                kept_dirs.append(dirname)
            dirnames[:] = kept_dirs

            for filename in sorted(filenames):
                file_path = current / filename
                rel = file_path.relative_to(root).as_posix()
                _validate_arcname(rel)
                if file_path.is_symlink():
                    raise PackagingError(f"Symlink rejected: {rel}")
                if not file_path.is_file():
                    raise PackagingError(f"Unsupported non-regular file in package tree: {rel}")
                if rel in allowed:
                    continue
                if rel in excluded and rel.startswith("literature/"):
                    continue
                if rel in github_only:
                    continue
                raise PackagingError(
                    f"Unapproved file discovered in package directory (not in allowlist): {rel}"
                )

    for rel in EXCLUDED_FILES:
        if rel in allowed:
            raise PackagingError(f"Excluded file selected for the package: {rel}")
    for rel in GITHUB_ONLY_FILES:
        if rel in allowed:
            raise PackagingError(f"GitHub-only file selected for the package: {rel}")

    return sorted(ALLOWED_FILES)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build_manifest(entries: dict[str, bytes]) -> bytes:
    """Build the archive-specific SHA-256 manifest from the actual entry bytes."""
    lines = []
    for rel in sorted(entries):
        _validate_arcname(rel)
        if rel == MANIFEST_NAME:
            raise PackagingError("The package manifest cannot include itself")
        lines.append(f"{_sha256_bytes(entries[rel])}  {rel}")
    if not lines:
        raise PackagingError("Cannot build an empty package manifest")
    return ("\n".join(lines) + "\n").encode("utf-8")


def parse_manifest(raw: bytes) -> dict[str, str]:
    """Parse an archive-specific SHA-256 manifest. Fail on malformed lines."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise PackagingError("Package manifest is not valid UTF-8") from exc
    entries: dict[str, str] = {}
    for line_no, line in enumerate(text.splitlines(), start=1):
        if not line:
            raise PackagingError(f"Empty line in package manifest at line {line_no}")
        match = _HEX_MANIFEST_RE.match(line)
        if match is None:
            raise PackagingError(f"Malformed package manifest line {line_no}")
        digest, rel = match.groups()
        _validate_arcname(rel)
        if rel == MANIFEST_NAME:
            raise PackagingError("Package manifest must not list itself")
        if rel in entries:
            raise PackagingError(f"Duplicate entry in package manifest: {rel}")
        entries[rel] = digest
    if not entries:
        raise PackagingError("Package manifest is empty")
    return entries


def _validate_output_path(root: Path, output_path: str | Path) -> Path:
    out = Path(output_path)
    if out.exists() and out.is_symlink():
        raise PackagingError(f"Output path must not be a symlink: {out}")
    resolved = out.resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError:
        pass
    else:
        raise PackagingError(
            f"Output path must be outside the source repository: {output_path}"
        )
    if resolved.exists() and resolved.is_dir():
        raise PackagingError(f"Output path is a directory: {output_path}")
    return resolved


def _write_zip(archive_path: Path, entries: dict[str, bytes]) -> None:
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = archive_path.with_name(archive_path.name + ".partial")
    if temp_path.exists():
        temp_path.unlink()
    try:
        with zipfile.ZipFile(
            temp_path,
            "w",
            compression=zipfile.ZIP_DEFLATED,
            compresslevel=9,
            strict_timestamps=True,
        ) as zf:
            for arcname in sorted(entries):
                _validate_arcname(arcname)
                data = entries[arcname]
                info = zipfile.ZipInfo(arcname, date_time=FIXED_ZIP_DATETIME)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.create_system = 3  # Unix, stable across platforms
                info.create_version = 20
                info.extract_version = 20
                info.external_attr = FILE_MODE << 16
                info.internal_attr = 0
                info.extra = b""
                info.comment = b""
                zf.writestr(
                    info,
                    data,
                    compress_type=zipfile.ZIP_DEFLATED,
                    compresslevel=9,
                )
        os.replace(temp_path, archive_path)
    finally:
        if temp_path.exists():
            temp_path.unlink()


def build_package(output_path: str | Path, repo_root: str | Path | None = None) -> dict:
    """Build a deterministic ZIP archive at output_path. Return a summary."""
    root = Path(REPO_ROOT if repo_root is None else repo_root).resolve()
    resolved_output = _validate_output_path(root, output_path)
    files = collect_package_files(root)
    entries: dict[str, bytes] = {}
    for rel in files:
        path = _assert_no_symlinks_or_escape(root, rel)
        entries[rel] = path.read_bytes()
    manifest = build_manifest(entries)
    all_entries = dict(entries)
    all_entries[MANIFEST_NAME] = manifest
    _write_zip(resolved_output, all_entries)
    return {
        "output": str(resolved_output),
        "file_count": len(entries),
        "archive_entries": len(all_entries),
        "manifest_entries": len(entries),
    }


def verify_package(archive_path: str | Path, repo_root: str | Path | None = None) -> list[str]:
    """Verify archive allowlist, exclusions, and the archive-specific manifest."""
    root = Path(REPO_ROOT if repo_root is None else repo_root).resolve()
    archive = Path(archive_path)
    if not archive.is_file():
        raise PackagingError(f"Archive does not exist: {archive_path}")

    expected_files = set(collect_package_files(root))
    try:
        with zipfile.ZipFile(archive, "r") as zf:
            data_map: dict[str, bytes] = {}
            for info in zf.infolist():
                name = info.filename
                _validate_arcname(name)
                if info.is_dir():
                    raise PackagingError(f"Directory entries are not allowed: {name}")
                if name in data_map:
                    raise PackagingError(f"Duplicate archive entry: {name}")
                mode = (info.external_attr >> 16) & 0xFFFF
                file_type = stat.S_IFMT(mode)
                if file_type == stat.S_IFLNK:
                    raise PackagingError(f"Symlink entry rejected in archive: {name}")
                if file_type not in (0, stat.S_IFREG):
                    raise PackagingError(f"Non-regular file entry rejected in archive: {name}")
                try:
                    data_map[name] = zf.read(info)
                except (zipfile.BadZipFile, RuntimeError) as exc:
                    raise PackagingError(f"Corrupt archive entry {name}: {exc}") from exc
    except zipfile.BadZipFile as exc:
        raise PackagingError(f"Invalid ZIP archive: {exc}") from exc

    if MANIFEST_NAME not in data_map:
        raise PackagingError(f"Missing archive manifest at root: {MANIFEST_NAME}")

    manifest = parse_manifest(data_map[MANIFEST_NAME])
    archive_files = set(data_map) - {MANIFEST_NAME}

    for excluded in EXCLUDED_FILES:
        if excluded in archive_files or excluded in manifest:
            raise PackagingError(f"Excluded third-party file present in archive: {excluded}")
    for github_only in GITHUB_ONLY_FILES:
        if github_only in archive_files or github_only in manifest:
            raise PackagingError(f"GitHub-only packaging-tool file present in archive: {github_only}")

    missing = sorted(expected_files - archive_files)
    extra = sorted(archive_files - expected_files)
    if missing or extra:
        details = []
        if missing:
            details.append("missing=" + ", ".join(missing))
        if extra:
            details.append("unapproved=" + ", ".join(extra))
        raise PackagingError("Archive contents do not match the allowlist: " + "; ".join(details))

    if set(manifest) != archive_files:
        raise PackagingError(
            "Archive manifest does not cover exactly the archive files"
        )

    for rel in sorted(manifest):
        actual = _sha256_bytes(data_map[rel])
        if actual != manifest[rel]:
            raise PackagingError(f"SHA-256 mismatch for archive file: {rel}")

    return sorted(archive_files)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="build_zenodo_package.py",
        description=(
            "List, build, or verify the deterministic strict-allowlist Zenodo "
            "release ZIP. Building does not upload or publish anything."
        ),
        epilog=(
            "Examples:\n"
            "  python environment/build_zenodo_package.py --list\n"
            "  python environment/build_zenodo_package.py --build /path/outside/repo/zenodo.zip\n"
            "  python environment/build_zenodo_package.py --verify /path/outside/repo/zenodo.zip"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--list",
        action="store_true",
        help="print the exact files that would enter the archive, including the generated manifest",
    )
    group.add_argument(
        "--build",
        metavar="OUTPUT",
        help="build the deterministic ZIP archive at OUTPUT (must be outside the repository)",
    )
    group.add_argument(
        "--verify",
        metavar="ARCHIVE",
        help="verify the archive allowlist, exclusions, and SHA-256 manifest",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if not (args.list or args.build or args.verify):
        parser.print_help()
        return 0
    try:
        if args.list:
            files = collect_package_files()
            for name in sorted(set(files) | {MANIFEST_NAME}):
                print(name)
            return 0
        if args.build:
            result = build_package(args.build)
            print(
                f"Built {result['output']} with {result['file_count']} source files "
                f"plus {MANIFEST_NAME}"
            )
            return 0
        if args.verify:
            files = verify_package(args.verify)
            print(f"VERIFY_OK {len(files)} files plus {MANIFEST_NAME}")
            return 0
    except PackagingError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
