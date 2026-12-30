"""Storage boundaries and CLI defaults, using only synthetic fixtures."""
from contextlib import closing, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from mansecalendar import records, verification
from mansecalendar.__main__ import main
from mansecalendar.macos import paths
from mansecalendar.classification import tables
from mansecalendar.engine import calculate, from_input


class MacIntegration(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(TemporaryDirectory())) / "합성 사용자"
        self.enterContext(patch.object(Path, "home", return_value=self.home))
        self.enterContext(patch.object(records, "MACOS", True))
        self.enterContext(patch.object(records, "paths", paths, create=True))
        # Platform-independent cases must never call the OS key service.
        self.backend = self.enterContext(patch.object(records, "protection", autospec=False))

    def test_no_source_bundle_or_document_writes(self):
        for frozen in (False, True):
            with patch.object(sys, "frozen", frozen, create=True):
                store = records.Records()
                self.assertEqual(store.path, self.home / "Library" / "Application Support" /
                                 "MomoManseCalendar" / "local_data" / "saju_records.sqlite3")
                self.assertTrue(store.needs_first_save_notice())
                self.assertEqual(store.summaries(), [])
                self.assertFalse(store.msix)
        self.assertEqual(paths.documents(), self.home / "Documents")
        self.assertFalse(self.home.exists())
        self.assertFalse(self.backend.mock_calls)

    def test_unavailable_home_is_not_a_fallback_to_the_bundle(self):
        for invalid in (Path("."), self.home.anchor):
            with patch.object(Path, "home", return_value=Path(invalid)):
                with self.assertRaises(records.RecordError):
                    records.Records().summaries()

    @unittest.skipUnless(sys.platform == "darwin", "Mac filesystem")
    def test_no_symlink_redirect(self):
        folder = paths.app_support()
        folder.parent.mkdir(parents=True)
        folder.symlink_to(self.home / "unrelated", target_is_directory=True)
        with self.assertRaises(records.RecordError):
            records.Records().summaries()
        self.assertFalse((self.home / "unrelated").exists())

    def test_windows_formats_are_never_opened_or_upgraded_on_mac(self):
        for version in (1, 2):
            path = self.home.parent / f"{version}.sqlite3"
            with closing(sqlite3.connect(path)) as db, db:
                db.execute(records.SCHEMA)
                db.execute(f"PRAGMA user_version={version}")
            original = path.read_bytes()
            store = records.Records(path)
            for action in (store.summaries, store.migrate_legacy, lambda: store.delete("missing")):
                with self.assertRaises(records.RecordError):
                    action()
            self.assertEqual(path.read_bytes(), original)
        self.assertFalse(self.backend.mock_calls)

    def test_failed_key_creation_does_not_create_store(self):
        store = records.Records()
        result = calculate(from_input("20240101", "2340"), "female", 127)
        result["kasi_verification"] = {"status": "not_requested"}
        info = dict(name="합성", date="20240101", time="2340", sex="여",
                    cal="양력", leap="", address="", fold="")
        self.backend.protect.side_effect = OSError("sensitive")
        with self.assertRaises(records.RecordError) as exc:
            store.save(records.snapshot(info, result, tables(result)))
        self.assertNotIn("sensitive", str(exc.exception))
        self.assertTrue(self.backend.protect.call_args.kwargs["create"])
        self.assertFalse(self.home.exists())

    def test_direct_calls_also_require_opt_in_on_mac(self):
        with patch.object(sys, "platform", "darwin"), patch.object(verification, "api_key") as key, \
                patch.object(verification, "urlopen") as net:
            self.assertEqual(verification.verify({}), {"status": "not_requested"})
            self.assertEqual(verification.verify({}, "unknown"), {"status": "not_requested"})
            key.assert_not_called()
            net.assert_not_called()

    def test_cli_requires_opt_in_on_mac(self):
        args = ["--date", "20240101", "--time", "2340", "--sex", "male", "--longitude", "127"]
        for platform, flags, expected in (("darwin", [], "not_requested"),
                                          ("darwin", ["--verify", "auto"], "no_key"),
                                          ("win32", [], "no_key")):
            out = StringIO()
            with patch.object(sys, "platform", platform), redirect_stdout(out), \
                    patch.object(verification, "api_key", return_value=None) as key, \
                    patch.object(verification, "urlopen") as net:
                self.assertEqual(main(args + flags), 0)
                report = json.loads(out.getvalue())
                self.assertEqual(report["kasi_verification"]["status"], expected)
                self.assertEqual(key.call_count, int(expected == "no_key"))
                net.assert_not_called()
                self.assertEqual(report["pillars"]["day"]["hanja"], "乙丑")
        self.assertFalse(self.home.exists())
