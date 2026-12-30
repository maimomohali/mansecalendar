"""Windowed entry point. Never display a traceback or pass arguments to the CLI."""
import ctypes
import os
import sys


def show_error(message):
    # Startup errors can occur before Tcl/Tk is available.
    ctypes.windll.user32.MessageBoxW(None, message, "모모의 만세력", 0x10)


def callback_error(_kind, _exception, _traceback):
    show_error("요청한 작업을 완료하지 못했습니다. 앱을 다시 시작해 주세요.")


def main():
    try:
        if getattr(sys, "frozen", False):
            # Tcl/Tk 9 uses the library archives embedded in the bundled DLLs.
            for key in ("TCL_LIBRARY", "TK_LIBRARY", "TCLLIBPATH"):
                os.environ.pop(key, None)
        from mansecalendar.gui import run
        run(on_callback_error=callback_error)
    except Exception:
        show_error("앱을 실행할 수 없습니다. 설치 파일로 다시 설치해 주세요.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
