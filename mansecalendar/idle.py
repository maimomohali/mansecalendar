"""Inactivity timeout confined to one Tk application. No system input hooks."""
import math
import time
import tkinter as tk
from tkinter import simpledialog, ttk


class IdleGuard:
    TIMEOUT = 600
    WARNING = 60
    EVENTS = ("<KeyPress>", "<KeyRelease>", "<ButtonPress>", "<ButtonRelease>",
              "<Motion>", "<MouseWheel>")

    def __init__(self, root, on_expire, *, clock=time.monotonic):
        self.root = root
        self._clock = clock
        self._deadline = clock() + self.TIMEOUT
        self._on_expire = on_expire
        self._stopped = False
        self._paused = False
        self._notice = None
        self._timer = None
        self._tag = f"IdleGuard{id(self)}"
        self._notice_tag = self._tag + "Notice"
        self._input = root.register(self._activity)
        self._map = root.register(self._attach)
        # The script passes no event data. The first bindtag sees even Escape
        # and navigation keys consumed by a widget's own class binding.
        self._events = self.EVENTS
        if tk.TkVersion >= 9 and root.tk.call("tk", "windowingsystem") == "aqua":
            self._events += ("<TouchpadScroll>",)
        for event in self._events:
            root.tk.call("bind", self._tag, event, f"if {{[{self._input}]}} {{break}}")
            # A dismissed button no longer exists when its class binding runs.
            root.tk.call("bind", self._notice_tag, event, f"{self._input}\nbreak")
        # Only map notifications need a widget name. This Tk interpreter also
        # owns newly created chart cells, combobox popups and modal dialogs.
        root.tk.call("bind", "all", "<Map>", f"+{self._map} %W")
        self._walk(str(root))
        self._timer = root.after(1000, self._tick)

    @property
    def expired(self):
        # A native dialog or suspended system may delay processing Tk timers.
        return not self._paused and self._clock() >= self._deadline

    @property
    def paused(self):
        return self._paused

    def set_paused(self, paused: bool) -> bool:
        """Return the effective setting. An expired session cannot be revived."""
        if self._stopped or self._paused == paused or self.expired:
            return self._paused
        self._paused = paused
        if paused:
            self._cancel_timer()
            self._dismiss()
        else:
            self._deadline = self._clock() + self.TIMEOUT
            self._timer = self.root.after(1000, self._tick)
        return self._paused

    def _cancel_timer(self):
        if self._timer is not None:
            self.root.after_cancel(self._timer)
            self._timer = None

    def _walk(self, path):
        self._attach(path)
        tkapp = self.root.tk
        for child in tkapp.splitlist(tkapp.call("winfo", "children", path)):
            self._walk(str(child))

    def _attach(self, path):
        tkapp = self.root.tk
        owner = str(self.root)
        if owner != "." and path != owner and not path.startswith(owner + "."):
            return
        if not tkapp.call("winfo", "exists", path):
            return
        tags = tkapp.splitlist(tkapp.call("bindtags", path))
        if self._stopped:
            if self._tag in tags:
                tkapp.call("bindtags", path, tuple(t for t in tags if t != self._tag))
        elif self._tag not in tags and self._notice_tag not in tags:
            notice = str(self._notice)
            tag = self._notice_tag if path == notice or path.startswith(notice + ".") else self._tag
            tkapp.call("bindtags", path, (tag, *tags))

    def _activity(self):
        if self._stopped or self._paused:
            return False
        now = self._clock()
        if now >= self._deadline:
            # Don't let the first click after a long sleep reset the timer
            # or activate a control while expiry is waiting for the event loop.
            return True
        self._deadline = now + self.TIMEOUT
        self._dismiss()
        return False

    def _dismiss(self):
        if self._notice is not None:
            self._notice.destroy()
            self._notice = None

    def _warn(self, seconds):
        if self._notice is None:
            bar = self._notice = ttk.Frame(self.root, padding=8, relief="solid")
            self._label = ttk.Label(bar, justify="left")
            self._label.pack(side="left", padx=8)
            ttk.Button(bar, text="계속 사용", command=self._activity).pack(side="right", padx=6)
            # Reserve a separate row instead of covering a save or delete button.
            if self.root.pack_slaves():
                bar.pack(side="bottom", fill="x")
            else:
                cols, rows = self.root.grid_size()
                bar.grid(row=rows, column=0, columnspan=max(1, cols), sticky="ew")
        self._label.configure(text=f"{seconds}초 후 자동 종료됩니다.\n저장하지 않은 입력은 사라집니다.")

    def _tick(self):
        self._timer = None
        if self._stopped or self._paused:
            return
        remaining = self._deadline - self._clock()
        if remaining <= 0:
            self._expire()
            return
        if remaining <= self.WARNING:
            self._warn(math.ceil(remaining))
        self._timer = self.root.after(min(1000, math.ceil(remaining * 1000)), self._tick)

    def _expire(self):
        # Never destroy the owner inside a native Windows dialog's nested
        # event loop. Callers also check expired before accepting its result.
        if (self.root.tk.call("tk", "windowingsystem") == "win32"
                and self.root.tk.getboolean(self.root.attributes("-disabled"))):
            self._timer = self.root.after(250, self._tick)
            return
        try:
            grabbed = self.root.grab_current()
        except KeyError:  # A combobox popdown can be a Tcl-only widget.
            grabbed = None
        if isinstance(grabbed, simpledialog.Dialog):
            grabbed.cancel()
            # Let wait_window unwind before closing the application.
            self._timer = self.root.after(0, self._tick)
            return
        self.stop()
        self._on_expire()

    def stop(self):
        if self._stopped:
            return
        self._stopped = True
        self._cancel_timer()
        self._dismiss()
        tkapp = self.root.tk
        script = tkapp.call("bind", "all", "<Map>")
        keep = [line for line in script.split("\n") if line != f"{self._map} %W"]
        tkapp.call("bind", "all", "<Map>", "\n".join(keep))
        self._walk(str(self.root))
        for event in self._events:
            tkapp.call("bind", self._tag, event, "")
            tkapp.call("bind", self._notice_tag, event, "")
        self.root.deletecommand(self._input)
        self.root.deletecommand(self._map)
