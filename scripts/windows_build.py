"""Build the Windows desktop MSI or a complete runnable EXE folder."""
import argparse
import filecmp
import hashlib
from importlib.metadata import distribution, version
from itertools import count
import os
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig
import ssl
import pyexpat
from tempfile import TemporaryDirectory

from mansecalendar import __version__ as VERSION

ROOT = Path(__file__).resolve().parents[1]
APP = "MomoManseCalendar"
TITLE = "모모의 만세력"
RESOURCES = ("momo.png", "places.csv.gz")
LICENSES = (
    "astronomy-engine-LICENSE",
    "korean-lunar-calendar-LICENSE",
    "tzdata-LICENSE",
    "tzdata-LICENSE_APACHE",
    "CPython-NOTICES.rst", "Expat-COPYING", "libmpdec-COPYRIGHT.txt",
    "OpenSSL-LICENSE.txt", "zlib-LICENSE", "xz-COPYING",
    "zlib-ng-LICENSE.md", "tcl-zlib-LICENSE", "libtommath-LICENSE", "zstd-LICENSE",
    "PyInstaller-zlib-LICENSE", "HACL-LICENSE.txt",
)


def check_environment():
    # The Windows CI host can also be Windows Server with the x64 toolchain.
    if (sys.prefix == sys.base_prefix or sys.platform != "win32" or sysconfig.get_platform() != "win-amd64"
            or sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 14, 11)):
        raise SystemExit("Use Windows x64 with CPython 3.14.11.")
    # The exact patch-level libraries are verified independently of the interpreter label.
    import tkinter
    if (ssl.OPENSSL_VERSION_INFO[:3] != (3, 5, 10) or pyexpat.EXPAT_VERSION != "expat_2.11.0"
            or tkinter.TclVersion != 9.0 or tkinter.TkVersion != 9.0):
        raise SystemExit("Unexpected bundled TLS, XML or Tcl/Tk runtime.")
    lock = (ROOT / "requirements-windows-build.txt").read_text(encoding="ascii")
    for line in lock.splitlines():
        if line and not line.startswith(("#", "--")):
            name, pinned = line.split()[0].split("==")
            if version(name) != pinned:
                raise SystemExit(f"Install the pinned build requirement: {name}=={pinned}")


def write_version(target: Path):
    from PyInstaller.utils.win32.versioninfo import (
        FixedFileInfo, StringFileInfo, StringStruct, StringTable,
        VarFileInfo, VarStruct, VSVersionInfo,
    )

    numbers = (*map(int, VERSION.split(".")), 0)
    fields = {
        "FileDescription": TITLE, "ProductName": TITLE, "InternalName": APP,
        "OriginalFilename": f"{APP}.exe", "FileVersion": VERSION, "ProductVersion": VERSION,
    }
    # Korean language (0x0412), Unicode code page (1200).
    strings = [StringStruct(key, value) for key, value in fields.items()]
    info = VSVersionInfo(
        ffi=FixedFileInfo(filevers=numbers, prodvers=numbers),
        kids=[
            StringFileInfo([StringTable("041204B0", strings)]),
            VarFileInfo([VarStruct("Translation", [0x0412, 1200])]),
        ],
    )
    target.write_text(str(info), encoding="utf-8")


def freeze_environment(work: Path) -> dict[str, str]:
    # A developer's PATH may contain third-party DLLs with Windows runtime names.
    base = Path(sys.base_prefix)
    windows = Path(os.environ["SystemRoot"])
    search = (base, base / "DLLs", windows / "System32", windows)
    env = dict(os.environ)
    # The Python 3.14 Windows Tcl/Tk 9 DLLs embed their own library archives.
    # Never inherit an unrelated Tcl 8.6 installation or user Tcl package path.
    for key in ("TCL_LIBRARY", "TK_LIBRARY", "TCLLIBPATH"):
        env.pop(key, None)
    return dict(
        env, PATH=os.pathsep.join(map(str, search)),
        PYI_LOG_LEVEL="ERROR", PYINSTALLER_CONFIG_DIR=str(work / "cache"),
        TEMP=str(work), TMP=str(work),
    )


def verify_libraries(internal: Path):
    """Every shipped DLL and extension must match this CPython installation."""
    base = Path(sys.base_prefix)
    for file in internal.rglob("*"):
        if file.suffix.lower() in {".dll", ".pyd"}:
            sources = (base / file.name, base / "DLLs" / file.name)
            if not any(p.is_file() and filecmp.cmp(p, file, shallow=False) for p in sources):
                raise RuntimeError("Unexpected native library in Windows package.")


def freeze(work: Path) -> tuple[Path, Path]:
    """Freeze the GUI in an empty, private workspace. No user data is an input."""
    check_environment()
    from PIL import Image

    work = work.resolve()
    if any(work.iterdir()):
        raise ValueError("Use an empty temporary build directory.")
    icon = work / f"{APP}.ico"
    sizes = [(size, size) for size in (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)]
    with Image.open(ROOT / "mansecalendar" / "momo.png", formats=("PNG",)) as art:
        art.convert("RGBA").save(icon, sizes=sizes)
    properties = work / "version.txt"
    write_version(properties)
    args = [
        sys.executable, "-I", "-B", "-m", "PyInstaller",
        "--onedir", "--windowed", "--disable-windowed-traceback", "--noupx",
        "--name", APP, "--icon", icon, "--version-file", properties,
        "--paths", ROOT, "--specpath", work, "--workpath", work / "build",
        "--distpath", work / "output", "--log-level", "ERROR",
        "--collect-data", "tzdata", "--hidden-import", "tkinter",
        "--hidden-import", "sqlite3", "--hidden-import", "ssl",
        "--exclude-module", "PIL", "--exclude-module", "msilib", "--exclude-module", "_msi",
    ]
    for name in RESOURCES:
        args.extend(["--add-data", f"{ROOT / 'mansecalendar' / name}:mansecalendar"])
    args.append(ROOT / "scripts" / "windows_gui.py")
    subprocess.run(args, cwd=work, env=freeze_environment(work), check=True)

    app = work / "output" / APP
    internal = app / "_internal"
    required = (
        "python314.dll", "_tkinter.pyd", "tcl90.dll", "tcl9tk90.dll",
        "libtommath.dll", "zlib1.dll",
        "_sqlite3.pyd", "sqlite3.dll", "_ssl.pyd", "libssl-3.dll", "libcrypto-3.dll",
        "tzdata/zoneinfo/Asia/Seoul", *(f"mansecalendar/{name}" for name in RESOURCES),
    )
    if not (app / f"{APP}.exe").is_file():
        raise RuntimeError("Missing frozen GUI.")
    for name in required:
        if not (internal / name).is_file():
            raise RuntimeError(f"Missing runtime file: {name}")
    verify_libraries(internal)
    return app, icon


def include_notices(app: Path):
    """Only copy named notices. Never walk the source tree or a user data folder."""
    shutil.copyfile(ROOT / "LICENSE", app / "LICENSE")
    shutil.copyfile(ROOT / "NOTICE.md", app / "NOTICE.md")
    shutil.copyfile(ROOT / "docs" / "WINDOWS_NOTICES.md", app / "WINDOWS_NOTICES.md")
    folder = app / "licenses"
    folder.mkdir()
    for name in LICENSES:
        shutil.copyfile(ROOT / "licenses" / name, folder / name)
    shutil.copyfile(Path(sys.base_prefix) / "LICENSE.txt", folder / "Python-LICENSE.txt")
    packager = distribution("pyinstaller")
    notice, = [p for p in packager.files if p.name == "COPYING.txt"]
    shutil.copyfile(packager.locate_file(notice), folder / "PyInstaller-COPYING.txt")


def export_exe(app: Path, dist: Path) -> Path:
    # Publish only a complete copy. Never merge with an existing app or its records.
    with TemporaryDirectory(dir=dist, prefix=".momo-exe-") as directory:
        staged = Path(directory) / APP
        shutil.copytree(app, staged)
        for number in count(1):
            target = dist / (APP if number == 1 else f"{APP}-{number}")
            if os.path.lexists(target):
                continue
            try:
                return staged.rename(target)
            except FileExistsError:  # Another Windows build claimed this name.
                continue


def export_msi(msi: Path, dist: Path) -> str:
    # Stage on the destination volume, even if TEMP is on another drive.
    with TemporaryDirectory(dir=dist, prefix=".momo-msi-") as directory:
        staged = Path(directory) / msi.name
        shutil.copyfile(msi, staged)
        with staged.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        staged.replace(dist / msi.name)
        return digest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--exe", action="store_true", help="Export a new runnable folder instead of an MSI.")
    args = parser.parse_args(argv)
    with TemporaryDirectory(prefix="momo-build-") as directory:
        work = Path(directory)
        app, icon = freeze(work)
        include_notices(app)
        dist = ROOT / "dist"
        dist.mkdir(exist_ok=True)
        if args.exe:
            output = export_exe(app, dist)
            print("EXE_FOLDER=" + output.name)
            return

        from scripts import windows_msi

        msi = work / f"{APP}-Setup-{VERSION}.msi"
        windows_msi.build(msi, app, icon, VERSION)
        digest = export_msi(msi, dist)
        print(f"SHA256 ({msi.name}) = {digest}")


if __name__ == "__main__":
    main()
