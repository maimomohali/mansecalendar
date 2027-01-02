"""Shared Windows and macOS tip below the calculated chart. No storage or actions."""
import tkinter as tk
from tkinter import font

NAVY = "#163455"
HIGHLIGHT = "‘저장된 만세력 조회’"


class SaveHint(tk.Canvas):
    def __init__(self, parent, message, bold):
        # Only request height, so widening the chart cannot prevent it shrinking again.
        super().__init__(parent, width=1, height=1, bg="white", highlightthickness=0,
                         borderwidth=0, takefocus=False)
        self.face = font.Font(self, font=bold)
        self.unit = self.face.metrics("linespace") / 20
        self.left = round(54 * self.unit)
        self.label = tk.Text(self, width=1, height=1, wrap="word", bg=NAVY, fg="white",
                             borderwidth=0, highlightthickness=0, padx=0, pady=0,
                             font=self.face, takefocus=False, cursor="arrow")
        before, title, after = message.partition(HIGHLIGHT)
        self.label.tag_configure("browse", foreground="#FFDF73")
        self.label.insert("end", before, (), title, "browse", after, ())
        self.label.configure(state="disabled")
        if self.tk.call("tk", "windowingsystem") == "aqua":
            # The Text widget only supplies wrapping and color. Leave Aqua
            # gestures and shortcuts to the page, as for a static label.
            self.label.bindtags(tuple(t for t in self.label.bindtags() if t != "Text"))
        self.label.place(x=self.left, rely=0.5, anchor="w", relwidth=1,
                         width=-self.left - round(12 * self.unit))
        self.label.bind("<Configure>", self._wrap)
        self.bind("<Configure>", self._draw)

    def _wrap(self, event):
        # Measure the actual wrapped text, including the final display line.
        lines = self.label.count("1.0", "end", "displaylines")[0]
        if self.label.cget("height") != lines:
            self.label.configure(height=lines)
            self.label.yview_moveto(0)
        height = max(round(56 * self.unit), self.label.winfo_reqheight() + round(28 * self.unit))
        if self.winfo_reqheight() != height:
            self.configure(height=height)

    def _draw(self, event):
        self.delete("all")
        u = self.unit
        w, h = event.width - 1, event.height - 1
        if w <= self.left or h < 32 * u:
            return
        for inset, radius, color, stroke in ((0, 8, NAVY, 0), (3, 5, "#FFD365", 2), (7, 3, "#F1BC4E", 1)):
            a, r = round(inset * u), round(radius * u)
            b, c = w - a, h - a
            self.create_polygon(a+r, a, b-r, a, b, a, b, a+r, b, c-r, b, c, b-r, c,
                                a+r, c, a, c, a, c-r, a, a+r, a, a, smooth=True,
                                fill=NAVY, outline=color, width=round(stroke * u))
        x, y, r = round(29*u), h/2, round(14*u)
        self.create_oval(x-r, y-r, x+r, y+r, fill="#FFD66A", outline="")
        self.create_text(x, y, text="!", font=(self.face.actual("family"), -round(22*u), "bold"),
                         fill=NAVY)
