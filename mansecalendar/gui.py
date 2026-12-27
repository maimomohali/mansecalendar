"""Windows-friendly Tk GUI. Calendar math and verification shared with CLI."""
import tkinter as tk
from tkinter import ttk, messagebox
from concurrent.futures import ThreadPoolExecutor
from .engine import calculate,from_input
from .places import search
from .verification import verify

def report(r):
    p=r["pillars"]
    lines=["원국 (시주 / 일주 / 월주 / 연주)",
           "   ".join(p[k]["hanja"] for k in ("hour","day","month","year")),
           "   ".join(p[k]["korean"] for k in ("hour","day","month","year")),
           "",f"입력 시각: {r['civil_birth']}",f"진태양시: {r['true_solar_time'][:19]}",
           f"평태양시: {r['mean_solar_time'][:19]}",
           f"기준: {r['time_basis']} / 날짜 경계 {r['day_boundary']}",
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
        self.root=root;root.title("만세력 — 원국과 대운");root.geometry("870x750")
        self.executor=ThreadPoolExecutor(max_workers=1)
        self.date=tk.StringVar(value="2000-01-01")
        self.time=tk.StringVar(value="12:00")
        self.cal=tk.StringVar(value="양력");self.leap=tk.BooleanVar()
        self.sex=tk.StringVar(value="선택")
        self.mode=tk.StringVar(value="주소");self.place=tk.StringVar();self.lon=tk.StringVar();self.lat=tk.StringVar()
        self.timebasis=tk.StringVar(value="진태양시");self.boundary=tk.StringVar(value="자정")
        self.fold=tk.StringVar(value="자동/일반")
        self.check=tk.BooleanVar()
        self.hits=[]
        frm=ttk.Frame(root,padding=12);frm.pack(fill="both",expand=True)
        def row(label,widget,i):
            ttk.Label(frm,text=label).grid(row=i,column=0,sticky="w",pady=3)
            widget.grid(row=i,column=1,columnspan=2,sticky="ew",pady=3)
        row("생년월일 YYYY-MM-DD",ttk.Entry(frm,textvariable=self.date),0)
        row("출생 당시 시계 시간 HH:MM[:SS]",ttk.Entry(frm,textvariable=self.time),1)
        cal=ttk.Frame(frm);ttk.Combobox(cal,textvariable=self.cal,values=("양력","음력"),state="readonly",width=10).pack(side="left");ttk.Checkbutton(cal,text="윤달",variable=self.leap).pack(side="left",padx=10);row("달력",cal,2)
        row("대운 순역 기준(전통 남/여)",ttk.Combobox(frm,textvariable=self.sex,values=("선택","남","여"),state="readonly"),3)
        row("입력 방법",ttk.Combobox(frm,textvariable=self.mode,values=("주소","경도/위도"),state="readonly"),4)
        pf=ttk.Frame(frm);ttk.Entry(pf,textvariable=self.place).pack(side="left",fill="x",expand=True)
        ttk.Button(pf,text="행정구역 검색",command=self.find).pack(side="right");row("시·군·구·읍·면·동",pf,5)
        self.selection=ttk.Combobox(frm,state="readonly");row("일치 장소 선택(대표점)",self.selection,6)
        ll=ttk.Frame(frm);ttk.Label(ll,text="경도 E").pack(side="left");ttk.Entry(ll,textvariable=self.lon,width=12).pack(side="left");ttk.Label(ll,text="위도 N(선택)").pack(side="left",padx=5);ttk.Entry(ll,textvariable=self.lat,width=12).pack(side="left");row("직접 좌표",ll,7)
        row("시간 보정",ttk.Combobox(frm,textvariable=self.timebasis,values=("진태양시","평태양시","시계시간"),state="readonly"),8)
        row("일주 교체 기준",ttk.Combobox(frm,textvariable=self.boundary,values=("자정","23시"),state="readonly"),9)
        row("DST 중복 시각",ttk.Combobox(frm,textvariable=self.fold,values=("자동/일반","첫째","둘째"),state="readonly"),10)
        row("공식 데이터 비교",ttk.Checkbutton(frm,text="KASI 검증 (일자만 전송, Documents 인증키 필요)",variable=self.check),11)
        self.btn=ttk.Button(frm,text="만세력 계산",command=self.start);self.btn.grid(row=12,column=0,columnspan=3,sticky="ew",pady=6)
        output=ttk.Frame(frm);output.grid(row=13,column=0,columnspan=3,sticky="nsew")
        self.output=tk.Text(output,font=("맑은 고딕",11),wrap="word",height=15)
        scroll=ttk.Scrollbar(output,command=self.output.yview);self.output.configure(yscrollcommand=scroll.set)
        self.output.pack(side="left",fill="both",expand=True);scroll.pack(side="right",fill="y")
        frm.columnconfigure(1,weight=1);frm.rowconfigure(13,weight=1)
        self.place.trace_add("write",self.clear_places)
        root.protocol("WM_DELETE_WINDOW",self.close)
    def clear_places(self,*_):
        self.hits=[];self.selection.set("");self.selection["values"]=()
    def find(self):
        try:
            self.hits=search(self.place.get())
            self.selection["values"]=[f"{x['name']} ({x['latitude']:.5f}, {x['longitude']:.5f})" for x in self.hits]
            if len(self.hits)==1: self.selection.current(0)
            else: self.selection.set("")
            if not self.hits: messagebox.showinfo("검색 결과","일치하는 행정구역 없음. 경도를 직접 입력해 주세요.")
        except Exception as e: messagebox.showerror("검색 오류",str(e))
    def start(self):
        try:
            birth=from_input(self.date.get(),self.time.get(),"solar" if self.cal.get()=="양력" else "lunar",self.leap.get())
            sex={"남":"male","여":"female"}.get(self.sex.get())
            if not sex: raise ValueError("전통 대운 순역을 위해 남/여를 선택하세요.")
            loc=None
            if self.mode.get()=="주소":
                i=self.selection.current()
                if i<0: raise ValueError("주소를 검색하고 일치 장소를 선택하세요.")
                loc=self.hits[i];lon,lat=loc["longitude"],loc["latitude"]
            else:
                lon=float(self.lon.get());lat=float(self.lat.get()) if self.lat.get().strip() else None
            inputs=(birth,sex,lon,lat,{"진태양시":"true","평태양시":"mean","시계시간":"civil"}[self.timebasis.get()],
                    {"자정":"midnight","23시":"23"}[self.boundary.get()],{"자동/일반":None,"첫째":0,"둘째":1}[self.fold.get()])
            mode="required" if self.check.get() else "off"
        except Exception as e:
            messagebox.showerror("입력 오류",str(e));return
        self.btn.configure(state="disabled")
        def work():
            r=calculate(*inputs)
            if loc:r["place"]=loc
            r["kasi_verification"]=verify(r,mode)
            if mode=="required" and r["kasi_verification"]["status"]!="matched":
                r["warnings"].append("공식 비교 미완료/불일치: 상담용 확정 자료로 사용하지 마세요.")
            return r
        f=self.executor.submit(work)
        def receive():
            if not f.done(): self.root.after(80,receive);return
            self.btn.configure(state="normal")
            try:
                r=f.result()
                self.output.delete("1.0","end"); self.output.insert("1.0",report(r))
                v=r["kasi_verification"]
                if v["status"]=="expired":
                    messagebox.showwarning("API 인증키 만료",v["reason"],parent=self.root)
            except Exception as e:messagebox.showerror("계산 오류",str(e))
        self.root.after(80,receive)
    def close(self):
        self.executor.shutdown(wait=False,cancel_futures=True); self.root.destroy()

def run():
    root=tk.Tk();App(root);root.mainloop()
