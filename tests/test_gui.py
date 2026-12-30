"""Calendar choices and saved-record searches without a display or an API key."""
import unittest
from unittest.mock import Mock, patch

from mansecalendar import gui
from mansecalendar.gui import lunar_choices, masked_rows
from mansecalendar.macos import ui


class MacInterface(unittest.TestCase):
    def test_shortcuts_preserve_save_guards_and_modal_cancel(self):
        app = Mock(page=2, busy=False)
        app.root.tk.call.return_value = ""
        app.idle.expired = False
        ui.install_bindings(app)
        commands = {event: handler for event, handler in
                    (call.args for call in app.root.bind.call_args_list)}
        save = commands["<Command-s>"]
        app.save_btn.instate.return_value = False
        save(None)
        app.save_btn.instate.return_value = True
        app.idle.expired = True
        save(None)
        app.idle.expired = False
        app.root.tk.call.return_value = ".dialog"
        save(None)
        app.save_btn.invoke.assert_not_called()
        app.root.tk.call.return_value = ""
        save(None)
        app.page = 3
        save(None)
        app.save_btn.invoke.assert_called_once_with()
        commands["<Command-f>"](None)
        app.search_entry.focus_set.assert_called_once_with()
        app.search_entry.selection_range.assert_called_once_with(0, "end")
        dialog = Mock(spec=gui.simpledialog.Dialog)
        app.root.grab_current.return_value = dialog
        commands["<Command-w>"](None)
        dialog.cancel.assert_called_once_with()
        app.close.assert_not_called()
        app.root.after_idle.assert_called_once_with(app.close)

    def test_key_picker_off_cancel_and_selected_path_privacy(self):
        app = Mock()
        app.custom.get.return_value = True
        app.check.get.return_value = False
        app.idle.expired = False
        with patch.object(gui, "mac_ui", ui), patch.object(gui.filedialog, "askopenfilename") as picker:
            gui.App.pick_key(app)
            picker.assert_not_called()
            app.check.get.return_value = True
            picker.return_value = ""
            gui.App.pick_key(app)
            app.key_path.set.assert_called_once_with("")
            app.key_path.get.return_value = "synthetic.external"
            gui.App.toggle_key(app)
            label = app.key_label.set.call_args.args[0]
            self.assertIn("선택됨", label)
            self.assertNotIn("synthetic.external", label)

    def test_mac_chart_focus_preserves_requested_title_position(self):
        # Aqua can send FocusIn with the old screen coordinates immediately
        # after the canvas has moved. A relative reveal would overscroll.
        app = Mock(page=4, _align_chart=True)
        app.natal.view.winfo_toplevel.return_value = app.root
        app.natal.view.winfo_rooty.return_value = 507
        app.natal.view.winfo_height.return_value = 214
        app.view.winfo_height.return_value = 605
        app.view.winfo_rooty.return_value = 0
        gui.App.reveal(app, Mock(widget=app.natal.view))
        app._scroll_to_chart.assert_called_once_with()
        app.view.yview.assert_not_called()

    def test_trackpad_scrolls_chart_by_columns_and_page_by_pixels(self):
        app = Mock()
        tkapp = app.root.tk
        tkapp.splitlist.side_effect = lambda value: value
        chart = Mock(spec=gui.tk.Canvas)
        chart.xview.return_value = (0.25, 0.75)
        chart.winfo_pixels.return_value = 60
        event = Mock(widget=chart, delta=1)
        tkapp.call.return_value = (-30, 0)
        ui.touchpad(app, event)
        chart.xview_scroll.assert_not_called()
        ui.touchpad(app, event)
        chart.xview_scroll.assert_called_once_with(1, "units")
        tkapp.call.return_value = (0, 50)
        app.view.cget.return_value = (0, 0, 800, 1000)
        app.view.yview.return_value = (0.25, 0.75)
        ui.touchpad(app, event)
        app.view.yview_moveto.assert_called_once_with(0.20)
        event.widget = app.tree
        ui.touchpad(app, event)
        app.view.yview_moveto.assert_called_once()


class RecordSearch(unittest.TestCase):
    rows = {
        "new": ("합성 봄빛", "음력 윤달 20230201", "0745", "2026-01-02"),
        "old": ("합성 봄빛", "양력 20000101", "1630", "2026-01-01"),
        "other": ("ABC %_[]", "양력 20240301", "1200", "2025-12-31"),
    }

    def test_mask_and_order(self):
        self.assertEqual(list(masked_rows(self.rows, "  봄  ")), [
            ("new", ("합성 봄빛", "—", "—", "2026-01-02")),
            ("old", ("합성 봄빛", "—", "—", "2026-01-01")),
        ])
        self.assertEqual([k for k, _ in masked_rows(self.rows, "  ")], list(self.rows))

    def test_names_only(self):
        for query in ("new", "0745", "20230201", "윤달", "2026-01-02"):
            with self.subTest(query=query):
                self.assertEqual(list(masked_rows(self.rows, query)), [])

    def test_literal_and_normalized_matches(self):
        for query in ("aBc", "%", "_", "[]"):
            with self.subTest(query=query):
                self.assertEqual([k for k, _ in masked_rows(self.rows, query)], ["other"])
        # A pasted Hangul syllable can arrive as its individual Unicode jamo.
        self.assertEqual([k for k, _ in masked_rows(self.rows, "\u1107\u1169\u11b7")], ["new", "old"])


class LunarChoices(unittest.TestCase):
    def test_both_dates(self):
        for day in ("20230201", "2023-02-01", "20120330"):
            with self.subTest(day=day):
                self.assertEqual(lunar_choices(day), (True, True, True))

    def test_no_leap_month(self):
        self.assertEqual(lunar_choices("20230301"), (True, False, False))

    def test_short_month(self):
        self.assertEqual(lunar_choices("2023-02-30"), (True, False, True))
        self.assertEqual(lunar_choices("19550330"), (False, True, True))

    def test_invalid_or_incomplete(self):
        for day in ("", "202302", "20230231", "20170530", "20230001", "20230200", "19070201"):
            with self.subTest(day=day):
                self.assertEqual(lunar_choices(day), (False, False, False))
