"""Check consent, read-only access and expiry in the real Tk app with synthetic files."""
from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
from unittest.mock import patch
from mansecalendar.classification import tables
from mansecalendar.engine import calculate, from_input
from mansecalendar.records import Records, snapshot
from mansecalendar.gui import App
from tests.test_windows_protection import create_plaintext


def main():
    with TemporaryDirectory() as tmp:
        store = Records(Path(tmp) / "records" / "synthetic.sqlite3")
        result = calculate(from_input("20240101", "1440"), "female", 127)
        result["kasi_verification"] = {"status": "not_requested"}
        info = dict(name="합성", date="20240101", time="1440", sex="여",
                    cal="양력", leap="", address="", fold="")
        create_plaintext(store.path, snapshot(info, result, tables(result)))
        before = store.path.read_bytes()
        root = tk.Tk()
        root.tk.call("tk", "scaling", 1.75)
        app = App(root, store)
        root.geometry("820x520")
        try:
            root.update()
            assert not app.keep_open.get() and not app.idle.paused
            assert app.keep_open_btn.winfo_ismapped()
            app.keep_open_btn.invoke()
            assert app.keep_open.get() and app.idle.paused
            assert app.legacy and app.migrate_btn.winfo_ismapped()
            app.list_btn.invoke()
            app.tree.selection_set(app.tree.get_children()[0])
            root.update()
            assert app.delete_btn.instate(["disabled"]) and app.open_btn.instate(["!disabled"])
            app.home_btn.invoke()
            with patch("mansecalendar.gui.messagebox.askyesno", return_value=False) as consent:
                app.migrate_btn.invoke()
                assert consent.call_args.kwargs["default"] == "no"
            assert store.path.read_bytes() == before
            with patch("mansecalendar.gui.messagebox.askyesno", return_value=True), \
                    patch("mansecalendar.gui.messagebox.showinfo") as success:
                app.migrate_btn.invoke()
                success.assert_called_once()
            root.update()
            assert not app.legacy and not app.migrate_btn.winfo_ismapped()
            assert len(store.summaries()) == 2 and "합성 별명".encode() not in store.path.read_bytes()
            app.list_btn.invoke()
            app.tree.selection_set(app.tree.get_children()[0])
            root.update()
            app.open_btn.invoke()
            root.update()
            assert app.page == 4
            protected = store.path.read_bytes()
            guard = app.idle
            assert app.keep_open.get() and guard.paused
            app.keep_open_btn.invoke()
            assert not guard.paused and not app.keep_open.get()
            guard._clock = lambda: guard._deadline - 60
            root.after_cancel(guard._timer)
            guard._tick()
            root.update_idletasks()
            assert guard._notice.winfo_ismapped() and guard._notice.winfo_height() > 24
            guard._clock = lambda: guard._deadline
            root.after_cancel(guard._timer)
            guard._tick()
            assert guard._stopped and protected == store.path.read_bytes()
            for msix in (False, True):
                store.msix = msix
                again = App(tk.Tk(), store)
                try:
                    again.root.update()
                    assert not again.keep_open.get() and not again.idle.paused
                    assert again.keep_open_btn.winfo_manager() == ("" if msix else "pack")
                    assert bool(again.keep_open_btn.winfo_ismapped()) == (not msix)
                finally:
                    again.close()
            print("Tk legacy read-only, cancel, consent, protected recall and idle close passed")
        finally:
            if not app.idle._stopped:
                app.close()


if __name__ == "__main__":
    main()
