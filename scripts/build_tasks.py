"""Build steps shared by the Tk window and Windows integration tests."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import sysconfig

from scripts.build_text import tr
from scripts.windows_build import APP, ROOT, VERSION

ENV = ROOT / ".venv-build-31411"
PYTHON = ENV / "Scripts" / "python.exe"
MARKER = ENV / ".momo-build"
DIST = ROOT / "dist"
MSI = DIST / f"{APP}-Setup-{VERSION}.msi"
SETUP = ("venv", "install")
CHECK = ("versions", "deps")
TESTS = ("unit", "cli", "gui", "privacy")
PLANS = {
    "setup": SETUP + CHECK,
    "run": CHECK + ("preview",),
    "test": CHECK + TESTS,
    "exe": CHECK + TESTS + ("pack_exe",),
    "msi": CHECK + TESTS + ("pack_msi",),
    "all": SETUP + CHECK + TESTS + ("pack_msi",),
}
PIP = ("-I", "-m", "pip", "--isolated", "--disable-pip-version-check", "--no-input")


class BuildError(Exception):
    """Only controlled messages from this module may reach the window."""


def supported():
    return (sys.implementation.name == "cpython" and sys.version_info[:3] == (3, 14, 11)
            and sysconfig.get_platform() == "win-amd64")


def local(path):
    return not (path.is_symlink() or path.is_junction())


def created():
    return (local(ENV) and local(MARKER) and MARKER.is_file() and local(ENV / "Scripts")
            and local(PYTHON) and PYTHON.is_file())


def ready():
    return created() and (ENV / ".ready").is_file()


@contextmanager
def workspace(create):
    # Only touch a dedicated, manager-created environment. The OS releases the
    # byte-range lock when this process closes the file or exits.
    import msvcrt
    if create and not os.path.lexists(ENV):
        ENV.mkdir()
        MARKER.write_bytes(b"1")
    if not local(ENV) or not local(MARKER) or not MARKER.is_file():
        raise BuildError(tr("repair"))
    with MARKER.open("r+b") as stream:
        try:
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise BuildError(tr("locked")) from None
        paths = (ENV / "Scripts", PYTHON, ENV / "pyvenv.cfg", ENV / "Lib",
                 ENV / "Lib" / "site-packages", ENV / ".ready", DIST)
        if not all(map(local, paths)):
            raise BuildError(tr("link"))
        if create:
            (ENV / ".ready").unlink(missing_ok=True)
        elif not ready():
            raise BuildError(tr("repair"))
        yield


def command(*args, hint="guide", program=PYTHON, timeout=600):
    # Use argument vectors and the chosen interpreter, never an activated shell.
    # Raw pip errors and CLI/test output may contain private paths or data.
    try:
        result = subprocess.run(
            [str(program), "-B", "-E", "-s", "-X", "utf8", *args],
            cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except subprocess.TimeoutExpired:
        raise BuildError(tr("timeout", hint=tr(hint))) from None
    except OSError:
        raise BuildError(tr(hint)) from None
    if result.returncode:
        raise BuildError(tr("exit", code=result.returncode, hint=tr(hint)))
    return (result.stdout + result.stderr).decode("utf-8", errors="replace").strip()


def verify_cli(output):
    try:
        data = json.loads(output)
        if (data["kasi_verification"]["status"] == "not_requested"
                and data["calculation_rule_version"] == "true_solar_zi23_v1"
                and len(data["daewoon"]["periods"]) == 12):
            return tr("cli_ok")
    except (ValueError, KeyError, TypeError):
        pass
    raise BuildError(tr("cli_error", hint=tr("guide")))


def package(exe):
    output = command("-m", "scripts.windows_build", *(["--exe"] if exe else []), hint="dist_hint")
    if exe:
        match = re.search(rf"^EXE_FOLDER=({APP}(?:-\d+)?)\r?$", output, re.M)
        if match:
            folder = DIST / match[1]
            if (folder / f"{APP}.exe").is_file() and (folder / "_internal").is_dir():
                return f"dist\\{folder.name}\\{APP}.exe  ·  " + tr("keep")
    elif MSI.is_file() and MSI.stat().st_size:
        with MSI.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if f"SHA256 ({MSI.name}) = {digest}" in output.splitlines():
            return f"dist\\{MSI.name}\nSHA-256  {digest}"
    raise BuildError(tr("output_error", hint=tr("dist_hint")))


def step(label):
    if label == "venv" and not created():
        command("-I", "-m", "venv", str(ENV), program=sys.executable, hint="repair")
    if label in ("venv", "versions"):
        command("-I", "-c", "import sys,pathlib,tkinter,pip; "
                "p=pathlib.Path('.venv-build-31411'); "
                "sys.exit(sys.prefix==sys.base_prefix or not p.samefile(sys.prefix))", hint="repair")
        if label == "venv":
            return ""
    if label == "install":
        command(*PIP, "install", "--require-hashes", "--only-binary=:all:",
                "-r", "requirements-windows-build.txt",
                hint="network")
    elif label == "versions":
        command("-c", "from scripts.windows_build import check_environment; check_environment()", hint="repair")
    elif label == "deps":
        command(*PIP, "check", hint="repair")
    elif label == "unit":
        summary = command("-m", "unittest", "discover", "-s", "tests", "-v")
        count = re.search(r"^Ran ([1-9]\d*) tests? in ", summary, re.M)
        if not count:
            raise BuildError(tr("empty"))
        return tr("count", count=count[1])
    elif label == "cli":
        return verify_cli(command("-m", "mansecalendar", "--calendar", "lunar", "--date", "20230201",
                                  "--leap", "--time", "1440", "--sex", "female",
                                  "--longitude", "127", "--verify", "off"))
    elif label == "gui":
        # gui_smoke starts the privacy audit in its own process first.
        command("-m", "tests.gui_smoke")
    elif label == "privacy":
        command("-m", "tests.windows_privacy_flow")
    elif label == "preview":
        command("-m", "mansecalendar", "--gui", timeout=None)
        return tr("closed")
    elif label in ("pack_msi", "pack_exe"):
        return package(label == "pack_exe")
    else:
        raise ValueError("Unknown build step")
    return ""


def perform(action, report):
    plan = PLANS[action]
    with workspace("venv" in plan):
        for index, label in enumerate(plan):
            report(index, label, None)
            result = step(label)
            if label == "deps" and "venv" in plan:
                (ENV / ".ready").touch(exist_ok=False)
            report(index + 1, label, result)
