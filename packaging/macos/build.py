"""Build and verify a native self-contained macOS test image. Run via build.command."""
import hashlib
from importlib.metadata import distribution, version
import os
from pathlib import Path
import platform
import plistlib
import pyexpat
import shutil
import ssl
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
APP = "MomoManseCalendar"
IDENTIFIER = "com.github.maimomohali.mansecalendar"
CPU = platform.machine()
ASSETS = ("momo.png", "places.csv.gz")
LICENSES = (
    "astronomy-engine-LICENSE", "korean-lunar-calendar-LICENSE",
    "tzdata-LICENSE", "tzdata-LICENSE_APACHE", "CPython-NOTICES.rst",
    "Expat-COPYING", "OpenSSL-LICENSE.txt", "zlib-LICENSE", "tcl-zlib-LICENSE",
    "libtommath-LICENSE", "zstd-LICENSE", "PyInstaller-zlib-LICENSE", "HACL-LICENSE.txt",
)


def run(*args, **options):
    subprocess.run(args, check=True, **options)


def check_environment():
    import tkinter
    if (sys.platform != "darwin" or CPU not in ("arm64", "x86_64")
            or int(platform.mac_ver()[0].split(".")[0]) < 26
            or sys.prefix == sys.base_prefix or sys.version_info[:3] != (3, 14, 11)
            or sys.implementation.name != "cpython"):
        raise SystemExit("Use build.command on macOS 26 or later with CPython 3.14.11.")
    if (ssl.OPENSSL_VERSION.split()[1] != "3.5.10" or pyexpat.EXPAT_VERSION != "expat_2.11.0"
            or tkinter.TclVersion != 9.0 or tkinter.TkVersion != 9.0):
        raise SystemExit("Unexpected TLS, XML or Tcl/Tk runtime.")
    for lock in (ROOT / "requirements.txt", HERE / "requirements.txt"):
        for line in lock.read_text(encoding="ascii").splitlines():
            if line and not line.startswith(("#", "-")):
                name, pin = line.split()[0].split("==")
                if version(name) != pin:
                    raise SystemExit(f"Install the pinned build requirement: {name}=={pin}")
    sys.path.insert(0, str(ROOT))
    from mansecalendar import __version__
    return __version__


def icon(work):
    folder = work / f"{APP}.iconset"
    folder.mkdir()
    for size in (16, 32, 128, 256, 512):
        for scale, suffix in ((1, ""), (2, "@2x")):
            pixels = str(size * scale)
            run("sips", "-z", pixels, pixels, ROOT / "mansecalendar" / "momo.png",
                "--out", folder / f"icon_{size}x{size}{suffix}.png", stdout=subprocess.DEVNULL)
    target = work / f"{APP}.icns"
    run("iconutil", "-c", "icns", folder, "-o", target)
    return target


def include_notices(resources):
    notices = resources / "Notices"
    folder = notices / "licenses"
    folder.mkdir(parents=True)
    for name in ("LICENSE", "NOTICE.md"):
        shutil.copyfile(ROOT / name, notices / name)
    for name in LICENSES:
        shutil.copyfile(ROOT / "licenses" / name, folder / name)
    shutil.copyfile(HERE / "libmpdec-COPYRIGHT.txt", folder / "libmpdec-COPYRIGHT.txt")
    base = Path(sys.base_prefix)
    shutil.copyfile(base / "lib/python3.14/LICENSE.txt", folder / "Python-LICENSE.txt")
    for name in ("Tcl", "Tk"):
        source = base / "Frameworks" / f"{name}.framework" / "Versions/9.0/Resources/license.terms"
        shutil.copyfile(source, folder / f"{name}-license.terms")
    packager = distribution("pyinstaller")
    notice, = [p for p in packager.files if p.name == "COPYING.txt"]
    shutil.copyfile(packager.locate_file(notice), folder / "PyInstaller-COPYING.txt")


def freeze(work, release, *, records_ci=False):
    # No recursion into a developer's project, Documents or Application Support.
    args = [
        sys.executable, "-I", "-B", "-m", "PyInstaller",
        "--onedir", "--windowed", "--noupx", "--target-arch", CPU,
        "--name", APP, "--icon", icon(work), "--osx-bundle-identifier", IDENTIFIER,
        "--paths", ROOT, "--specpath", work, "--workpath", work / "build",
        "--distpath", work / "output", "--log-level", "WARN",
        "--hidden-import", "tzdata", "--collect-data", "tzdata",
        "--exclude-module", "curses", "--exclude-module", "readline",
        "--exclude-module", "dbm", "--exclude-module", "PIL",
        "--exclude-module", "mansecalendar.windows_protection",
    ]
    for name in ASSETS:
        args.extend(["--add-data", f"{ROOT / 'mansecalendar' / name}:mansecalendar"])
    entry = HERE / "launcher.py"
    if records_ci:
        # Only this disposable executable can import the narrow Keychain fixture.
        # Never freeze the test package or include this driver in a normal build.
        fixture = work / "fixture"
        fixture.mkdir()
        shutil.copyfile(ROOT / "tests/mac_keychain.py", fixture / "fixture_keychain.py")
        args.extend(["--paths", fixture])
        entry = HERE / "records_smoke.py"
    run(*args, entry, cwd=work,
        env=dict(os.environ, PYINSTALLER_CONFIG_DIR=str(work / "cache")))
    app = work / "output" / f"{APP}.app"
    contents = app / "Contents"
    include_notices(contents / "Resources")
    info = contents / "Info.plist"
    metadata = plistlib.loads(info.read_bytes())
    metadata.update(CFBundleDisplayName="모모의 만세력", CFBundleShortVersionString=release,
                    CFBundleVersion=release, LSMinimumSystemVersion="26.0",
                    NSDocumentsFolderUsageDescription="선택한 KASI 비교에 필요한 인증키 파일을 읽습니다.")
    info.write_bytes(plistlib.dumps(metadata))
    # PyInstaller signs the nested code ad hoc. Re-seal the modified outer bundle.
    run("codesign", "--force", "--sign", "-", "--timestamp=none", app)
    return app


def audit(app):
    run("codesign", "--verify", "--deep", "--strict", app)
    contents = app / "Contents"
    resources = contents / "Resources"
    for name in ("tzdata/zoneinfo/Asia/Seoul", *(f"mansecalendar/{n}" for n in ASSETS)):
        if not (resources / name).is_file():
            raise RuntimeError(f"Missing bundled resource: {name}")
    binaries = []
    native = {APP, "Python", "Tcl", "Tk", "libssl.3.dylib", "libcrypto.3.dylib"}
    # Reject external links and non-system references, even if the developer's
    # installed interpreter would allow a broken package to pass a launch test.
    for path in app.rglob("*"):
        name = path.name.lower()
        if (name in ("local_data", "saju_dataportal_api_key.txt", ".env")
                or ".sqlite" in name or name.endswith((".db", ".key", ".p12", ".pfx", ".pem"))):
            raise RuntimeError("Unexpected private file in app.")
        if path.is_symlink():
            if not path.resolve(strict=True).is_relative_to(app):
                raise RuntimeError("External link in app.")
        elif path.is_file():
            if path.name in native or path.name.startswith("libzstd.") or path.suffix == ".so":
                binaries.append(path)
            elif path.suffix == ".dylib":
                raise RuntimeError("Unreviewed native library in app.")
    if not native.issubset({p.name for p in binaries}):
        raise RuntimeError("Missing Python, Tcl/Tk or TLS runtime.")
    if subprocess.check_output(["lipo", "-archs", contents / "MacOS" / APP], text=True).strip() != CPU:
        raise RuntimeError("Wrong application architecture.")
    links = subprocess.check_output(["otool", "-L", *binaries], text=True)
    for line in links.splitlines():
        if line.startswith("\t") and not line.strip().startswith(("/usr/lib/", "/System/Library/", "@")):
            raise RuntimeError("External native dependency in app.")
    print("Bundle signature, links, CPU, assets and embedded libraries checked.", flush=True)


def disk_image(work, app, name, *, records_ci=False):
    layout = work / "image"
    layout.mkdir()
    app.rename(layout / app.name)
    (layout / "Applications").symlink_to("/Applications")
    dmg = work / name
    run("hdiutil", "create", "-quiet", "-srcfolder", layout, "-volname", APP,
        "-format", "UDZO", "-fs", "HFS+", dmg)
    run("hdiutil", "verify", "-quiet", dmg)
    mount = work / "mount"
    mount.mkdir()
    installed = work / "Test Applications" / app.name
    installed.parent.mkdir()
    run("hdiutil", "attach", "-readonly", "-nobrowse", "-quiet", "-mountpoint", mount, dmg)
    try:
        if os.readlink(mount / "Applications") != "/Applications":
            raise RuntimeError("Incorrect Applications link.")
        run("ditto", mount / app.name, installed)
        if records_ci:
            replacement = work / "replacement" / app.name
            replacement.parent.mkdir()
            run("ditto", mount / app.name, replacement)
    finally:
        run("hdiutil", "detach", "-quiet", mount)
    audit(installed)
    home = work / "test-home"
    home.mkdir()
    if records_ci:
        launch(installed, home, "--ci-save", b"MOMO_SAVE_OK")
        db = home / "Library/Application Support" / APP / "local_data/saju_records.sqlite3"
        original = db.read_bytes()
        if not original or any(marker in original for marker in ("합성 별빛".encode(), b"true_solar_zi23_v1")):
            raise RuntimeError("Missing or unprotected synthetic record.")
        # Same path, same ad-hoc signature. This does not test a new code identity.
        installed.rename(work / "previous.app")
        replacement.rename(installed)
        audit(installed)
        launch(installed, home, "--ci-recall", b"MOMO_RECALL_OK")
        if db.read_bytes() != original:
            raise RuntimeError("Recall modified the synthetic database.")
        print("Aqua first save, exit, same-signed app recopy, fresh launch and read-only recall passed.")
        print("Aqua chart tip before save, no tip on recall and linked chart selection passed.")
    else:
        launch(installed, home, "--smoke-test", b"MOMO_OFFLINE_OK")
        print("Mounted DMG, copied app, Aqua startup and offline calculation passed.")
        print("Aqua navy/gold chart tip placement, text, styling and visibility passed.")
    return dmg


def launch(installed, home, mode, success):
    result = home.parent / (mode + ".log")
    result.touch()
    # LaunchServices may report success even if an app crashes. Require a
    # completion signal after the frozen GUI has rendered and closed cleanly.
    run("open", "-n", "-W", "-g", "--env", f"HOME={home}", "--env", "PATH=/usr/bin:/bin",
        "--stdout", result, installed, "--args", mode, cwd=home, timeout=90)
    signals = result.read_bytes().splitlines()
    if success not in signals:
        for line in signals:
            if line.startswith(b"Smoke test failed at launcher:"):
                print(line.decode("ascii", errors="replace"))
        raise RuntimeError(f"Installed app smoke test failed: {mode}")


def main():
    release = check_environment()
    name = f"{APP}-{release}-macOS-{CPU}.dmg"
    if sys.argv[1:]:
        if (sys.argv[1:] != ["--ci-records"] or os.environ.get("GITHUB_ACTIONS") != "true"
                or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"):
            raise SystemExit("The record probe is restricted to disposable GitHub-hosted runners.")
        from tests.mac_keychain import temporary_keychain
        with temporary_keychain() as chain:
            work = chain.parent.resolve() / "momo-records-ci"
            work.mkdir(mode=0o700)
            app = freeze(work, release, records_ci=True)
            disk_image(work, app, name, records_ci=True)
        return  # The fixture, app, DMG and test home never leave the temporary directory.
    dist = ROOT / "dist"
    if dist.is_symlink():
        raise SystemExit("Use an ordinary dist directory.")
    dist.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix=".momo-mac-", dir=dist) as directory:
        work = Path(directory).resolve()
        dmg = disk_image(work, freeze(work, release), name)
        with dmg.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        dmg.replace(dist / name)
        print(f"SHA256 ({name}) = {digest}")


if __name__ == "__main__":
    main()
