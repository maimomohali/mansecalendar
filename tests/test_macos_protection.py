"""Mac encryption tests use synthetic records and never consult a real Keychain."""
from base64 import b64decode, b64encode
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from hashlib import sha256
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import patch

from mansecalendar.macos import protection
from tests.mac_keychain import temporary_keychain


class EnvelopeTests(unittest.TestCase):
    def test_mac_authenticates_before_decrypting(self):
        # This test isolates framing and the integrity check on every platform.
        with patch.object(protection, "_key", return_value=bytes(range(64))) as key, \
             patch.object(protection, "_aes", return_value=b"x" * 16) as aes:
            payload = protection.protect("합성", "a" * 32)
            key.assert_called_once_with(create=True)
            self.assertEqual(aes.call_args.args[1], bytes(range(32)))
            aes.reset_mock()
            aes.return_value = "합성".encode()
            self.assertEqual(protection.unprotect(payload, "a" * 32), "합성")
            key.assert_called_with(create=False)
            aes.reset_mock()
            with self.assertRaises(ValueError):
                protection.unprotect(payload, "b" * 32)
            raw = b64decode(payload, validate=True)
            for pos in (0, len(protection._MAGIC), len(protection._MAGIC) + 16, -1):
                altered = bytearray(raw)
                altered[pos] ^= 1
                with self.assertRaises(ValueError):
                    protection.unprotect(b64encode(altered).decode(), "a" * 32)
            aes.assert_not_called()

    def test_invalid_framing_never_reads_keychain(self):
        with patch.object(protection, "_key") as key:
            for payload in ("", "{}", "not-base64", "PQ==", b64encode(b"X" * 128).decode()):
                with self.assertRaises(ValueError):
                    protection.unprotect(payload, "a" * 32)
            key.assert_not_called()

    def test_no_encryption_fallback(self):
        with patch.object(protection, "_key", side_effect=OSError("denied")) as key, \
             patch.object(protection, "_aes") as aes, self.assertRaises(OSError):
            protection.protect("합성", "a" * 32, create=False)
        key.assert_called_once_with(create=False)
        aes.assert_not_called()


@unittest.skipUnless(sys.platform == "darwin", "Requires macOS Security and CommonCrypto")
class MacStorage(unittest.TestCase):
    def setUp(self):
        from mansecalendar import records
        from mansecalendar.classification import tables
        from mansecalendar.engine import calculate, from_input
        self.records = records
        self.keychain_path = self.enterContext(temporary_keychain())
        folder = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.store = records.Records(folder / "local_data" / "test.sqlite3")
        result = calculate(from_input("20240101", "1440"), "female", 127)
        result["kasi_verification"] = {"status": "not_requested"}
        info = dict(name="합성 별빛", date="20240101", time="1440", sex="여",
                    cal="양력", leap="", address="", fold="")
        self.sample = records.snapshot(info, result, tables(result))

    def test_first_save_failure_creates_no_db_and_no_fallback(self):
        with patch.object(protection, "_key", side_effect=OSError("secret-marker")), \
             self.assertRaises(self.records.RecordError) as error:
            self.store.save(self.sample)
        self.assertNotIn("secret-marker", str(error.exception))
        with patch.object(protection, "_aes", side_effect=OSError("secret-marker")), \
             self.assertRaises(self.records.RecordError):
            self.store.save(self.sample)
        self.assertFalse(self.store.path.parent.exists())

    def test_no_new_key_after_loss_during_confirmation(self):
        with self.assertRaises(self.records.RecordError):
            self.store.save(self.sample, allow_create=False)
        with self.assertRaises(OSError):
            protection._key(create=False)
        self.assertFalse(self.store.path.parent.exists())

    def test_concurrent_creators_use_the_same_persisted_key(self):
        ready = Barrier(2)

        def save(index):
            ready.wait(timeout=10)
            return protection.protect(f"합성 {index}", str(index) * 32)

        with ThreadPoolExecutor(max_workers=2) as workers:
            payloads = list(workers.map(save, (0, 1)))
        for index, payload in enumerate(payloads):
            self.assertEqual(protection.unprotect(payload, str(index) * 32), f"합성 {index}")

    def test_reopen_in_new_process_then_delete(self):
        row = self.store.save(self.sample)
        original = self.store.path.read_bytes()
        for text in ("합성 별빛", "20240101", "true_solar_zi23_v1", "kasi_verification"):
            self.assertNotIn(text.encode(), original)
        with closing(sqlite3.connect(self.store.path.as_uri() + "?mode=ro", uri=True)) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone(), (3,))
            payload, digest = db.execute("SELECT payload,digest FROM records").fetchone()
        self.assertEqual(digest, sha256((row + payload).encode()).hexdigest())
        raw = protection.unprotect(payload, row)
        self.assertNotEqual(protection.protect(raw, row), payload)
        # No key bytes or passwords are given to the child. A fresh interpreter
        # must ask the same isolated Keychain for the secret.
        subprocess.run([sys.executable, "-c", """
import sys
from pathlib import Path
from tests.mac_keychain import reopen_keychain
from mansecalendar.records import Records
with reopen_keychain(Path(sys.argv[1])):
    if Records(sys.argv[2]).summaries()[0][1]["name"] != "합성 별빛":
        raise RuntimeError("Unexpected restored snapshot")
""", self.keychain_path, self.store.path], timeout=30, check=True)
        self.assertEqual(original, self.store.path.read_bytes())
        fresh = self.records.Records(self.store.path)
        self.assertEqual(fresh.get(row)["input"], self.sample["input"])
        self.assertEqual(fresh.duplicates(self.sample)[0][0], "합성 별빛")
        another = fresh.save(self.sample)
        self.assertEqual(len(fresh.summaries()), 2)
        fresh.delete(another)
        fresh.delete(row)
        self.assertEqual(self.store.summaries(), [])

    def test_keychain_access_is_scoped_to_one_scan(self):
        self.store.save(self.sample)
        self.store.save(self.sample)
        with patch.object(protection, "_key", wraps=protection._key) as key:
            self.assertEqual(len(self.store.summaries()), 2)
            key.assert_called_once_with(create=False)
            key.reset_mock()
            self.assertEqual(len(self.store.duplicates(self.sample)), 2)
            key.assert_called_once_with(create=False)

    def test_missing_or_wrong_key_never_overwrites(self):
        row = self.store.save(self.sample)
        original = self.store.path.read_bytes()
        with temporary_keychain():
            for operation in (self.store.summaries, lambda: self.store.get(row),
                              lambda: self.store.save(self.sample), lambda: self.store.delete(row)):
                with self.assertRaises(self.records.RecordError):
                    operation()
            with self.assertRaises(OSError):
                protection._key(create=False)
            protection.protect("합성", "a" * 32)
            with self.assertRaises(self.records.RecordError):
                self.store.get(row)
        self.assertEqual(original, self.store.path.read_bytes())
        self.assertEqual(self.store.get(row)["input"], self.sample["input"])

    def test_reject_plaintext_and_windows_schemas(self):
        self.store.path.parent.mkdir()
        for version in (1, 2):
            with closing(sqlite3.connect(self.store.path)) as db, db:
                db.execute(self.records.SCHEMA)
                db.execute(f"PRAGMA user_version={version}")
            original = self.store.path.read_bytes()
            for operation in (self.store.summaries, self.store.is_legacy, self.store.migrate_legacy,
                              lambda: self.store.save(self.sample)):
                with self.assertRaises(self.records.RecordError):
                    operation()
            self.assertEqual(original, self.store.path.read_bytes())
            self.store.path.unlink()
