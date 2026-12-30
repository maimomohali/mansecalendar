"""Only synthetic data, mock API calls and temporary databases."""
from contextlib import closing
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from mansecalendar.classification import tables
from mansecalendar.engine import calculate, from_input
from mansecalendar.gui import App
from mansecalendar.records import Records, RecordError, snapshot
from mansecalendar.verification import verify, KEY_NAME


class Storage(unittest.TestCase):
    def setUp(self):
        if sys.platform == "darwin":
            from tests.mac_keychain import temporary_keychain
            self.enterContext(temporary_keychain())
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.path = self.folder / "local_data" / "test.sqlite3"
        self.store = Records(self.path)
        self.result = calculate(from_input("20230201", "1440", "lunar", True), "female", 127)
        self.result["kasi_verification"] = {"status": "error", "reason": "private-url",
                                            "api_key": "private-key"}
        self.info = dict(name="가상 ' 하나", date="20230201", time="1440", sex="여",
                         cal="음력", leap="윤달", address="", fold="", key_path="private-file")
        self.sample = snapshot(self.info, self.result, tables(self.result))

    def test_lazy_create(self):
        self.assertEqual(self.store.summaries(), [])
        with self.assertRaises(RecordError):
            self.store.get("absent")
        self.assertFalse(self.path.parent.exists())
        for bad in ("", " " * 5, "가" * 41, "a\nb"):
            self.sample["input"]["name"] = bad
            with self.assertRaises(RecordError):
                self.store.save(self.sample)
        self.assertFalse(self.path.exists())

    def test_first_save_is_per_store_even_after_last_delete(self):
        self.assertTrue(self.store.needs_first_save_notice())
        self.assertFalse(self.path.parent.exists())
        self.path.parent.mkdir()
        self.assertTrue(self.store.needs_first_save_notice())
        key = self.store.save(self.sample)
        restarted = Records(self.path)
        self.assertFalse(restarted.needs_first_save_notice())
        restarted.delete(key)
        self.assertFalse(Records(self.path).needs_first_save_notice())
        self.assertEqual([self.path], list(self.path.parent.iterdir()))

    def test_existing_store_cannot_be_silently_recreated(self):
        self.store.save(self.sample)
        self.assertFalse(self.store.needs_first_save_notice())
        self.path.rename(self.folder / "moved.sqlite3")
        with self.assertRaises(RecordError):
            self.store.save(self.sample, allow_create=False)
        self.assertFalse(self.path.exists())
        self.assertTrue(self.store.needs_first_save_notice())

    def test_cancel_stale_or_expired_notice_never_writes(self):
        app = Mock(page=2, busy=False, legacy=False, records=self.store)
        for state in ("cancel", "expired", "changed", "home"):
            app.pending, app.page, app.idle.expired = self.sample, 2, False

            def respond(*args):
                if state == "expired":
                    app.idle.expired = True
                elif state == "changed":
                    app.pending = None
                elif state == "home":
                    app.page = 0
                return Mock(result=state != "cancel")

            with self.subTest(state=state), patch("mansecalendar.gui.FirstSaveDialog", side_effect=respond) as dialog:
                App.save_record(app)
                dialog.assert_called_once()
                self.assertFalse(self.path.parent.exists())

    def test_recheck_duplicates_after_first_save_notice(self):
        app = Mock(page=2, busy=False, legacy=False, records=self.store, pending=self.sample)
        app.idle.expired = False

        def another_window_saved(*args):
            self.store.save(self.sample)
            return Mock(result=True)

        def moved_while_confirming(*args):
            self.path.rename(self.folder / "moved.sqlite3")
            return Mock(result=True)

        with patch("mansecalendar.gui.FirstSaveDialog", side_effect=another_window_saved), \
                patch("mansecalendar.gui.DuplicateDialog", side_effect=moved_while_confirming) as duplicate, \
                patch("mansecalendar.gui.messagebox.showerror") as error:
            App.save_record(app)
            duplicate.assert_called_once()
            error.assert_called_once()
            self.assertFalse(self.path.exists())
            self.assertEqual(len(Records(self.folder / "moved.sqlite3").summaries()), 1)
            self.assertIs(app.pending, self.sample)

    def test_invalid_empty_file_is_not_a_new_store(self):
        self.path.parent.mkdir()
        self.path.touch()
        self.assertFalse(self.store.needs_first_save_notice())
        for action in (lambda: self.store.duplicates(self.sample), lambda: self.store.save(self.sample)):
            with self.assertRaises(RecordError):
                action()
        self.assertEqual(self.path.read_bytes(), b"")

    def test_restart_read_only_and_minimization(self):
        key = self.store.save(self.sample)
        before = self.path.read_bytes()
        self.assertNotIn(b"private-", before)
        restarted = Records(self.path)
        self.assertEqual(len(restarted.summaries()), 1)
        data = restarted.get(key)
        self.assertEqual(data["input"]["leap"], "윤달")
        self.assertEqual(data["result"]["kasi_verification"], {"status": "error"})
        self.assertEqual(data["result"]["daewoon"], self.result["daewoon"])
        self.assertEqual(data["charts"][0][2][1], tables(self.result)[0][2][1])
        self.assertEqual(self.path.read_bytes(), before)

    def test_duplicate_id_and_delete(self):
        a, b = self.store.save(self.sample), self.store.save(self.sample)
        self.assertNotEqual(a, b)
        with self.assertRaises(RecordError):
            self.store.delete("' OR 1=1 --")
        self.store.delete(a)
        self.assertEqual([row[0] for row in self.store.summaries()], [b])

    def test_read_only_duplicates_across_calendars(self):
        self.assertFalse(self.store.duplicates(self.sample))
        self.assertFalse(self.path.parent.exists())
        key = self.store.save(self.sample)
        before = self.path.read_bytes()
        solar = calculate(from_input("2023-03-22", "1440"), "female", 127.0)
        solar["kasi_verification"] = {"status": "not_requested"}
        other = snapshot(dict(self.info, name="다른 별명", cal="양력", leap="", date="2023-03-22"),
                         solar, tables(solar))
        self.assertEqual(self.store.duplicates(other), [(self.info["name"], self.store.get(key)["saved"])])
        self.assertEqual(before, self.path.read_bytes())

    def test_identical_characters_are_insufficient(self):
        from copy import deepcopy
        self.store.save(self.sample)
        for field, value in (("civil_birth", "2023-03-23T14:40:00"),
                             ("civil_birth", "2023-03-22T14:41:00"), ("utc_offset_minutes", 480),
                             ("longitude_east", 127.00001), ("latitude_north", 37.0),
                             ("sex", "남"), ("calculation_rule_version", "another")):
            with self.subTest(field=field):
                candidate = deepcopy(self.sample)
                candidate["input" if field == "sex" else "result"][field] = value
                self.assertFalse(self.store.duplicates(candidate))
        for key in ("pillars", "daewoon"):
            candidate = deepcopy(self.sample)
            if key == "pillars":
                candidate["result"][key]["hour"]["hanja"] = "甲子"
            else:
                candidate["result"][key]["direction"] = "reverse"
            self.assertFalse(self.store.duplicates(candidate))

    def test_bad_database_and_bad_version(self):
        self.path.parent.mkdir()
        self.path.write_bytes(b"not a database")
        for action in (self.store.summaries, lambda: self.store.save(self.sample)):
            with self.assertRaises(RecordError):
                action()
        self.assertEqual(self.path.read_bytes(), b"not a database")
        other = self.folder / "unknown.db"
        with closing(sqlite3.connect(other)) as db:
            db.execute("PRAGMA user_version=99")
        with self.assertRaises(RecordError):
            Records(other).summaries()

    def test_corrupt_snapshot(self):
        key = self.store.save(self.sample)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE records SET payload='{}'")
        for action in (self.store.summaries, lambda: self.store.get(key), lambda: self.store.duplicates(self.sample)):
            with self.assertRaises(RecordError):
                action()
        self.sample["result"]["schema_version"] = "unknown"
        with self.assertRaises(RecordError):
            self.store.save(self.sample)

    def test_custom_key_only_when_enabled(self):
        custom = self.folder / "synthetic.any"
        custom.write_text("mock%2Bkey\n", encoding="utf-8-sig")
        with patch("mansecalendar.verification.api_key") as reader, patch("mansecalendar.verification.fetch") as fetch:
            self.assertEqual(verify(self.result, "off", key_path=custom)["status"], "not_requested")
            reader.assert_not_called()
            fetch.assert_not_called()
        with patch("mansecalendar.verification.documents", return_value=self.folder) as default, \
             patch("mansecalendar.verification.fetch", return_value={"lunar_match": True, "day_ganzhi_match": True}) as fetch:
            self.assertEqual(verify(self.result, "required", key_path=custom)["status"], "matched")
            self.assertEqual(fetch.call_args.args[1], "mock+key")
            fetch.reset_mock()
            for content in (b"two\nlines", b"", b"\xff", b"x"*4097, None):
                if content is None:
                    custom.unlink()
                else:
                    custom.write_bytes(content)
                error = verify(self.result, "required", key_path=custom)
                self.assertEqual(error["status"], "error")
                self.assertNotIn(custom.name, str(error))
            default.assert_not_called()
            fetch.assert_not_called()
            (self.folder / KEY_NAME).write_text("mock-default", encoding="utf-8")
            self.assertEqual(verify(self.result, "required")["status"], "matched")
            self.assertEqual(fetch.call_args.args[1], "mock-default")
