"""Only synthetic data, mock API calls and temporary databases."""
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from mansecalendar.classification import tables
from mansecalendar.engine import calculate, from_input
from mansecalendar.records import Records, RecordError, snapshot
from mansecalendar.verification import verify, KEY_NAME


class Storage(unittest.TestCase):
    def setUp(self):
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
        for action in (self.store.summaries, lambda: self.store.get(key)):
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
