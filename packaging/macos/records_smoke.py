"""Disposable CI entry only. Not imported or bundled by the regular Mac build."""
import ctypes as ct
from hashlib import sha256
import os
from pathlib import Path
import sys
from time import monotonic, sleep
import tkinter as tk
from tkinter import messagebox

import launcher
from fixture_keychain import reopen_keychain
from mansecalendar.macos import keychain


def fail(*_args, **_kwargs):
    raise RuntimeError("Unexpected dialog, network request or calculation.")


def first_save(app, dialog_type):
    app.new_btn.invoke()
    app.name.set("합성 별빛")
    app.date.set("20240101")
    app.time.set("1200")
    app.next_btn.invoke()
    app.sex.set("남")
    app.mode.set("경도/위도")
    app.lon.set("127")
    if app.check.get() or app.records.path.parent.exists():
        fail()
    app.btn.invoke()
    deadline = monotonic() + 30
    while app.busy and monotonic() < deadline:
        app.root.update()
        sleep(0.02)
    if app.busy or not app.pending or app.save_btn.instate(["disabled"]):
        fail()
    launcher.check_hint(app)

    confirmed = False

    def confirm():
        nonlocal confirmed
        dialog = app.root.grab_current()
        if dialog is None:
            app.root.after(30, confirm)
            return
        if (isinstance(dialog, dialog_type) and "키체인" in dialog.notice.cget("text")
                and not app.records.path.parent.exists()):
            confirmed = True
            dialog.save_btn.invoke()
        else:
            dialog.cancel()

    app.root.after(50, confirm)
    app.save_btn.invoke()
    if not confirmed or app.save_btn.cget("text") != "저장 완료" or not app.records.path.is_file():
        fail()


def recall(app):
    from mansecalendar.save_hint import SaveHint

    app.list_btn.invoke()
    row, = app.tree.get_children()
    if tuple(app.tree.item(row, "values"))[:3] != ("합성 별빛", "—", "—"):
        fail()
    app.tree.selection_set(row)
    app.root.update()
    app.open_btn.invoke()
    app.root.update()
    if app.page != 4 or "합성 별빛" not in app.summary.get() or not app.explorer:
        fail()
    if any(isinstance(w, SaveHint) for w in app.charts.winfo_children()):
        fail()
    # The saved view replaces the tip with working linked charts.
    panel = app.explorer
    for index, table in ((0, "luck"), (1, "year_chart"), (2, "month_chart")):
        chart = getattr(panel, table)
        chart.columns[index].event_generate("<Button-1>", x=2, y=2)
        app.root.update()
        if chart.selected != index:
            fail()
    if "절운" not in panel.detail.cget("text"):
        fail()


def exercise(home, save):
    from mansecalendar import gui, verification
    from mansecalendar.classification import tsv

    # Fail closed on a regression. A recall must never invoke the engine.
    messagebox.showerror = messagebox.showinfo = messagebox.showwarning = fail
    verification.api_key = verification.urlopen = fail
    if not save:
        gui.calculate = gui.verify = gui.tables = fail
    records = gui.Records()
    if not records.path.is_relative_to(home) or records.path.exists() == save:
        fail()
    root = tk.Tk()
    root.report_callback_exception = fail
    app = gui.App(root, records)
    root.update()
    if root.tk.call("tk", "windowingsystem") != "aqua" or app.page != 0:
        fail()
    if save:
        first_save(app, gui.FirstSaveDialog)
    else:
        recall(app)
    report = app.output.get("1.0", "end")
    if "甲子" not in report or "庚午" not in report or "not_requested" not in report:
        fail()
    chart = "\n".join([tsv(app.natal.rows), tsv(app.luck.rows), app.corrected.get()])
    fingerprint = sha256(chart.encode()).digest()
    expected = home / "expected"
    if save:
        expected.write_bytes(fingerprint)
    elif expected.read_bytes() != fingerprint:
        fail()
    app.exit_btn.invoke()


def main():
    # No path arguments. Only a sibling temporary keychain and private home
    # created by the build process can be used by this disposable executable.
    exe = Path(sys.executable).resolve()
    work = exe.parents[4]
    home = work / "test-home"
    chain = work.parent / "synthetic.keychain"
    if (not getattr(sys, "frozen", False) or work.name != "momo-records-ci"
            or exe.parents[3].name != "Test Applications"
            or work.parent.stat().st_uid != os.getuid() or work.parent.stat().st_mode & 0o077
            or not home.is_dir() or home.is_symlink() or chain.is_symlink()
            or chain.with_suffix(".keychain-db").is_symlink()):
        fail()
    os.environ["HOME"] = str(home)
    _, security = keychain._frameworks()
    disable_prompts = keychain._bind(security, "SecKeychainSetUserInteractionAllowed", ct.c_int32, ct.c_uint8)
    if disable_prompts(False):
        fail()
    with reopen_keychain(chain):
        if sys.argv[1:] not in (["--ci-save"], ["--ci-recall"]):
            return launcher.main()
        save = sys.argv[1] == "--ci-save"
        exercise(home, save)
    os.write(1, b"MOMO_SAVE_OK\n" if save else b"MOMO_RECALL_OK\n")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        trace = error.__traceback__
        while trace.tb_next and trace.tb_next.tb_frame.f_code.co_filename == __file__:
            trace = trace.tb_next
        os.write(1, f"Smoke test failed at launcher:{trace.tb_lineno} ({type(error).__name__}).\n".encode())
        raise SystemExit(1) from None
