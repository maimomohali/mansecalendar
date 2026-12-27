"""Run on Windows desktop or a runner with GUI display; no network or key."""
import time
import tkinter as tk
from mansecalendar.gui import App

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
                return
            time.sleep(0.02)
        raise RuntimeError("GUI did not produce expected result")
    finally:
        app.close()

if __name__=="__main__":
    main()
