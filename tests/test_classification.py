"""Synthetic checks independent of Tk, the network and the user's files."""
import copy
import unittest

from mansecalendar.classification import column, luck_title, stage, tables, ten_star, tsv
from mansecalendar.engine import BRANCHES, calculate, from_input, pillar


class Classification(unittest.TestCase):
    def test_ten_stars(self):
        expected = "비견 겁재 식신 상관 편재 정재 편관 정관 편인 정인".split()
        for day in range(10):
            for offset, name in enumerate(expected):
                # Advance by element, then switch polarity for the second star.
                target = ((day + (offset // 2) * 2) % 10) ^ (offset % 2)
                self.assertEqual(ten_star(day, target), name)

    def test_elements(self):
        for i, element in enumerate("목목화화토토금금수수"):
            self.assertEqual(column(0, pillar(i, 0), "시주")[2].element, element)
        for i, element in enumerate("수토목목토화화토금금토수"):
            self.assertEqual(column(0, pillar(0, i), "연주")[3].element, element)

    def test_branch_principal_stem(self):
        expected = "정인 정재 비견 겁재 편재 식신 상관 정재 편관 정관 편재 편인"
        for branch, star in enumerate(expected.split()):
            self.assertEqual(column(0, pillar(0, branch), "월주")[4], star)

    def test_hidden_rows(self):
        self.assertEqual(column(0, pillar(0, 8), "월주")[-3:], ["戊 편재", "壬 편인", "庚 편관"])
        self.assertEqual(column(0, pillar(0, 0), "월주")[-3:], ["壬 편인", "—", "癸 정인"])
        for b in range(12):
            values = column(8, pillar(b, b), "시주")
            self.assertEqual(values[-2] == "—", b in (0, 3, 9))
            self.assertEqual(values[-1].split()[1], values[4])
        self.assertEqual(column(8, pillar(5, 7), "시주")[-3], "丁 정재")

    def test_dual_stage_and_copy(self):
        result = calculate(from_input("20240101", "1200"), "male", 127)
        natal, luck = tables(result)
        self.assertEqual(natal[5][1:3], ("사(목욕)", "목욕(목욕)"))
        self.assertEqual(luck[5][1], "장생(제왕)")
        self.assertIn("지장간 여기\t丙 식신\t壬 편인", tsv(natal))
        self.assertIn("지장간 중기\t己 정재\t—", tsv(natal))
        self.assertIn("지장간 정기\t丁 상관\t癸 정인", tsv(natal))
        self.assertIn("12운성\t장생(제왕)", tsv(luck))

    def test_all_stages(self):
        names = "장생 목욕 관대 건록 제왕 쇠 병 사 묘 절 태 양".split()
        for day, start in enumerate("亥午寅酉寅酉巳子申卯"):
            for step, name in enumerate(names):
                b = BRANCHES.index(start) + (step if day % 2 == 0 else -step)
                self.assertEqual(stage(day, b % 12), name)
        for b in range(12):
            self.assertEqual(stage(2, b), stage(4, b))
            self.assertEqual(stage(3, b), stage(5, b))
        self.assertEqual(stage(9, 11), "제왕")

    def test_tables_preserve_engine_data(self):
        result = calculate(from_input("20240101", "1200"), "male", 127)
        before = copy.deepcopy(result)
        natal, luck = tables(result)
        self.assertEqual(natal[0], ("원국", "시주", "일주", "월주", "연주"))
        self.assertEqual(natal[1][2], "일간(나)")
        self.assertEqual(luck[0][1:], tuple(str(8+i*10) for i in range(12)))
        self.assertEqual(luck[-1][1], "2032")
        self.assertEqual(luck_title(result["daewoon"]), "대운   역행    ·    첫 시작일 2032-03-29경")
        self.assertIn("甲 (갑·목)", tsv(natal))
        self.assertTrue(all(line.count("\t") == 12 for line in tsv(luck).splitlines()))
        self.assertEqual(result, before)
        self.assertEqual(result["daewoon"]["periods"][0]["start_age_years"], 8.242314)

    def test_floor_near_boundary(self):
        period = dict(pillar(0, 0), start_age_years=7.0, start_age_months_floor=83,
                      start_civil_approx="2030-01-01")
        self.assertEqual(column(0, period)[:2], ["6", "비견"])
