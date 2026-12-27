"""Exercise failure gates with temporary files, synthetic subprocesses and no network."""
from contextlib import nullcontext
import hashlib
import json
from pathlib import Path
from queue import Queue
import subprocess
import sys
from string import Formatter
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import build_tasks as tasks, build_text
from scripts.build_manager import work


class BuildTasks(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        env = self.root / "가상 환경"
        dist = self.root / "dist"
        self.enterContext(patch.multiple(
            tasks, ENV=env, MARKER=env / ".momo-build", PYTHON=env / "Scripts" / "python.exe",
            DIST=dist, MSI=dist / tasks.MSI.name,
        ))

    def test_one_click_checks_first_and_stops_on_failure(self):
        completed = []

        def fake(label):
            completed.append(label)
            if label == "cli":
                raise tasks.BuildError("합성 오류")

        tasks.ENV.mkdir()
        with patch.object(tasks, "workspace", return_value=nullcontext()), patch.object(tasks, "step", fake):
            with self.assertRaises(tasks.BuildError):
                tasks.perform("all", lambda *_: None)
        self.assertEqual(tuple(completed), tasks.SETUP + tasks.CHECK + tasks.TESTS[:2])
        for kind in ("exe", "msi"):
            self.assertEqual(tasks.PLANS[kind][:-1], tasks.CHECK + tasks.TESTS)

    @unittest.skipUnless(sys.platform == "win32", "Windows lock")
    def test_foreign_directory_is_untouched_and_parallel_use_is_blocked(self):
        tasks.ENV.mkdir()
        existing = tasks.ENV / "existing"
        existing.write_bytes(b"keep")
        with self.assertRaises(tasks.BuildError), tasks.workspace(True):
            self.fail()
        self.assertEqual(list(tasks.ENV.iterdir()), [existing])
        self.assertEqual(existing.read_bytes(), b"keep")
        tasks.MARKER.write_bytes(b"1")
        with tasks.workspace(True):
            with self.assertRaises(tasks.BuildError), tasks.workspace(True):
                self.fail()
        self.assertFalse(tasks.ready())

    @unittest.skipUnless(sys.platform == "win32", "Windows process flags")
    def test_command_hides_private_output_and_propagates_failure(self):
        raw = b"private-value"
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 2, raw, raw)):
            with self.assertRaises(tasks.BuildError) as caught:
                tasks.command("-m", "pip", "check")
        self.assertNotIn("private", str(caught.exception))
        events = Queue()
        with patch.object(tasks, "perform", side_effect=RuntimeError("private-value")):
            work("test", events)
        kind, message = events.get_nowait()
        self.assertEqual(kind, "failure")
        self.assertNotIn("private", message)

    def test_setup_is_pinned_and_run_uses_the_gui(self):
        with patch.object(tasks, "command") as run:
            tasks.step("install")
            args = run.call_args.args
            for flag in ("--isolated", "--require-hashes", "--only-binary=:all:", "requirements-windows-build.txt"):
                self.assertIn(flag, args)
            tasks.step("preview")
            self.assertEqual(run.call_args.args, ("-m", "mansecalendar", "--gui"))

    def test_empty_suite_or_invalid_offline_result_stops_the_build(self):
        with patch.object(tasks, "command", return_value="Ran 0 tests in 0.01s"):
            with self.assertRaises(tasks.BuildError):
                tasks.step("unit")
        data = {"kasi_verification": {"status": "not_requested"},
                "calculation_rule_version": "true_solar_zi23_v1", "daewoon": {"periods": list(range(12))}}
        with patch.object(tasks, "command", return_value=json.dumps(data)) as cli:
            tasks.step("cli")
            self.assertEqual(cli.call_args.args[-2:], ("--verify", "off"))
        data["kasi_verification"]["status"] = "failed"
        for output in (json.dumps(data), "not-json", "{}"):
            with self.assertRaises(tasks.BuildError):
                tasks.verify_cli(output)

    def test_old_installer_alone_is_never_success(self):
        tasks.DIST.mkdir()
        tasks.MSI.write_bytes(b"old")
        with patch.object(tasks, "command", return_value="") as run:
            with self.assertRaises(tasks.BuildError):
                tasks.package(False)
            run.return_value = f"SHA256 ({tasks.MSI.name}) = {hashlib.sha256(b'new').hexdigest()}"
            with self.assertRaises(tasks.BuildError):
                tasks.package(False)
            tasks.MSI.write_bytes(b"new")
            self.assertIn(tasks.MSI.name, tasks.package(False))

    def test_exe_needs_a_real_folder_and_runtime(self):
        tasks.DIST.mkdir()
        target = tasks.DIST / (tasks.APP + "-2")
        target.mkdir()
        (target / (tasks.APP + ".exe")).write_bytes(b"synthetic")
        with patch.object(tasks, "command", return_value="EXE_FOLDER=" + target.name) as run:
            with self.assertRaises(tasks.BuildError):
                tasks.package(True)
            (target / "_internal").mkdir()
            self.assertIn(target.name, tasks.package(True))
            run.return_value = "EXE_FOLDER=../elsewhere"
            with self.assertRaises(tasks.BuildError):
                tasks.package(True)


class DisplayLanguage(unittest.TestCase):
    def test_windows_ui_language_and_fallback(self):
        with patch.object(build_text.ctypes, "WinDLL", create=True) as loader:
            api = loader.return_value.GetUserDefaultUILanguage
            for langid, expected in ((0x0412, "ko"), (0x0012, "ko"), (0x0409, "en"),
                                     (0x0411, "en"), (0x040C, "en"), (0, "en")):
                api.return_value = langid
                self.assertEqual(build_text.windows_language(), expected)
            for error in (AttributeError, OSError):
                loader.side_effect = error
                self.assertEqual(build_text.windows_language(), "en")

    def test_all_stages_and_placeholders_in_both_languages(self):
        def fields(text):
            return {name for _, name, _, _ in Formatter().parse(text) if name}

        for plan in tasks.PLANS.values():
            for stage in plan:
                self.assertIn(stage, build_text.TEXT)
        for key, (ko, en) in build_text.TEXT.items():
            with self.subTest(message=key):
                self.assertEqual(fields(ko), fields(en))
                self.assertRegex(ko, "[가-힣]")
                self.assertRegex(en, "[a-zA-Z]")
                self.assertNotRegex(en, "[가-힣]")

    @unittest.skipUnless(sys.platform == "win32", "Windows process flags")
    def test_worker_translates_errors_and_results_without_raw_output(self):
        for language, code, result in (("ko", "종료 코드 2", "10건 실행"),
                                       ("en", "Exit code 2", "Tests run · 10")):
            with patch.object(build_text, "LANGUAGE", language):
                with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 2, b"", b"private")):
                    with self.assertRaises(tasks.BuildError) as error:
                        tasks.step("install")
                self.assertIn(code, str(error.exception))
                self.assertIn(build_text.tr("network"), str(error.exception))
                self.assertNotIn("private", str(error.exception))
                with patch.object(tasks, "command", return_value="Ran 10 tests in 1.0s"):
                    self.assertEqual(tasks.step("unit"), result)
