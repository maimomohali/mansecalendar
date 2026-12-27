"""Traditional classifications of existing engine pillars. No predictions or Tk."""
from dataclasses import dataclass

from .engine import BRANCHES, K_BRANCHES, K_STEMS, STEMS

ELEMENTS = "목화토금수"
# Seasonal residual, middle and principal stems, in 子..亥 order.
# See docs/VALIDATION.md for school differences and source comparisons.
HIDDEN = ("壬—癸", "癸辛己", "戊丙甲", "甲—乙", "乙癸戊", "戊庚丙",
          "丙己丁", "丁乙己", "戊壬庚", "庚—辛", "辛丁戊", "戊甲壬")
RELATIONS = (("비견", "겁재"), ("식신", "상관"), ("편재", "정재"),
             ("편관", "정관"), ("편인", "정인"))
STAGES = ("장생", "목욕", "관대", "건록", "제왕", "쇠", "병", "사", "묘", "절", "태", "양")
LONGEVITY = "亥午寅酉寅酉巳子申卯"


def ten_star(day, target):
    """Stem indices in 甲..癸 order. Element offset identifies 生/剋 direction."""
    relation = (target // 2 - day // 2) % 5
    return RELATIONS[relation][(day + target) % 2]


def stage(day, branch):
    start = BRANCHES.index(LONGEVITY[day])
    direction = 1 if day % 2 == 0 else -1
    return STAGES[((branch - start) * direction) % 12]


@dataclass(frozen=True)
class Symbol:
    hanja: str
    reading: str
    element: str

    def __str__(self):
        return f"{self.hanja} ({self.reading}·{self.element})"


SHARED_ROWS = ("천간 십성", "천간", "지지", "지지 십성", "12운성")


def pillar_values(day, pillar, is_day=False):
    s, b = pillar["stem_index"], pillar["branch_index"]
    principal = STEMS.index(HIDDEN[b][-1])
    return [
        "일간(나)" if is_day else ten_star(day, s),
        Symbol(STEMS[s], K_STEMS[s], ELEMENTS[s // 2]),
        Symbol(BRANCHES[b], K_BRANCHES[b], ELEMENTS[principal // 2]),
        ten_star(day, principal),
        f"{stage(day, b)}({stage(s, b)})",
    ]


def column(day, pillar, title=None):
    """None denotes a luck period. Only the natal day column represents self."""
    values = pillar_values(day, pillar, title == "일주")
    if title is None:
        # Avoid rounding up near an integer in the six-decimal year field.
        age = pillar["start_age_months_floor"] // 12
        return [str(age), *values, pillar["start_civil_approx"][:4]]
    b = pillar["branch_index"]
    hidden = [
        "—" if stem == "—" else f"{stem} {ten_star(day, STEMS.index(stem))}"
        for stem in HIDDEN[b]
    ]
    return [title, *values, *hidden]


def tables(result):
    pillars = result["pillars"]
    day = pillars["day"]["stem_index"]
    order = (("hour", "시주"), ("day", "일주"), ("month", "월주"), ("year", "연주"))
    natal = [column(day, pillars[k], title) for k, title in order]
    periods = result["daewoon"]["periods"]
    luck = [column(day, period) for period in periods]
    hidden_rows = ("지장간 여기", "지장간 중기", "지장간 정기")
    return (
        list(zip(("원국", *SHARED_ROWS, *hidden_rows), *natal, strict=True)),
        list(zip(("만 나이(세)", *SHARED_ROWS, "시작년(경)"), *luck, strict=True)),
    )


def luck_title(daewoon):
    direction = "순행" if daewoon["direction"] == "forward" else "역행"
    first = daewoon["periods"][0]["start_civil_approx"]
    return f"대운   {direction}    ·    첫 시작일 {first}경"


def tsv(rows):
    return "\n".join("\t".join(map(str, row)) for row in rows)
