"""Dedicated process: install the irreversible audit hook before importing the app."""
import sys


def main():
    forbidden = []
    connections = []

    def audit(event, args):
        if event.startswith(("socket.", "http.client.")) or event == "urllib.Request":
            # Keep a count even if the caller catches the exception. Never record args.
            forbidden.append(event)
            raise AssertionError("Unexpected network operation")
        if event == "sqlite3.connect":
            connections.append(args[0])

    sys.addaudithook(audit)
    for probe in ("socket.__new__", "urllib.Request"):
        try:
            sys.audit(probe)
        except AssertionError:
            pass
    assert forbidden == ["socket.__new__", "urllib.Request"]
    forbidden.clear()

    from pathlib import Path
    from tempfile import TemporaryDirectory
    from unittest.mock import patch
    from mansecalendar import gui, verification
    from mansecalendar.__main__ import main as launch
    from mansecalendar.records import Records
    from tests.gui_smoke import answer_duplicate, answer_first_save, wait_for

    errors = []
    completed = []
    real_app = gui.App

    def drive(app):
        root = app.root
        try:
            root.update_idletasks()
            assert app.home_privacy.winfo_ismapped()
            assert not path.parent.exists()
            app.new_btn.invoke()
            app.name.set("합성 오프라인")
            app.date.set("20240101")
            app.time.set("2340")
            app.next_btn.invoke()
            app.sex.set("여")
            app.place.set("경기도 화성시 향남읍")
            app.search_btn.invoke()
            assert app.selection.current() == 0 and not app.check.get()
            app.btn.invoke()
            wait_for(root, lambda: not app.busy)
            assert app.pending and "미검증" in app.summary.get()
            assert app.result_privacy.winfo_ismapped()
            assert not path.parent.exists() and connections == []
            pending = app.pending
            for action in ("cancel", "close", "escape"):
                answer_first_save(app, action)
                assert app.pending is pending and app.save_btn.instate(["!disabled"])
                assert not path.parent.exists() and connections == []
            answer_first_save(app, "save")
            assert app.save_btn.cget("text") == "저장 완료"
            assert app.save_btn.instate(["disabled"])
            assert path.is_file() and connections == [uri + "?mode=rwc"]
            original = path.read_bytes()
            assert "합성 오프라인".encode() not in original and b"20240101" not in original
            original_table = app.natal.rows
            app.back_btn.invoke()
            app.name.set("합성 다른 별명")
            app.next_btn.invoke()
            app.btn.invoke()
            wait_for(root, lambda: not app.busy)
            assert app.pending and not app.check.get()
            with patch.object(gui, "calculate") as calculate, patch.object(gui, "verify") as verify, \
                 patch.object(gui, "tables") as tables:
                matches = answer_duplicate(app, False)
                assert matches[0][0] == "합성 오프라인"
                assert connections[1:] == [uri + "?mode=ro"]
                assert original == path.read_bytes()
                app.home_btn.invoke()
                app.list_btn.invoke()
                root.update_idletasks()
                assert app.list_privacy.winfo_ismapped()
                key, = app.tree.get_children()
                hidden = ("—", "—")
                assert app.tree.item(key, "values")[1:3] == hidden
                app.search_entry.insert(0, "오프")
                assert app.tree.get_children() == (key,)
                app.tree.selection_set(key)
                root.update()
                assert app.tree.item(key, "values")[1:3] == hidden
                app.reveal_btn.invoke()
                date, time = app.tree.item(key, "values")[1:3]
                assert date.endswith("20240101") and time == "2340"
                app.reveal_btn.invoke()
                assert app.tree.item(key, "values")[1:3] == hidden
                app.search_entry.insert("end", "없음")
                assert not app.tree.get_children()
                app.clear_search_btn.invoke()
                assert not app.record_search.get() and app.tree.get_children() == (key,)
                assert app.tree.item(key, "values")[1:3] == hidden
                assert original == path.read_bytes()
                app.tree.selection_set(key)
                root.update()
                app.open_btn.invoke()
                root.update_idletasks()
                assert app.page == 4 and app.result_privacy.winfo_ismapped()
                assert [list(row) for row in original_table] == app.natal.rows
                assert "합성 오프라인" in app.summary.get()
                panel = app.explorer
                panel.choose_decade(3)
                panel.choose_year(2)
                panel.choose_month(4)
                root.update()
                assert panel.month_chart.selected == 4
                panel.reset.invoke()
                root.update()
                assert [list(row) for row in original_table] == app.natal.rows
                assert original == path.read_bytes()
                # Duplicate check, format check, home count, list, detail.
                assert connections[1:] == [uri + "?mode=ro"] * 5
                app.return_btn.invoke()
                app.tree.selection_set(key)
                root.update()
                with patch.object(gui.messagebox, "askyesno", return_value=True) as confirm:
                    app.delete_btn.invoke()
                    confirm.assert_called_once()
                assert app.page == 0 and "0건" in app.count.get()
                assert connections.count(uri + "?mode=rw") == 1
                assert all(c in (uri+"?mode="+m for m in ("ro", "rw", "rwc")) for c in connections)
                calculate.assert_not_called()
                verify.assert_not_called()
                tables.assert_not_called()
            completed.append(True)
        except BaseException as exc:
            errors.append(exc)
        finally:
            app.close()

    def start(root):
        def fail(kind, exc, tb):
            errors.append(exc)
            root.quit()
        root.report_callback_exception = fail
        app = real_app(root, Records(path))
        root.after(30, drive, app)
        return app

    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "local_data" / "saju_records.sqlite3"
        uri = path.absolute().as_uri()
        with patch.object(gui, "App", start), patch.object(gui.messagebox, "showerror") as alert, \
             patch.object(verification, "api_key", side_effect=AssertionError) as reader:
            assert launch(["--gui"]) == 0
            if errors:
                raise errors[0]
            alert.assert_not_called()
            reader.assert_not_called()
    assert completed and not path.parent.exists()
    assert not forbidden, forbidden
    print("GUI audit: search / calculate off / first save (cancel, close, guide, Escape, confirm) / duplicate cancel / home / list / filter / reveal / hide / clear / recall / linked periods / delete / exit")
    print("socket.* = 0, urllib.Request = 0, http.client.* = 0, key reads = 0; duplicate + recall mode=ro")


if __name__ == "__main__":
    if sys.platform == "darwin":
        from tests.mac_keychain import temporary_keychain
        with temporary_keychain():
            main()
    else:
        main()
