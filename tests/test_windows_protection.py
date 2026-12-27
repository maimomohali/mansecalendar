"""Synthetic snapshots only. Real DPAPI operations are limited to the Windows user running the test."""
from base64 import b64decode, b64encode
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from mansecalendar import records, windows_protection
from mansecalendar.classification import tables
from mansecalendar.engine import calculate, from_input


@unittest.skipUnless(sys.platform == "win32", "Requires Windows DPAPI")
class StoreProtection(unittest.TestCase):
    def setUp(self):
        folder = Path(self.enterContext(TemporaryDirectory())) / "LocalState"
        self.enterContext(patch.object(sys, "frozen", True, create=True))
        self.enterContext(patch.object(records, "_package_local_state", return_value=folder))
        self.store = records.Records()
        self.assertIs(self.store.msix, True)
        self.assertEqual(self.store.path, folder / "local_data" / "saju_records.sqlite3")
        result = calculate(from_input("20240101", "1440"), "female", 127)
        result["kasi_verification"] = {"status": "not_requested"}
        info = dict(name="합성 은하수", date="20240101", time="1440", sex="여",
                    cal="양력", leap="", address="", fold="")
        self.sample = records.snapshot(info, result, tables(result))

    def row(self):
        with closing(sqlite3.connect(self.store.path.as_uri() + "?mode=ro", uri=True)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone(), (2,))
            return db.execute("SELECT id,payload,digest FROM records").fetchone()

    def test_protected_disk_and_read_only_reopen(self):
        key = self.store.save(self.sample)
        _, payload, digest = self.row()
        self.assertTrue(b64decode(payload, validate=True))
        self.assertEqual(digest, sha256((key + payload).encode()).hexdigest())
        original = self.store.path.read_bytes()
        for data in ("합성 은하수", "20240101", "true_solar_zi23_v1", "kasi_verification"):
            self.assertNotIn(data.encode("utf-8"), original)
        another = records.Records()
        self.assertEqual(another.summaries()[0][1], self.sample["input"])
        self.assertEqual(another.get(key)["result"]["pillars"], self.sample["result"]["pillars"])
        self.assertEqual(another.duplicates(self.sample)[0][0], self.sample["input"]["name"])
        self.assertEqual(original, self.store.path.read_bytes())
        second = another.save(self.sample)
        self.assertEqual(len(another.summaries()), 2)
        another.delete(second)
        self.assertEqual(another.get(key)["input"], self.sample["input"])

    def test_protection_failure_before_database_creation(self):
        with patch.object(windows_protection, "protect", side_effect=OSError("private-data")), \
             self.assertRaises(records.RecordError) as error:
            self.store.save(self.sample)
        self.assertNotIn("private-data", str(error.exception))
        self.assertFalse(self.store.path.parent.exists())

    def test_inaccessible_account_does_not_modify_data(self):
        key = self.store.save(self.sample)
        before = self.store.path.read_bytes()
        with patch.object(windows_protection, "unprotect", side_effect=OSError("private-account")):
            for action in (self.store.summaries, lambda: self.store.get(key), lambda: self.store.save(self.sample),
                           lambda: self.store.delete(key)):
                with self.assertRaises(records.RecordError) as error:
                    action()
                self.assertNotIn("private-account", str(error.exception))
        self.assertEqual(before, self.store.path.read_bytes())

    def test_malformed_or_plaintext_row_cannot_be_read_or_overwritten(self):
        self.store.save(self.sample)
        key, payload, _ = self.row()
        plaintext = windows_protection.unprotect(payload, key)
        other = windows_protection.protect(plaintext, "0" * 32)
        damaged = b64encode(b64decode(payload)[:-12]).decode("ascii")
        for invalid in (damaged, plaintext, "not-base64", other):
            with closing(sqlite3.connect(self.store.path)) as db, db:
                digest = sha256((key + invalid).encode()).hexdigest()
                db.execute("UPDATE records SET payload=?, digest=?", (invalid, digest))
            before = self.store.path.read_bytes()
            for action in (self.store.summaries, lambda: self.store.get(key), lambda: self.store.save(self.sample),
                           lambda: self.store.delete(key)):
                with self.assertRaises(records.RecordError):
                    action()
            self.assertEqual(before, self.store.path.read_bytes())

    def test_no_plaintext_store_migration_or_fallback(self):
        create_plaintext(self.store.path, self.sample)
        before = self.store.path.read_bytes()
        for action in (self.store.summaries, self.store.is_legacy, self.store.migrate_legacy,
                       lambda: self.store.save(self.sample), lambda: self.store.delete("0" * 32)):
            with self.assertRaises(records.RecordError):
                action()
        self.assertEqual(before, self.store.path.read_bytes())


def create_plaintext(path, sample):
    """Build the former schema explicitly. Production has no plaintext write switch."""
    path.parent.mkdir(exist_ok=True, parents=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(records.SCHEMA)
        db.execute("PRAGMA user_version=1")
        for index, rowid in enumerate((5, 18)):
            key = str(index) * 32
            info = dict(sample["input"], name=f"합성 별명 {index}")
            raw = json.dumps(dict(sample, input=info, app="0.5.0", saved="2024-04-01T00:00:00+09:00"),
                             ensure_ascii=False, allow_nan=False)
            db.execute("INSERT INTO records(rowid,id,payload,digest) VALUES(?,?,?,?)",
                       (rowid, key, raw, sha256((key + raw).encode()).hexdigest()))


@unittest.skipUnless(sys.platform == "win32", "Requires Windows DPAPI")
class DesktopProtection(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory())).resolve()
        module = self.folder / "mansecalendar" / "records.py"
        self.enterContext(patch.object(sys, "frozen", False, create=True))
        self.enterContext(patch.object(records, "__file__", str(module)))
        self.store = records.Records()
        self.assertIs(self.store.msix, False)
        self.assertEqual(self.store.path, self.folder / "local_data" / "saju_records.sqlite3")
        result = calculate(from_input("20240101", "1440"), "female", 127)
        result["kasi_verification"] = {"status": "not_requested"}
        info = dict(name="합성 은하수", date="20240101", time="1440", sex="여",
                    cal="양력", leap="", address="", fold="")
        self.sample = records.snapshot(info, result, tables(result))

    def test_source_new_storage_encrypts_before_writing(self):
        self.assertFalse(self.store.is_legacy())
        with self.assertRaises(records.RecordError):
            self.store.migrate_legacy()
        with patch.object(windows_protection, "protect", side_effect=OSError("private")):
            with self.assertRaises(records.RecordError):
                self.store.save(self.sample)
        self.assertFalse(self.store.path.parent.exists())
        key = self.store.save(self.sample)
        before = self.store.path.read_bytes()
        self.assertFalse(self.store.is_legacy())
        self.assertNotIn(self.sample["input"]["name"].encode(), before)
        self.assertEqual(records.Records().get(key)["input"], self.sample["input"])
        with self.assertRaises(records.RecordError):
            self.store.migrate_legacy()
        self.assertEqual(before, self.store.path.read_bytes())

    def test_readonly_until_conversion_preserves_order_and_records(self):
        create_plaintext(self.store.path, self.sample)
        before = self.store.path.read_bytes()
        self.assertTrue(self.store.is_legacy())
        self.assertIn("합성 별명 0".encode(), before)
        with patch.object(records.sqlite3, "connect", wraps=sqlite3.connect) as connects:
            summaries = self.store.summaries()
            originals = [self.store.get(key) for key, _, _ in summaries]
            duplicates = self.store.duplicates(self.sample)
            with self.assertRaises(records.RecordError):
                self.store.save(self.sample)
            with self.assertRaises(records.RecordError):
                self.store.delete(summaries[0][0])
            self.assertTrue(all(call.args[0].endswith("?mode=ro") for call in connects.call_args_list))
        self.assertEqual(before, self.store.path.read_bytes())
        self.assertEqual(self.store.migrate_legacy(), 2)
        restored = records.Records()
        self.assertFalse(restored.is_legacy())
        self.assertNotIn("합성 별명".encode(), restored.path.read_bytes())
        self.assertEqual(restored.summaries(), summaries)
        self.assertEqual(restored.duplicates(self.sample), duplicates)
        self.assertEqual([restored.get(key) for key, _, _ in summaries], originals)
        self.assertEqual(list(restored.path.parent.iterdir()), [restored.path])
        restored.delete(summaries[0][0])
        restored.save(self.sample)
        self.assertEqual(len(restored.summaries()), 2)

    def test_conversion_failure_never_replaces_original(self):
        create_plaintext(self.store.path, self.sample)
        before = self.store.path.read_bytes()
        decrypt = windows_protection.unprotect
        for failure in ("encrypt", "verify", "replace", "lock"):
            calls = 0

            def fail_during_reread(payload, key):
                nonlocal calls
                calls += 1
                if calls == 3:
                    raise OSError("private")
                return decrypt(payload, key)

            if failure == "encrypt":
                problem = patch.object(windows_protection, "protect", side_effect=OSError("private"))
            elif failure == "verify":
                problem = patch.object(windows_protection, "unprotect", side_effect=fail_during_reread)
            elif failure == "replace":
                problem = patch.object(Path, "replace", side_effect=PermissionError("private"))
            else:
                problem = patch.object(self.store, "_source_stamp", side_effect=["before", "changed"])
            with self.subTest(failure=failure), problem, self.assertRaises(records.RecordError) as error:
                self.store.migrate_legacy()
            self.assertNotIn("private", str(error.exception))
            self.assertTrue(self.store.is_legacy())
            self.assertEqual(before, self.store.path.read_bytes())
            self.assertEqual(list(self.store.path.parent.iterdir()), [self.store.path])

    def test_bad_legacy_records_never_replace_original(self):
        create_plaintext(self.store.path, self.sample)
        with closing(sqlite3.connect(self.store.path)) as db, db:
            db.execute("UPDATE records SET digest='corrupt' WHERE rowid=18")
        before = self.store.path.read_bytes()
        with self.assertRaises(records.RecordError):
            self.store.migrate_legacy()
        self.assertEqual(self.store.path.read_bytes(), before)
        self.assertEqual(list(self.store.path.parent.iterdir()), [self.store.path])
