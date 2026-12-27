"""Windows-friendly Tk GUI. Calendar math and verification shared with CLI."""
import re
import tkinter as tk
from tkinter import ttk, messagebox
from concurrent.futures import ThreadPoolExecutor
from .engine import calculate,from_input,localize,AmbiguousTimeError
from .places import search
from .chart import Chart
from .classification import tables, luck_title
from .verification import verify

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


class App:
    def __init__(self, root):
        self.root = root
        root.title("만세력 — 원국과 대운")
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

        self.family = "Malgun Gothic" if root.tk.call("tk", "windowingsystem") == "win32" else "Noto Sans CJK KR"
        self.font = (self.family, 11)
        self.bold = (self.family, 11, "bold")
        unit = root.winfo_fpixels("1i") / 96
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
        style.configure("Primary.TButton", background=TEAL, foreground=PAPER)
        style.map("Primary.TButton", background=[("disabled", MUTED), ("pressed", INK), ("active", "#00554f")])

        # Keep the form at its natural width. Small screens can scroll both axes.
        self.view = tk.Canvas(root, background=BG, highlightthickness=0)
        self.view.grid(row=0, column=0, sticky="nsew")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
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
        header = tk.Frame(outer, bg=BG)
        header.pack(fill="x", pady=(0, 12))
        tk.Label(header, text="만세력", bg=BG, fg=INK, font=(self.family, 20, "bold")).pack(side="left")
        tk.Label(header, text="원국과 대운", bg=BG, fg=MUTED, font=self.font).pack(side="left", padx=10)
        tk.Label(header, textvariable=self.step, bg=BG, fg=TEAL, font=self.bold).pack(side="right")
        self.p1 = tk.Frame(outer, bg=BG)
        self.p2 = tk.Frame(outer, bg=BG)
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
        self.show_page(1)
        root.minsize(min(self.width+60, sw), min(480, sh))
        root.geometry(f"{min(self.width+90, sw)}x{min(round(720*unit), sh)}")
        root.protocol("WM_DELETE_WINDOW", self.close)

    def layout(self, event=None):
        width, height = self.view.winfo_width(), self.view.winfo_height()
        outer = self.p2.master
        expanded = self.page == 2 and getattr(self, "luck", None) is not None
        target = max(outer.winfo_reqwidth(), min(width, self.width*2)) if expanded else 0
        self.view.itemconfigure(self.window, width=target)
        left, _, right, h = self.view.bbox(self.window)
        w = right - left
        self.view.coords(self.window, max(0, (width-w)//2), 0)
        self.view.configure(scrollregion=(0, 0, max(width, w), max(height, h)))
        if h > height:
            self.vertical.grid(row=0, column=1, sticky="ns")
        else:
            self.vertical.grid_remove()
        if w > width:
            self.horizontal.grid(row=1, column=0, sticky="ew")
        else:
            self.horizontal.grid_remove()

    def wheel(self, event):
        if event.widget not in (self.output, self.selection):
            self.view.yview_scroll(-1 if event.num == 4 or event.delta > 0 else 1, "units")

    def reveal(self, event):
        widget = event.widget
        if widget.winfo_toplevel() != self.root or widget == self.view or isinstance(widget, (tk.Tk, tk.Frame, ttk.Frame)):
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
        row = self.row(card, 1, "달력 종류")
        self.choice(row, self.cal, "양력")
        self.choice(row, self.cal, "음력")
        row = self.row(card, 2, "생년월일")
        self.date_entry = self.entry(row, self.date, 13)
        ttk.Label(row, text="19800125  또는  1980-01-25", foreground=MUTED).pack(side="left")
        row = self.row(card, 3, "음력 구분")
        self.regular_btn = self.choice(row, self.leap, "평달")
        self.leap_btn = self.choice(row, self.leap, "윤달")
        ttk.Label(card, textvariable=self.hint, foreground=TEAL, wraplength=round(self.width*.7)).grid(
            row=4, column=1, sticky="w", pady=(0, 8))
        row = self.row(card, 5, "출생시간")
        self.time_entry = self.entry(row, self.time, 8)
        ttk.Label(row, text="24시간제  ·  HHMM", foreground=MUTED).pack(side="left")
        ttk.Label(card, text="오후 2시 40분 → 1440     오전 5시 5분 → 0505", font=self.bold).grid(
            row=6, column=1, sticky="w", pady=4)
        self.fold_frame = ttk.Frame(card)
        self.fold_frame.grid(row=7, column=0, columnspan=2, sticky="w", pady=8)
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
        card = self.card(self.p2, "성별과 출생지")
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
        self.selection = ttk.Combobox(row, width=41, state="readonly", font=self.font)
        self.selection.pack()
        row = self.row(card, 5, "직접 좌표")
        ttk.Label(row, text="동경 E  ").pack(side="left")
        self.lon_entry = self.entry(row, self.lon, 10, 14)
        ttk.Label(row, text="위도 N (선택)  ").pack(side="left")
        self.lat_entry = self.entry(row, self.lat, 10, 14)
        ttk.Checkbutton(card, text="KASI 음양력·일진 비교 (선택, 공공데이터포털 인증키 필요)",
                        variable=self.check).grid(row=6, column=0, columnspan=2, sticky="w", pady=(8, 0))
        self.rules(self.p2, "현지 시계시간에 당시 표준시·경도 보정과 날짜별 균시차를 적용합니다.\n"
                   "표준 경도 135°E에서 127°E로 이동하면 경도 보정은 약 −32분입니다.\n"
                   "진태양시 23:00(자시)부터 다음 일주입니다. 시계시간 기준 경계는 날짜와 경도에 따라 달라집니다.")
        nav = tk.Frame(self.p2, bg=BG)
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
        self.charts = ttk.Frame(output)
        self.charts.pack(fill="x")
        self.output = tk.Text(output, font=self.font, wrap="word", height=10, width=1,
                              background=PAPER, foreground=INK, relief="flat", spacing3=4)
        scroll = ttk.Scrollbar(output, command=self.output.yview)
        self.output.configure(yscrollcommand=scroll.set, state="disabled")
        scroll.pack(side="right", fill="y")
        self.output.pack(side="left", fill="both", expand=True)

    def add_chart(self, title, rows):
        bar = ttk.Frame(self.charts)
        bar.pack(fill="x", pady=(6, 5))
        ttk.Label(bar, text=title, foreground=INK, font=(self.family, 13, "bold")).pack(side="left")
        chart = Chart(self.charts, self.family, rows)
        chart.pack(fill="x")
        button = ttk.Button(bar, text="표 복사", command=lambda: chart.copy(button))
        button.pack(side="right")
        return chart

    def render(self, result=None):
        for child in self.charts.winfo_children():
            child.destroy()
        self.natal = self.luck = None
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        if result:
            warnings = result["warnings"]
            if warnings:
                ttk.Label(self.charts, text="\n".join(warnings), foreground="#923221",
                          wraplength=self.width-40).pack(anchor="w")
            natal, luck = tables(result)
            self.natal = self.add_chart("원국", natal)
            ttk.Label(self.charts, text="지장간 십성은 일간 기준이며, 지지 십성은 정기를 사용합니다.\n원국과 대운의 12운성은 일간 기준이고 괄호 안은 각 기둥의 천간 기준입니다.",
                      font=(self.family, 10), foreground=MUTED, wraplength=self.width-40).pack(anchor="w", pady=5)
            self.luck = self.add_chart(luck_title(result["daewoon"]), luck)
            ttk.Label(self.charts, text="시작 만 나이는 소수점 아래를 버립니다. 시작 연도는 근사치입니다.",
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
        self.p1.pack_forget()
        self.p2.pack_forget()
        if n==1:
            self.step.set("1 / 2  ·  생년월일과 출생시간")
            self.p1.pack(fill="both",expand=True)
            self.date_entry.focus_set()
        else:
            self.step.set("2 / 2  ·  성별, 출생지 및 만세력 결과")
            self.p2.pack(fill="both",expand=True)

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
        except Exception as e: messagebox.showerror("검색 오류",str(e),parent=self.root)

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
        except Exception as e:
            messagebox.showerror("입력 오류",str(e),parent=self.root)
            return
        self.busy=True
        self.btn.configure(state="disabled")
        self.back_btn.configure(state="disabled")
        self.corrected.set("진태양시와 만세력을 계산 중입니다…")
        self.render()
        def work():
            r=calculate(birth,sex,lon,lat,fold=fold)
            if loc:r["place"]=loc
            r["kasi_verification"]=verify(r,mode)
            if mode=="required" and r["kasi_verification"]["status"]!="matched":
                r["warnings"].append("공식 비교 미완료/불일치: 상담용 확정 자료로 사용하지 마세요.")
            return r
        f=self.executor.submit(work)
        def receive():
            if not f.done(): self.root.after(80,receive);return
            self.busy=False
            self.btn.configure(state="normal")
            self.back_btn.configure(state="normal")
            try:
                r=f.result()
                corrected=r["true_solar_time"][:19].replace("T"," ")
                self.corrected.set(f"진태양시   {corrected}   (총 보정 {r['total_clock_correction_minutes']:+.2f}분)")
                self.render(r)
                self.root.update_idletasks()
                # Keep the time and the first lines visible even on a short display.
                top = self.output.master.winfo_y() + self.p2.winfo_y()
                self.view.xview_moveto(0)
                self.view.yview_moveto(top / self.p2.master.winfo_height())
                v=r["kasi_verification"]
                if v["status"]=="expired":
                    messagebox.showwarning("API 인증키 만료",v["reason"],parent=self.root)
            except Exception as e:
                self.corrected.set("계산을 완료하지 못했습니다.")
                messagebox.showerror("계산 오류",str(e),parent=self.root)
        self.root.after(80,receive)

    def close(self):
        self.executor.shutdown(wait=False,cancel_futures=True)
        self.root.destroy()

def run():
    root=tk.Tk()
    App(root)
    root.mainloop()
