"""Run on Windows desktop or a runner with GUI display; no network or key."""
import time
import tkinter as tk
from mansecalendar.gui import App
from mansecalendar.verification import EXPIRED_REASON
from unittest.mock import patch

def main():
    root=tk.Tk()
    root.withdraw()
    app=App(root)
    try:
        app.date.set("2024-01-01")
        app.time.set("12:00")
        app.sex.set("남")
        app.mode.set("경도/위도")
        app.lon.set("127.0")
        app.start()
        deadline=time.monotonic()+10
        while time.monotonic()<deadline:
            root.update()
            if "甲子" in app.output.get("1.0","end"):
                assert "庚午" in app.output.get("1.0","end")
                print("GUI calculation and render passed")
                break
            time.sleep(0.02)
        else:
            raise RuntimeError("GUI did not produce expected result")
        app.check.set(True)
        with patch("mansecalendar.gui.verify",return_value={"status":"expired","error_code":"31","reason":EXPIRED_REASON}), patch("mansecalendar.gui.messagebox.showwarning") as alert:
            app.start()
            deadline=time.monotonic()+10
            while time.monotonic()<deadline:
                root.update()
                if alert.called:
                    alert.assert_called_once_with("API 인증키 만료",EXPIRED_REASON,parent=root)
                    assert "인증키 만료" in app.output.get("1.0","end")
                    print("GUI expired key alert passed")
                    return
                time.sleep(0.02)
        raise RuntimeError("GUI expired-key warning did not appear")
    finally:
        app.close()

if __name__=="__main__":
    main()
