"""Run on Windows desktop or a runner with GUI display; no network or key."""
import time
import tkinter as tk
from mansecalendar.gui import App
from mansecalendar.chart import COLORS
from mansecalendar.__main__ import main as launch
from mansecalendar.verification import EXPIRED_REASON
from unittest.mock import patch

def wait_for(root, predicate, timeout=10):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        root.update()
        if predicate(): return
        time.sleep(0.02)
    raise RuntimeError("GUI did not produce expected result")

def main():
    # Use the same --gui path as run_gui.bat. Pump Tk events in wait_for.
    instances = []
    with patch("mansecalendar.gui.App", side_effect=lambda root: instances.append(App(root))), patch.object(tk.Tk, "mainloop"):
        assert launch(["--gui"]) == 0
    app, = instances
    root = app.root
    root.update()
    try:
        # Page 1: input validation, 24-hour shorthand, Next/Back.
        assert app.page==1 and app.p1.winfo_manager()=="pack"
        assert app.p2.winfo_manager()==""
        app.time_entry.insert(0, "0505")
        app.cal.set("음력")
        app.date_entry.insert(0, "20230201")
        assert not app.leap.get()
        with patch("mansecalendar.gui.messagebox.showerror") as alert:
            app.next_btn.invoke()
            assert alert.called and app.page == 1
        app.regular_btn.invoke()
        assert str(app._birth()[0]) == "2023-02-20 05:05:00"
        app.leap_btn.invoke()
        assert str(app._birth()[0]) == "2023-03-22 05:05:00"
        app.next_btn.invoke()
        app.sex.set("여")
        app.place.set("경기도 화성시 향남읍")
        app.search_btn.invoke()
        app.btn.invoke()
        wait_for(root, lambda: not app.busy)
        assert "2023-03-22" in app.output.get("1.0", "end")
        assert "대운" in app.output.get("1.0", "end")
        app.back_btn.invoke()
        app.date_entry.delete(7)
        assert not app.leap.get() and app.leap_btn.instate(["disabled"])
        app.date_entry.insert(7, "2")
        assert not app.leap.get() and app.leap_btn.instate(["!disabled"])
        for date, valid, disabled, label in (
            ("20230230", app.regular_btn, app.leap_btn, "평달"),
            ("19550330", app.leap_btn, app.regular_btn, "윤달"),
        ):
            app.date.set(date)
            disabled.invoke()
            assert not app.leap.get() and label in app.hint.get()
            valid.invoke()
            assert app.leap.get() == label
            app._birth()
        app.date.set("20230231")
        with patch("mansecalendar.gui.messagebox.showerror") as alert:
            app.next_btn.invoke()
            assert alert.called and app.page == 1 and app.date.get() == "20230231"
        app.date.set("20230301")
        assert app.leap.get() == "평달" and app.leap_btn.instate(["disabled"])
        app.date.set("20230201")
        app.leap_btn.invoke()
        app.cal.set("양력")
        assert not app.leap.get() and app.leap_btn.instate(["disabled"])
        app.cal.set("음력")
        assert not app.leap.get()
        app.cal.set("양력")
        app.date.set("20230229")
        with patch("mansecalendar.gui.messagebox.showerror") as alert:
            app.next_btn.invoke()
            assert alert.called and app.page == 1
        app.date.set("20240229")
        app.next_btn.invoke()
        assert app.page == 2
        app.back_btn.invoke()
        print("GUI calendar choices and leap-year validation passed")
        app.date.set("20240101")
        app.time.set("2460")
        with patch("mansecalendar.gui.messagebox.showerror") as alert:
            app.next_btn.invoke()
            assert alert.called and app.page==1
        app.time.set("1440")
        app.next_btn.invoke()
        assert app.page==2 and app.p2.winfo_manager()=="pack"
        assert app.p1.winfo_manager()==""
        app.back_btn.invoke()
        assert app.page==1 and app.time.get()=="1440"
        app.time.set("1200")
        app.next_btn.invoke()

        # Page 2: address/longitude toggles and disabled state.
        assert app.place_entry.instate(["!disabled"])
        assert app.lon_entry.instate(["disabled"])
        app.place.set("경기도 화성시 향남읍")
        app.search_btn.invoke()
        assert len(app.hits)==1 and app.selection.current()==0
        app.mode.set("경도/위도")
        assert app.place_entry.instate(["disabled"])
        assert app.search_btn.instate(["disabled"])
        assert app.selection.instate(["disabled"])
        assert app.lon_entry.instate(["!disabled"])
        app.sex.set("남")
        app.lon.set("127.0")
        app.btn.invoke()
        wait_for(root,lambda: "甲子" in app.output.get("1.0","end"))
        assert "庚午" in app.output.get("1.0","end")
        assert "진태양시" in app.corrected.get()
        assert "23:00" in app.output.get("1.0","end")
        root.update()
        natal, luck = app.natal, app.luck
        assert natal.cells["지장간 중기", 1].cget("text") == "—"
        assert natal.cells["지장간 정기", 1].cget("text") == "癸 정인"
        assert natal.cells["12운성", 0].cget("text") == "사(목욕)"
        assert luck.cells["12운성", 0].cget("text") == "장생(제왕)"
        assert natal.cells["천간", 1].cget("bg") == COLORS["목"][0]
        assert natal.cells["지지", 1].cget("bg") == COLORS["수"][0]
        assert natal.cells["천간", 1].winfo_children()[0].cget("text") == "甲"
        assert natal.cells["지지", 1].winfo_children()[0].cget("text") == "子"
        assert luck.cells["만 나이(세)", 0].cget("text") == "8"
        assert luck.cells["시작년(경)", 0].cget("text") == "2032"
        for table in (natal, luck):
            for (label, index), cell in table.cells.items():
                assert cell.winfo_rooty() == table.headings[label].winfo_rooty(), label
                assert cell.winfo_rootx() == table.cells["천간", index].winfo_rootx()
            assert table.cells["천간", 0].winfo_rooty() < table.cells["지지", 0].winfo_rooty()
        # Force a narrow viewport even on runners with tiny fallback fonts.
        root.minsize(360, 400)
        root.geometry("400x480")
        luck.pack_configure(fill="none", ipadx=100)
        root.update()
        assert app.view.yview()[1] - app.view.yview()[0] < 1
        app.view.yview_moveto(1)
        root.update()
        assert app.view.yview()[1] == 1
        assert luck.view.xview()[1] < 1
        pitch = int(luck.view.cget("xscrollincrement"))
        assert luck.cells["천간", 0].winfo_width() + 1 == pitch
        left = luck.headings["천간"].winfo_rootx()
        luck.view.xview_moveto(1)
        root.update()
        assert luck.view.xview()[0] > 0 and luck.view.xview()[1] == 1
        assert luck.headings["천간"].winfo_rootx() == left
        last = luck.cells["천간", 11]
        assert luck.view.winfo_rootx() <= last.winfo_rootx()
        assert last.winfo_rootx() + last.winfo_width() <= luck.view.winfo_rootx() + luck.view.winfo_width()
        assert luck.cells["만 나이(세)", 11].winfo_rootx() == luck.cells["시작년(경)", 11].winfo_rootx()
        # Check the copy callback without touching the system clipboard.
        with patch.object(luck, "clipboard_clear"), patch.object(luck, "clipboard_append") as copy:
            copy_button = [w for w in app.charts.winfo_children()
                           for w in w.winfo_children() if w.winfo_class() == "TButton"][-1]
            copy_button.invoke()
            copy.assert_called_once()
            assert copy.call_args.args[0].splitlines()[0].endswith("\t118")
        print("GUI chart colors, alignment, horizontal scrolling and copy passed")
        print("GUI wizard, coordinate toggle and corrected-time output passed")

        # Expired key remains a non-blocking warning in the displayed result.
        app.check.set(True)
        with patch("mansecalendar.gui.verify",return_value={"status":"expired","error_code":"31","reason":EXPIRED_REASON}), patch("mansecalendar.gui.messagebox.showwarning") as alert:
            app.btn.invoke()
            wait_for(root,lambda:alert.called)
            alert.assert_called_once_with("API 인증키 만료",EXPIRED_REASON,parent=root)
            assert "인증키 만료" in app.output.get("1.0","end")
        print("GUI expired key alert passed")
    finally:
        app.close()

if __name__=="__main__":
    main()
