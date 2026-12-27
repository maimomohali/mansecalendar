"""Interactive, transient comparison below a restored natal chart."""
from datetime import datetime
from tkinter import ttk

from .chart import chart_block, SELECTED
from .classification import luck_title
from .engine import KOREA, UTC
from .periods import decades, years, months, rows

ERRORS = (ValueError, TypeError, KeyError, IndexError, OverflowError, RuntimeError)
UNAVAILABLE = "기간을 확인할 수 없어 비교를 표시하지 못했습니다. 저장된 표는 그대로 볼 수 있습니다."


def now_utc():
    return datetime.now(UTC)


def containing(spans, instant):
    return next((i for i, span in enumerate(spans) if span.contains(instant)), None)


def local(instant, fmt="%Y.%m.%d"):
    return instant.astimezone(KOREA).strftime(fmt)


def captions(spans, decade):
    for span in spans:
        if not span.overlaps(decade):
            yield "범위 밖"
        else:
            partial = span.start < decade.start or span.end > decade.end
            yield local(span.start, "%m.%d") + ("*" if partial else "")


class PeriodExplorer(ttk.Frame):
    def __init__(self, parent, family, result, saved_rows, wrap):
        super().__init__(parent)
        self.family = family
        self.day = result["pillars"]["day"]["stem_index"]
        self.year_chart = self.month_chart = None
        self.annual = self.monthly = ()
        self.decades = ()
        try:
            self.decades = decades(result)
        except ERRORS:
            # Failure in the optional comparison must not hide a saved chart.
            pass
        controls = ttk.Frame(self)
        controls.pack(fill="x", pady=(2, 0))
        self.reset = ttk.Button(controls, text="현재로 돌아가기", style="Chart.TButton", command=self.current)
        self.reset.pack(side="right")
        self.summary = ttk.Label(controls, font=(family, 10, "bold"), foreground=SELECTED,
                                 wraplength=wrap - self.reset.winfo_reqwidth() - 12)
        self.summary.pack(side="left")
        self.luck = chart_block(self, family, luck_title(result["daewoon"]), saved_rows,
                                self.choose_decade if self.decades else None)
        self.hint = ttk.Label(self, style="Chart.TLabel", foreground="#455f73", wraplength=wrap)
        self.hint.pack(anchor="w", pady=(2, 0))
        self.year_box = ttk.Frame(self)
        self.year_box.pack(fill="x")
        self.month_box = ttk.Frame(self)
        self.month_box.pack(fill="x")
        self.detail = ttk.Label(self, style="Chart.TLabel", foreground="#164a73", wraplength=wrap)
        self.detail.pack(anchor="w", pady=(2, 0))
        if self.decades:
            self.current()
        else:
            self.hint.configure(text=UNAVAILABLE)
            self.reset.state(["disabled"])

    def replace_chart(self, box, title, table, callback, disabled=()):
        # Let Tk measure the new grid offscreen. Collapsing the old one first
        # can move the outer scrollbar while the user is reading another row.
        previous = box.winfo_children()
        block = ttk.Frame(box)
        chart = chart_block(block, self.family, title, table, callback, disabled)
        block.pack(fill="x")
        for child in previous:
            child.destroy()
        return chart

    def clear_months(self):
        self.month_chart = None
        self.monthly = ()
        for child in self.month_box.winfo_children():
            child.destroy()
        self.detail.configure(text="")

    def clear_years(self):
        self.clear_months()
        self.year_chart = None
        self.annual = ()
        for child in self.year_box.winfo_children():
            child.destroy()

    def current(self):
        self.now = now_utc()
        index = containing(self.decades, self.now)
        if index is None:
            self.clear_years()
            self.luck.highlight(None)
            message = "첫 대운 시작 전" if self.now < self.decades[0].start else "마지막 대운 종료 후"
            self.summary.configure(text=f"현재  ·  {message}")
            self.hint.configure(text=f"한국 시각 {local(self.now, '%Y.%m.%d %H:%M')} 기준\n"
                                "대운을 선택하면 해당 기간의 세운과 절운을 볼 수 있습니다.")
            return
        self.choose_decade(index)

    def choose_decade(self, index):
        self.luck.highlight(index)
        decade = self.decades[index]
        self.hint.configure(text=f"한국 시각 {local(self.now, '%Y.%m.%d %H:%M')} 기준 · 클릭 또는 ← → 선택 · "
                                 "대운 날짜 근사 · * 일부 겹침 · 소한은 이듬해 1월")
        try:
            self.annual = years(decade)
            table = rows(self.day, self.annual, "연도", "입춘일", captions(self.annual, decade))
        except ERRORS:
            self.clear_years()
            self.summary.configure(text="")
            self.detail.configure(text=UNAVAILABLE)
            return
        title = f"세운    {decade.label}세 대운  ·  {local(decade.start)} ~ {local(decade.end)} 직전"
        self.year_chart = self.replace_chart(self.year_box, title, table, self.choose_year)
        point = self.now if decade.contains(self.now) else decade.start
        self.choose_year(containing(self.annual, point))

    def choose_year(self, index):
        self.year_chart.highlight(index)
        decade = self.decades[self.luck.selected]
        year = self.annual[index]
        try:
            self.monthly = months(year)
            table = rows(self.day, self.monthly, f"{year.label} 절기", "절입일", captions(self.monthly, decade))
        except ERRORS:
            self.clear_months()
            self.summary.configure(text="")
            self.detail.configure(text=UNAVAILABLE)
            return
        disabled = {i for i, month in enumerate(self.monthly) if not month.overlaps(decade)}
        title = f"절운    {year.label}년 세운  ·  {local(year.start)} ~ {local(year.end)} 입춘 직전"
        self.month_chart = self.replace_chart(self.month_box, title, table, self.choose_month, disabled)
        point = self.now if decade.contains(self.now) and year.contains(self.now) else max(year.start, decade.start)
        self.choose_month(containing(self.monthly, point))

    def choose_month(self, index):
        if index not in self.month_chart.enabled:
            return
        self.month_chart.highlight(index)
        decade = self.decades[self.luck.selected]
        year = self.annual[self.year_chart.selected]
        month = self.monthly[index]
        start = max(month.start, decade.start)
        end = min(month.end, decade.end)
        mode = "현재" if start <= self.now < end else "선택"
        self.summary.configure(text=f"{mode}   {decade.label}세 {decade.pillar['hanja']} 대운  ›  "
                                    f"{year.label}년 {year.pillar['hanja']}  ›  {month.label} {month.pillar['hanja']}")
        fmt = "%Y.%m.%d %H:%M:%S"
        detail = f"{month.label} 절운   {local(month.start, fmt)} ~ {local(month.end, fmt)} 직전  ·  한국 시각(초 미만 생략)"
        if start != month.start or end != month.end:
            detail += f"\n대운과 겹치는 기간(근사)   {local(start, fmt)} ~ {local(end, fmt)} 직전"
        self.detail.configure(text=detail)
