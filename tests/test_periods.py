"""Synthetic regression tests for the read-only comparison under saved charts."""
from copy import deepcopy
from datetime import datetime, timedelta
import unittest

from mansecalendar.classification import column, tables
from mansecalendar.engine import KOREA, UTC, calculate, term
from mansecalendar.periods import Span, decades, months, rows, years
from mansecalendar.records import snapshot

TICK = timedelta(microseconds=1)


class LinkedPeriods(unittest.TestCase):
    def test_saved_decades_are_half_open_and_do_not_change_snapshot(self):
        for sex in ("male", "female"):
            with self.subTest(sex=sex):
                # Using the six-decimal age here would end the forward chart a day early.
                result = calculate(datetime(2024, 6, 20, 8, 38), sex, 127, count=13)
                # The thirteenth engine date is an oracle, not part of the saved chart.
                end = result["daewoon"]["periods"].pop()["start_civil_approx"]
                result["kasi_verification"] = {"status": "not_requested"}
                info = dict(name="합성", date="20240620", time="0838", cal="양력",
                            sex="남" if sex == "male" else "여", leap="", fold="", address="")
                saved = snapshot(info, result, tables(result))["result"]
                before = deepcopy(saved)
                periods = decades(saved)
                self.assertEqual(len(periods), 12)
                self.assertEqual(periods[-1].end, datetime.fromisoformat(end).replace(tzinfo=KOREA))
                for span, source in zip(periods, saved["daewoon"]["periods"], strict=True):
                    start = datetime.fromisoformat(source["start_civil_approx"]).replace(tzinfo=KOREA)
                    self.assertEqual(span.start, start)
                    self.assertEqual(span.pillar["hanja"], source["hanja"])
                    self.assertFalse(span.contains(start - TICK))
                    self.assertTrue(span.contains(start))
                    self.assertTrue(span.contains(span.end - TICK))
                    self.assertFalse(span.contains(span.end))
                for left, right in zip(periods, periods[1:]):
                    self.assertEqual(left.end, right.start)
                    self.assertFalse(left.overlaps(right))
                self.assertEqual(len(months(years(periods[-1])[-1])), 12)
                self.assertEqual(saved, before)

    def test_historical_midnight_gap(self):
        first = decades(calculate(datetime(1951, 5, 7, 3, 37), "female", 127))[0]
        # In Seoul the first clock time on 1961-08-10 was 00:30.
        self.assertEqual(first.start, datetime(1961, 8, 9, 15, 30, tzinfo=UTC))
        self.assertEqual((first.start - TICK).astimezone(KOREA).day, 9)

    def test_midyear_change_includes_both_partial_years(self):
        first, second, *_ = decades(calculate(datetime(2024, 6, 1, 12), "male", 127))
        sequence = years(first)
        self.assertEqual([s.label for s in sequence], [str(y) for y in range(2025, 2036)])
        self.assertTrue(all(first.overlaps(s) for s in sequence))
        self.assertEqual(sequence[-1], years(second)[0])
        self.assertTrue(sequence[-1].contains(second.start))
        self.assertEqual(sequence[-1].start, term(2035, 2)[1])
        self.assertEqual(sequence[-1].end, term(2036, 2)[1])

    def test_exact_lichun_and_all_twelve_term_boundaries(self):
        start, change, end = (term(y, 2)[1] for y in (2024, 2025, 2026))
        previous, current = years(Span("경계", start, end, {}))
        self.assertEqual((previous.pillar["hanja"], current.pillar["hanja"]), ("甲辰", "乙巳"))
        self.assertTrue(previous.contains(change - TICK))
        self.assertFalse(previous.contains(change))
        self.assertTrue(current.contains(change))
        sequence = months(current)
        self.assertEqual([s.label for s in sequence],
                         "입춘 경칩 청명 입하 망종 소서 입추 백로 한로 입동 대설 소한".split())
        self.assertEqual(sequence[0].pillar["hanja"], "戊寅")
        self.assertEqual(sequence[-1].end, end)
        prior = months(previous)[-1]
        for i, span in enumerate(sequence):
            with self.subTest(term=span.label):
                boundary = term(2025, i + 2)[1] if i < 11 else term(2026, 1)[1]
                self.assertEqual(prior.end, boundary)
                self.assertEqual(span.start, boundary)
                self.assertTrue(prior.contains(boundary - TICK))
                self.assertFalse(prior.contains(boundary))
                self.assertTrue(span.contains(boundary))
                local = boundary.astimezone(KOREA).replace(tzinfo=None)
                natal = calculate(local, "male", 127)["pillars"]
                self.assertEqual(current.pillar, natal["year"])
                self.assertEqual(span.pillar, natal["month"])
                prior = span

    def test_table_uses_natal_day_for_both_levels(self):
        annual = years(Span("합성", term(2025, 2)[1], term(2026, 2)[1], {}))
        for spans in (annual, months(annual[0])):
            captions = [s.start.astimezone(KOREA).strftime("%m/%d") for s in spans]
            grid = rows(7, spans, "구간", "시작", captions)
            self.assertEqual(len(grid), 7)
            self.assertEqual(tuple(grid[0]), ("구간", *(s.label for s in spans)))
            self.assertEqual(tuple(grid[-1]), ("시작", *captions))
            for i, s in enumerate(spans, 1):
                self.assertEqual([r[i] for r in grid[1:6]], column(7, s.pillar, "연주")[1:6])
