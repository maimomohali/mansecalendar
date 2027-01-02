"""Exercise Tk with synthetic inputs, temporary records and no external API."""
import sys
import time
from pathlib import Path
from datetime import datetime
from tempfile import TemporaryDirectory
from mansecalendar.records import Records
import tkinter as tk
from mansecalendar.gui import App, DuplicateDialog, FirstSaveDialog
from mansecalendar.chart import COLORS
from mansecalendar.save_hint import SaveHint
from mansecalendar.__main__ import main as launch
from mansecalendar.verification import EXPIRED_REASON
from tests.mac_keychain import temporary_keychain
from unittest.mock import patch

def wait_for(root, predicate, timeout=10):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        root.update()
        if predicate(): return
        time.sleep(0.02)
    raise RuntimeError("GUI did not produce expected result")

def answer_first_save(app, action):
    """Wait for the modal grab. Always unwind the dialog on a failed check."""
    handled = []
    errors = []
    deadline = time.monotonic() + 5

    def choose():
        dialog = app.root.grab_current()
        if dialog is None and time.monotonic() < deadline:
            app.root.after(20, choose)
            return
        try:
            assert isinstance(dialog, FirstSaveDialog)
            assert not app.records.path.parent.exists()
            assert app.save_btn.instate(["disabled"])
            assert dialog.initial_focus is dialog.cancel_btn
            assert str(app.records.path.parent) not in dialog.notice.cget("text")
            if sys.platform == "darwin":
                notice = dialog.notice.cget("text")
                assert "~/Library/Application Support/MomoManseCalendar/local_data" in notice
                assert all(word in notice for word in ("키체인", "삭제", "백업", "복구"))
                assert "Windows 계정" not in notice and "MSI" not in notice
            assert dialog.winfo_reqwidth() <= dialog.winfo_screenwidth()
            assert dialog.winfo_reqheight() <= dialog.winfo_screenheight()
            for button in (dialog.help_btn, dialog.cancel_btn, dialog.save_btn):
                assert button.winfo_ismapped() and button.winfo_width() >= button.winfo_reqwidth()
            if action == "close":
                dialog.tk.call(dialog.protocol("WM_DELETE_WINDOW"))
            elif action == "cancel":
                dialog.cancel_btn.invoke()
            else:
                dialog.help_btn.invoke()
                assert dialog.heading.cget("text") == "백업과 복구"
                assert "폴더 전체" in dialog.guide.cget("text")
                assert dialog.save_btn.instate(["disabled"])
                dialog.save_btn.invoke()
                assert not app.records.path.parent.exists()
                if action == "escape":
                    dialog.event_generate("<Escape>")
                else:
                    assert action == "save"
                    dialog.help_btn.invoke()
                    assert dialog.save_btn.instate(["!disabled"])
                    dialog.save_btn.invoke()
            handled.append(action)
        except BaseException as exc:
            errors.append(exc)
        finally:
            if dialog is not None and dialog.winfo_exists():
                errors.append(AssertionError("First-save action did not close dialog"))
                dialog.cancel()

    timer = app.root.after(50, choose)
    app.save_btn.invoke()
    app.root.after_cancel(timer)
    if errors:
        raise errors[0]
    assert handled == [action]


def answer_duplicate(app, separate):
    """Drive the real modal dialog, allowing Tk to finish its visibility wait."""
    observed = []

    def choose():
        dialog = app.root.grab_current()
        if isinstance(dialog, DuplicateDialog):
            observed.extend(dialog.matches)
            (dialog.separate_btn if separate else dialog.cancel_btn).invoke()
        else:
            app.root.after(20, choose)

    timer = app.root.after(50, choose)
    app.save_btn.invoke()
    app.root.after_cancel(timer)
    assert observed
    return observed


def saved_flow(app, records):
    root = app.root
    app.home_btn.invoke()
    app.new_btn.invoke()
    app.name.set("합성 새싹")
    app.cal.set("음력")
    app.date.set("20230201")
    app.leap_btn.invoke()
    app.time.set("1440")
    app.next_btn.invoke()
    app.sex.set("여")
    app.place.set("경기도 화성시 향남읍")
    app.search_btn.invoke()
    assert app.save_btn.instate(["disabled"])
    assert app.custom_btn.instate(["disabled"]) and app.pick_btn.instate(["disabled"])
    app.check.set(True)
    assert app.pick_btn.instate(["disabled"])
    app.custom_btn.invoke()
    assert app.pick_btn.instate(["!disabled"])
    with patch("mansecalendar.gui.filedialog.askopenfilename", return_value=""), \
         patch("mansecalendar.gui.messagebox.showerror") as alert, patch("mansecalendar.gui.verify") as check:
        app.pick_btn.invoke()
        app.btn.invoke()
        assert alert.called and not app.busy
        check.assert_not_called()
    path = records.path.parent.parent / "synthetic.external"
    path.write_text("dummy-session", encoding="utf-8")
    with patch("mansecalendar.gui.filedialog.askopenfilename", return_value=str(path)):
        app.pick_btn.invoke()
        assert app.key_path.get() == str(path)
        if sys.platform == "darwin":
            assert "선택됨" in app.key_label.get() and str(path) not in app.key_label.get()
        else:
            assert app.key_label.get() == str(path)
    app.restore_btn.invoke()
    assert not app.custom.get() and "Documents" in app.key_label.get()
    app.custom_btn.invoke()
    app.key_path.set(str(path))
    app.check.set(False)
    assert app.pick_btn.instate(["disabled"]) and str(path) not in app.key_label.get()
    with patch("mansecalendar.verification.api_key") as read:
        app.btn.invoke()
        app.sex.set("남")
        wait_for(root, lambda: not app.busy)
        assert app.save_btn.instate(["disabled"]) and app.pending is None
        app.btn.invoke()
        wait_for(root, lambda: not app.busy)
        read.assert_not_called()
    app.sex.set("여")
    assert app.save_btn.instate(["disabled"]) and app.luck is None
    app.check.set(True)
    assert not records.path.exists()
    app.key_path.set(str(path) + ".missing")
    with patch("mansecalendar.verification.documents") as docs, patch("mansecalendar.verification.fetch") as fetch:
        app.btn.invoke()
        wait_for(root, lambda: not app.busy)
        assert "미검증 (오류)" in app.summary.get()
        docs.assert_not_called()
        fetch.assert_not_called()
    app.key_path.set(str(path))
    with patch("mansecalendar.verification.fetch", return_value={"lunar_match": False, "day_ganzhi_match": True}):
        app.btn.invoke()
        wait_for(root, lambda: not app.busy)
        assert "불일치" in app.summary.get()
        if sys.platform in ("win32", "darwin"):
            root.update()
            hint, = (w for w in app.charts.winfo_children() if isinstance(w, SaveHint))
            app.view.yview_moveto(1)
            root.update()
            x, y, width, height = hint.label.bbox("browse.first")
            pending = app.pending
            with patch("mansecalendar.gui.FirstSaveDialog") as dialog:
                for event in ("<ButtonPress-1>", "<ButtonRelease-1>"):
                    hint.label.event_generate(event, x=x + width//2, y=y + height//2)
                root.update()
                dialog.assert_not_called()
            assert app.page == 2 and app.pending is pending and not records.path.parent.exists()
            if sys.platform == "darwin":
                assert "Text" not in hint.label.bindtags()
                before = app.view.yview()[0]
                hint.label.event_generate("<MouseWheel>", delta=1)
                root.update()
                assert app.view.yview()[0] < before
            print("Read-only chart tip click preserved the unsaved calculation")
        original = app.corrected.get()
        with patch("mansecalendar.records.protection.protect", side_effect=OSError), \
                patch("mansecalendar.gui.messagebox.showerror") as error:
            answer_first_save(app, "save")
            error.assert_called_once()
            assert not records.path.parent.exists() and app.save_btn.instate(["!disabled"])
        answer_first_save(app, "save")
        app.save_btn.invoke()
        assert app.save_btn.cget("text") == "저장 완료"
        assert len(records.summaries()) == 1
        app.btn.invoke()
        wait_for(root, lambda: not app.busy)
        before = records.path.read_bytes()
        matches = answer_duplicate(app, False)
        assert matches == [("합성 새싹", records.summaries()[0][2])]
        assert before == records.path.read_bytes() and app.save_btn.instate(["!disabled"])
        # Identical display fields, including save time, must still identify one row.
        with patch("mansecalendar.records.datetime", wraps=datetime) as clock:
            clock.now.return_value = datetime.fromisoformat(matches[0][1])
            answer_duplicate(app, True)
        assert app.save_btn.cget("text") == "저장 완료"
    assert b"synthetic.external" not in records.path.read_bytes()
    assert b"dummy-session" not in records.path.read_bytes()
    app.home_btn.invoke()
    assert "2건" in app.count.get()
    app.list_btn.invoke()
    first, second = app.tree.get_children()
    assert first != second and len(app.tree["columns"]) == 4
    assert app.tree.item(first, "values") == app.tree.item(second, "values")
    assert first[:8] not in str(app.tree.item(first, "values"))
    app.tree.selection_set(first)
    root.update()
    app.reveal_btn.invoke()
    assert app.tree.item(first, "values")[1:3] == ("음력 윤달 20230201", "1440")
    assert app.tree.item(second, "values")[1:3] == ("—", "—")
    before = records.path.read_bytes()
    with patch("mansecalendar.gui.calculate") as calc, patch("mansecalendar.gui.verify") as verify, \
         patch("mansecalendar.gui.tables") as classify:
        app.open_btn.invoke()
        assert app.page == 4 and app.corrected.get() == original
        assert not any(isinstance(w, SaveHint) for w in app.charts.winfo_children())
        assert first[:8] not in app.summary.get() and "ID" not in app.summary.get()
        assert all(s in app.summary.get() for s in ("합성 새싹", "윤달", "20230201", "1440", "불일치", "저장"))
        assert not app.actions.winfo_manager() and not app.inputs.winfo_manager()
        calc.assert_not_called()
        verify.assert_not_called()
        classify.assert_not_called()
    assert before == records.path.read_bytes()
    app.return_btn.invoke()
    assert not app.tree.selection() and app.tree.item(first, "values")[1:3] == ("—", "—")
    app.tree.selection_set(first)
    root.update()
    with patch("mansecalendar.gui.messagebox.askyesno", return_value=False) as confirm:
        app.delete_btn.invoke()
        assert first[:8] not in str(confirm.call_args) and "ID" not in str(confirm.call_args)
    assert len(records.summaries()) == 2
    with patch("mansecalendar.gui.messagebox.askyesno", return_value=True):
        app.delete_btn.invoke()
    assert app.tree.get_children() == (second,)
    print("GUI key selection, stale inputs, opt-in storage, recall and delete passed")


def check_ten_stars(chart):
    def check(label, text, weight):
        assert label.cget("text") == text
        assert label.tk.splitlist(label.cget("font"))[1:] == ("10", weight)

    for key, *values in chart.rows:
        for j, value in enumerate(values):
            cell = chart.cells[key, j]
            if key in ("천간 십성", "지지 십성"):
                check(cell, value, "normal" if value == "일간(나)" else "bold")
            elif key == "12운성" or value == "—":
                check(cell, value, "normal")
            elif key.startswith("지장간"):
                stem, star = value.split()
                left, right = cell.winfo_children()
                check(left, stem + " ", "normal")
                check(right, star, "bold")
                assert left.winfo_rootx() + left.winfo_width() <= right.winfo_rootx()
                for part in (left, right):
                    assert part.winfo_width() >= part.winfo_reqwidth()
                    assert part.winfo_height() >= part.winfo_reqheight()


def linked_layout(app):
    """Measure content even when the CI desktop is shorter than the four tables."""
    panel = app.explorer
    charts = (app.natal, app.luck, panel.year_chart, panel.month_chart)

    def fits(widget):
        assert widget.winfo_width() >= widget.winfo_reqwidth(), str(widget)
        assert widget.winfo_height() >= widget.winfo_reqheight(), str(widget)

    def points(widget):
        return int(widget.tk.splitlist(widget.cget("font"))[1])

    fits(panel.summary)
    fits(panel.detail)
    assert app.natal.view.xview() == (0.0, 1.0)
    assert app.natal.winfo_width() == app.natal.bar.winfo_width()
    margin = app.natal.winfo_rootx() - app.luck.winfo_rootx()
    assert abs(2 * margin + app.natal.winfo_width() - app.luck.winfo_width()) <= 1
    for chart in charts:
        check_ten_stars(chart)
        assert chart.bar.winfo_rooty() + chart.bar.winfo_height() == chart.winfo_rooty()
        for widget in chart.bar.winfo_children():
            fits(widget)
        for heading in chart.headings.values():
            fits(heading)
        for (label, index), cell in chart.cells.items():
            fits(cell)
            assert cell.winfo_rooty() == chart.headings[label].winfo_rooty(), label
            assert cell.winfo_rootx() == chart.cells["천간", index].winfo_rootx(), label
            if label in ("천간", "지지"):
                glyph, *extra = cell.winfo_children()
                fits(glyph)
                assert points(glyph) == (17 if chart is app.natal else 15)
                if chart is app.natal:
                    reading, = extra
                    fits(reading)
                    assert glyph.winfo_rooty() + glyph.winfo_height() <= reading.winfo_rooty()
                    assert points(reading) == 9 and " · " in reading.cget("text")
                else:
                    assert not extra
    height = panel.detail.winfo_rooty() + panel.detail.winfo_height() - app.natal.bar.winfo_rooty()
    if app.root.tk.call("tk", "windowingsystem") == "win32":
        assert 0 < height <= 900, height
    return tuple(chart.winfo_height() for chart in charts)


def linked_flow(app, item, records):
    """Reopen a synthetic record and drive real Tk cells across a solar year."""
    from datetime import timedelta
    from mansecalendar.engine import term
    from mansecalendar.chart import SELECTED

    root = app.root
    original = records.path.read_bytes()
    app.tree.selection_set(item)
    root.update()
    boundary = term(2054, 2)[1]
    tick = timedelta(microseconds=1)
    with patch("mansecalendar.period_view.now_utc", return_value=boundary - tick) as clock:
        app.open_btn.invoke()
        root.update()
        panel = app.explorer
        assert app.page == 4 and panel is not None
        clock.assert_called_once()
        assert panel.annual[panel.year_chart.selected].label == "2053"
        assert panel.month_chart.selected == 11 and "소한" in panel.detail.cget("text")

        def visible(chart):
            j = chart.selected
            assert chart.columns[j].cget("bg") == SELECTED
            assert chart.cells[chart.rows[0][0], j].cget("text").startswith("● ")
            x = chart.cells["천간", j].winfo_rootx() - chart.view.winfo_rootx()
            assert 0 <= x and x + chart.cells["천간", j].winfo_width() <= chart.view.winfo_width()
            for key, heading in chart.headings.items():
                assert chart.cells[key, j].winfo_rooty() == heading.winfo_rooty()

        def click(chart, index):
            chart.view.xview_moveto(index / len(chart.columns))
            root.update()
            glyph = chart.cells["천간", index].winfo_children()[0]
            glyph.event_generate("<Button-1>", x=2, y=2)
            root.update()
            assert chart.selected == index
            visible(chart)

        for chart in (app.luck, panel.year_chart, panel.month_chart):
            visible(chart)
        heights = linked_layout(app)
        root.geometry("1200x900")
        root.update()
        app.chart_btn.invoke()
        root.update()
        top = app.view.winfo_rooty()
        offset = app.natal.bar.winfo_rooty() - top
        assert 0 <= offset <= 4, (offset, app.view.winfo_height(), app.view.yview())
        if sys.platform == "darwin":
            # Exercise a viewport taller than the four charts. The button
            # should keep its two-pixel margin even at the bottom of the page.
            root.geometry("1200x1080")
            root.update()
            app.chart_btn.invoke()
            root.update()
            offset = app.natal.bar.winfo_rooty() - app.view.winfo_rooty()
            assert 0 <= offset <= 4, (offset, app.view.winfo_height(), app.view.yview())
            print("Aqua chart jump checked at two window sizes", flush=True)
            root.geometry("1200x900")
            root.update()
        if app.view.winfo_height() >= 900 and root.tk.call("tk", "windowingsystem") == "win32":
            assert panel.detail.winfo_rooty() + panel.detail.winfo_height() <= top + app.view.winfo_height()
        pillar_width = app.natal.winfo_width()
        period_widths = [chart.winfo_width() for chart in (app.luck, panel.year_chart, panel.month_chart)]
        first_years = panel.annual
        click(app.luck, 11)
        assert panel.annual != first_years and panel.year_chart.selected == 0
        assert panel.month_chart.selected == panel.month_chart.enabled[0]
        assert "*" in panel.year_chart.rows[-1][1]
        assert linked_layout(app) == heights
        first_months = panel.monthly
        click(panel.year_chart, 2)
        assert panel.monthly != first_months and len(panel.monthly) == 12
        assert panel.month_chart.selected == 0 and "입춘" in panel.detail.cget("text")
        click(panel.month_chart, 9)
        assert "입동" in panel.detail.cget("text")
        panel.month_chart.view.focus_force()
        root.update()
        panel.month_chart.view.event_generate("<Right>")
        root.update()
        assert panel.month_chart.selected == 10 and "대설" in panel.detail.cget("text")
        visible(panel.month_chart)
        clock.assert_called_once()

        assert linked_layout(app) == heights
        # Check the selected column stays visible when the window narrows.
        root.geometry("790x900")
        root.update()
        if root.tk.call("tk", "windowingsystem") == "win32":
            assert app.natal.winfo_width() == pillar_width
            for chart, wide in zip((app.luck, panel.year_chart, panel.month_chart), period_widths):
                assert chart.winfo_width() < wide and chart.view.xview() != (0.0, 1.0)
            assert app.luck.view.xview()[0] > 0 and app.luck.view.xview()[1] == 1
            assert app.view.xview() == (0.0, 1.0)
            app.chart_btn.invoke()
            root.update()
            linked_layout(app)
            if app.view.winfo_height() >= 900:
                assert panel.detail.winfo_rooty() + panel.detail.winfo_height() <= app.view.winfo_rooty() + 900
            visible(app.luck)
            visible(panel.month_chart)
        app.luck.view.xview_moveto(0)
        root.update()
        assert app.luck.view.xview()[0] == 0
        clock.return_value = boundary
        panel.reset.invoke()
        root.update()
        assert panel.decades[app.luck.selected].contains(boundary)
        assert panel.annual[panel.year_chart.selected].label == "2054"
        assert panel.month_chart.selected == 0 and "현재" in panel.summary.cget("text")
        clock.return_value = term(2054, 3)[1]
        panel.reset.invoke()
        assert panel.month_chart.selected == 1 and "경칩" in panel.detail.cget("text")
        for outside in (panel.decades[0].start - tick, panel.decades[-1].end):
            clock.return_value = outside
            panel.reset.invoke()
            assert app.luck.selected is None and panel.year_chart is panel.month_chart is None
        clock.return_value = panel.decades[1].start
        panel.reset.invoke()
        root.update()
        assert app.luck.selected == 1 and panel.year_chart.selected == 0
        assert panel.month_chart.selected == panel.month_chart.enabled[0]
        assert panel.monthly[panel.month_chart.selected].contains(clock.return_value)
        # Even with two lines of boundary detail the last period row must fit.
        if app.view.winfo_height() >= 900 and root.tk.call("tk", "windowingsystem") == "win32":
            app.chart_btn.invoke()
            root.update()
            bottom = app.view.winfo_rooty() + app.view.winfo_height()
            assert panel.month_chart.winfo_rooty() + panel.month_chart.winfo_height() <= bottom
            app.view.yview_scroll(1, "units")
            root.update()
            assert panel.detail.winfo_rooty() + panel.detail.winfo_height() <= bottom
        for j in set(range(12)) - set(panel.month_chart.enabled):
            panel.choose_month(j)
            assert panel.month_chart.selected != j
        with patch("mansecalendar.period_view.months", side_effect=RuntimeError):
            panel.choose_year(2)
            assert panel.month_chart is None and "표시하지 못했습니다" in panel.detail.cget("text")
            assert app.natal.rows and app.luck.rows
        app.return_btn.invoke()
        root.update()
        assert app.explorer is None and not panel.winfo_exists()
        assert records.path.read_bytes() == original
    print("GUI linked decades / solar years / solar terms / keyboard / current time / read-only passed")


def search_flow(app, records):
    """Exercise identical aliases without relying on displayed values as row IDs."""
    tree, root = app.tree, app.root
    app.home_btn.invoke()
    for clock in ("0745", "1325"):
        app.new_btn.invoke()
        app.name.set("합성 별빛 AbC " + "별" * 30)  # 40 characters, wider than the list.
        app.date.set("20010304")
        app.time.set(clock)
        app.next_btn.invoke()
        app.sex.set("여")
        app.mode.set("경도/위도")
        app.lon.set("127")
        app.btn.invoke()
        wait_for(root, lambda: not app.busy)
        app.save_btn.invoke()
        app.home_btn.invoke()

    def check(keys, selected=None, revealed_time=None):
        root.update()  # Process <<TreeviewSelect>> as a user action would.
        assert tree.get_children() == keys
        assert tree.selection() == ((selected,) if selected else ())
        for button in (app.reveal_btn, app.open_btn, app.delete_btn):
            assert button.instate(["!disabled" if selected else "disabled"])
        for key in keys:
            values = tree.item(key, "values")
            assert key[:8] not in str(values)
            if key == selected and revealed_time:
                assert values[1:3] == ("양력 20010304", revealed_time)
            else:
                assert values[1:3] == ("—", "—")

    before = records.path.read_bytes()
    app.list_btn.invoke()
    newest, older, other = (row[0] for row in records.summaries())
    matches = (newest, older)
    check((newest, older, other))
    app.search_entry.insert(0, "  빛 aB  ")
    check(matches)
    tree.selection_set(newest)
    check(matches, newest)
    app.reveal_btn.invoke()
    check(matches, newest, "1325")
    for col in ("생년월일", "출생 시각"):
        x, _, width, _ = tree.bbox(newest, col)
        assert 0 <= x and x + width <= tree.winfo_width()
    tree.selection_set(older)
    check(matches, older)
    app.reveal_btn.invoke()
    check(matches, older, "0745")
    app.reveal_btn.invoke()
    check(matches, older)
    app.reveal_btn.invoke()
    tree.selection_remove(older)
    check(matches)
    tree.selection_set(older)
    root.update()
    app.reveal_btn.invoke()
    app.record_search.set("20010304")  # Search names only.
    check(())
    assert app.no_results.winfo_ismapped()
    app.clear_search_btn.invoke()
    check((newest, older, other))
    assert not app.no_results.winfo_ismapped()
    app.record_search.set("별빛")
    check(matches)
    tree.selection_set(older)
    root.update()
    app.reveal_btn.invoke()
    check(matches, older, "0745")
    app.record_search.set("별")
    check(matches)  # A search edit must hide the row even if the same results remain.
    app.record_search.set("별빛")
    tree.selection_set(older)
    root.update()
    app.open_btn.invoke()
    assert app.page == 4 and "0745" in app.summary.get()
    app.return_btn.invoke()
    check(matches)
    assert app.record_search.get() == "별빛"
    assert not app.summary.get() and not app.corrected.get() and not app.output.get("1.0", "end-1c")
    tree.selection_set(older)
    root.update()
    with patch("mansecalendar.gui.messagebox.askyesno", return_value=False) as confirm:
        app.delete_btn.invoke()
        confirm.assert_called_once()
        assert "20010304" not in str(confirm.call_args) and "0745" not in str(confirm.call_args)
    assert before == records.path.read_bytes()
    with patch("mansecalendar.gui.messagebox.askyesno", return_value=True):
        app.delete_btn.invoke()
        check((newest,))
        tree.selection_set(newest)
        root.update()
        app.delete_btn.invoke()
        check(())
    assert app.record_search.get() == "별빛"
    app.home_btn.invoke()
    assert not app.record_search.get()
    app.list_btn.invoke()
    check((other,))
    print("GUI alias search, single-row reveal, filtered recall and deletion passed")


def main():
    with temporary_keychain():
        exercise_gui()


def exercise_gui():
    # Use the same --gui path as run_gui.bat. Pump Tk events in wait_for.
    tmp = TemporaryDirectory()
    records = Records(Path(tmp.name)/"local_data"/"test.sqlite3")
    instances = []
    with patch("mansecalendar.gui.App", side_effect=lambda root: instances.append(App(root, records))), patch.object(tk.Tk, "mainloop"):
        assert launch(["--gui"]) == 0
    app, = instances
    root = app.root
    root.update()
    try:
        assert app.page == 0 and "0건" in app.count.get() and not records.path.exists()
        if sys.platform == "darwin":
            assert root.tk.call("tk", "windowingsystem") == "aqua"
            assert "키체인" in app.storage_note.get() and "Windows" not in app.storage_note.get()
            assert "~/Documents/" in app.key_label.get() and not app.check.get()
            storage = "~/Library/Application Support/MomoManseCalendar/local_data/saju_records.sqlite3"
            assert any(storage in str(w.cget("text")) for w in app.actions.winfo_children()
                       if w.winfo_class() == "TLabel")
            assert app.family and root.tk.call("info", "commands", "::tk::mac::Quit")
            for event in ("<Command-s>", "<Command-f>", "<Command-w>", "<Shift-MouseWheel>"):
                assert root.bind(event)
            if tk.TkVersion >= 9:
                assert root.bind("<TouchpadScroll>")
        app.new_btn.invoke()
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
        assert app.explorer is None and luck.on_select is None
        assert len(luck.cells["천간", 0].winfo_children()) == 1
        assert len(natal.cells["천간", 0].winfo_children()) == 2
        if sys.platform in ("win32", "darwin"):
            hint, = (w for w in app.charts.winfo_children() if isinstance(w, SaveHint))
            assert hint.label.get("1.0", "end-1c") == (
                "명식을 저장한 뒤 ‘저장된 만세력 조회’에서 열면 대운별 세운과 절운을 비교할 수 있습니다.")
            age, = (w for w in app.charts.winfo_children() if w.winfo_class() == "TLabel"
                    and str(w.cget("text")).startswith("시작 만 나이는"))
            assert luck.winfo_y() + luck.winfo_height() <= hint.winfo_y()
            assert hint.winfo_y() + hint.winfo_height() <= age.winfo_y()
            assert hint.label.yview() == (0.0, 1.0)
            assert hint.label.get(*hint.label.tag_ranges("browse")) == f"‘{app.list_btn.cget('text')}’"
            assert hint.label.cget("state") == "disabled" and not app.pending
            assert not records.path.parent.exists()
            app.view.yview_moveto(1)
            root.update()
            top = app.view.winfo_rooty()
            assert top <= hint.winfo_rooty()
            assert age.winfo_rooty() + age.winfo_height() <= top + app.view.winfo_height()
            print("Calculated chart tip visible above age note:",
                  hint.winfo_width(), "x", hint.winfo_height(), "lines", hint.label.cget("height"))
        else:
            assert any("세운과 절운" in str(w.cget("text")) for w in app.charts.winfo_children()
                       if w.winfo_class() == "TLabel")
        assert natal.cells["지장간 중기", 1].cget("text") == "—"
        check_ten_stars(natal)
        check_ten_stars(luck)
        assert natal.cells["천간 십성", 1].cget("text") == "일간(나)"
        with patch.object(natal, "clipboard_clear"), patch.object(natal, "clipboard_append") as copy:
            next(w for w in natal.bar.winfo_children() if w.winfo_class() == "TButton").invoke()
            assert copy.call_args.args[0].splitlines()[-1].split("\t")[2] == "癸 정인"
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
        if sys.platform in ("win32", "darwin"):
            # The page retains its natural width at this forced size. Pan
            # the page independently of the table and verify both tip edges.
            app.view.xview_moveto(0)
            root.update()
            assert app.view.winfo_rootx() <= hint.winfo_rootx() < app.view.winfo_rootx() + app.view.winfo_width()
            app.view.xview_moveto(1)
            root.update()
            right = hint.winfo_rootx() + hint.winfo_width()
            assert app.view.winfo_rootx() < right <= app.view.winfo_rootx() + app.view.winfo_width()
            assert hint.label.bbox("end-2c") and hint.label.yview() == (0.0, 1.0)
            app.view.xview_moveto(0)
            root.update()
            print("Chart tip reachable at both edges of a 400 x 480 window")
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
            before = (luck.bar.winfo_height(), luck.winfo_rooty())
            copy_button.invoke()
            root.update()
            assert (luck.bar.winfo_height(), luck.winfo_rooty()) == before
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
        assert app.save_btn.instate(["disabled"]) and not records.path.exists()
        saved_flow(app, records)
        search_flow(app, records)
    finally:
        app.close()
    try:
        root = tk.Tk()
        root.tk.call("tk", "scaling", 96 / 72)
        root.maxsize(1920, 1080)
        restarted = App(root, records)
        root.geometry("1200x720+0+0")
        assert "1건" in restarted.count.get() and not restarted.key_path.get()
        restarted.list_btn.invoke()
        item, = restarted.tree.get_children()
        assert restarted.tree.item(item, "values")[1:3] == ("—", "—")
        linked_flow(restarted, item, records)
        restarted.home_btn.invoke()
        restarted.new_btn.invoke()
        restarted.date.set("20240101")
        restarted.time.set("1200")
        restarted.next_btn.invoke()
        restarted.sex.set("남")
        restarted.mode.set("경도/위도")
        restarted.lon.set("127")
        restarted.btn.invoke()
        wait_for(restarted.root, lambda: not restarted.busy)
        restarted.exit_btn.invoke()
        assert len(records.summaries()) == 1
        records.path.write_bytes(b"synthetic bad database")
        broken = App(tk.Tk(), records)
        assert "확인 실패" in broken.count.get() and "0건" not in broken.count.get()
        broken.close()
    finally:
        tmp.cleanup()

if __name__=="__main__":
    import subprocess
    subprocess.run([sys.executable, "-m", "tests.privacy_audit"], check=True, timeout=90)
    main()
