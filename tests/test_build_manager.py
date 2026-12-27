"""Exercise failure gates with temporary files, synthetic subprocesses and no network."""
from contextlib import nullcontext
import hashlib
import json
from pathlib import Path
from queue import Queue
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import build_tasks as tasks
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
            if label == "오프라인 계산":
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
            tasks.step("패키지 설치")
            args = run.call_args.args
            for flag in ("--isolated", "--require-hashes", "--only-binary=:all:", "requirements-windows-build.txt"):
                self.assertIn(flag, args)
            tasks.step("소스 실행")
            self.assertEqual(run.call_args.args, ("-m", "mansecalendar", "--gui"))

    def test_empty_suite_or_invalid_offline_result_stops_the_build(self):
        with patch.object(tasks, "command", return_value="Ran 0 tests in 0.01s"):
            with self.assertRaises(tasks.BuildError):
                tasks.step("단위 테스트")
        data = {"kasi_verification": {"status": "not_requested"},
                "calculation_rule_version": "true_solar_zi23_v1", "daewoon": {"periods": list(range(12))}}
        with patch.object(tasks, "command", return_value=json.dumps(data)) as cli:
            tasks.step("오프라인 계산")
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
