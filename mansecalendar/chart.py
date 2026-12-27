"""Tk rendering for a classification table with fixed row headings."""
import tkinter as tk
from tkinter import ttk

from .classification import Symbol, tsv

INK = "#16334a"
LINE = "#d7e2e8"
COLORS = {
    "목": ("#176647", "#ffffff"),
    "화": ("#ac343a", "#ffffff"),
    "토": ("#f6d487", "#54360b"),
    "금": ("#e3e9f0", "#23364d"),
    "수": ("#183657", "#ffffff"),
}


class Chart(tk.Frame):
    def __init__(self, parent, family, rows):
        super().__init__(parent, bg=LINE, padx=1, pady=1)
        self.rows = rows
        self.family = family
        self.cells = {}
        self.columnconfigure(1, weight=1)
        labels = tk.Frame(self, bg=LINE)
        labels.columnconfigure(0, minsize=self.winfo_pixels("70p"))
        self.headings = {}
        labels.grid(row=0, column=0, sticky="ns")
        self.view = tk.Canvas(self, width=1, highlightthickness=0, bg=LINE)
        self.view.grid(row=0, column=1, sticky="ew")
        body = tk.Frame(self.view, bg=LINE)
        bar = ttk.Scrollbar(self, orient="horizontal", command=self.view.xview)
        # Position the whole grid as one unit. Embedded canvas windows can keep
        # their old width until scrolled when the outer form starts off-screen.
        def scroll(first, last):
            bar.set(first, last)
            body.place_configure(x=-round(self.view.canvasx(0)))

        self.view.configure(xscrollcommand=scroll)

        for i, (label, *values) in enumerate(rows):
            heading = tk.Label(labels, text=label, font=(family, 10, "bold"),
                               padx=6, bg="#edf3f6", fg=INK)
            self.headings[label] = heading
            heading.grid(row=i, column=0, sticky="nsew", pady=(0, 1))
            for j, value in enumerate(values):
                cell = self.cell(body, value, i)
                self.cells[label, j] = cell
                cell.grid(row=i, column=j, sticky="nsew", padx=(1, 0), pady=(0, 1))

        # Packed glyphs acquire their requested heights only after geometry propagation.
        self.update_idletasks()
        for i in range(len(rows)):
            height = max(w.winfo_reqheight() for container in (labels, body)
                         for w in container.grid_slaves(row=i))
            for frame in (labels, body):
                frame.rowconfigure(i, minsize=height+1)
        for j in range(len(rows[0])-1):
            body.columnconfigure(j, uniform="pillar", weight=1)
        self.update_idletasks()
        count = len(rows[0]) - 1
        minimum = body.winfo_reqwidth() // count
        height = body.winfo_reqheight()
        self.view.configure(height=height)

        def resize(event):
            visible = max(1, min(count, event.width // minimum))
            pitch = max(minimum, event.width // visible)
            width = pitch * count if visible < count else event.width
            self.view.configure(xscrollincrement=pitch)
            body.place(x=-round(self.view.canvasx(0)), y=0, width=width, height=height)
            self.view.configure(scrollregion=(0, 0, width, body.winfo_reqheight()))
            if visible < count:
                bar.grid(row=1, column=1, sticky="ew")
            else:
                self.view.xview_moveto(0)
                bar.grid_remove()

        self.view.bind("<Configure>", resize)
        self.view.configure(takefocus=True)
        self.view.bind("<Left>", lambda _: self.view.xview_scroll(-1, "units"))
        self.view.bind("<Right>", lambda _: self.view.xview_scroll(1, "units"))

    def cell(self, parent, value, row):
        if isinstance(value, Symbol):
            bg, fg = COLORS[value.element]
            frame = tk.Frame(parent, bg=bg, padx=8, pady=3)
            tk.Label(frame, text=value.hanja, font=(self.family, 22, "bold"),
                     bg=bg, fg=fg, pady=0).pack()
            tk.Label(frame, text=f"{value.reading} · {value.element}",
                     font=(self.family, 10), bg=bg, fg=fg, pady=0).pack()
            return frame
        return tk.Label(parent, text=value, font=(self.family, 11, "bold" if not row else "normal"),
                        fg="white" if not row else INK, bg="#20505c" if not row else "white",
                        padx=8, pady=3)

    def copy(self, button):
        self.clipboard_clear()
        self.clipboard_append(tsv(self.rows))
        button.configure(text="복사 완료")
        timer = button.after(1500, lambda: button.configure(text="표 복사"))
        button.bind("<Destroy>", lambda _: button.after_cancel(timer), add="+")
