"""Lightweight tests for the deterministic Zenodo package builder."""
from __future__ import annotations

import hashlib
import io
import os
import stat
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
ENV_DIR = PACKAGE_ROOT / "environment"
if str(ENV_DIR) not in sys.path:
    sys.path.insert(0, str(ENV_DIR))

import build_zenodo_package as bzp  # noqa: E402


def make_fixture_repo(root: Path) -> None:
    """Create a small fixture repository with the full allowlist and excluded files."""
    for rel in bzp.ALLOWED_FILES:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(f"fixture content: {rel}\n".encode("utf-8"))
    for directory in bzp.ALLOWED_DIRECTORIES:
        path = root / directory / f"fixture_{directory.replace('/', '_')}.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(f"fixture directory content: {directory}\n".encode("utf-8"))
    for rel in bzp.EXCLUDED_FILES:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(f"third-party fixture: {rel}\n".encode("utf-8"))
    # Unapproved files that must never be packaged.
    (root / "EXTRA.md").write_bytes(b"unapproved root file\n")
    (root / "literature" / "notes.txt").write_bytes(b"unapproved literature note\n")
    (root / "environment" / "unapproved.txt").write_bytes(b"unapproved environment file\n")
    (root / "environment" / "build_zenodo_package.py").write_bytes(b"# not in archive\n")


class ZenodoPackageTests(unittest.TestCase):
    def setUp(self):
        self._repo_tmp = tempfile.TemporaryDirectory()
        self._out_tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._repo_tmp.name)
        self.out_dir = Path(self._out_tmp.name)
        make_fixture_repo(self.repo)
        self.archive = self.out_dir / "release.zip"

    def tearDown(self):
        self._out_tmp.cleanup()
        self._repo_tmp.cleanup()

    def build(self, name: str = "release.zip") -> Path:
        target = self.out_dir / name
        bzp.build_package(target, repo_root=self.repo)
        return target

    def archive_names(self, archive: Path) -> list[str]:
        with zipfile.ZipFile(archive, "r") as zf:
            return zf.namelist()

    def test_required_allowlisted_files_are_included(self):
        archive = self.build()
        names = set(self.archive_names(archive))
        self.assertIn(bzp.MANIFEST_NAME, names)
        for rel in bzp.ALLOWED_FILES:
            self.assertIn(rel, names, msg=rel)
        for directory in bzp.ALLOWED_DIRECTORIES:
            marker = f"{directory}/fixture_{directory.replace('/', '_')}.txt"
            self.assertIn(marker, names, msg=directory)

    def test_five_excluded_files_are_absent_and_unchanged_in_repository(self):
        archive = self.build()
        names = set(self.archive_names(archive))
        self.assertEqual(len(bzp.EXCLUDED_FILES), 5)
        for rel in bzp.EXCLUDED_FILES:
            self.assertNotIn(rel, names)
            source = self.repo / rel
            self.assertTrue(source.is_file(), msg=rel)
            self.assertEqual(
                source.read_bytes(),
                f"third-party fixture: {rel}\n".encode("utf-8"),
            )

    def test_exactly_three_literature_scripts_are_included(self):
        archive = self.build()
        names = set(self.archive_names(archive))
        literature = {name for name in names if name.startswith("literature/")}
        expected = {
            "literature/build_literature.py",
            "literature/verify_crossref.py",
            "literature/verify_openalex.py",
        }
        self.assertEqual(literature, expected)
        self.assertEqual(len(literature), 3)

    def test_no_unapproved_files_are_included(self):
        archive = self.build()
        names = set(self.archive_names(archive))
        allowed = set(bzp.collect_package_files(self.repo))
        self.assertEqual(names - {bzp.MANIFEST_NAME}, allowed)
        for bad in (
            "EXTRA.md",
            "literature/notes.txt",
            "environment/unapproved.txt",
            "environment/build_zenodo_package.py",
        ):
            self.assertNotIn(bad, names)

    def test_missing_required_file_causes_clear_failure(self):
        (self.repo / "LICENSE").unlink()
        with self.assertRaisesRegex(bzp.PackagingError, "Missing required package files.*LICENSE"):
            bzp.collect_package_files(self.repo)
        with self.assertRaisesRegex(bzp.PackagingError, "Missing required package files"):
            bzp.build_package(self.archive, repo_root=self.repo)
        self.assertFalse(self.archive.exists())

    def test_unexpected_file_in_approved_directory_fails_closed(self):
        (self.repo / "data" / "raw" / "unexpected.env").write_bytes(b"secret=1\n")
        with self.assertRaisesRegex(bzp.PackagingError, "Unexpected or disallowed file"):
            bzp.collect_package_files(self.repo)

    def test_symlinks_are_rejected(self):
        target = self.out_dir / "outside.txt"
        target.write_bytes(b"outside the repository\n")
        link = self.repo / "data" / "raw" / "link.txt"
        try:
            os.symlink(target, link)
        except (OSError, NotImplementedError):
            # Windows without symlink privilege: simulate a symlinked package file
            # so the builder's symlink rejection branch is still exercised.
            real_is_symlink = Path.is_symlink
            marker = "data/raw/fixture_data_raw.txt"

            def fake_is_symlink(self):
                if str(self).replace("\\", "/").lower().endswith(marker):
                    return True
                return real_is_symlink(self)

            with mock.patch.object(Path, "is_symlink", fake_is_symlink):
                with self.assertRaisesRegex(bzp.PackagingError, "Symlink rejected"):
                    bzp.collect_package_files(self.repo)
                with self.assertRaisesRegex(bzp.PackagingError, "Symlink rejected"):
                    bzp.build_package(self.archive, repo_root=self.repo)
            self.assertFalse(self.archive.exists())
            return
        with self.assertRaisesRegex(bzp.PackagingError, "Symlink rejected"):
            bzp.collect_package_files(self.repo)
        with self.assertRaisesRegex(bzp.PackagingError, "Symlink rejected"):
            bzp.build_package(self.archive, repo_root=self.repo)
        self.assertFalse(self.archive.exists())

    def test_symlink_archive_entry_is_rejected(self):
        archive = self.build()
        tampered = self.out_dir / "symlink_entry.zip"
        with zipfile.ZipFile(archive, "r") as src, zipfile.ZipFile(tampered, "w") as dst:
            for info in src.infolist():
                data = src.read(info)
                new_info = zipfile.ZipInfo(info.filename, date_time=info.date_time)
                if info.filename == "README.md":
                    new_info.external_attr = (stat.S_IFLNK | 0o777) << 16
                else:
                    new_info.external_attr = info.external_attr
                dst.writestr(new_info, data)
        with self.assertRaisesRegex(bzp.PackagingError, "Symlink entry rejected"):
            bzp.verify_package(tampered, repo_root=self.repo)

    def test_archive_manifest_verifies_and_extracted_files_match(self):
        archive = self.build()
        verified = bzp.verify_package(archive, repo_root=self.repo)
        with zipfile.ZipFile(archive, "r") as zf:
            names = set(zf.namelist())
            self.assertIn(bzp.MANIFEST_NAME, names)
            self.assertEqual(names - {bzp.MANIFEST_NAME}, set(verified))
            with tempfile.TemporaryDirectory() as extract_td:
                zf.extractall(extract_td)
                extract_root = Path(extract_td)
                manifest_path = extract_root / bzp.MANIFEST_NAME
                lines = manifest_path.read_text(encoding="utf-8").splitlines()
                listed = {}
                for line in lines:
                    digest, rel = line.split("  ", 1)
                    listed[rel] = digest
                self.assertEqual(set(listed), set(verified))
                extracted_files = {
                    p.relative_to(extract_root).as_posix()
                    for p in extract_root.rglob("*")
                    if p.is_file()
                } - {bzp.MANIFEST_NAME}
                self.assertEqual(set(listed), extracted_files)
                for rel, expected in listed.items():
                    data = (extract_root / rel).read_bytes()
                    self.assertEqual(hashlib.sha256(data).hexdigest(), expected, msg=rel)

    def test_modified_archive_contents_cause_verification_failure(self):
        archive = self.build()
        tampered = self.out_dir / "tampered.zip"
        with zipfile.ZipFile(archive, "r") as src, zipfile.ZipFile(tampered, "w") as dst:
            for info in src.infolist():
                data = src.read(info)
                if info.filename == "README.md":
                    data = data + b"tampered\n"
                dst.writestr(info.filename, data)
        with self.assertRaisesRegex(bzp.PackagingError, "SHA-256 mismatch"):
            bzp.verify_package(tampered, repo_root=self.repo)

    def test_path_traversal_is_rejected(self):
        for bad in ("../evil.txt", "/abs.txt", "a/../../b.txt", "a\\b.txt", "C:/evil.txt", "a//b.txt"):
            with self.subTest(bad=bad), self.assertRaises(bzp.PackagingError):
                bzp._validate_arcname(bad)
        bad_archive = self.out_dir / "traversal.zip"
        with zipfile.ZipFile(bad_archive, "w") as zf:
            zf.writestr("../evil.txt", b"evil")
        with self.assertRaisesRegex(bzp.PackagingError, "traversal|Absolute|path"):
            bzp.verify_package(bad_archive, repo_root=self.repo)

    def test_repeated_builds_are_deterministic(self):
        first = self.build("first.zip").read_bytes()
        second = self.build("second.zip").read_bytes()
        self.assertEqual(first, second)
        first_zip = self.out_dir / "first.zip"
        second_zip = self.out_dir / "second.zip"
        with zipfile.ZipFile(first_zip, "r") as z1, zipfile.ZipFile(second_zip, "r") as z2:
            self.assertEqual(z1.namelist(), z2.namelist())
            self.assertEqual(z1.namelist(), sorted(z1.namelist()))
            for i1, i2 in zip(z1.infolist(), z2.infolist()):
                self.assertEqual(i1.filename, i2.filename)
                self.assertEqual(i1.date_time, bzp.FIXED_ZIP_DATETIME)
                self.assertEqual(i2.date_time, bzp.FIXED_ZIP_DATETIME)
                self.assertEqual(i1.compress_type, zipfile.ZIP_DEFLATED)
                self.assertEqual(i1.external_attr, i2.external_attr)
                self.assertEqual(i1.external_attr >> 16, bzp.FILE_MODE)
                self.assertEqual(i1.create_system, 3)
                self.assertEqual(z1.read(i1), z2.read(i2))

    def test_output_path_inside_repository_is_rejected(self):
        inside = self.repo / "release.zip"
        with self.assertRaisesRegex(bzp.PackagingError, "outside the source repository"):
            bzp.build_package(inside, repo_root=self.repo)
        self.assertFalse(inside.exists())

    def test_cli_list_is_exact_and_cli_build_verify(self):
        with mock.patch.object(bzp, "REPO_ROOT", self.repo):
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = bzp.main(["--list"])
            self.assertEqual(rc, 0)
            listed = buf.getvalue().splitlines()
            self.assertEqual(
                listed,
                sorted(set(bzp.collect_package_files(self.repo)) | {bzp.MANIFEST_NAME}),
            )
            for rel in bzp.EXCLUDED_FILES:
                self.assertNotIn(rel, listed)

            target = self.out_dir / "cli.zip"
            with redirect_stdout(io.StringIO()):
                rc = bzp.main(["--build", str(target)])
            self.assertEqual(rc, 0)
            self.assertTrue(target.is_file())

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = bzp.main(["--verify", str(target)])
            self.assertEqual(rc, 0)
            self.assertIn("VERIFY_OK", buf.getvalue())

            # Default action prints help and does not create an archive.
            with redirect_stdout(io.StringIO()):
                rc = bzp.main([])
            self.assertEqual(rc, 0)
            self.assertEqual(
                sorted(p.name for p in self.out_dir.iterdir()),
                ["cli.zip"],
            )

    def test_real_repository_allowlist_matches_metadata_draft(self):
        files = set(bzp.collect_package_files(PACKAGE_ROOT))
        self.assertEqual(len(bzp.EXCLUDED_FILES), 5)
        for rel in bzp.EXCLUDED_FILES:
            self.assertNotIn(rel, files)
        self.assertEqual(
            {name for name in files if name.startswith("literature/")},
            {
                "literature/build_literature.py",
                "literature/verify_crossref.py",
                "literature/verify_openalex.py",
            },
        )
        for rel in bzp.ALLOWED_FILES:
            self.assertIn(rel, files, msg=rel)
        # Every package builder test file is in the tests/ directory allowlist.
        self.assertIn("tests/test_zenodo_package.py", files)


if __name__ == "__main__":
    unittest.main()
