"""Aqua-specific presentation and input. No I/O or Keychain access here."""
import tkinter as tk
from tkinter import font, simpledialog


LOCATION = "~/Library/Application Support/MomoManseCalendar"
FIRST_SAVE = (
    f"Mac 앱과 Python 소스판은 {LOCATION}/local_data 폴더를 함께 씁니다. "
    "앱이나 소스만 삭제하면 기록은 남습니다. Windows판과는 기록이 자동 이전되지 않습니다."
)
RECOVERY = (
    "명식은 이 Mac의 현재 사용자 키체인에 보관한 키로 암호화합니다. "
    "복구하려면 원래 키가 필요합니다. Mac이나 계정을 바꾸거나 키를 삭제하면 "
    "폴더를 백업해도 복구하지 못할 수 있습니다."
)
STORAGE_NOTE = (
    "명식은 이 Mac의 사용자 키체인에 보관한 키로 암호화합니다. 같은 계정에서는 열어 볼 수 있습니다.\n"
    "앱을 삭제해도 기록은 남습니다. 원래 키가 없으면 백업만으로는 복구할 수 없습니다."
)
STORAGE_ERROR = "저장 위치와 이 Mac의 키체인 접근 권한을 확인하세요."
PRIVACY = "공용 Mac에서는 저장하지 마세요. 자리를 비울 때는 Control + Command + Q로 잠그세요."
KEY_DEFAULT = "기본 경로  ·  ~/Documents/saju_dataportal_api_key.txt"


def family(root):
    available = font.families(root)
    for name in ("Apple SD Gothic Neo", "Apple SD 산돌고딕 Neo"):
        if name in available:
            return name
    return font.nametofont("TkDefaultFont", root=root).actual("family")


def install_bindings(app):
    """Only the main window owns the shortcuts. Preserve modal confirmations."""
    root = app.root

    def save(_):
        if (app.page == 2 and not app.busy and not app.idle.expired
                and app.save_btn.instate(["!disabled"]) and not root.tk.call("grab", "current", root)):
            app.save_btn.invoke()
        return "break"

    def find(_):
        if app.page == 3:
            app.search_entry.focus_set()
            app.search_entry.selection_range(0, "end")
        return "break"

    def close(_=None):
        try:
            modal = root.grab_current()
        except KeyError:  # A Tcl combobox popdown is not a Python widget.
            return "break"
        if isinstance(modal, simpledialog.Dialog):
            modal.cancel()
            root.after_idle(app.close)
        elif modal is None:
            app.close()
        return "break"

    root.createcommand("::tk::mac::Quit", close)
    root.bind("<Command-w>", close)
    root.bind("<Command-s>", save)
    root.bind("<Command-f>", find)
    root.bind("<Shift-MouseWheel>", lambda event: horizontal(app, event))
    if tk.TkVersion >= 9:
        root.bind("<TouchpadScroll>", lambda event: touchpad(app, event))


def _horizontal_view(app, widget):
    # Each chart scrolls by a column independently of the surrounding page.
    while isinstance(widget, tk.Misc) and widget is not app.view:
        if isinstance(widget, tk.Canvas) and widget.xview() != (0.0, 1.0):
            return widget
        widget = widget.master
    return app.view


def horizontal(app, event):
    if event.widget in (app.output, app.selection, app.tree) or not event.delta:
        return
    view = _horizontal_view(app, event.widget)
    view.xview_scroll(-1 if event.delta > 0 else 1, "units")


def touchpad(app, event):
    """Tk 9 packs signed horizontal and vertical pixel deltas in %D."""
    if event.widget in (app.output, app.selection, app.tree):
        return
    tkapp = app.root.tk
    dx, dy = map(int, tkapp.splitlist(tkapp.call("tk::PreciseScrollDeltas", event.delta)))
    if abs(dx) > abs(dy):
        view = _horizontal_view(app, event.widget)
        # Accumulate fractional columns instead of jumping a full column
        # per high-resolution event. Each canvas owns its own remainder.
        pitch = view.winfo_pixels(view.cget("xscrollincrement"))
        if pitch:
            pixels = getattr(view, "_trackpad_x", 0) - dx
            steps = int(pixels / pitch)
            view._trackpad_x = pixels - steps * pitch
            if steps:
                view.xview_scroll(steps, "units")
            return
        region = tkapp.splitlist(view.cget("scrollregion"))
        if region:
            view.xview_moveto(view.xview()[0] - dx / max(1, int(region[2])))
    elif dy:
        region = tkapp.splitlist(app.view.cget("scrollregion"))
        if region:
            app.view.yview_moveto(app.view.yview()[0] - dy / max(1, int(region[3])))
