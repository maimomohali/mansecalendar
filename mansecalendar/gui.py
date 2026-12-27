"""Windows-friendly Tk GUI. Calendar math and verification shared with CLI."""
import re
import tkinter as tk
from tkinter import ttk, messagebox
from concurrent.futures import ThreadPoolExecutor
from .engine import calculate,from_input,localize,AmbiguousTimeError
from .places import search
from .verification import verify

def report(r):
    p=r["pillars"]
    lines=["원국 (시주 / 일주 / 월주 / 연주)",
           "   ".join(p[k]["hanja"] for k in ("hour","day","month","year")),
           "   ".join(p[k]["korean"] for k in ("hour","day","month","year")),
           "",f"입력 시각: {r['civil_birth']}",f"보정된 만세력 기준 시각(진태양시): {r['true_solar_time'][:19].replace(chr(84),chr(32))}",
           f"평태양시: {r['mean_solar_time'][:19]}",
           "일주 교체: 진태양시 23:00부터 다음 일주",
           f"시계시간 대비 경도·표준시 보정: {r['longitude_clock_correction_minutes']:+.2f}분 / 총 보정: {r['total_clock_correction_minutes']:+.2f}분",
           f"UTC 차이: {r['utc_offset_minutes']:.0f}분 / 당시 서머타임: {r['dst_minutes']:.0f}분",
           f"균시차: {r['equation_of_time_minutes']:.2f}분",
           f"경도: {r['longitude_east']:.5f}°E", "",
           f"대운: {'순행' if r['daewoon']['direction']=='forward' else '역행'}",
           f"기산 만 나이(환산): {r['daewoon']['start_age_years']:.3f}세",
           "대운      시작 만 나이(환산)     예상 시작일(근사)"]
    if r.get("place"): lines.insert(10,"출생지 대표점: "+r["place"]["name"]+" (GeoNames, CC BY 4.0)")
    for d in r["daewoon"]["periods"]:
        lines.append(f"{d['hanja']} ({d['korean']})   {d['start_age_years']:7.3f}세       {d['start_civil_approx']}")
    v=r["kasi_verification"]
    lines.extend(["", "KASI 음양력·일진 비교: "+("인증키 만료" if v["status"]=="expired" else v["status"]),v.get("reason",""), *r["warnings"],
                  "명리학의 전통 계산 규칙이며 미래 예측의 과학적 검증을 뜻하지 않습니다."])
    return "\n".join(lines)

class App:
    def __init__(self,root):
        self.root=root
        root.title("만세력 — 원국과 대운")
        root.geometry("900x820")
        root.minsize(760,680)
        self.executor=ThreadPoolExecutor(max_workers=1)
        self.date=tk.StringVar(value="")
        self.time=tk.StringVar(value="")
        self.cal=tk.StringVar(value="양력")
        self.leap=tk.BooleanVar()
        self.sex=tk.StringVar(value="")
        self.mode=tk.StringVar(value="주소")
        self.place=tk.StringVar()
        self.lon=tk.StringVar()
        self.lat=tk.StringVar()
        self.fold=tk.StringVar(value="")
        self.check=tk.BooleanVar()
        self.hits=[]
        self.page=1
        self.busy=False
        self.corrected=tk.StringVar(value="보정된 진태양시는 만세력 계산 후 여기에 표시됩니다.")
        self.step=tk.StringVar()
        outer=ttk.Frame(root,padding=14)
        outer.pack(fill="both",expand=True)
        ttk.Label(outer,text="만세력 · 원국과 대운",font=("맑은 고딕",17,"bold")).pack(anchor="w")
        ttk.Label(outer,textvariable=self.step,font=("맑은 고딕",11,"bold")).pack(anchor="w",pady=(4,10))
        self.body=ttk.Frame(outer)
        self.body.pack(fill="both",expand=True)
        self.p1=ttk.Frame(self.body)
        self.p2=ttk.Frame(self.body)
        self.build_first()
        self.build_second()
        self.place.trace_add("write",self.clear_places)
        self.mode.trace_add("write",self.toggle_location)
        for v in (self.date,self.time,self.cal,self.leap):
            v.trace_add("write",self.reset_fold)
        self.cal.trace_add("write",self.toggle_leap)
        self.toggle_leap()
        self.toggle_location()
        self.show_page(1)
        root.protocol("WM_DELETE_WINDOW",self.close)

    def build_first(self):
        p=self.p1
        p.columnconfigure(1,weight=1)
        ttk.Label(p,text="생년월일",font=("맑은 고딕",11)).grid(row=0,column=0,sticky="w",pady=8,padx=(0,18))
        self.date_entry=ttk.Entry(p,textvariable=self.date,width=28)
        self.date_entry.grid(row=0,column=1,sticky="ew",pady=8)
        ttk.Label(p,text="출생시간 (24시간제 HHMM)",font=("맑은 고딕",11)).grid(row=1,column=0,sticky="w",pady=8)
        self.time_entry=ttk.Entry(p,textvariable=self.time,width=28)
        self.time_entry.grid(row=1,column=1,sticky="ew",pady=8)
        ttk.Label(p,text="날짜 예시: 19800125 또는 1980-01-25").grid(row=2,column=1,sticky="w")
        ttk.Label(p,text="시간 예시: 오후 2시 40분 → 1440 / 오전 5시 5분 → 0505").grid(row=3,column=1,sticky="w",pady=(0,12))
        ttk.Label(p,text="달력 종류").grid(row=4,column=0,sticky="w",pady=6)
        cal=ttk.Frame(p)
        cal.grid(row=4,column=1,sticky="w")
        ttk.Radiobutton(cal,text="양력",variable=self.cal,value="양력").pack(side="left",padx=(0,10))
        ttk.Radiobutton(cal,text="음력",variable=self.cal,value="음력").pack(side="left",padx=(0,10))
        self.leap_btn=ttk.Checkbutton(cal,text="윤달",variable=self.leap)
        self.leap_btn.pack(side="left")
        self.fold_frame=ttk.Frame(p)
        self.fold_frame.grid(row=5,column=0,columnspan=2,sticky="ew",pady=8)
        ttk.Label(self.fold_frame,text="당시 시계시간이 두 번 존재합니다. 어느 시각인지 확인하세요.").pack(anchor="w")
        ttk.Radiobutton(self.fold_frame,text="첫째 시각",variable=self.fold,value="첫째").pack(side="left",padx=5)
        ttk.Radiobutton(self.fold_frame,text="둘째 시각",variable=self.fold,value="둘째").pack(side="left",padx=5)
        self.fold_frame.grid_remove()
        info=ttk.LabelFrame(p,text="시간 입력 안내",padding=12)
        info.grid(row=6,column=0,columnspan=2,sticky="ew",pady=14)
        ttk.Label(info,text="태어났을 당시 기록된 시계시간을 그대로 입력하세요. 직접 시간을 빼거나 더하지 마세요.\n다음 단계에서 출생지를 입력하면 역사적 한국 표준시·서머타임, 경도 및 균시차를 자동 보정합니다.",wraplength=710,justify="left").pack(anchor="w")
        btns=ttk.Frame(p)
        btns.grid(row=7,column=0,columnspan=2,sticky="ew",pady=10)
        self.next_btn=ttk.Button(btns,text="Next  →",command=self.next_page)
        self.next_btn.pack(side="right",ipadx=24,ipady=5)

    def build_second(self):
        p=self.p2
        p.columnconfigure(1,weight=1)
        p.rowconfigure(10,weight=1)
        sex=ttk.Frame(p)
        ttk.Label(p,text="성별 (전통 대운 순역)").grid(row=0,column=0,sticky="w",pady=4,padx=(0,16))
        sex.grid(row=0,column=1,sticky="w")
        ttk.Radiobutton(sex,text="남성",variable=self.sex,value="남").pack(side="left",padx=(0,12))
        ttk.Radiobutton(sex,text="여성",variable=self.sex,value="여").pack(side="left")
        ttk.Label(p,text="출생지 입력 방법").grid(row=1,column=0,sticky="w",pady=4)
        methods=ttk.Frame(p)
        methods.grid(row=1,column=1,sticky="w")
        ttk.Radiobutton(methods,text="주소 입력",variable=self.mode,value="주소").pack(side="left",padx=(0,12))
        ttk.Radiobutton(methods,text="경도 직접 입력",variable=self.mode,value="경도/위도").pack(side="left")
        ttk.Label(p,text="시·군·구·읍·면·동").grid(row=2,column=0,sticky="w",pady=4)
        pf=ttk.Frame(p)
        pf.grid(row=2,column=1,sticky="ew")
        self.place_entry=ttk.Entry(pf,textvariable=self.place)
        self.place_entry.pack(side="left",fill="x",expand=True)
        self.search_btn=ttk.Button(pf,text="검색",command=self.find)
        self.search_btn.pack(side="right",padx=(6,0))
        ttk.Label(p,text="검색 결과 (대표 좌표)").grid(row=3,column=0,sticky="w",pady=4)
        self.selection=ttk.Combobox(p,state="readonly")
        self.selection.grid(row=3,column=1,sticky="ew")
        ttk.Label(p,text="직접 좌표 (경도 필수)").grid(row=4,column=0,sticky="w",pady=4)
        ll=ttk.Frame(p)
        ll.grid(row=4,column=1,sticky="w")
        ttk.Label(ll,text="동경 E").pack(side="left")
        self.lon_entry=ttk.Entry(ll,textvariable=self.lon,width=12)
        self.lon_entry.pack(side="left",padx=5)
        ttk.Label(ll,text="위도 N (선택)").pack(side="left",padx=(8,0))
        self.lat_entry=ttk.Entry(ll,textvariable=self.lat,width=12)
        self.lat_entry.pack(side="left",padx=5)
        rules=ttk.LabelFrame(p,text="계산 기준 · 진태양시",padding=8)
        rules.grid(row=5,column=0,columnspan=2,sticky="ew",pady=(8,4))
        ttk.Label(rules,text="항상 출생 당시 시계시간에 표준시·경도 보정과 날짜별 균시차를 적용합니다.\n예: 한국 표준시 기준 경도 135°E, 출생지 127°E일 때 경도만 약 −32분 보정됩니다.\n최종 보정시각이 23:00(자시 시작)이면 다음 일주입니다. 시계시간의 23:30 전후가 될 수 있으나 날짜와 경도마다 다릅니다.",wraplength=780,justify="left").pack(anchor="w")
        ttk.Checkbutton(p,text="공공데이터포털 KASI 음양력·일진 비교 (선택, 인증키 필요)",variable=self.check).grid(row=6,column=0,columnspan=2,sticky="w",pady=4)
        nav=ttk.Frame(p)
        nav.grid(row=7,column=0,columnspan=2,sticky="ew",pady=(4,6))
        self.back_btn=ttk.Button(nav,text="← Back",command=lambda:self.show_page(1))
        self.back_btn.pack(side="left",ipadx=12,ipady=3)
        self.btn=ttk.Button(nav,text="만세력 계산",command=self.start)
        self.btn.pack(side="right",ipadx=20,ipady=3)
        ttk.Separator(p).grid(row=8,column=0,columnspan=2,sticky="ew",pady=(2,6))
        ttk.Label(p,textvariable=self.corrected,font=("맑은 고딕",12,"bold"),wraplength=780).grid(row=9,column=0,columnspan=2,sticky="w",pady=(0,6))
        output=ttk.Frame(p)
        output.grid(row=10,column=0,columnspan=2,sticky="nsew")
        self.output=tk.Text(output,font=("맑은 고딕",11),wrap="word",height=10)
        scroll=ttk.Scrollbar(output,command=self.output.yview)
        self.output.configure(yscrollcommand=scroll.set)
        self.output.pack(side="left",fill="both",expand=True)
        scroll.pack(side="right",fill="y")

    def toggle_leap(self,*_):
        if self.cal.get()=="양력":
            if self.leap.get(): self.leap.set(False)
            self.leap_btn.configure(state="disabled")
        else:
            self.leap_btn.configure(state="normal")

    def reset_fold(self,*_):
        self.fold.set("")
        self.fold_frame.grid_remove()

    def show_page(self,n):
        if self.busy: return
        self.page=n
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
        b=from_input(self.date.get(),self.time.get(),"solar" if self.cal.get()=="양력" else "lunar",self.leap.get())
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
        self.output.delete("1.0","end")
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
        self.output.delete("1.0","end")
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
                self.corrected.set(f"보정된 출생시각: {corrected}  (진태양시, 총 보정 {r['total_clock_correction_minutes']:+.2f}분)")
                self.output.insert("1.0",report(r))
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
