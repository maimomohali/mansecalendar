"""Synthetic Tk activity only. No user data, OS hooks, network or real waits."""
import tkinter as tk
from tkinter import simpledialog, ttk
import unittest
from unittest.mock import Mock, patch

from mansecalendar.idle import IdleGuard


class IdleTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk display required: {exc}")
        self.root.withdraw()
        self.root.geometry("680x320+12000+12000")
        self.root.overrideredirect(True)
        self.addCleanup(self.root.destroy)
        self.root.report_callback_exception = self._callback_error
        self.errors = []
        self.now = 0
        self.exit = Mock()
        self.entry = ttk.Entry(self.root)
        self.entry.grid()
        self.root.bind_all("<Map>", lambda event: None, add="+")
        self.previous_map = self.root.bind_all("<Map>")
        self.guard = IdleGuard(self.root, self.exit, clock=lambda: self.now)
        self.addCleanup(self.guard.stop)
        self.root.deiconify()
        self.root.update()

    def _callback_error(self, kind, error, traceback):
        self.errors.append(kind)

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def tick(self, now):
        self.now = now
        self.root.after_cancel(self.guard._timer)
        self.guard._tick()
        self.root.update()

    def test_notice_and_expire_once(self):
        self.tick(539.99)
        self.assertIsNone(self.guard._notice)
        self.tick(540)
        notice = self.guard._notice
        self.assertTrue(notice.winfo_ismapped())
        self.assertIn("60초", self.guard._label.cget("text"))
        self.assertIsNone(self.root.grab_current())
        self.tick(599.9)
        self.assertIs(self.guard._notice, notice)
        self.assertIn("1초", self.guard._label.cget("text"))
        self.exit.assert_not_called()
        self.tick(600)
        self.exit.assert_called_once_with()
        self.assertTrue(self.guard.expired)
        self.assertIsNone(self.guard._notice)
        self.assertIsNone(self.guard._timer)
        self.guard.stop()
        self.guard._tick()
        self.exit.assert_called_once_with()

    def test_pause_dismisses_notice_and_resumes_with_full_timeout(self):
        self.assertFalse(self.guard.paused)
        self.tick(540)
        notice, timer = self.guard._notice, self.guard._timer
        self.assertTrue(self.guard.set_paused(True))
        self.assertTrue(self.guard.paused)
        self.assertFalse(notice.winfo_exists())
        self.assertNotIn(timer, self.root.tk.call("after", "info"))
        self.now = 9000
        self.guard._tick()
        self.assertFalse(self.guard.expired)
        self.assertIsNone(self.guard._timer)
        self.assertIsNone(self.guard._notice)
        self.assertFalse(self.guard._activity())
        self.exit.assert_not_called()
        self.assertFalse(self.guard.set_paused(False))
        resumed = self.guard._timer
        self.now = 9050
        self.guard.set_paused(False)
        self.assertEqual(resumed, self.guard._timer)
        self.tick(9539)
        self.assertIsNone(self.guard._notice)
        self.tick(9540)
        self.assertIsNotNone(self.guard._notice)
        self.tick(9600)
        self.exit.assert_called_once_with()

    def test_pause_cannot_override_expiry(self):
        self.now = 600
        self.assertFalse(self.guard.set_paused(True))
        self.assertTrue(self.guard.expired)
        self.tick(601)
        self.assertFalse(self.guard.set_paused(True))
        self.exit.assert_called_once_with()

    def test_pause_never_persists_across_sessions(self):
        self.guard.set_paused(True)
        self.guard.stop()
        self.guard.set_paused(False)
        self.assertIsNone(self.guard._timer)
        fresh = IdleGuard(self.root, self.exit, clock=lambda: self.now)
        self.addCleanup(fresh.stop)
        self.assertFalse(fresh.paused)
        self.assertIsNotNone(fresh._timer)

    def test_resume_button_and_repeated_input(self):
        self.tick(540)
        button = next(w for w in self.guard._notice.winfo_children() if isinstance(w, ttk.Button))
        self.assertEqual(button.cget("text"), "계속 사용")
        button.invoke()
        self.assertIsNone(self.guard._notice)
        self.tick(1080)
        self.entry.event_generate("<Motion>", x=2, y=2)
        self.assertIsNone(self.guard._notice)
        self.tick(1620)
        self.entry.event_generate("<MouseWheel>", delta=120)
        self.assertIsNone(self.guard._notice)
        self.tick(2160)
        self.entry.event_generate("<ButtonPress-1>")
        self.assertIsNone(self.guard._notice)
        self.tick(2759.9)
        self.exit.assert_not_called()
        self.tick(2760)
        self.exit.assert_called_once_with()

    def test_late_input_after_suspend_does_not_activate_controls(self):
        action = Mock()
        self.entry.bind("<ButtonPress-1>", action)
        self.now = 8000
        self.assertTrue(self.guard.expired)
        self.entry.event_generate("<ButtonPress-1>")
        action.assert_not_called()
        self.tick(8000)
        self.exit.assert_called_once_with()

    def test_click_does_not_dispatch_to_a_destroyed_warning_button(self):
        self.root.tk.createcommand("bgerror", lambda message: self.errors.append("Tcl background error"))
        self.tick(540)
        button = next(w for w in self.guard._notice.winfo_children() if isinstance(w, ttk.Button))
        button.event_generate("<ButtonPress-1>", x=4, y=4)
        self.root.update()
        self.assertIsNone(self.guard._notice)
        self.exit.assert_not_called()

    def test_later_dialog_and_widget_bindings(self):
        dialog = tk.Toplevel(self.root)
        dialog.geometry("100x100+12000+12000")
        late = ttk.Button(dialog)
        late.pack()
        self.root.update()
        self.assertEqual(late.bindtags()[0], self.guard._tag)
        self.tick(540)
        late.event_generate("<ButtonPress-1>")
        self.assertIsNone(self.guard._notice)
        self.tick(1080)
        # Dispatch a synthetic key binding without moving system focus.
        script = self.root.tk.call("bind", self.guard._tag, "<KeyPress>")
        self.assertNotIn("%", script)
        self.root.tk.eval(script)
        self.assertIsNone(self.guard._notice)
        dialog.destroy()
        self.tick(1680)
        self.exit.assert_called_once_with()

    def test_modal_cancel_before_close(self):
        modal = Mock(spec=simpledialog.Dialog)
        with patch.object(self.root, "grab_current", side_effect=[modal, None]):
            self.now = 600
            self.root.after_cancel(self.guard._timer)
            self.guard._tick()
            modal.cancel.assert_called_once_with()
            self.exit.assert_not_called()
            self.root.update()
        self.exit.assert_called_once_with()

    def test_disabled_windows_owner_waits_for_native_dialog(self):
        if self.root.tk.call("tk", "windowingsystem") != "win32":
            self.skipTest("Windows native windows only")
        with patch.object(self.root, "attributes", return_value=True):
            self.tick(600)
            self.exit.assert_not_called()
            self.assertTrue(self.guard.expired)
        self.tick(605)
        self.exit.assert_called_once_with()

    def test_focus_and_stop_do_not_restart_or_replace_other_handlers(self):
        self.tick(540)
        self.entry.event_generate("<FocusIn>")
        self.entry.event_generate("<FocusOut>")
        self.assertIsNotNone(self.guard._notice)
        self.guard.stop()
        self.guard.stop()
        self.assertEqual(self.root.bind_all("<Map>"), self.previous_map)
        self.assertNotIn(self.guard._tag, self.entry.bindtags())
        self.assertIsNone(self.guard._timer)
        self.assertIsNone(self.guard._notice)
        self.assertFalse(self.root.tk.call("info", "commands", self.guard._input))
        self.exit.assert_not_called()
