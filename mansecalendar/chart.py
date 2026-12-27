"""Tk rendering for a classification table with fixed row headings."""
import tkinter as tk
from tkinter import font, ttk

from .classification import RELATIONS, Symbol, tsv

TEN_STARS = frozenset(star for pair in RELATIONS for star in pair)
INK = "#16334a"
SELECTED = "#1057b1"
HOVER = "#77b4ef"
HEADER = "#20505c"
LINE = "#d7e2e8"
COLORS = {
    "목": ("#176647", "#ffffff"),
    "화": ("#ac343a", "#ffffff"),
    "토": ("#f6d487", "#54360b"),
    "금": ("#e3e9f0", "#23364d"),
    "수": ("#183657", "#ffffff"),
}


class Chart(tk.Frame):
    def __init__(self, parent, family, rows, on_select=None, disabled=(), *, natal=False):
        super().__init__(parent, bg=LINE, padx=1, pady=1)
        self.rows = rows
        self.family = family
        self.natal = natal
        self.cells = {}
        self.on_select = on_select
        self.selected = None
        count = len(rows[0]) - 1
        self.enabled = [j for j in range(count) if j not in disabled]
        self.columns = []
        edge = max(3, self.winfo_pixels("2p")) if on_select else 0
        vertical_edge = max(0, edge - 1)
        self.columnconfigure(1, weight=1)
        labels = tk.Frame(self, bg=LINE)
        labels.columnconfigure(0, minsize=self.winfo_pixels("70p"))
        self.headings = {}
        labels.grid(row=0, column=0, sticky="ns", pady=vertical_edge)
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

        if on_select:
            for j in range(count):
                column = tk.Frame(body, bg=LINE, padx=edge, pady=vertical_edge)
                column.grid(row=0, column=j, sticky="nsew")
                column.columnconfigure(0, weight=1)
                self.columns.append(column)
        for i, (label, *values) in enumerate(rows):
            heading = tk.Label(labels, text=label, font=(family, 10, "bold"),
                               borderwidth=0, padx=5, pady=0, bg="#edf3f6", fg=INK)
            self.headings[label] = heading
            heading.grid(row=i, column=0, sticky="nsew", pady=(0, 1))
            for j, value in enumerate(values):
                cell = self.cell(self.columns[j] if on_select else body, value, i)
                self.cells[label, j] = cell
                if on_select:
                    cell.grid(row=i, column=0, sticky="nsew")
                    if j in disabled and i in (0, len(rows)-1):
                        cell.configure(fg="#455f73", bg="#e5eaef")
                else:
                    cell.grid(row=i, column=j, sticky="nsew", padx=(1, 0), pady=(0, 1))

        # Packed glyphs acquire their requested heights only after geometry propagation.
        self.update_idletasks()
        frames = [labels, *(self.columns or [body])]
        for i in range(len(rows)):
            height = max(w.winfo_reqheight() for container in frames
                         for w in container.grid_slaves(row=i))
            for frame in frames:
                frame.rowconfigure(i, minsize=height+1)
        for j in range(count):
            body.columnconfigure(j, uniform="pillar", weight=1)
        self.update_idletasks()
        minimum = body.winfo_reqwidth() // count
        if on_select:
            header = font.Font(root=self, font=self.cells[rows[0][0], 0].cget("font"))
            marker = max(header.measure("● " + label) for label in rows[0][1:])
            minimum = max(minimum, marker + edge * 2 + 10)
        height = body.winfo_reqheight()
        self.view.configure(height=height)

        def resize(event):
            visible = max(1, min(count, event.width // minimum))
            pitch = max(minimum, event.width // visible)
            width = pitch * count if visible < count else event.width
            self.view.configure(xscrollincrement=pitch)
            body.place(x=-round(self.view.canvasx(0)), y=0, width=width, height=height)
            self.view.configure(scrollregion=(0, 0, width, height))
            if visible < count:
                bar.grid(row=1, column=1, sticky="ew")
                self.see_selection()
            else:
                self.view.xview_moveto(0)
                bar.grid_remove()

        self.view.bind("<Configure>", resize)
        self.view.configure(takefocus=True)
        if on_select:
            for j in self.enabled:
                self.bind_column(self.columns[j], j)
            self.view.bind("<Left>", lambda _: self.step(-1))
            self.view.bind("<Right>", lambda _: self.step(1))
            self.view.bind("<Home>", lambda _: self.on_select(self.enabled[0]))
            self.view.bind("<End>", lambda _: self.on_select(self.enabled[-1]))
            self.view.bind("<FocusIn>", lambda _: self.focus_ring(True))
            self.view.bind("<FocusOut>", lambda _: self.focus_ring(False))
        else:
            self.view.bind("<Left>", lambda _: self.view.xview_scroll(-1, "units"))
            self.view.bind("<Right>", lambda _: self.view.xview_scroll(1, "units"))

    def focus_ring(self, active):
        for heading in self.headings.values():
            heading.configure(bg="#cbe5ff" if active else "#edf3f6")

    def bind_column(self, widget, index):
        def click(_):
            self.view.focus_set()
            self.on_select(index)

        def hover(active):
            if index != self.selected:
                self.columns[index].configure(bg=HOVER if active else LINE)

        widget.configure(cursor="hand2")
        widget.bind("<Button-1>", click)
        widget.bind("<Enter>", lambda _: hover(True))
        widget.bind("<Leave>", lambda _: hover(False))
        # Let clicks on the glyph, its reading and the margins use a single binding.
        children = widget.winfo_children()
        while children:
            child = children.pop()
            child.bindtags((str(widget), *child.bindtags()))
            children.extend(child.winfo_children())

    def step(self, direction):
        if self.selected is None:
            self.on_select(self.enabled[0 if direction > 0 else -1])
            return
        pos = self.enabled.index(self.selected) + direction
        if 0 <= pos < len(self.enabled):
            self.on_select(self.enabled[pos])

    def highlight(self, index):
        """Reserve the border before selection so the grid never shifts."""
        heading = self.rows[0][0]
        if self.selected is not None:
            old = self.selected
            self.columns[old].configure(bg=LINE)
            self.cells[heading, old].configure(bg=HEADER, text=self.rows[0][old+1])
        self.selected = index
        if index is not None:
            self.columns[index].configure(bg=SELECTED)
            self.cells[heading, index].configure(bg=SELECTED, text="● " + self.rows[0][index+1])
            self.see_selection()

    def see_selection(self):
        if self.selected is None or self.view.winfo_width() < 2:
            return
        count = len(self.columns)
        first, last = self.view.xview()
        if self.selected < first * count - 0.01 or self.selected + 1 > last * count + 0.01:
            self.view.xview_moveto((self.selected + 0.5) / count - (last - first) / 2)

    def cell(self, parent, value, row):
        if isinstance(value, Symbol):
            bg, fg = COLORS[value.element]
            frame = tk.Frame(parent, bg=bg, padx=3)
            tk.Label(frame, text=value.hanja, font=(self.family, 17 if self.natal else 15, "bold"),
                     bg=bg, fg=fg, bd=0, padx=0, pady=0).pack()
            if self.natal:
                tk.Label(frame, text=f"{value.reading} · {value.element}", font=(self.family, 9),
                         bg=bg, fg=fg, bd=0, padx=0, pady=0).pack()
            return frame
        # Keep the stored and copied hidden stem intact, styling only its ten star.
        if self.natal:
            stem, _, star = value.partition(" ")
            if star in TEN_STARS:
                frame = tk.Frame(parent, bg="white", padx=3)
                frame.grid_anchor("center")
                for j, (text, weight) in enumerate(((stem + " ", "normal"), (star, "bold"))):
                    tk.Label(frame, text=text, font=(self.family, 10, weight), fg=INK,
                             bg="white", bd=0, padx=0, pady=0).grid(row=0, column=j)
                return frame
        is_star = value in TEN_STARS
        weight = "bold" if not row or is_star else "normal"
        return tk.Label(parent, text=value, font=(self.family, 10, weight),
                        fg="white" if not row else INK, bg=HEADER if not row else "white",
                        bd=0, padx=3, pady=1 if is_star else 0)

    def copy(self, button):
        self.clipboard_clear()
        self.clipboard_append(tsv(self.rows))
        button.configure(text="복사 완료")
        timer = button.after(1500, lambda: button.configure(text="표 복사"))
        button.bind("<Destroy>", lambda _: button.after_cancel(timer), add="+")


def chart_block(parent, family, title, rows, on_select=None, disabled=(), *, natal=False):
    bar = ttk.Frame(parent)
    bar.pack(fill="x", pady=(2, 0))
    ttk.Label(bar, text=title, style="Chart.TLabel", foreground=INK,
              font=(family, 11, "bold")).pack(side="left", anchor="s")
    chart = Chart(parent, family, rows, on_select, disabled, natal=natal)
    chart.bar = bar
    chart.pack(fill="x")
    button = ttk.Button(bar, text="표 복사", style="Chart.TButton", width=8, command=lambda: chart.copy(button))
    button.pack(side="right")
    return chart
