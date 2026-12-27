"""Run the launcher against a synthetic GUI. Smoke checks never request a download."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig
from tempfile import TemporaryDirectory
import unittest


@unittest.skipUnless(sys.platform == "win32", "Windows batch launcher")
class BuildLauncher(unittest.TestCase):
    def setUp(self):
        source = Path(__file__).resolve().parents[1]
        self.root = Path(self.enterContext(TemporaryDirectory(prefix="합성 빌드 ")))
        scripts = self.root / "scripts"
        scripts.mkdir()
        shutil.copyfile(source / "Build_Manager.bat", self.root / "Build_Manager.bat")
        shutil.copyfile(source / "scripts" / "build_messages.json", scripts / "build_messages.json")
        (scripts / "build_manager.py").write_text(
            "import sys\n"
            "assert sys.flags.isolated and sys.dont_write_bytecode\n"
            "assert sys.version_info[:3] == (3, 13, 17)\n"
            "assert sys.argv[1:] == ['--smoke']\n"
            "raise SystemExit(37)\n", encoding="ascii")
        self.system = Path(os.environ["SystemRoot"]) / "System32"

    def launch(self, *folders):
        env = dict(os.environ, PATH=os.pathsep.join(map(str, (*folders, self.system))))
        result = subprocess.run(
            [self.system / "cmd.exe", "/d", "/c", "Build_Manager.bat", "--smoke"],
            timeout=30, env=env, cwd=self.root, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW,
        )
        return result.returncode

    def test_missing_runtime_fails_without_changing_files(self):
        self.assertEqual(self.launch(), 1)
        self.assertFalse(list(self.root.glob(".venv-runtime*")))
        partial = self.root / ".venv-runtime"
        partial.mkdir()
        marker = partial / "existing.txt"
        marker.write_text("keep", encoding="ascii")
        self.assertEqual(self.launch(), 1)
        self.assertEqual(marker.read_text(encoding="ascii"), "keep")

    def test_path_interpreter_requires_exact_build_and_propagates_exit(self):
        exact = (sys.implementation.name == "cpython" and sys.version_info[:3] == (3, 13, 17)
                 and sysconfig.get_platform() == "win-amd64")
        self.assertEqual(self.launch(sys.base_prefix), 37 if exact else 1)
        self.assertFalse(list(self.root.glob(".venv-runtime*")))
