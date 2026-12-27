"""Read-only comparison of saved decades and local astronomical solar terms."""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from itertools import pairwise

from .classification import SHARED_ROWS, pillar_values
from .engine import KOREA, UTC, daewoon_age, daewoon_date, pillar, term, year_month_indices


@dataclass(frozen=True)
class Span:
    label: str
    start: datetime
    end: datetime
    pillar: dict

    def __post_init__(self):
        if self.start >= self.end:
            raise ValueError("운의 시작과 끝이 올바르지 않습니다.")

    def contains(self, instant):
        return self.start <= instant < self.end

    def overlaps(self, other):
        return self.start < other.end and other.start < self.end


def _day_start(day):
    # With fold=0 a skipped midnight maps to the first valid instant of the day.
    return datetime.combine(day, time.min, KOREA).astimezone(UTC)


def decades(result):
    """Use the dates and pillars as saved. Only the final exclusive end is missing."""
    luck = result["daewoon"]
    periods = luck["periods"]
    boundaries = [_day_start(date.fromisoformat(p["start_civil_approx"])) for p in periods]
    # Recover the full precision of the elapsed interval from the two saved
    # instants. Using the rounded starting age could move the end by one day.
    birth = datetime.fromisoformat(result["civil_birth"])
    utc = birth.replace(tzinfo=UTC) - timedelta(minutes=result["utc_offset_minutes"])
    reference = datetime.fromisoformat(luck["reference_term_utc"])
    age = daewoon_age(utc, reference)
    boundaries.append(_day_start(daewoon_date(birth, age, len(periods))))
    return tuple(Span(str(p["start_age_months_floor"] // 12), start, end, p.copy())
                 for p, (start, end) in zip(periods, pairwise(boundaries), strict=True))


def years(decade):
    """Complete Ipchun-to-Ipchun spans intersecting the selected decade."""
    spans = []
    for year in range(decade.start.year - 1, decade.end.year + 1):
        start = term(year, 2)[1]
        end = term(year + 1, 2)[1]
        ys, yb, _, _ = year_month_indices(year, 2)
        span = Span(str(year), start, end, pillar(ys, yb))
        if span.overlaps(decade):
            spans.append(span)
    return tuple(spans)


def months(year):
    """Twelve solar months, including next January's Sohan as the last month."""
    starts = []
    for i in range(12):
        y, m = year.start.year + (i + 1) // 12, (i + 1) % 12 + 1
        name, start = term(y, m)
        _, _, ms, mb = year_month_indices(y, m)
        starts.append((name, start, pillar(ms, mb)))
    ends = [start for _, start, _ in starts[1:]] + [year.end]
    return tuple(Span(name, start, end, p)
                 for (name, start, p), end in zip(starts, ends, strict=True))


def rows(day, spans, heading, foot, captions):
    """Use the same birth-day relationships and symbols as the saved tables."""
    columns = [(s.label, *pillar_values(day, s.pillar), caption)
               for s, caption in zip(spans, captions, strict=True)]
    return list(zip((heading, *SHARED_ROWS, foot), *columns, strict=True))
