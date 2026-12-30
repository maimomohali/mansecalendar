"""Exercise the installed app layout with a temporary directory and mock windows."""
import ctypes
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
    @unittest.skipIf(sys.platform == "darwin", "Windows source path")
    def test_source_storage_is_still_under_the_project(self):
        with TemporaryDirectory() as tmp, patch.object(sys, "frozen", False, create=True):
            folder = Path(tmp).resolve() / "합성 소스"
            with patch.object(records, "__file__", str(folder / "mansecalendar" / "records.py")):
                store = records.Records()
                self.assertEqual(store.path, folder / "local_data" / "saju_records.sqlite3")
                location = gui.first_save_location(store)
                self.assertIn("소스 폴더를 삭제하면 기록도 삭제", location)
                self.assertNotIn("MSI", location)
                self.assertNotIn(str(folder), location)
                self.assertFalse(folder.exists())

    @unittest.skipUnless(sys.platform == "win32", "Requires Windows DPAPI")
    def test_frozen_storage_is_next_to_exe_and_created_on_save(self):
        with TemporaryDirectory() as tmp, patch.object(sys, "frozen", True, create=True):
            folder = Path(tmp).resolve() / "합성 앱"
            internal = folder / "_internal"
            internal.mkdir(parents=True)
            exe = folder / "MomoManseCalendar.exe"
            module = internal / "mansecalendar" / "records.py"
            with patch.object(records, "__file__", str(module)), patch.object(sys, "executable", str(exe)):
                with patch.object(ctypes, "WinDLL") as dll:
                    api = dll.return_value
                    api.GetCurrentPackageFamilyName.return_value = 15700
                    store = records.Records()
                    self.assertIs(store.msix, False)
                    location = gui.first_save_location(store)
                    self.assertIn("MSI 설치판", location)
                    self.assertIn("제거해도 설치 폴더에 기록이 남", location)
                    self.assertNotIn("소스", location)
                    self.assertNotIn(str(folder), location)
                    api.SHGetKnownFolderPath.assert_not_called()
                self.assertEqual(store.path, folder / "local_data" / "saju_records.sqlite3")
                self.assertEqual(store.summaries(), [])
                result = calculate(from_input("20230201", "1440", "lunar", True), "female", 127)
                result["kasi_verification"] = {"status": "not_requested"}
                info = dict(name="합성 예시", date="20230201", time="1440", sex="여",
                            cal="음력", leap="윤달", address="", fold="")
                self.assertFalse(store.path.parent.exists())
                key = store.save(records.snapshot(info, result, tables(result)))
                self.assertTrue(store.path.is_file())
                self.assertNotIn(info["name"].encode(), store.path.read_bytes())
                with patch.object(ctypes, "WinDLL", return_value=api):
                    restarted = records.Records()
                self.assertEqual(restarted.get(key)["input"], info)
                self.assertFalse((internal / "local_data").exists())

    @unittest.skipUnless(sys.platform == "win32", "Requires Windows DPAPI")
    def test_msix_uses_per_family_local_state_across_updates(self):
        with TemporaryDirectory() as tmp, patch.object(sys, "frozen", True, create=True):
            folder = Path(tmp).resolve()
            local = folder / "합성 로컬"
            family = "Sample.App_0123456789abc"
            api = Mock()
            buffer = ctypes.create_unicode_buffer(str(local))

            def identify(size, output):
                self.assertGreater(len(output), len(family))
                output.value = family
                return 0

            def lookup(folder_id, flags, token, result):
                self.assertEqual(flags, 0x00010000)
                self.assertEqual(folder_id.raw, records.UUID("F1B32785-6FBA-4FCF-9D55-7B8E7F157091").bytes_le)
                self.assertIsNone(token)
                ctypes.cast(result, ctypes.POINTER(ctypes.c_wchar_p))[0] = ctypes.cast(buffer, ctypes.c_wchar_p)
                return 0

            api.GetCurrentPackageFamilyName.side_effect = identify
            api.SHGetKnownFolderPath.side_effect = lookup
            with patch.object(sys, "executable", str(folder / "version1" / "app.exe")):
                with patch.object(ctypes, "WinDLL", return_value=api):
                    store = records.Records()
                self.assertIs(store.msix, True)
                location = gui.first_save_location(store)
                self.assertIn("사용자별 앱 데이터(LocalState)", location)
                self.assertIn("제거하거나 초기화하면 기록이 삭제", location)
                self.assertNotIn("MSI 설치판", location)
                self.assertNotIn(family, location)
                self.assertNotIn(str(local), location)
                self.assertEqual(store.path, local / "Packages" / family / "LocalState" /
                                 "local_data" / "saju_records.sqlite3")
                self.assertEqual(store.summaries(), [])
                self.assertFalse(local.exists())
                result = calculate(from_input("20240101", "1440"), "female", 127)
                result["kasi_verification"] = {"status": "not_requested"}
                info = dict(name="합성 예시", date="20240101", time="1440", sex="여",
                            cal="양력", leap="", address="", fold="")
                key = store.save(records.snapshot(info, result, tables(result)))
                self.assertTrue(store.path.is_file())
                self.assertFalse((folder / "version1").exists())
            with patch.object(sys, "executable", str(folder / "version2" / "app.exe")):
                with patch.object(ctypes, "WinDLL", return_value=api):
                    updated = records.Records()
                self.assertEqual(updated.get(key)["input"], info)
                updated.delete(key)
                self.assertEqual(updated.summaries(), [])
                self.assertFalse((folder / "version2").exists())
            self.assertEqual(api.CoTaskMemFree.call_count, 2)

    @unittest.skipIf(sys.platform == "darwin", "Windows package path")
    def test_package_errors_block_storage_without_fallback_or_path_leak(self):
        with TemporaryDirectory() as tmp, patch.object(sys, "frozen", True, create=True), \
             patch.object(ctypes, "WinDLL", create=True) as dll, \
             patch.object(sys, "executable", str(Path(tmp) / "private-app" / "app.exe")), \
             patch.object(records.sqlite3, "connect") as connect:
            api = dll.return_value

            def identify(size, output):
                output.value = family
                return status

            api.GetCurrentPackageFamilyName.side_effect = identify
            api.SHGetKnownFolderPath.return_value = -1
            for status, family in ((5, ""), (0, ""), (0, "../private"), (0, "Sample.App_0123456789abc")):
                with self.subTest(status=status, family=family):
                    store = records.Records()
                    self.assertIsNone(store.msix)
                    with self.assertRaises(records.RecordError):
                        gui.first_save_location(store)
                    with self.assertRaises(records.RecordError):
                        store.needs_first_save_notice()
                    with self.assertRaises(records.RecordError) as error:
                        store.summaries()
                    self.assertNotIn("private", str(error.exception))
                    with self.assertRaises(records.RecordError):
                        with store.connect("rwc"):
                            self.fail("A storage failure must not open a database")
            api.CoTaskMemFree.assert_called_once()
            api.GetCurrentPackageFamilyName.side_effect = OSError("private-file")
            with self.assertRaises(records.RecordError) as error:
                records.Records().summaries()
            self.assertNotIn("private", str(error.exception))
            self.assertFalse((Path(tmp) / "private-app").exists())
            connect.assert_not_called()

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
