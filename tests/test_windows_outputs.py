"""Test the desktop build outputs without PyInstaller, MSI tools or user files."""
from contextlib import redirect_stdout
import hashlib
import os
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import scripts
from scripts import windows_build as build


class WindowsOutputs(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory())) / "합성 프로젝트"
        root.mkdir()
        self.dist = root / "dist"
        self.msi = self.dist / f"{build.APP}-Setup-{build.VERSION}.msi"
        self.output = self.dist / build.APP
        self.exe = build.APP + ".exe"
        self.stdout = self.enterContext(redirect_stdout(StringIO()))
        self.enterContext(patch.object(build, "ROOT", root))
        self.enterContext(patch.object(build, "freeze", self.freeze))
        self.enterContext(patch.object(build, "include_notices", self.notices))
        self.builder = Mock()
        self.builder.build.side_effect = self.make_msi
        self.enterContext(patch.object(scripts, "windows_msi", self.builder, create=True))

    def freeze(self, work):
        app = work / build.APP
        (app / "_internal").mkdir(parents=True)
        (app / self.exe).write_bytes(b"synthetic executable")
        (app / "_internal" / "resource").write_bytes(b"runtime")
        return app, work / "example.ico"

    @staticmethod
    def notices(app):
        (app / "NOTICE.md").write_bytes(b"notice")

    def make_msi(self, msi, app, icon, version):
        self.assertEqual(version, build.VERSION)
        self.assertTrue((app / "NOTICE.md").is_file())
        self.assertNotEqual(msi, self.msi)
        msi.write_bytes(b"synthetic installer")

    def test_freeze_environment_ignores_unrelated_tcl_paths(self):
        with patch.dict(os.environ, {"SystemRoot": "C:/Windows", "TCL_LIBRARY": "private-tcl",
                                      "TK_LIBRARY": "private-tk", "TCLLIBPATH": "private-packages"}):
            env = build.freeze_environment(self.dist)
            for variable in ("TCL_LIBRARY", "TK_LIBRARY", "TCLLIBPATH"):
                self.assertNotIn(variable, env)
                self.assertIn(variable, os.environ)

    def test_rebuild_exports_complete_folders_without_touching_old_files(self):
        build.main(["--exe"])
        records = self.output / "local_data"
        records.mkdir()
        saved = records / "synthetic"
        saved.write_bytes(b"saved")
        (self.output / self.exe).write_bytes(b"old executable")
        build.main(["--exe"])
        build.main(["--exe"])
        self.assertEqual(saved.read_bytes(), b"saved")
        self.assertEqual((self.output / self.exe).read_bytes(), b"old executable")
        for suffix in ("-2", "-3"):
            folder = self.dist / (build.APP + suffix)
            self.assertEqual((folder / self.exe).read_bytes(), b"synthetic executable")
            self.assertEqual((folder / "_internal" / "resource").read_bytes(), b"runtime")
            self.assertEqual((folder / "NOTICE.md").read_bytes(), b"notice")
            self.assertFalse((folder / "local_data").exists())
        self.assertEqual(self.stdout.getvalue().splitlines(),
                         [f"EXE_FOLDER={build.APP}{suffix}" for suffix in ("", "-2", "-3")])
        self.builder.build.assert_not_called()

    def test_existing_file_and_empty_directory_are_reserved(self):
        self.dist.mkdir()
        self.output.write_bytes(b"untouched")
        empty = self.dist / f"{build.APP}-2"
        empty.mkdir()
        build.main(["--exe"])
        self.assertEqual(self.output.read_bytes(), b"untouched")
        self.assertEqual(list(empty.iterdir()), [])
        self.assertEqual(self.stdout.getvalue(), f"EXE_FOLDER={build.APP}-3\n")

    def test_failed_exe_copy_publishes_no_folder(self):
        with patch.object(build.shutil, "copytree", side_effect=OSError), self.assertRaises(OSError):
            build.main(["--exe"])
        self.assertEqual(list(self.dist.iterdir()), [])
        self.assertEqual(self.stdout.getvalue(), "")

    def test_default_build_replaces_msi_and_reports_digest(self):
        self.dist.mkdir()
        self.msi.write_bytes(b"old")
        build.main([])
        self.builder.build.assert_called_once()
        self.assertEqual(list(self.dist.iterdir()), [self.msi])
        self.assertEqual(self.msi.read_bytes(), b"synthetic installer")
        digest = hashlib.sha256(b"synthetic installer").hexdigest()
        self.assertEqual(self.stdout.getvalue(), f"SHA256 ({self.msi.name}) = {digest}\n")

    def test_failed_msi_export_keeps_previous_output_and_never_reports_success(self):
        self.dist.mkdir()
        self.msi.write_bytes(b"old")

        def partial_copy(source, target):
            target.write_bytes(b"partial")
            raise OSError("out of space")

        for failure in (patch.object(build.shutil, "copyfile", side_effect=partial_copy),
                        patch.object(build.hashlib, "file_digest", side_effect=OSError),
                        patch.object(Path, "replace", side_effect=PermissionError)):
            with failure, self.assertRaises(OSError):
                build.main([])
            self.assertEqual(self.msi.read_bytes(), b"old")
            self.assertEqual(list(self.dist.iterdir()), [self.msi])
            self.assertEqual(self.stdout.getvalue(), "")
