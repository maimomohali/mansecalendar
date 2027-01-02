"""Desktop Tk GUI. Calendar math and verification shared with CLI."""
import re
import sys
from unicodedata import normalize
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, font, simpledialog
from pathlib import Path
from . import __version__
from .records import Records, RecordError, STATUS, snapshot
from .idle import IdleGuard
from concurrent.futures import ThreadPoolExecutor
from .engine import calculate,from_input,localize,AmbiguousTimeError
from .places import search
from .chart import chart_block
from .period_view import PeriodExplorer
from .classification import tables, luck_title
from .verification import verify

if sys.platform == "darwin":
    from .macos import ui as mac_ui
else:
    mac_ui = None

def report(r):
    p=r["pillars"]
    lines=["원국  ·  " + "   ".join(p[k]["hanja"] for k in ("hour", "day", "month", "year")),
           "대운  ·  " + "   ".join(d["hanja"] for d in r["daewoon"]["periods"]),
           f"입력 시각: {r['civil_birth']}",f"보정된 만세력 기준 시각(진태양시): {r['true_solar_time'][:19].replace(chr(84),chr(32))}",
           f"평태양시: {r['mean_solar_time'][:19]}",
           "일주 교체: 진태양시 23:00부터 다음 일주",
           f"시계시간 대비 경도·표준시 보정: {r['longitude_clock_correction_minutes']:+.2f}분 / 총 보정: {r['total_clock_correction_minutes']:+.2f}분",
           f"UTC 차이: {r['utc_offset_minutes']:.0f}분 / 당시 서머타임: {r['dst_minutes']:.0f}분",
           f"균시차: {r['equation_of_time_minutes']:.2f}분",
           f"경도: {r['longitude_east']:.5f}°E"]
    if r.get("place"):
        lines.append("출생지 대표점: "+r["place"]["name"]+" (GeoNames, CC BY 4.0)")
    v=r["kasi_verification"]
    lines.extend(["", "KASI 음양력·일진 비교: "+("인증키 만료" if v["status"]=="expired" else v["status"]),v.get("reason",""), *r["warnings"],
                  "명리학의 전통 계산 규칙이며 미래 예측의 과학적 검증을 뜻하지 않습니다."])
    return "\n".join(lines)

BG, INK, MUTED = "#eef3f7", "#16334a", "#455f73"
TEAL, PALE = "#006b64", "#e2f4ef"
PAPER = "#ffffff"


def lunar_choices(day):
    """Check the month independently of day 30, which can exist on just one side."""
    def valid(value, leap):
        try:
            from_input(value, "1200", "lunar", leap)
            return True
        except ValueError:
            return False

    day = day.strip()
    regular, leap = valid(day, False), valid(day, True)
    repeated = leap or (regular and valid(day[:-2] + "01", True))
    return regular, leap, repeated


def masked_rows(records, query):
    """Filter on names only. Birth details never enter a collapsed Treeview row."""
    needle = normalize("NFC", query.strip()).casefold()
    for key, (name, _, _, saved) in records.items():
        if needle in normalize("NFC", name).casefold():
            yield key, (name, "—", "—", saved)


def first_save_location(records):
    if records.msix is None:
        raise RecordError("저장 위치를 확인할 수 없습니다. 앱을 다시 시작해 주세요.")
    if mac_ui:
        return mac_ui.FIRST_SAVE
    if records.msix:
        return ("Microsoft Store판 · 사용자별 앱 데이터(LocalState)의 local_data 폴더에 저장합니다. "
                "앱을 제거하거나 초기화하면 기록이 삭제됩니다.")
    if records.frozen:
        return ("실행 파일과 같은 위치의 local_data 폴더에 저장합니다. "
                "MSI 설치판은 앱을 제거해도 설치 폴더에 기록이 남습니다.")
    return ("Python 소스판 · 소스 폴더 안의 local_data 폴더에 저장합니다. "
            "소스 폴더를 삭제하면 기록도 삭제됩니다.")


class FirstSaveDialog(simpledialog.Dialog):
    """Keep the backup guide offline and inside the same modal grab."""
    def __init__(self, parent, location, family):
        self.location = location
        self.family = family
        super().__init__(parent, "첫 명식 저장")

    def body(self, master):
        master.configure(bg=PAPER, padx=14, pady=10)
        self.heading = ttk.Label(master, text="저장하기 전에 확인하세요",
                                 font=(self.family, 13, "bold"), foreground=TEAL)
        self.heading.pack(anchor="w", pady=(0, 10))
        pages = ttk.Frame(master)
        pages.pack(fill="both", expand=True)
        width = min(self.winfo_pixels("324p"), self.winfo_screenwidth() - 100)
        recovery = mac_ui.RECOVERY if mac_ui else (
            "명식은 현재 Windows 계정으로 암호화됩니다. 복구하려면 보통 저장 당시의 PC와 "
            "Windows 계정이 필요합니다. PC를 바꾸거나 Windows를 다시 설치하면 "
            "백업이 있어도 복구하지 못할 수 있습니다.")
        location = self.location if mac_ui else self.location + " 다른 설치판으로 기록이 자동 이전되지 않습니다."
        self.notice = ttk.Label(pages, wraplength=width, justify="left", anchor="nw",
                                text=f"{location}\n\n{recovery}")
        self.guide = ttk.Label(pages, wraplength=width, justify="left", anchor="nw", text=(
            "백업 전에는 앱을 모두 닫고 local_data 폴더 전체를 안전한 개인 저장소에 복사하세요.\n\n"
            "복구 전에는 현재 폴더를 따로 보관한 뒤 호환되는 백업 폴더 전체를 원래 위치로 되돌리세요. "
            "손상이나 버전 오류가 나면 원본을 덮어쓰거나 초기화하지 마세요."))
        # Reserve the taller page's space so the actions stay in place.
        for page in (self.guide, self.notice):
            page.grid(row=0, column=0, sticky="nsew")
        self.notice.tkraise()

    def buttonbox(self):
        bar = ttk.Frame(self, padding=(14, 4, 14, 14))
        bar.pack(fill="x")
        self.help_btn = ttk.Button(bar, text="백업 안내", command=self.toggle_guide)
        self.help_btn.pack(side="left")
        self.save_btn = ttk.Button(bar, text="저장하기", style="Primary.TButton", command=self.ok)
        self.save_btn.pack(side="right")
        self.cancel_btn = ttk.Button(bar, text="취소", command=self.cancel)
        self.cancel_btn.pack(side="right", padx=8)
        self.initial_focus = self.cancel_btn
        self.bind("<Escape>", self.cancel)

    def toggle_guide(self):
        show_guide = self.save_btn.instate(["!disabled"])
        (self.guide if show_guide else self.notice).tkraise()
        self.heading.configure(text="백업과 복구" if show_guide else "저장하기 전에 확인하세요")
        self.help_btn.configure(text="돌아가기" if show_guide else "백업 안내")
        self.save_btn.configure(state="disabled" if show_guide else "normal")

    def apply(self):
        self.result = True


class DuplicateDialog(simpledialog.Dialog):
    """No action writes data here. Only the explicit save button returns True."""
    def __init__(self, parent, matches, family):
        self.matches = matches
        self.family = family
        super().__init__(parent, "같은 명식 확인")

    def body(self, master):
        master.configure(bg=PAPER, padx=12, pady=10)
        ttk.Label(master, text=f"같은 출생 정보와 명식이 {len(self.matches)}건 있습니다.",
                  font=(self.family, 13, "bold"), foreground=TEAL).pack(anchor="w", pady=(0, 8))
        box = ttk.Frame(master)
        box.pack(fill="x")
        rows = tk.Listbox(box, font=(self.family, 11), width=38, height=min(4, len(self.matches)),
                          background=BG, foreground=INK, relief="flat", exportselection=False)
        for name, saved in self.matches:
            rows.insert("end", f"{saved[:19].replace('T', ' ')}    {name}")
        y = ttk.Scrollbar(box, command=rows.yview)
        x = ttk.Scrollbar(box, orient="horizontal", command=rows.xview)
        rows.configure(xscrollcommand=x.set, yscrollcommand=y.set)
        rows.grid(row=0, column=0, sticky="ew")
        box.columnconfigure(0, weight=1)
        if len(self.matches) > 4:
            y.grid(row=0, column=1, sticky="ns")
        if any(len(name) > 8 for name, _ in self.matches):
            x.grid(row=1, column=0, sticky="ew")
        ttk.Label(master, text="별도로 저장하면 기존 기록을 그대로 두고 새 기록을 만듭니다.\n"
                  "이름이나 별명을 바꾸려면 취소 후 이전 단계에서 수정하고 다시 계산하세요.",
                  wraplength=min(self.parent.winfo_width()-90, self.winfo_pixels("320p")),
                  foreground=MUTED).pack(anchor="w", pady=(10, 0))

    def buttonbox(self):
        bar = ttk.Frame(self, padding=10)
        bar.pack(fill="x")
        self.cancel_btn = ttk.Button(bar, text="취소", command=self.cancel)
        self.cancel_btn.pack(side="left")
        self.separate_btn = ttk.Button(bar, text="별도로 저장", style="Primary.TButton", command=self.ok)
        self.separate_btn.pack(side="right")
        self.bind("<Escape>", self.cancel)

    def apply(self):
        self.result = True


class App:
    def __init__(self, root, records=None):
        self.root = root
        root.title(f"모모의 만세력  v{__version__}")
        self.records = records or Records()
        self.legacy = False
        self.storage_note = tk.StringVar(master=root)
        self.name = tk.StringVar()
        self.choice_text = tk.StringVar()
        self.summary = tk.StringVar()
        self.custom = tk.BooleanVar()
        self.key_path = tk.StringVar()
        self.key_label = tk.StringVar()
        self.revision = 0
        self.pending = self.luck = self.explorer = None
        self._align_chart = False
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.date = tk.StringVar()
        self.time = tk.StringVar()
        self.cal = tk.StringVar(value="양력")
        self.leap = tk.StringVar()
        self.hint = tk.StringVar()
        self.sex = tk.StringVar()
        self.mode = tk.StringVar(value="주소")
        self.place = tk.StringVar()
        self.lon = tk.StringVar()
        self.lat = tk.StringVar()
        self.fold = tk.StringVar()
        self.check = tk.BooleanVar()
        self.hits = []
        self.page = 1
        self.busy = False
        self.corrected = tk.StringVar()
        self.step = tk.StringVar()

        if mac_ui:
            self.family = mac_ui.family(root)
        else:
            self.family = "Malgun Gothic" if root.tk.call("tk", "windowingsystem") == "win32" else "Noto Sans CJK KR"
        self.font = (self.family, 13 if mac_ui else 11)
        self.bold = (*self.font, "bold")
        unit = root.winfo_fpixels("1i") / 96
        if mac_ui:
            unit = max(1, unit)  # Aqua reports logical points even on a Retina display.
        sw, sh = root.winfo_screenwidth()-48, root.winfo_screenheight()-100
        self.width = max(round(560 * unit), min(round(700 * unit), sw-72))
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", font=self.font, background=PAPER, foreground=INK)
        style.configure("TEntry", padding=6, bordercolor="#8ca4b4")
        style.configure("TCombobox", padding=5)
        root.option_add("*TCombobox*Listbox.font", self.font)
        for name in ("TEntry", "TCombobox"):
            style.map(name, fieldbackground=[("disabled", BG), ("!disabled", PAPER)],
                      bordercolor=[("focus", TEAL)])
        for name in ("TRadiobutton", "TCheckbutton"):
            style.map(name, background=[("active", PALE)], indicatorbackground=[("selected", "#86dace")])
        style.configure("TButton", padding=(12, 6), width=-5, font=self.bold, background=BG)
        style.configure("Chart.TButton", padding=(6, 0), font=(self.family, 9, "bold"))
        style.configure("Chart.TLabel", padding=0, borderwidth=0, font=(self.family, 10))
        style.configure("Primary.TButton", background=TEAL, foreground=PAPER)
        style.map("Primary.TButton", foreground=[("disabled", PAPER)],
                  background=[("disabled", MUTED), ("pressed", INK), ("active", "#00554f")])

        # Keep the form at its natural width. Small screens can scroll both axes.
        self.view = tk.Canvas(root, background=BG, highlightthickness=0)
        self.keep_open = tk.BooleanVar(master=root, value=False)
        self.normal_idle_text = "10분 미사용 시 자동 종료"
        self.idle_status = tk.StringVar(master=root, value=self.normal_idle_text)
        strip = tk.Frame(root, bg=BG, padx=14, pady=6)
        strip.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.keep_open_btn = ttk.Checkbutton(strip, text="이번 실행 동안 자동 종료 안 함",
                                            variable=self.keep_open, command=self.toggle_idle)
        if self.records.msix is False:
            self.keep_open_btn.pack(side="right")
        else:
            tk.Label(strip, text="공용 PC에서는 저장하지 마세요.", bg=BG, fg=MUTED,
                     font=(self.family, 10)).pack(side="right")
        tk.Label(strip, textvariable=self.idle_status, bg=BG, fg=TEAL,
                 font=(self.family, 10, "bold"), anchor="w").pack(side="left")
        self.view.grid(row=1, column=0, sticky="nsew")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)
        self.vertical = ttk.Scrollbar(root, command=self.view.yview)
        self.horizontal = ttk.Scrollbar(root, orient="horizontal", command=self.view.xview)
        self.view.configure(yscrollcommand=self.vertical.set, xscrollcommand=self.horizontal.set)
        outer = tk.Frame(self.view, bg=BG, padx=18, pady=16)
        self.window = self.view.create_window(0, 0, window=outer, anchor="nw")
        outer.bind("<Configure>", self.layout)
        self.view.bind("<Configure>", self.layout)
        root.bind("<MouseWheel>", self.wheel)
        root.bind("<Button-4>", self.wheel)
        root.bind("<Button-5>", self.wheel)
        root.bind("<FocusIn>", self.reveal)
        tk.Frame(outer, bg=BG, width=self.width, height=1).pack()
        self.header = header = tk.Frame(outer, bg=BG)
        header.pack(fill="x", pady=(0, 12))
        self.home_btn = ttk.Button(header, text="홈", command=self.go_home)
        self.home_btn.pack(side="left")
        tk.Label(header, text="모모의 만세력", bg=BG, fg=MUTED, font=self.font).pack(side="left", padx=10)
        tk.Label(header, textvariable=self.step, bg=BG, fg=TEAL, font=self.bold).pack(side="right")
        self.p1 = tk.Frame(outer, bg=BG)
        self.p2 = tk.Frame(outer, bg=BG)
        self.home = tk.Frame(outer, bg=BG)
        self.library = tk.Frame(outer, bg=BG)
        self.build_home(unit)
        self.build_list(unit)
        self.build_first()
        self.build_second()
        self.place.trace_add("write", self.clear_places)
        self.mode.trace_add("write", self.toggle_location)
        for v in (self.date, self.time, self.cal, self.leap):
            v.trace_add("write", self.reset_fold)
        for v in (self.date, self.cal):
            v.trace_add("write", self.toggle_leap)
        self.toggle_leap()
        self.toggle_location()
        for var in (self.name, self.date, self.time, self.cal, self.leap, self.sex, self.mode,
                    self.place, self.choice_text, self.lon, self.lat, self.fold, self.check,
                    self.custom, self.key_path):
            var.trace_add("write", self.changed)
        for var in (self.check, self.custom, self.key_path):
            var.trace_add("write", self.toggle_key)
        self.toggle_key()
        self.go_home()
        root.minsize(min(self.width+60, sw), min(480, sh))
        root.geometry(f"{min(self.width+90, sw)}x{min(round(720*unit), sh)}")
        self.idle = IdleGuard(root, self.close)
        root.protocol("WM_DELETE_WINDOW", self.close)
        if mac_ui and root.tk.call("tk", "windowingsystem") == "aqua":
            mac_ui.install_bindings(self)

    def toggle_idle(self):
        self.idle.set_paused(self.records.msix is False and self.keep_open.get())
        self.keep_open.set(self.idle.paused)
        self.idle_status.set("자동 종료 꺼짐 · 공용 PC 주의" if self.idle.paused else self.normal_idle_text)

    def privacy_notice(self, parent):
        box = tk.Frame(parent, bg=PALE, padx=14, pady=9)
        box.pack(fill="x", pady=(6, 8))
        lock = mac_ui.PRIVACY if mac_ui else "공용 PC에서는 저장하지 마세요. 자리를 비울 때는 Windows + L로 잠그세요."
        tk.Label(box, text=lock,
                 bg=PALE, fg=TEAL, font=(self.family, 10, "bold"), anchor="w",
                 justify="left", wraplength=self.width-65).pack(fill="x")
        tk.Label(box, textvariable=self.storage_note, bg=PALE, fg=INK, font=(self.family, 10),
                 anchor="w", justify="left", wraplength=self.width-65).pack(fill="x")
        for text, color, weight in (
            ("기본 설정에서는 10분간 사용하지 않으면 종료 1분 전에 안내합니다. 종료 시 미저장 내용은 사라집니다.",
             INK, "normal"),
            ("계산 시 KASI 비교를 선택하면 공공데이터포털 API에 인증키와 양력 날짜(최대 2개)를 보냅니다.\n"
             "이름·출생시각·주소·성별·명식 결과는 보내지 않습니다.", MUTED, "normal"),
        ):
            tk.Label(box, text=text, bg=PALE, fg=color, font=(self.family, 10, weight),
                     anchor="w", justify="left", wraplength=self.width-65).pack(fill="x")
        return box

    def build_home(self, unit):
        art = tk.PhotoImage(file=str(Path(__file__).with_name("momo.png")))
        self.icon = art.subsample(9)
        if not mac_ui:
            self.root.iconphoto(True, self.icon)
        self.mascot = art.subsample(2 if unit < 1.7 else 1)
        ivory = "#fffaf0"
        banner = tk.Frame(self.home, bg=ivory, padx=14, pady=18)
        banner.pack(fill="x", pady=(0, 12))
        tk.Label(banner, image=self.mascot, bg=ivory).pack(side="left", padx=10)
        tk.Label(banner, text="모모의 만세력", font=(self.family, 23, "bold"),
                 bg=ivory, fg=INK).pack(anchor="w", pady=(24, 0))
        tk.Label(banner, text=f"원국과 대운    ·    v{__version__}", font=self.bold,
                 bg=ivory, fg=TEAL).pack(anchor="w", pady=(0, 12))
        tk.Label(banner, text="태어난 날과 시각을 입력하면\n출생지에 맞춰 진태양시를 보정합니다.",
                 font=self.font, bg=ivory, fg=MUTED, justify="left").pack(anchor="w")
        actions = tk.Frame(self.home, bg=BG)
        actions.pack(fill="x", pady=(0, 12))
        self.new_btn = ttk.Button(actions, text="새 명식 입력", command=self.new, style="Primary.TButton")
        self.new_btn.pack(side="left", expand=True, fill="x", padx=(0, 5), ipady=6)
        self.list_btn = ttk.Button(actions, text="저장된 만세력 조회", command=self.browse)
        self.list_btn.pack(side="left", expand=True, fill="x", padx=(5, 0), ipady=6)
        guide = self.card(self.home, "이용 안내")
        for i, line in enumerate(("생년월일과 현지 시각을 입력하세요. 이름은 저장할 때만 필요합니다.",
                                  "성별과 출생지를 선택한 뒤 만세력을 계산하세요."), 1):
            ttk.Label(guide, text=f"{i:02}    {line}", font=self.font, wraplength=self.width-65).grid(
                row=i, column=0, columnspan=2, sticky="w", pady=3)
        self.count = tk.StringVar()
        ttk.Label(guide, textvariable=self.count, foreground=TEAL, font=self.bold,
                  wraplength=self.width-65).grid(row=4, column=0, columnspan=2, sticky="w", pady=(12, 0))

        self.migrate_btn = ttk.Button(guide, text="기존 기록 암호화", command=self.migrate_records)
        self.migrate_btn.grid(row=5, column=0, columnspan=2, sticky="w", pady=4)
        self.migrate_btn.grid_remove()
        self.home_privacy = self.privacy_notice(self.home)

    def build_list(self, unit):
        self.record_rows = {}
        self.revealed_key = None
        self.record_search = tk.StringVar()
        bar = ttk.Frame(self.library, padding=10)
        bar.pack(fill="x")
        ttk.Label(bar, text="이름·별명 검색", font=self.bold).pack(side="left")
        self.search_entry = ttk.Entry(bar, textvariable=self.record_search, font=self.font, width=16,
                                      exportselection=False)
        self.search_entry.pack(side="left", fill="x", expand=True, padx=10)
        self.clear_search_btn = ttk.Button(bar, text="검색 지우기", command=self.clear_record_search)
        self.clear_search_btn.pack(side="left")
        self.search_count = ttk.Label(bar, foreground=TEAL, font=self.bold, anchor="e", width=14)
        self.search_count.pack(side="right", padx=(8, 0))
        self.search_entry.bind("<Escape>", self.clear_record_search)

        self.name_font = font.Font(root=self.root, font=self.font)
        style = ttk.Style(self.root)
        style.configure("Treeview", rowheight=round(36*unit), font=self.font)
        style.configure("Treeview.Heading", font=self.bold, padding=(3, 5), background=BG, foreground=INK)
        body = ttk.Frame(self.library, padding=10)
        body.pack(fill="x", pady=10)
        body.configure(width=self.width, height=round(270*unit))
        body.grid_propagate(False)
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)
        cols = ("이름·별명", "생년월일", "출생 시각", "저장 일시")
        self.tree = ttk.Treeview(body, show="headings", columns=cols, selectmode="browse", height=9)
        for col, width in zip(cols, (155, 192, 99, 204)):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=round(width*unit), stretch=False, anchor="center")
        self.tree.grid(row=0, column=0, sticky="nsew")
        y = ttk.Scrollbar(body, command=self.tree.yview)
        x = ttk.Scrollbar(body, orient="horizontal", command=self.tree.xview)
        y.grid(row=0, column=1, sticky="ns")
        x.grid(row=1, column=0, sticky="ew")
        self.tree.configure(xscrollcommand=x.set, yscrollcommand=y.set)
        self.no_results = ttk.Label(self.tree, text="일치하는 이름이나 별명이 없습니다.", foreground=MUTED)
        actions = tk.Frame(self.library, bg=BG)
        actions.pack(fill="x", pady=(0, 10))
        self.reveal_btn = ttk.Button(actions, text="생년월일·시각 보기", width=19, command=self.toggle_birth)
        self.reveal_btn.pack(side="left")
        self.delete_btn = ttk.Button(actions, text="선택 삭제", command=self.delete_record)
        self.delete_btn.pack(side="right")
        self.open_btn = ttk.Button(actions, text="선택한 명식 조회", command=self.open_record,
                                  style="Primary.TButton")
        self.open_btn.pack(side="left", padx=8)
        self.rules(self.library, "최근 저장한 순서입니다. 한 건을 선택한 뒤 ‘생년월일·시각 보기’를 누르세요.\n"
                   "선택이나 검색어를 바꾸면 출생 정보가 다시 가려집니다.")
        self.list_privacy = self.privacy_notice(self.library)
        # In short or scaled windows keep the row actions within reach.
        def fit_list(event):
            controls = sum(w.winfo_reqheight() for w in (self.header, bar, actions))
            available = event.height - controls - 72  # outer margins and row spacing
            body.configure(height=max(round(170*unit), min(round(270*unit), available)))

        self.view.bind("<Configure>", fit_list, add="+")
        self.tree.bind("<<TreeviewSelect>>", self.record_selection_changed)
        self.record_search.trace_add("write", self.filter_records)

    def clear_record_search(self, event=None):
        self.record_search.set("")
        self.search_entry.focus_set()

    def filter_records(self, *_):
        query = self.record_search.get()
        self.revealed_key = None
        self.tree.delete(*self.tree.get_children())
        self.record_selection_changed()
        count = 0
        width = round(self.width * 0.22)
        for key, values in masked_rows(self.record_rows, query):
            self.tree.insert("", "end", iid=key, values=values)
            width = max(width, self.name_font.measure(values[0]) + 18)
            count += 1
        self.tree.column("이름·별명", width=width)
        if count or not query.strip():
            self.no_results.place_forget()
        else:
            self.no_results.place(relx=0.5, rely=0.55, anchor="center")
        self.tree.yview_moveto(0)
        self.tree.xview_moveto(0)
        label = "검색 결과" if query.strip() else "전체"
        self.search_count.configure(text=f"{label} {count}건")
        self.clear_search_btn.configure(state="normal" if query else "disabled")

    def hide_birth(self):
        if self.revealed_key is not None:
            self.tree.set(self.revealed_key, "생년월일", "—")
            self.tree.set(self.revealed_key, "출생 시각", "—")
            self.revealed_key = None
            self.tree.xview_moveto(0)
        self.reveal_btn.configure(text="생년월일·시각 보기")

    def record_selection_changed(self, event=None):
        self.hide_birth()
        state = "normal" if len(self.tree.selection()) == 1 else "disabled"
        for button in (self.reveal_btn, self.open_btn, self.delete_btn):
            button.configure(state=state)
        if self.legacy:
            self.delete_btn.configure(state="disabled")

    def toggle_birth(self):
        key = self.selected()
        if not key:
            return
        hide = self.revealed_key == key
        self.hide_birth()
        if not hide:
            _, date, time, _ = self.record_rows[key]
            self.tree.set(key, "생년월일", date)
            self.tree.set(key, "출생 시각", time)
            self.revealed_key = key
            self.tree.see(key)
            # A long alias can push the fixed-width date/time columns out of view.
            self.tree.xview_moveto(1)
            self.reveal_btn.configure(text="생년월일·시각 가리기")

    def go_home(self):
        if self.busy:
            return
        self.show_page(0)
        self.render()
        self.pending = None
        self.summary.set("")
        self.record_rows.clear()
        self.record_search.set("")
        self.migrate_btn.grid_remove()
        self.legacy = False
        try:
            self.legacy = self.records.is_legacy()
            count = len(self.records.summaries())
            if self.legacy:
                self.migrate_btn.grid()
                self.storage_note.set("기존 명식은 평문으로 저장되어 있습니다. 지금은 조회만 가능합니다.\n"
                                      "홈에서 ‘기존 기록 암호화’를 마치면 저장·삭제할 수 있습니다.")
            elif mac_ui:
                self.storage_note.set(mac_ui.STORAGE_NOTE)
            else:
                warning = ("앱을 제거하거나 초기화하면 기록이 삭제됩니다." if self.records.msix
                           else "기존 백업이나 동기화된 사본은 별도로 관리하세요.")
                self.storage_note.set("명식은 이 PC의 Windows 계정으로 암호화합니다. 같은 계정에서는 열어 볼 수 있습니다.\n"
                                      "다른 PC나 계정에서는 복구가 어려울 수 있습니다. " + warning)
            self.count.set(f"저장된 만세력  {count}건" if count else "저장된 만세력  0건  ·  아직 저장한 명식이 없습니다.")
            self.list_btn.configure(state="normal" if count else "disabled")
        except RecordError as exc:
            self.storage_note.set(mac_ui.STORAGE_ERROR if mac_ui else
                                  "저장 기록을 확인할 수 없습니다. 저장 위치와 Windows 계정을 확인하세요.")
            self.count.set(f"저장 건수 확인 실패  ·  {exc}")
            self.list_btn.configure(state="disabled")

    def migrate_records(self):
        if not self.legacy or self.page != 0 or self.busy:
            return
        prompt = ("기존 명식 전체를 현재 Windows 계정으로 암호화할까요?\n\n"
                  "다른 만세력 창을 닫고 진행하세요. 변환 후 이전 버전에서는 열 수 없습니다.\n"
                  "PC나 Windows 계정이 바뀌면 복구가 어려울 수 있습니다.\n"
                  "변환 결과를 확인한 뒤 원본 파일을 교체합니다. 별도의 평문 백업은 만들지 않습니다.\n"
                  "다른 곳에 복사한 기록과 저장 장치에 남은 흔적은 지워지지 않습니다.\n\n"
                  "취소하면 기존 파일은 그대로 유지되며 조회만 할 수 있습니다.")
        if not messagebox.askyesno("기존 기록 암호화", prompt, default="no", parent=self.root):
            return
        if self.idle.expired:
            return
        try:
            count = self.records.migrate_legacy()
        except RecordError as exc:
            messagebox.showerror("암호화 실패", str(exc), parent=self.root)
        else:
            messagebox.showinfo("암호화 완료", f"기존 명식 {count}건을 암호화했습니다.", parent=self.root)
        self.go_home()

    def new(self):
        for var in (self.name, self.date, self.time, self.sex, self.place, self.lon, self.lat):
            var.set("")
        self.check.set(False)
        self.cal.set("양력")
        self.mode.set("주소")
        self.show_page(1)

    def browse(self):
        try:
            rows = self.records.summaries()
        except RecordError as exc:
            self.go_home()
            messagebox.showerror("저장 목록 오류", str(exc), parent=self.root)
            return
        if not rows:
            self.go_home()
            return
        self.record_rows.clear()
        for key, info, saved in rows:
            date = f"{info['cal']} {info['leap']} {info['date']}".replace("  ", " ")
            self.record_rows[key] = (info["name"], date, info["time"], saved[:19].replace("T", " "))
        if self.page == 4:
            self.summary.set("")
            self.corrected.set("")
            self.render()
        self.filter_records()
        self.show_page(3)
        self.search_entry.focus_set()

    def selected(self):
        selected = self.tree.selection()
        if len(selected) == 1:
            return selected[0]
        messagebox.showinfo("명식 선택", "목록에서 한 건을 선택하세요.", parent=self.root)

    def delete_record(self):
        key = self.selected()
        if not key:
            return
        details = self.tree.set(key, "이름·별명")
        if self.revealed_key == key:
            details += f"  ·  {self.tree.set(key, '생년월일')}  {self.tree.set(key, '출생 시각')}"
        details += f"\n저장 일시  {self.tree.set(key, '저장 일시')}"
        if self.revealed_key != key:
            details += "\n\n출생 정보를 확인하려면 취소 후 ‘생년월일·시각 보기’를 누르세요."
        if messagebox.askyesno("명식 삭제", f"{details}\n선택한 한 건을 삭제할까요? 되돌릴 수 없습니다.",
                               default="no", parent=self.root) and not self.idle.expired:
            try:
                self.records.delete(key)
                self.browse()
            except RecordError as exc:
                messagebox.showerror("삭제 오류", str(exc), parent=self.root)

    def open_record(self):
        key = self.selected()
        if not key:
            return
        self.hide_birth()
        try:
            data = self.records.get(key)
            self.show_page(4)
            self.present(data["input"], data["result"], data["charts"],
                         f"저장 {data['saved'].replace('T', ' ')}   ·   v{data['app']}")
        except (RecordError, ValueError, KeyError, IndexError, TypeError, AttributeError):
            self.show_page(3)
            messagebox.showerror("조회 오류", "기록을 읽을 수 없습니다. DB 형식과 손상 여부를 확인하세요.",
                                 parent=self.root)

    def _chart_offset(self):
        return max(0, self.natal.bar.winfo_rooty() - self.p2.master.winfo_rooty() - 2)

    def _scroll_to_chart(self):
        region = self.view.tk.splitlist(self.view.cget("scrollregion"))
        self.view.yview_moveto(self._chart_offset() / max(1, int(region[3])))

    def show_charts(self):
        """Align the first title without scrolling past warnings on initial recall."""
        if self.page != 4 or self.natal is None:
            return
        self.root.update_idletasks()
        if mac_ui:
            # On a tall Aqua window the remaining content can be shorter than
            # the viewport. Give the explicit jump enough room to align.
            self._align_chart = True
            self.layout()
            self.root.update_idletasks()
        self._scroll_to_chart()
        if mac_ui:
            # Commit the canvas move before Aqua delivers the focus event.
            self.root.update_idletasks()
        self.natal.view.focus_set()

    def changed(self, *_):
        self.revision += 1
        self.pending = None
        self.exit_btn.configure(text="저장하지 않고 종료")
        self.save_btn.configure(state="disabled", text="만세력 저장")
        if self.page == 2 and (self.busy or self.luck is not None):
            self.render()
            self.summary.set("")
            self.corrected.set("입력이 변경되었습니다. 다시 계산하세요.")

    def present(self, info, result, charts, stamp=""):
        status = STATUS[result["kasi_verification"]["status"]]
        location = result.get("place", {}).get("name", "직접 입력")
        coords = f"동경 {result['longitude_east']}°"
        if result["latitude_north"] is not None:
            coords += f"  북위 {result['latitude_north']}°"
        original = f"{info['cal']} {info['leap']} {info['date']}  {info['time']} {info['fold']}"
        query = f"검색 {info['address']}  →  " if info["address"] else ""
        self.summary.set(f"{info['name'] or '익명'}   ·   {info['sex']}   ·   {original}\n"
                         f"{query}{location}  ·  {coords}\nKASI  {status}" + ("\n"+stamp if stamp else ""))
        corrected = result["true_solar_time"][:19].replace("T", " ")
        self.corrected.set(f"진태양시   {corrected}   (총 보정 {result['total_clock_correction_minutes']:+.2f}분)")
        self.render(result, charts)

    def save_record(self):
        if self.page != 2 or self.busy or self.legacy or not self.pending:
            return
        pending = self.pending
        self.save_btn.configure(state="disabled")
        try:
            first = self.records.needs_first_save_notice()
            if first:
                location = first_save_location(self.records)
                if not FirstSaveDialog(self.root, location, self.family).result:
                    return
                if self.idle.expired or self.page != 2 or self.pending is not pending:
                    return
            # Another instance may have saved a matching chart during the notice.
            matches = self.records.duplicates(pending)
            if matches and not DuplicateDialog(self.root, matches, self.family).result:
                return
            if self.idle.expired or self.page != 2 or self.pending is not pending:
                return
            self.records.save(pending, allow_create=first and not matches)
            self.pending = None
        except RecordError as exc:
            messagebox.showerror("저장 오류", str(exc), parent=self.root)
            return
        finally:
            if self.pending is pending:
                self.save_btn.configure(state="normal")
        self.save_btn.configure(state="disabled", text="저장 완료")
        self.exit_btn.configure(text="종료")

    def toggle_key(self, *_):
        active = self.check.get() and self.custom.get()
        self.custom_btn.configure(state="normal" if self.check.get() else "disabled")
        self.pick_btn.configure(state="normal" if active else "disabled")
        self.restore_btn.configure(state="normal" if active else "disabled")
        default = mac_ui.KEY_DEFAULT if mac_ui else "기본 경로  ·  Windows 문서(Documents) / saju_dataportal_api_key.txt"
        selected = "별도 인증키 파일 선택됨 · 이번 실행에서만 사용" if mac_ui and self.key_path.get() else self.key_path.get()
        self.key_label.set((selected or "파일을 선택해야 비교할 수 있습니다.") if active else default)

    def pick_key(self):
        if self.custom.get() and self.check.get():
            try:
                options = {} if mac_ui else {"filetypes": [("모든 파일", "*")]}
                selected = filedialog.askopenfilename(parent=self.root, title="인증키 파일 선택", **options)
            except (OSError, tk.TclError):
                selected = ""
                messagebox.showerror("파일 선택", "파일 선택창을 열 수 없습니다.", parent=self.root)
            if not self.idle.expired:
                self.key_path.set(selected or "")

    def restore_key(self):
        self.key_path.set("")
        self.custom.set(False)

    def layout(self, event=None):
        width, height = self.view.winfo_width(), self.view.winfo_height()
        outer = self.p2.master
        expanded = self.page in (2, 4) and getattr(self, "luck", None) is not None
        target = max(outer.winfo_reqwidth(), min(width, self.width*2)) if expanded else 0
        self.view.itemconfigure(self.window, width=target)
        left, _, right, h = self.view.bbox(self.window)
        w = right - left
        self.view.coords(self.window, max(0, (width-w)//2), 0)
        if self._align_chart and self.page == 4 and self.natal is not None:
            h = max(h, self._chart_offset() + height)
        self.view.configure(scrollregion=(0, 0, max(width, w), max(height, h)))
        if h > height:
            self.vertical.grid(row=1, column=1, sticky="ns")
        else:
            self.vertical.grid_remove()
        if w > width:
            self.horizontal.grid(row=2, column=0, sticky="ew")
        else:
            self.horizontal.grid_remove()

    def wheel(self, event):
        if event.widget not in (self.output, self.selection, self.tree):
            self.view.yview_scroll(-1 if event.num == 4 or event.delta > 0 else 1, "units")

    def reveal(self, event):
        widget = event.widget
        if self._align_chart and self.page == 4 and self.natal and widget is self.natal.view:
            # Aqua may still report the pre-jump screen coordinates. Keep the
            # absolute title anchor instead of adding a second relative scroll.
            self._scroll_to_chart()
            return
        if widget.winfo_toplevel() != self.root or widget in (self.view, self.keep_open_btn) or isinstance(widget, (tk.Tk, tk.Frame, ttk.Frame)):
            return
        for axis in ("x", "y"):
            size = "width" if axis == "x" else "height"
            pos = getattr(widget, "winfo_root"+axis)() - getattr(self.view, "winfo_root"+axis)()
            end = pos + getattr(widget, "winfo_"+size)()
            limit = getattr(self.view, "winfo_"+size)()
            if pos < 0 or end > limit:
                move = getattr(self.view, axis+"view")
                first, last = move()
                offset = pos-6 if pos < 0 else end-limit+6
                move("moveto", first + offset*(last-first)/limit)

    def card(self, page, title):
        card = tk.Frame(page, bg=PAPER, padx=20, pady=14, highlightthickness=1,
                        highlightbackground="#d4e0e8")
        card.pack(fill="x", pady=(0, 12))
        card.columnconfigure(1, weight=1)
        ttk.Label(card, text=title, foreground=TEAL, font=(self.family, 14, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
        return card

    def row(self, card, index, label):
        ttk.Label(card, text=label, font=self.bold, width=15).grid(
            row=index, column=0, sticky="w", padx=(0, 10))
        row = ttk.Frame(card)
        row.grid(row=index, column=1, sticky="w", pady=4)
        return row

    def choice(self, row, var, text, value=None):
        button = ttk.Radiobutton(row, variable=var, text=text, value=value or text)
        button.pack(side="left", padx=(0, 14))
        return button

    def entry(self, row, var, width, size=15):
        entry = ttk.Entry(row, textvariable=var, width=width, font=(self.family, size))
        entry.pack(side="left", padx=(0, 10))
        return entry

    def build_first(self):
        card = self.card(self.p1, "생년월일과 출생시간")
        row = self.row(card, 1, "이름 또는 별명")
        self.name_entry = self.entry(row, self.name, 16, 12)
        ttk.Label(row, text="저장 시 필수 · 최대 40자\n공용 PC에서는 비워 두세요.", foreground=MUTED).pack(side="left")
        row = self.row(card, 2, "달력 종류")
        self.choice(row, self.cal, "양력")
        self.choice(row, self.cal, "음력")
        row = self.row(card, 3, "생년월일")
        self.date_entry = self.entry(row, self.date, 13)
        ttk.Label(row, text="19800125  또는  1980-01-25", foreground=MUTED).pack(side="left")
        row = self.row(card, 4, "음력 구분")
        self.regular_btn = self.choice(row, self.leap, "평달")
        self.leap_btn = self.choice(row, self.leap, "윤달")
        ttk.Label(card, textvariable=self.hint, foreground=TEAL, wraplength=round(self.width*.7)).grid(
            row=5, column=1, sticky="w", pady=(0, 8))
        row = self.row(card, 6, "출생시간")
        self.time_entry = self.entry(row, self.time, 8)
        ttk.Label(row, text="24시간제  ·  HHMM", foreground=MUTED).pack(side="left")
        ttk.Label(card, text="오후 2시 40분 → 1440     오전 5시 5분 → 0505", font=self.bold).grid(
            row=7, column=1, sticky="w", pady=4)
        self.fold_frame = ttk.Frame(card)
        self.fold_frame.grid(row=8, column=0, columnspan=2, sticky="w", pady=8)
        ttk.Label(self.fold_frame, text="두 번 존재하는 시계시간입니다.").pack(side="left", padx=8)
        self.choice(self.fold_frame, self.fold, "첫째 시각", "첫째")
        self.choice(self.fold_frame, self.fold, "둘째 시각", "둘째")
        self.fold_frame.grid_remove()
        self.rules(self.p1, "태어났을 당시 현지 시계시간을 그대로 입력하세요.\n"
                   "다음 단계에서 출생지에 따라 당시 표준시·서머타임, 경도와 균시차를 자동 보정합니다.")
        self.next_btn = ttk.Button(self.p1, text="다음   Next →", command=self.next_page, style="Primary.TButton")
        self.next_btn.pack(anchor="e")

    def rules(self, page, text):
        tk.Label(page, text=text, justify="left", anchor="w", bg=PALE, fg=INK,
                 font=self.font, padx=16, pady=10, wraplength=self.width-40).pack(fill="x", pady=(0, 12))

    def build_second(self):
        self.inputs = tk.Frame(self.p2, bg=BG)
        self.recall_nav = ttk.Frame(self.p2)
        self.return_btn = ttk.Button(self.recall_nav, text="← 저장 목록", command=self.browse)
        self.return_btn.pack(side="left")
        self.chart_btn = ttk.Button(self.recall_nav, text="원국부터 보기 ↓", command=self.show_charts)
        self.chart_btn.pack(side="left", padx=6)
        card = self.card(self.inputs, "성별과 출생지")
        row = self.row(card, 1, "대운 순역 기준")
        self.choice(row, self.sex, "남성", "남")
        self.choice(row, self.sex, "여성", "여")
        row = self.row(card, 2, "입력 방법")
        self.choice(row, self.mode, "주소 입력", "주소")
        self.choice(row, self.mode, "경도 직접 입력", "경도/위도")
        row = self.row(card, 3, "시·군·구·읍·면·동")
        self.place_entry = self.entry(row, self.place, 26, 12)
        self.search_btn = ttk.Button(row, text="검색", command=self.find)
        self.search_btn.pack(side="left")
        row = self.row(card, 4, "대표 좌표 선택")
        self.selection = ttk.Combobox(row, textvariable=self.choice_text, width=41, state="readonly", font=self.font)
        self.selection.pack()
        row = self.row(card, 5, "직접 좌표")
        ttk.Label(row, text="동경 E  ").pack(side="left")
        self.lon_entry = self.entry(row, self.lon, 10, 14)
        ttk.Label(row, text="위도 N (선택)  ").pack(side="left")
        self.lat_entry = self.entry(row, self.lat, 10, 14)
        ttk.Checkbutton(card, text="KASI 음양력·일진 비교 (선택 시 인증키와 양력 날짜 최대 2개 전송)",
                        variable=self.check).grid(row=6, column=0, columnspan=2, sticky="w", pady=(8, 0))
        keys = ttk.Frame(card)
        keys.grid(row=7, column=0, columnspan=2, sticky="w", pady=4)
        self.custom_btn = ttk.Checkbutton(keys, text="별도 인증키 파일 사용", variable=self.custom)
        self.custom_btn.pack(side="left")
        self.pick_btn = ttk.Button(keys, text="인증키 파일 선택…", command=self.pick_key)
        self.pick_btn.pack(side="left", padx=8)
        self.restore_btn = ttk.Button(keys, text="기본값으로 복원", command=self.restore_key)
        self.restore_btn.pack(side="left")
        ttk.Label(card, textvariable=self.key_label, wraplength=self.width-60, foreground=MUTED,
                  font=(self.family, 10)).grid(row=8, column=0, columnspan=2, sticky="w")
        self.rules(self.inputs, "현지 시계시간에 당시 표준시·경도 보정과 날짜별 균시차를 적용합니다.\n"
                   "표준 경도 135°E에서 127°E로 이동하면 경도 보정은 약 −32분입니다.\n"
                   "진태양시 23:00(자시)부터 다음 일주입니다. 시계시간 기준 경계는 날짜와 경도에 따라 달라집니다.")
        nav = tk.Frame(self.inputs, bg=BG)
        nav.pack(fill="x", pady=(0, 12))
        self.back_btn = ttk.Button(nav, text="← Back   이전", command=lambda: self.show_page(1))
        self.back_btn.pack(side="left")
        self.btn = ttk.Button(nav, text="만세력 계산", command=self.start, style="Primary.TButton")
        self.btn.pack(side="right")
        output = ttk.Frame(self.p2, padding=14)
        output.pack(fill="x")
        result = ttk.Label(output, textvariable=self.corrected, font=(self.family, 13, "bold"),
                                foreground=TEAL, wraplength=self.width-40)
        result.pack(anchor="w", pady=(0, 8))
        ttk.Label(output, textvariable=self.summary, foreground=MUTED,
                  wraplength=self.width-40).pack(anchor="w")
        self.result_privacy = self.privacy_notice(output)
        self.actions = ttk.Frame(output)
        location = {True: "사용자 앱 데이터 / LocalState", False: "앱 폴더"}.get(self.records.msix)
        if mac_ui and location:
            label = f"저장 위치  ·  {mac_ui.LOCATION}/local_data/saju_records.sqlite3"
        else:
            label = f"저장 위치  ·  {location} / local_data/saju_records.sqlite3" if location else "저장 위치 확인 불가"
        ttk.Label(self.actions, text=label,
                  font=(self.family, 10), foreground=MUTED, wraplength=self.width-50).pack(anchor="w")
        self.save_btn = ttk.Button(self.actions, text="만세력 저장", style="Primary.TButton",
                                   command=self.save_record, state="disabled")
        self.save_btn.pack(side="left", pady=5)
        self.exit_btn = ttk.Button(self.actions, text="저장하지 않고 종료", command=self.close)
        self.exit_btn.pack(side="right", pady=5)
        ttk.Button(self.actions, text="홈으로", command=self.go_home).pack(side="right", padx=6)
        self.charts = ttk.Frame(output)
        self.charts.pack(fill="x")
        self.output = tk.Text(output, font=self.font, wrap="word", height=10, width=1,
                              background=PAPER, foreground=INK, relief="flat", spacing3=4)
        scroll = ttk.Scrollbar(output, command=self.output.yview)
        self.output.configure(yscrollcommand=scroll.set, state="disabled")
        scroll.pack(side="right", fill="y")
        self.output.pack(side="left", fill="both", expand=True)

    def render(self, result=None, charts=None):
        self._align_chart = False
        for child in self.charts.winfo_children():
            child.destroy()
        self.natal = self.luck = self.explorer = None
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        if result:
            warnings = result["warnings"]
            if warnings:
                ttk.Label(self.charts, text="\n".join(warnings), foreground="#923221",
                          wraplength=self.width-40).pack(anchor="w")
            natal, luck = charts
            # Keep the four pillars together while the longer period charts can grow.
            pillars = ttk.Frame(self.charts)
            pillars.pack()
            ttk.Frame(pillars, width=self.width - 20, height=1).pack()
            self.natal = chart_block(pillars, self.family, "원국", natal, natal=True)
            ttk.Label(self.natal.bar, text="십성은 일간 기준, 지지는 정기 사용  ·  12운성은 일간 기준, 괄호 안은 각 기둥의 천간 기준",
                      style="Chart.TLabel", foreground=MUTED, wraplength=self.width-160).pack(side="left", padx=10)
            if self.page == 4:
                self.explorer = PeriodExplorer(self.charts, self.family, result, luck, self.width-40)
                self.explorer.pack(fill="x")
                self.luck = self.explorer.luck
            else:
                self.luck = chart_block(self.charts, self.family, luck_title(result["daewoon"]), luck)
                note = "명식을 저장한 뒤 ‘저장된 만세력 조회’에서 열면 대운별 세운과 절운을 비교할 수 있습니다."
                if sys.platform in ("win32", "darwin"):
                    from .save_hint import SaveHint
                    SaveHint(self.charts, note, self.bold).pack(fill="x", pady=(6, 0))
                else:
                    ttk.Label(self.charts, text=note, font=self.bold, foreground=TEAL,
                              wraplength=self.width-40).pack(anchor="w", pady=(6, 0))
            ttk.Label(self.charts, text="시작 만 나이는 소수점 아래를 버립니다. 대운 시작일과 연도는 근사치입니다.",
                      font=(self.family, 10), foreground=MUTED, wraplength=self.width-40).pack(anchor="w", pady=5)
            ttk.Separator(self.charts).pack(fill="x", pady=10)
            self.output.insert("1.0", report(result))
        self.output.configure(state="disabled")
        self.output.yview_moveto(0)
        self.layout()

    def toggle_leap(self, *_):
        self.leap.set("")
        self.regular_btn.state(["disabled"])
        self.leap_btn.state(["disabled"])
        if self.cal.get() == "양력":
            self.hint.set("양력 윤년은 자동으로 확인합니다.")
            return
        regular, leap, repeated = lunar_choices(self.date.get())
        if not regular and not leap:
            self.hint.set("음력 날짜를 확인하세요. 입력 범위는 1908~2050년입니다.")
        elif not repeated:
            self.leap.set("평달")
            self.hint.set("이 달은 윤달이 없어 평달을 자동 적용합니다.")
        else:
            if regular:
                self.regular_btn.state(["!disabled"])
            if leap:
                self.leap_btn.state(["!disabled"])
            if regular and leap:
                self.hint.set("같은 날짜가 두 번 있습니다. 평달 또는 윤달을 선택하세요.")
            else:
                only = "평달" if regular else "윤달"
                self.hint.set(f"이 날짜는 {only}에만 있습니다. {only}을 선택하세요.")

    def reset_fold(self,*_):
        self.fold.set("")
        self.fold_frame.grid_remove()

    def show_page(self,n):
        if self.busy: return
        self.view.yview_moveto(0)
        self.view.xview_moveto(0)
        self.page=n
        self.layout()
        for panel in (self.p1, self.p2, self.home, self.library, self.inputs, self.recall_nav, self.actions):
            panel.pack_forget()
        if n == 0:
            self.header.pack_forget()
        else:
            self.header.pack(fill="x", pady=(0, 12))
        self.step.set(("시작하기", "1 / 2  ·  생년월일과 출생시간", "2 / 2  ·  성별과 출생지",
                       "저장된 만세력", "저장 기록  ·  읽기 전용")[n])
        (self.home, self.p1, self.p2, self.library, self.p2)[n].pack(fill="both", expand=True)
        if n == 1:
            self.date_entry.focus_set()
        elif n == 2:
            self.inputs.pack(before=self.output.master, fill="x")
            self.actions.pack(before=self.charts, fill="x", pady=5)
            self.summary.set("")
            self.changed()
        elif n == 4:
            self.recall_nav.pack(before=self.output.master, anchor="w", pady=(0, 8))

    def _birth(self):
        if not re.fullmatch(r"[0-9]{4}",self.time.get().strip()):
            raise ValueError("출생시간은 24시간제 숫자 네 자리로 입력하세요. 예: 1440, 0505")
        lunar = self.cal.get() == "음력"
        if lunar and not self.leap.get():
            raise ValueError(self.hint.get())
        b = from_input(self.date.get(), self.time.get(), "lunar" if lunar else "solar",
                       lunar and self.leap.get() == "윤달")
        fold={"첫째":0,"둘째":1}.get(self.fold.get())
        localize(b,fold)
        return b,fold

    def next_page(self):
        try:
            name = self.name.get().strip()
            if len(name) > 40 or not name.isprintable():
                raise ValueError("이름 또는 별명은 40자 이내 한 줄로 입력하세요.")
            self._birth()
        except AmbiguousTimeError as exc:
            self.fold_frame.grid()
            messagebox.showwarning("출생시간 확인",str(exc),parent=self.root)
            return
        except ValueError as exc:
            messagebox.showerror("입력 오류",str(exc),parent=self.root)
            return
        self.corrected.set("보정된 진태양시는 만세력 계산 후 여기에 표시됩니다.")
        self.render()
        self.show_page(2)

    def clear_places(self,*_):
        self.hits=[]
        self.selection.set("")
        self.selection["values"]=()

    def toggle_location(self,*_):
        by_place=self.mode.get()=="주소"
        for w in (self.place_entry,self.search_btn):
            w.configure(state="normal" if by_place else "disabled")
        self.selection.configure(state="readonly" if by_place else "disabled")
        for w in (self.lon_entry,self.lat_entry):
            w.configure(state="disabled" if by_place else "normal")

    def find(self):
        if self.mode.get()!="주소": return
        try:
            self.hits=search(self.place.get())
            self.selection["values"]=[f"{x['name']} ({x['latitude']:.5f}, {x['longitude']:.5f})" for x in self.hits]
            if len(self.hits)==1: self.selection.current(0)
            else: self.selection.set("")
            if not self.hits: messagebox.showinfo("검색 결과","일치하는 행정구역 없음. 경도를 직접 입력해 주세요.",parent=self.root)
        except ValueError as exc:
            messagebox.showerror("검색 오류", str(exc), parent=self.root)
        except Exception:
            messagebox.showerror("검색 오류", "지명 자료를 읽을 수 없습니다. 앱 설치 상태를 확인하세요.", parent=self.root)

    def start(self):
        if self.busy or self.page!=2: return
        try:
            birth,fold=self._birth()
            sex={"남":"male","여":"female"}.get(self.sex.get())
            if not sex: raise ValueError("전통 대운 순역을 위해 성별을 선택하세요.")
            loc=None
            if self.mode.get()=="주소":
                i=self.selection.current()
                if i<0: raise ValueError("주소를 검색하고 일치 장소를 선택하세요.")
                loc=self.hits[i];lon,lat=loc["longitude"],loc["latitude"]
            else:
                lon=float(self.lon.get())
                lat=float(self.lat.get()) if self.lat.get().strip() else None
            mode="required" if self.check.get() else "off"
            key_path = None
            if self.check.get() and self.custom.get():
                key_path = self.key_path.get()
                if not key_path:
                    raise ValueError("별도 인증키 파일을 선택하거나 기본값으로 복원하세요.")
            info = dict(name=self.name.get().strip(), date=self.date.get().strip(),
                        time=self.time.get().strip(), cal=self.cal.get(), leap=self.leap.get(),
                        sex=self.sex.get(), fold=self.fold.get(), address=self.place.get().strip() if loc else "")
            if len(info["address"]) > 120 or not info["address"].isprintable():
                raise ValueError("주소는 한 줄로 120자 이내로 입력하세요.")
        except Exception as e:
            messagebox.showerror("입력 오류",str(e),parent=self.root)
            return
        self.changed()
        revision = self.revision
        self.summary.set("")
        self.busy=True
        self.home_btn.configure(state="disabled")
        self.btn.configure(state="disabled")
        self.back_btn.configure(state="disabled")
        self.corrected.set("진태양시와 만세력을 계산 중입니다…")
        self.render()
        def work():
            r=calculate(birth,sex,lon,lat,fold=fold)
            if loc:r["place"]=loc
            r["kasi_verification"]=verify(r, mode, key_path=key_path)
            if mode=="required" and r["kasi_verification"]["status"]!="matched":
                r["warnings"].append("공식 비교 미완료/불일치: 상담용 확정 자료로 사용하지 마세요.")
            return r
        f=self.executor.submit(work)
        def receive():
            if not f.done(): self.root.after(80,receive);return
            self.busy=False
            self.btn.configure(state="normal")
            self.back_btn.configure(state="normal")
            self.home_btn.configure(state="normal")
            if self.revision != revision:
                return
            try:
                r=f.result()
                charts = tables(r)
                self.present(info, r, charts)
                if r["kasi_verification"]["status"] == "error":
                    self.summary.set(self.summary.get()+"\n"+r["kasi_verification"].get("reason", "비교 실패"))
                if self.legacy:
                    self.summary.set(self.summary.get()+"\n저장하려면 먼저 홈에서 ‘기존 기록 암호화’를 완료하세요.")
                elif info["name"]:
                    self.pending = snapshot(info, r, charts)
                    self.save_btn.configure(state="normal")
                else:
                    self.summary.set(self.summary.get()+"\n이름 없이 계산했습니다. 공용 PC에서는 저장하지 마세요. 개인 PC에서 저장하려면 별명을 입력하고 다시 계산하세요.")
                self.root.update_idletasks()
                # Keep the time and the first lines visible even on a short display.
                top = self.output.master.winfo_y() + self.p2.winfo_y()
                self.view.xview_moveto(0)
                self.view.yview_moveto(top / self.p2.master.winfo_height())
                v=r["kasi_verification"]
                if v["status"]=="expired":
                    messagebox.showwarning("API 인증키 만료",v["reason"],parent=self.root)
            except Exception as exc:
                self.corrected.set("계산을 완료하지 못했습니다.")
                message = str(exc) if isinstance(exc, ValueError) else "입력값과 앱 설치 상태를 확인하세요."
                messagebox.showerror("계산 오류", message, parent=self.root)
        self.root.after(80,receive)

    def close(self):
        self.idle.stop()
        self.executor.shutdown(wait=False,cancel_futures=True)
        self.root.destroy()

def run(*, on_callback_error=None):
    root=tk.Tk()
    if on_callback_error is not None:
        root.report_callback_exception = on_callback_error
    App(root)
    root.mainloop()
