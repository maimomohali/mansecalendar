"""Calendar choices without a display or an API key."""
import unittest
from mansecalendar.gui import lunar_choices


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
