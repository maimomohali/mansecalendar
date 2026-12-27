"""Run in a clean test checkout. Drive the real Tk actions and verify their outputs."""
import tkinter as tk
from time import monotonic
from unittest.mock import patch

from scripts.build_manager import Manager
from scripts import build_tasks as tasks


def drive(ui, action):
    assert str(ui.buttons[action]["state"]) == "normal"
    ui.buttons[action].invoke()
    assert ui.active == action
    assert all(str(button["state"]) == "disabled" for button in ui.buttons.values())
    limit = monotonic() + 600
    while ui.active and monotonic() < limit:
        ui.root.update()
        ui.root.after(25)
    if not ui.success:
        raise AssertionError(f"Build Manager failed at {ui.stage}")
    assert ui.progress["value"] == ui.progress["maximum"]


def main():
    if not tasks.supported() or tasks.MSI.exists():
        raise SystemExit("Use a fresh Windows build checkout without an existing MSI.")
    root = tk.Tk()
    try:
        ui = Manager(root)
        root.update()
        assert all(button.winfo_ismapped() for button in ui.buttons.values())
        drive(ui, "all")
        assert tasks.ready() and tasks.MSI.stat().st_size > 0
        assert "SHA-256" in ui.log.get("1.0", "end")
        with patch("scripts.build_manager.messagebox.askyesno", return_value=False) as prompt:
            ui.buttons["msi"].invoke()
            prompt.assert_called_once()
            assert ui.active is None
        with patch("scripts.build_manager.os.startfile") as open_folder:
            ui.buttons["open"].invoke()
            open_folder.assert_called_once_with(tasks.DIST)
        print("Build Manager Tk setup, tests, MSI, replacement cancel and folder button passed.", flush=True)
        drive(ui, "exe")
        assert any((d / f"{tasks.APP}.exe").is_file() and (d / "_internal").is_dir()
                   for d in tasks.DIST.glob(tasks.APP + "*") if d.is_dir())
        print("Build Manager runnable EXE folder passed.", flush=True)
    finally:
        root.destroy()


if __name__ == "__main__":
    main()
