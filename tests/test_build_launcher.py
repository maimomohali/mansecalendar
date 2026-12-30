"""Run the launcher against a synthetic GUI. Smoke checks never request a download."""
import json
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
            "assert sys.version_info[:3] == (3, 14, 11)\n"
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
        self.assertFalse(list(self.root.glob(".venv-runtime-31411*")))
        partial = self.root / ".venv-runtime-31411"
        partial.mkdir()
        marker = partial / "existing.txt"
        marker.write_text("keep", encoding="ascii")
        self.assertEqual(self.launch(), 1)
        self.assertEqual(marker.read_text(encoding="ascii"), "keep")

    def test_path_interpreter_requires_exact_build_and_propagates_exit(self):
        exact = (sys.implementation.name == "cpython" and sys.version_info[:3] == (3, 14, 11)
                 and sysconfig.get_platform() == "win-amd64")
        self.assertEqual(self.launch(sys.base_prefix), 37 if exact else 1)
        self.assertFalse(list(self.root.glob(".venv-runtime-31411*")))

    def test_previous_runtime_is_preserved(self):
        old = self.root / ".venv-runtime"
        old.mkdir()
        marker = old / "existing.txt"
        marker.write_text("keep", encoding="ascii")
        self.assertEqual(self.launch(), 1)
        self.assertEqual(marker.read_text(encoding="ascii"), "keep")
        self.assertFalse(list(self.root.glob(".venv-runtime-31411*")))

    def test_bootstrap_messages_follow_display_language_offline(self):
        batch = (self.root / "Build_Manager.bat").read_text(encoding="ascii")
        catalog = json.loads((self.root / "scripts" / "build_messages.json").read_text(encoding="utf-8"))
        self.assertEqual(set(catalog), {"ko", "en"})
        for language in catalog:
            self.assertEqual(set(catalog[language]), {"title", "checking", "download", "preparing", "error"})
            for message in catalog[language].values():
                self.assertTrue(message.strip())
                self.assertEqual(any("가" <= c <= "힣" for c in message), language == "ko")
            for marker in ("python.org", "SHA-256", ".venv-runtime-31411"):
                self.assertIn(marker, catalog[language]["download"])

        # Execute only the launcher's message selector. Substitute a culture object
        # in memory, never changing the OS or invoking a dialog or web request.
        line, = [s for s in batch.splitlines() if s.startswith('set "messages=')]
        selector = line.removeprefix('set "messages=').removesuffix('"')
        source = "[Globalization.CultureInfo]::CurrentUICulture"
        self.assertIn(source + ".TwoLetterISOLanguageName", selector)
        self.assertNotIn("Invoke-WebRequest", selector)
        self.assertNotIn("MessageBox", selector)
        commands = ["$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[Text.Encoding]::UTF8;"]
        for locale in ("ko-KR", "en-US", "ja-JP", None):
            mock = (f"([Globalization.CultureInfo]::GetCultureInfo('{locale}'))" if locale
                    else "$(throw 'No display language')")
            commands.append(selector.replace(source, mock) + " $msg | ConvertTo-Json -Compress;")
        shell = self.system / "WindowsPowerShell" / "v1.0" / "powershell.exe"
        result = subprocess.run(
            [shell, "-NoProfile", "-NonInteractive", "-Command", " ".join(commands)],
            timeout=30, cwd=self.root, capture_output=True, check=True, creationflags=subprocess.CREATE_NO_WINDOW,
        )
        actual = [json.loads(s) for s in result.stdout.decode("utf-8-sig").splitlines()]
        self.assertEqual(actual, [catalog[key] for key in ("ko", "en", "en", "en")])
