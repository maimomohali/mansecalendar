"""Run on Windows desktop or a runner with GUI display; no network or key."""
import time
import tkinter as tk
from mansecalendar.gui import App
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
    root=tk.Tk()
    root.withdraw()
    app=App(root)
    try:
        # Page 1: input validation, 24-hour shorthand, Next/Back.
        assert app.page==1 and app.p1.winfo_manager()=="pack"
        assert app.p2.winfo_manager()==""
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
        assert app.place_entry.cget("state")=="normal"
        assert app.lon_entry.cget("state")=="disabled"
        app.place.set("경기도 화성시 향남읍")
        app.search_btn.invoke()
        assert len(app.hits)==1 and app.selection.current()==0
        app.mode.set("경도/위도")
        assert app.place_entry.cget("state")=="disabled"
        assert app.search_btn.cget("state")=="disabled"
        assert app.selection.cget("state")=="disabled"
        assert app.lon_entry.cget("state")=="normal"
        app.sex.set("남")
        app.lon.set("127.0")
        app.btn.invoke()
        wait_for(root,lambda: "甲子" in app.output.get("1.0","end"))
        assert "庚午" in app.output.get("1.0","end")
        assert "진태양시" in app.corrected.get()
        assert "23:00" in app.output.get("1.0","end")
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
