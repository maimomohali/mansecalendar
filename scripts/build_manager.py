"""Windows developer tools. Only the standard library is needed to open the window."""
from pathlib import Path
from queue import Empty, Queue
import os
import sys
from threading import Thread
from time import monotonic
import tkinter as tk
from tkinter import messagebox, ttk

if __package__ in (None, ""):  # Build_Manager.bat uses isolated Python (-I).
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import build_tasks as tasks

INK = "#183447"
MUTED = "#485F70"
TEAL = "#00685E"
RED = "#A4292A"
PAPER = "#F3F6F8"
FONT = "맑은 고딕"
ACTIONS = {
    "all": "한 번에 MSI 만들기",
    "setup": "개발환경 구성", "run": "Python 소스 실행", "test": "전체 테스트",
    "exe": "EXE 빌드", "msi": "MSI 빌드", "open": "결과 폴더 열기",
}


def work(action, events):
    try:
        tasks.perform(action, lambda *progress: events.put(("progress", progress)))
    except tasks.BuildError as error:
        events.put(("failure", str(error)))
    except Exception:
        # Never forward exception text, command output or local paths to the UI.
        events.put(("failure", "작업을 완료하지 못했습니다. 폴더 쓰기 권한과 빌드 안내서를 확인하세요."))
    else:
        events.put(("success", ""))


class Manager:
    def __init__(self, root):
        self.root = root
        self.active = None
        self.buttons = {}
        self.events = Queue()
        self.success = None
        root.title(f"모모의 만세력  |  빌드 관리자  v{tasks.VERSION}")
        root.configure(bg=PAPER)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)

        header = tk.Frame(root, bg=INK, padx=20, pady=10)
        header.grid(sticky="ew")
        art = tk.PhotoImage(file=str(tasks.ROOT / "mansecalendar" / "momo.png"))
        self.image = art.subsample(6)
        root.iconphoto(True, self.image)
        tk.Label(header, image=self.image, bg=INK).pack(side="left", padx=(0, 12))
        tk.Label(header, text="모모의 만세력   빌드 관리자", bg=INK, fg="white",
                 font=(FONT, 15, "bold")).pack(side="left")
        tk.Label(header, text=f"v{tasks.VERSION}\nPython 3.13.17  ·  x64", justify="right",
                 bg=INK, fg="#C3E4E2", font=(FONT, 10)).pack(side="right")

        body = tk.Frame(root, bg=PAPER, padx=20, pady=15)
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(5, weight=1)
        quick = tk.Frame(body, bg="white", padx=15, pady=13)
        quick.grid(row=0, column=0, sticky="ew")
        quick.columnconfigure(0, weight=1)
        tk.Label(quick, text="Windows 설치 파일 만들기", fg=INK, bg="white",
                 font=(FONT, 12, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(quick, text="개발환경 구성  →  전체 테스트  →  MSI 빌드",
                 fg=MUTED, bg="white", font=(FONT, 10)).grid(row=1, column=0, sticky="w")
        self.button(quick, "all").grid(row=0, column=1, rowspan=2, sticky="nsew", padx=(10, 0))

        section = tk.Frame(body, bg=PAPER)
        section.grid(row=1, column=0, sticky="ew", pady=(13, 6))
        tk.Label(section, text="단계별 작업", fg=INK, bg=PAPER,
                 font=(FONT, 11, "bold")).pack(side="left")
        self.environment = tk.Label(section, bg=PAPER, fg=MUTED, font=(FONT, 10))
        self.environment.pack(side="right")
        actions = tk.Frame(body, bg=PAPER)
        actions.grid(row=2, column=0, sticky="ew")
        for i, key in enumerate(list(ACTIONS)[1:]):
            actions.columnconfigure(i % 3, weight=1, uniform="tools")
            self.button(actions, key).grid(row=i // 3, column=i % 3,
                                          sticky="ew", padx=(0, 6 if i % 3 < 2 else 0), pady=(0, 6))

        state = tk.Frame(body, bg=PAPER)
        state.grid(row=3, column=0, sticky="ew", pady=(9, 4))
        self.status = tk.Label(state, text="작업 대기 중", fg=INK, bg=PAPER, font=(FONT, 11, "bold"))
        self.status.pack(side="left")
        self.elapsed = tk.Label(state, fg=MUTED, bg=PAPER, font=(FONT, 10))
        self.elapsed.pack(side="right")
        self.progress = ttk.Progressbar(body, mode="determinate")
        self.progress.grid(row=4, column=0, sticky="ew", pady=(0, 8))
        panel = tk.Frame(body, bg="white")
        panel.grid(row=5, column=0, sticky="nsew")
        self.log = tk.Text(panel, width=1, height=8, wrap="char", font=(FONT, 10), bg="white",
                           fg=INK, relief="flat", padx=12, pady=9, spacing3=3, state="disabled")
        scrollbar = ttk.Scrollbar(panel, command=self.log.yview)
        scrollbar.pack(side="right", fill="y")
        self.log.configure(yscrollcommand=scrollbar.set)
        self.log.pack(fill="both", expand=True)
        self.log.tag_configure("ok", foreground=TEAL)
        self.log.tag_configure("error", foreground=RED)
        self.write("처음이라면 ‘한 번에 MSI 만들기’를 누르세요. 패키지 설치에는 인터넷 연결이 필요합니다.")
        self.write("소스를 고쳤다면 ‘Python 소스 실행’으로 확인하세요. EXE와 MSI는 테스트 통과 후 만듭니다.")
        self.refresh()
        root.update_idletasks()
        width = max(740, root.winfo_reqwidth() + 24)
        height = min(root.winfo_screenheight() - 90, max(550, root.winfo_reqheight()))
        root.minsize(min(width, root.winfo_reqwidth()), min(height, root.winfo_reqheight() - 85))
        root.geometry(f"{width}x{height}")

    def button(self, parent, action):
        main = action == "all"
        button = tk.Button(parent, text=ACTIONS[action], command=lambda: self.start(action),
                           font=(FONT, 11 if main else 10, "bold"), relief="flat", bd=0,
                           cursor="hand2", padx=15, pady=9, bg=TEAL if main else "#E2EAEE",
                           fg="white" if main else INK, activebackground="#115348" if main else "#CDE3DF",
                           activeforeground="white" if main else TEAL,
                           disabledforeground="#ABCDCA" if main else "#748694")
        button.bind("<Return>", lambda event: button.invoke())
        self.buttons[action] = button
        return button

    def write(self, message, tag=""):
        self.log.configure(state="normal")
        self.log.insert("end", message + "\n", tag)
        self.log.see("end")
        self.log.configure(state="disabled")

    def refresh(self):
        ready = tasks.ready()
        self.environment.configure(text="전용 환경 있음  ·  .venv-build" if ready else "먼저 개발환경을 구성하세요")
        for key, button in self.buttons.items():
            enabled = ready or key in ("setup", "all")
            if key == "open":
                enabled = tasks.local(tasks.DIST) and tasks.DIST.is_dir()
            button.configure(state="normal" if enabled and not self.active else "disabled")

    def start(self, action):
        if self.active:
            return
        if action == "open":
            try:
                if tasks.local(tasks.DIST) and tasks.DIST.is_dir():
                    os.startfile(tasks.DIST)
                else:
                    raise OSError
            except OSError:
                self.write("프로젝트의 dist 폴더를 열지 못했습니다.", "error")
                self.refresh()
            return
        if action in ("all", "msi") and tasks.MSI.exists():
            if not messagebox.askyesno("기존 설치 파일 교체", f"{tasks.MSI.name}\n\n"
                                       "빌드에 성공하면 기존 MSI가 교체됩니다. 계속할까요?",
                                       default="no", parent=self.root):
                return
        self.active, self.success, self.stage = action, None, "준비"
        self.started = monotonic()
        self.refresh()
        self.progress.configure(value=0, maximum=len(tasks.PLANS[action]))
        self.status.configure(text="준비 중", fg=INK)
        self.write(f"\n[ {ACTIONS[action]} ]")
        if action == "run":
            self.write("만세력 창을 닫으면 빌드 관리자로 돌아옵니다. 실습에는 가상 자료만 사용하세요.")
        if action in ("all", "test", "msi", "exe"):
            self.write("테스트 창은 자동으로 열리고 닫힙니다. 완료될 때까지 기다려 주세요.")
        Thread(target=work, args=(action, self.events), daemon=True).start()
        self.root.after(80, self.poll)

    def poll(self):
        seconds = int(monotonic() - self.started)
        self.elapsed.configure(text=f"{seconds // 60:02d}:{seconds % 60:02d}")
        while True:
            try:
                event, data = self.events.get_nowait()
            except Empty:
                self.root.after(100, self.poll)
                return
            if event == "progress":
                n, label, result = data
                self.progress.configure(value=n)
                if result is None:
                    self.stage = label
                    self.status.configure(text=f"{n + 1} / {len(tasks.PLANS[self.active])}    {label} 진행 중")
                else:
                    self.write("완료   " + label + ("   ·   " + result if result else ""), "ok")
                continue
            self.success = event == "success"
            if self.success:
                self.status.configure(text=ACTIONS[self.active] + " 완료", fg=TEAL)
                if self.active in ("all", "msi", "exe"):
                    self.write("‘결과 폴더 열기’에서 새 파일을 확인하세요. 자동으로 설치하지 않습니다.")
            else:
                self.status.configure(text=self.stage + " 실패", fg=RED)
                self.write("중단   " + self.stage + " · " + data, "error")
            self.active = None
            self.refresh()
            return

    def close(self):
        if self.active:
            self.write("만세력 창을 닫거나 진행 중인 작업이 끝난 뒤 종료하세요.")
        else:
            self.root.destroy()


def main():
    if not tasks.supported():
        return 1
    root = tk.Tk()
    manager = Manager(root)
    if sys.argv[1:] == ["--smoke"]:
        root.update()
        visible = all(button.winfo_ismapped() for button in manager.buttons.values())
        root.destroy()
        return 0 if visible else 1
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
