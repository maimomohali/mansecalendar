"""Exercise both Build Manager languages in real Tk without starting any builds."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import tkinter as tk
import unittest
from unittest.mock import patch

from scripts import build_text, build_manager


@unittest.skipUnless(sys.platform == "win32", "Windows Tk")
class BuildManagerLanguage(unittest.TestCase):
    def test_korean(self):
        self.check_window("ko", {
            "all": "한 번에 MSI 만들기", "setup": "개발환경 구성", "run": "Python 소스 실행",
            "test": "전체 테스트", "exe": "EXE 빌드", "msi": "MSI 빌드", "open": "결과 폴더 열기",
        })

    def test_english(self):
        self.check_window("en", {
            "all": "Build MSI in one step", "setup": "Set up environment", "run": "Run Python source",
            "test": "Run all tests", "exe": "Build EXE", "msi": "Build MSI", "open": "Open output folder",
        })

    def check_window(self, language, buttons):
        ko = language == "ko"
        dist = Path(self.enterContext(TemporaryDirectory()))
        msi = dist / "sample.msi"
        msi.write_bytes(b"old")
        tasks = build_manager.tasks
        self.enterContext(patch.object(build_text, "LANGUAGE", language))
        self.enterContext(patch.multiple(tasks, DIST=dist, MSI=msi, ready=lambda: True))
        thread = self.enterContext(patch.object(build_manager, "Thread"))
        dialog = self.enterContext(patch.object(build_manager, "messagebox"))
        dialog.askyesno.return_value = False
        startfile = self.enterContext(patch.object(build_manager.os, "startfile", side_effect=OSError))
        with patch.object(tk.Tk, "readprofile"):
            root = tk.Tk()
        self.addCleanup(root.destroy)
        ui = build_manager.Manager(root)
        root.after(30, root.quit)
        root.mainloop()
        self.assertTrue(all(button.winfo_ismapped() for button in ui.buttons.values()))
        self.assertEqual({k: b["text"] for k, b in ui.buttons.items()}, buttons)
        self.assertIn("빌드 관리자" if ko else "Build Manager", root.title())
        self.assertEqual(ui.status["text"], "작업 대기 중" if ko else "Ready")
        self.assertIn(buttons["all"], ui.log.get("1.0", "end"))

        ui.buttons["msi"].invoke()
        dialog.askyesno.assert_called_once()
        title, question = dialog.askyesno.call_args.args
        self.assertIn("교체" if ko else "replace", title.lower())
        self.assertIn(msi.name, question)
        self.assertIn("계속할까요?" if ko else "Continue?", question)
        self.assertIsNone(ui.active)
        self.assertEqual(msi.read_bytes(), b"old")
        thread.assert_not_called()
        ui.buttons["open"].invoke()
        startfile.assert_called_once_with(dist)
        self.assertIn("열지 못" if ko else "could not open", ui.log.get("1.0", "end").lower())

        # Deliver worker events directly. Suppress scheduled polling to keep the test bounded.
        with patch.object(root, "after"):
            ui.buttons["exe"].invoke()
            ui.events.put(("progress", (0, "versions", None)))
            ui.poll()
            self.assertIn("버전 확인 진행 중" if ko else "Check versions…", ui.status["text"])
            ui.events.put(("progress", (len(tasks.PLANS["exe"]), "pack_exe", "sample.exe")))
            ui.events.put(("success", ""))
            ui.poll()
            self.assertTrue(ui.success)
            self.assertEqual(ui.status["text"], "EXE 빌드 완료" if ko else "Completed · Build EXE")
            self.assertIn("sample.exe", ui.log.get("1.0", "end"))
            self.assertIn(buttons["open"], ui.log.get("1.0", "end"))

            ui.buttons["test"].invoke()
            ui.events.put(("progress", (0, "unit", None)))
            with patch.object(tasks, "perform", side_effect=RuntimeError("private-value")):
                build_manager.work("test", ui.events)
            ui.poll()
            self.assertIs(ui.success, False)
            self.assertEqual(ui.status["text"], "단위 테스트 실패" if ko else "Failed · Run unit tests")
            log = ui.log.get("1.0", "end")
            self.assertIn("쓰기 권한" if ko else "permission", log.lower())
            self.assertNotIn("private-value", log)
            self.assertNotIn(str(dist), log)
