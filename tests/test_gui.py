"""Calendar choices and saved-record searches without a display or an API key."""
import unittest
from mansecalendar.gui import lunar_choices, masked_rows


class RecordSearch(unittest.TestCase):
    rows = {
        "new": ("합성 봄빛", "음력 윤달 20230201", "0745", "2026-01-02"),
        "old": ("합성 봄빛", "양력 20000101", "1630", "2026-01-01"),
        "other": ("ABC %_[]", "양력 20240301", "1200", "2025-12-31"),
    }

    def test_mask_and_order(self):
        self.assertEqual(list(masked_rows(self.rows, "  봄  ")), [
            ("new", ("합성 봄빛", "—", "—", "2026-01-02")),
            ("old", ("합성 봄빛", "—", "—", "2026-01-01")),
        ])
        self.assertEqual([k for k, _ in masked_rows(self.rows, "  ")], list(self.rows))

    def test_names_only(self):
        for query in ("new", "0745", "20230201", "윤달", "2026-01-02"):
            with self.subTest(query=query):
                self.assertEqual(list(masked_rows(self.rows, query)), [])

    def test_literal_and_normalized_matches(self):
        for query in ("aBc", "%", "_", "[]"):
            with self.subTest(query=query):
                self.assertEqual([k for k, _ in masked_rows(self.rows, query)], ["other"])
        # A pasted Hangul syllable can arrive as its individual Unicode jamo.
        self.assertEqual([k for k, _ in masked_rows(self.rows, "\u1107\u1169\u11b7")], ["new", "old"])


class LunarChoices(unittest.TestCase):
    def test_both_dates(self):
        for day in ("20230201", "2023-02-01", "20120330"):
            with self.subTest(day=day):
                self.assertEqual(lunar_choices(day), (True, True, True))

    def test_no_leap_month(self):
        self.assertEqual(lunar_choices("20230301"), (True, False, False))

    def test_short_month(self):
        self.assertEqual(lunar_choices("2023-02-30"), (True, False, True))
        self.assertEqual(lunar_choices("19550330"), (False, True, True))

    def test_invalid_or_incomplete(self):
        for day in ("", "202302", "20230231", "20170530", "20230001", "20230200", "19070201"):
            with self.subTest(day=day):
                self.assertEqual(lunar_choices(day), (False, False, False))
