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
from scripts.build_text import tr

INK = "#183447"
MUTED = "#485F70"
TEAL = "#00685E"
RED = "#A4292A"
PAPER = "#F3F6F8"
ACTIONS = ("all", "setup", "run", "test", "exe", "msi", "open")


def work(action, events):
    try:
        tasks.perform(action, lambda *progress: events.put(("progress", progress)))
    except tasks.BuildError as error:
        events.put(("failure", str(error)))
    except Exception:
        # Never forward exception text, command output or local paths to the UI.
        events.put(("failure", tr("unexpected")))
    else:
        events.put(("success", ""))


class Manager:
    def __init__(self, root):
        self.root = root
        self.active = None
        self.buttons = {}
        self.events = Queue()
        self.success = None
        self.font = tr("font")
        root.title(f"{tr('title')}  v{tasks.VERSION}")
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
        tk.Label(header, text=tr("heading"), bg=INK, fg="white",
                 font=(self.font, 15, "bold")).pack(side="left")
        tk.Label(header, text=f"v{tasks.VERSION}\nPython 3.13.17  ·  x64", justify="right",
                 bg=INK, fg="#C3E4E2", font=(self.font, 10)).pack(side="right")

        body = tk.Frame(root, bg=PAPER, padx=20, pady=15)
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(5, weight=1)
        quick = tk.Frame(body, bg="white", padx=15, pady=13)
        quick.grid(row=0, column=0, sticky="ew")
        quick.columnconfigure(0, weight=1)
        tk.Label(quick, text=tr("quick"), fg=INK, bg="white",
                 font=(self.font, 12, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(quick, text=tr("sequence"),
                 fg=MUTED, bg="white", font=(self.font, 10)).grid(row=1, column=0, sticky="w")
        self.button(quick, "all").grid(row=0, column=1, rowspan=2, sticky="nsew", padx=(10, 0))

        section = tk.Frame(body, bg=PAPER)
        section.grid(row=1, column=0, sticky="ew", pady=(13, 6))
        tk.Label(section, text=tr("tools"), fg=INK, bg=PAPER,
                 font=(self.font, 11, "bold")).pack(side="left")
        self.environment = tk.Label(section, bg=PAPER, fg=MUTED, font=(self.font, 10))
        self.environment.pack(side="right")
        actions = tk.Frame(body, bg=PAPER)
        actions.grid(row=2, column=0, sticky="ew")
        for i, key in enumerate(ACTIONS[1:]):
            actions.columnconfigure(i % 3, weight=1, uniform="tools")
            self.button(actions, key).grid(row=i // 3, column=i % 3,
                                          sticky="ew", padx=(0, 6 if i % 3 < 2 else 0), pady=(0, 6))

        state = tk.Frame(body, bg=PAPER)
        state.grid(row=3, column=0, sticky="ew", pady=(9, 4))
        self.status = tk.Label(state, text=tr("idle"), fg=INK, bg=PAPER, font=(self.font, 11, "bold"))
        self.status.pack(side="left")
        self.elapsed = tk.Label(state, fg=MUTED, bg=PAPER, font=(self.font, 10))
        self.elapsed.pack(side="right")
        self.progress = ttk.Progressbar(body, mode="determinate")
        self.progress.grid(row=4, column=0, sticky="ew", pady=(0, 8))
        panel = tk.Frame(body, bg="white")
        panel.grid(row=5, column=0, sticky="nsew")
        self.log = tk.Text(panel, width=1, height=8, wrap="char", font=(self.font, 10), bg="white",
                           fg=INK, relief="flat", padx=12, pady=9, spacing3=3, state="disabled")
        scrollbar = ttk.Scrollbar(panel, command=self.log.yview)
        scrollbar.pack(side="right", fill="y")
        self.log.configure(yscrollcommand=scrollbar.set)
        self.log.pack(fill="both", expand=True)
        self.log.tag_configure("ok", foreground=TEAL)
        self.log.tag_configure("error", foreground=RED)
        self.write(tr("welcome"))
        self.write(tr("preview_tip"))
        self.refresh()
        root.update_idletasks()
        width = max(740, root.winfo_reqwidth() + 24)
        height = min(root.winfo_screenheight() - 90, max(550, root.winfo_reqheight()))
        root.minsize(min(width, root.winfo_reqwidth()), min(height, root.winfo_reqheight() - 85))
        root.geometry(f"{width}x{height}")

    def button(self, parent, action):
        main = action == "all"
        button = tk.Button(parent, text=tr(action), command=lambda: self.start(action),
                           font=(self.font, 11 if main else 10, "bold"), relief="flat", bd=0,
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
        self.environment.configure(text=tr("ready") if ready else tr("missing"))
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
                self.write(tr("open_error"), "error")
                self.refresh()
            return
        if action in ("all", "msi") and tasks.MSI.exists():
            if not messagebox.askyesno(tr("replace_title"), tasks.MSI.name + "\n\n" + tr("replace"),
                                       default="no", parent=self.root):
                return
        self.active, self.success, self.stage = action, None, tr("start")
        self.started = monotonic()
        self.refresh()
        self.progress.configure(value=0, maximum=len(tasks.PLANS[action]))
        self.status.configure(text=tr("starting"), fg=INK)
        self.write(f"\n[ {tr(action)} ]")
        if action == "run":
            self.write(tr("run_tip"))
        if action in ("all", "test", "msi", "exe"):
            self.write(tr("test_tip"))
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
                n, key, result = data
                label = tr(key)
                self.progress.configure(value=n)
                if result is None:
                    self.stage = label
                    prefix = f"{n + 1} / {len(tasks.PLANS[self.active])}    "
                    self.status.configure(text=prefix + tr("running", stage=label))
                else:
                    self.write(tr("done", stage=label) + ("   ·   " + result if result else ""), "ok")
                continue
            self.success = event == "success"
            if self.success:
                self.status.configure(text=tr("success", action=tr(self.active)), fg=TEAL)
                if self.active in ("all", "msi", "exe"):
                    self.write(tr("output_tip"))
            else:
                self.status.configure(text=tr("failed", stage=self.stage), fg=RED)
                self.write(tr("stopped", stage=self.stage, reason=data), "error")
            self.active = None
            self.refresh()
            return

    def close(self):
        if self.active:
            self.write(tr("close"))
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
