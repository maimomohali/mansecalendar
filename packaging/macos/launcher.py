"""Finder entry point. Do not expose paths, records or exception details in alerts."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import tkinter as tk
from tkinter import messagebox
from time import monotonic, sleep


def report_error(*_args):
    messagebox.showerror("모모의 만세력", "요청을 처리하지 못했습니다. 앱을 다시 시작해 주세요.")


def check_hint(app):
    """Inspect the actual widgets in the installed Aqua app, without screen capture."""
    from mansecalendar.save_hint import SaveHint

    app.view.yview_moveto(1)
    app.root.update()
    widgets = app.charts.winfo_children()
    hint, = (w for w in widgets if isinstance(w, SaveHint))
    age, = (w for w in widgets if w.winfo_class() == "TLabel"
            and str(w.cget("text")).startswith("시작 만 나이는"))
    label = hint.label
    # The standard Aqua window should show both ends at once. On a
    # smaller display, check that the page scrollbar can reach both ends.
    narrow = app.root.winfo_width() < app.width + 90
    if narrow:
        app.view.xview_moveto(0)
        app.root.update()
    left = hint.winfo_rootx() - app.view.winfo_rootx()
    if narrow:
        app.view.xview_moveto(1)
        app.root.update()
    right = hint.winfo_rootx() + hint.winfo_width() - app.view.winfo_rootx()
    if (not 0 <= left < app.view.winfo_width() or not 0 < right <= app.view.winfo_width()
            or app.luck.winfo_y() + app.luck.winfo_height() > hint.winfo_y()
            or hint.winfo_y() + hint.winfo_height() > age.winfo_y()
            or not label.winfo_viewable()
            or hint.winfo_rooty() < app.view.winfo_rooty()
            or hint.winfo_rooty() + hint.winfo_height() > app.view.winfo_rooty() + app.view.winfo_height()
            or label.yview() != (0.0, 1.0) or not label.bbox("end-2c")):
        raise RuntimeError("Chart tip misplaced or clipped.")
    if (label.get("1.0", "end-1c") !=
            "명식을 저장한 뒤 ‘저장된 만세력 조회’에서 열면 대운별 세운과 절운을 비교할 수 있습니다."
            or label.get(*label.tag_ranges("browse")) != "‘저장된 만세력 조회’"
            or label.tag_cget("browse", "foreground") != "#FFDF73"
            or label.cget("bg") != "#163455" or label.cget("fg") != "white"
            or hint.face.actual("weight") != "bold"):
        raise RuntimeError("Incorrect chart tip text or styling.")
    if (str(label.cget("state")) != "disabled" or label.tk.getboolean(label.cget("takefocus"))
            or label.tk.call(label, "tag", "bind", "browse", "<Button-1>")
            or app.luck.on_select is not None):
        raise RuntimeError("Unexpected chart tip action.")


def smoke():
    # Even if launched by hand or LaunchServices drops the caller's environment,
    # create a new home before importing the app. Never open the user's data.
    with TemporaryDirectory(prefix="momo-smoke-") as home:
        os.environ["HOME"] = home
        from mansecalendar.gui import App, Records
        records = Records()
        if not records.path.is_relative_to(home):
            raise RuntimeError("Invalid test home.")

        def fail(*_args, **_kwargs):
            raise RuntimeError("Unexpected Tk error.")

        messagebox.showerror = fail
        root = tk.Tk()
        root.report_callback_exception = fail
        app = App(root, records)
        try:
            root.update()
            if root.tk.call("tk", "windowingsystem") != "aqua" or app.page != 0:
                raise RuntimeError("Missing Aqua home page.")
            for variable in ("tcl_library", "tk_library"):
                location = Path(str(root.tk.getvar(variable))).resolve()
                if not location.is_relative_to(Path(sys.executable).resolve().parents[1]):
                    raise RuntimeError("External Tcl/Tk library.")
            app.new_btn.invoke()
            app.date.set("20240101")
            app.time.set("1200")
            app.next_btn.invoke()
            app.sex.set("남")
            app.place.set("경기도 화성시 향남읍")
            app.search_btn.invoke()
            if len(app.hits) != 1 or app.check.get():
                raise RuntimeError("Unexpected search or API setting.")
            app.mode.set("경도/위도")
            app.lon.set("127")
            app.btn.invoke()
            end = monotonic() + 30
            while app.busy and monotonic() < end:
                root.update()
                sleep(0.02)
            report = app.output.get("1.0", "end")
            if (app.busy or "甲子" not in report or "庚午" not in report or "not_requested" not in report
                    or not app.natal or not app.luck or records.path.parent.exists()):
                raise RuntimeError("Offline calculation failed.")
            check_hint(app)
        finally:
            app.close()
    os.write(1, b"MOMO_OFFLINE_OK\n")


def main():
    if "--smoke-test" in sys.argv[1:]:
        try:
            smoke()
        except Exception as error:
            trace = error.__traceback__
            while trace.tb_next and trace.tb_next.tb_frame.f_code.co_filename == trace.tb_frame.f_code.co_filename:
                trace = trace.tb_next
            os.write(1, f"Smoke test failed at launcher:{trace.tb_lineno} ({type(error).__name__}).\n".encode())
            return 1
        return 0
    try:
        from mansecalendar.gui import run
        run(on_callback_error=report_error)
    except Exception:
        report_error()
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
