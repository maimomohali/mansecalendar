"""Exercise the installed app layout with a temporary directory and mock windows."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from mansecalendar import gui, records
from mansecalendar.classification import tables
from mansecalendar.engine import calculate, from_input
from scripts import windows_gui


class WindowsApp(unittest.TestCase):
    def test_source_storage_is_still_under_the_project(self):
        with TemporaryDirectory() as tmp, patch.object(sys, "frozen", False, create=True):
            folder = Path(tmp).resolve() / "합성 소스"
            with patch.object(records, "__file__", str(folder / "mansecalendar" / "records.py")):
                self.assertEqual(records.Records().path, folder / "local_data" / "saju_records.sqlite3")
                self.assertFalse(folder.exists())

    def test_frozen_storage_is_next_to_exe_and_created_on_save(self):
        with TemporaryDirectory() as tmp, patch.object(sys, "frozen", True, create=True):
            folder = Path(tmp).resolve() / "합성 앱"
            internal = folder / "_internal"
            internal.mkdir(parents=True)
            exe = folder / "MomoManseCalendar.exe"
            module = internal / "mansecalendar" / "records.py"
            with patch.object(records, "__file__", str(module)), patch.object(sys, "executable", str(exe)):
                store = records.Records()
                self.assertEqual(store.path, folder / "local_data" / "saju_records.sqlite3")
                self.assertEqual(store.summaries(), [])
                result = calculate(from_input("20230201", "1440", "lunar", True), "female", 127)
                result["kasi_verification"] = {"status": "not_requested"}
                info = dict(name="합성 예시", date="20230201", time="1440", sex="여",
                            cal="음력", leap="윤달", address="", fold="")
                self.assertFalse(store.path.parent.exists())
                key = store.save(records.snapshot(info, result, tables(result)))
                self.assertTrue(store.path.is_file())
                self.assertEqual(records.Records().get(key)["input"], info)
                self.assertFalse((internal / "local_data").exists())

    def test_desktop_launch_opens_gui_without_parsing_arguments(self):
        with patch.object(sys, "argv", ["app.exe", "--help"]), patch.object(gui.tk, "Tk") as tk, \
             patch.object(gui, "App") as app, patch.object(windows_gui, "show_error") as alert:
            self.assertEqual(windows_gui.main(), 0)
            app.assert_called_once_with(tk.return_value)
            tk.return_value.mainloop.assert_called_once_with()
            alert.assert_not_called()
            tk.return_value.report_callback_exception(ValueError, ValueError("private-data"), None)
            alert.assert_called_once()
            self.assertNotIn("private-data", str(alert.call_args))

    def test_startup_failure_uses_private_native_message_even_without_tk(self):
        with patch.object(gui.tk, "Tk", side_effect=OSError("private-data")), \
             patch.object(windows_gui.ctypes, "windll", create=True) as windows:
            self.assertEqual(windows_gui.main(), 1)
            alert = windows.user32.MessageBoxW
            alert.assert_called_once()
            self.assertNotIn("private-data", str(alert.call_args))
            self.assertIn("설치", alert.call_args.args[1])

    def test_missing_place_data_does_not_show_path(self):
        app = Mock()
        app.mode.get.return_value = "주소"
        with patch.object(gui, "search", side_effect=OSError("private-data")), \
             patch.object(gui.messagebox, "showerror") as alert:
            gui.App.find(app)
            alert.assert_called_once()
            self.assertNotIn("private-data", str(alert.call_args))
