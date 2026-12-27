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

from scripts.windows_build import APP, ROOT, VERSION

ENV = ROOT / ".venv-build"
PYTHON = ENV / "Scripts" / "python.exe"
MARKER = ENV / ".momo-build"
DIST = ROOT / "dist"
MSI = DIST / f"{APP}-Setup-{VERSION}.msi"
SETUP = ("환경 준비", "패키지 설치")
CHECK = ("버전 확인", "의존성 검사")
TESTS = ("단위 테스트", "오프라인 계산", "화면과 저장 테스트", "암호화와 자동 종료")
PLANS = {
    "setup": SETUP + CHECK,
    "run": CHECK + ("소스 실행",),
    "test": CHECK + TESTS,
    "exe": CHECK + TESTS + ("EXE 빌드",),
    "msi": CHECK + TESTS + ("MSI 빌드",),
    "all": SETUP + CHECK + TESTS + ("MSI 빌드",),
}
PIP = ("-I", "-m", "pip", "--isolated", "--disable-pip-version-check", "--no-input")
REPAIR = "개발환경 구성을 다시 실행하세요. 기존 폴더에 문제가 있으면 새 폴더에서 시작하세요."
GUIDE = "수정한 소스와 docs/WINDOWS_BUILD.md의 같은 단계 명령을 확인하세요."


class BuildError(Exception):
    """Only controlled messages from this module may reach the window."""


def supported():
    return (sys.implementation.name == "cpython" and sys.version_info[:3] == (3, 13, 17)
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
        raise BuildError(REPAIR)
    with MARKER.open("r+b") as stream:
        try:
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise BuildError("같은 폴더에서 다른 작업이 진행 중입니다. 끝난 뒤 다시 시도하세요.") from None
        paths = (ENV / "Scripts", PYTHON, ENV / "pyvenv.cfg", ENV / "Lib",
                 ENV / "Lib" / "site-packages", ENV / ".ready", DIST)
        if not all(map(local, paths)):
            raise BuildError("연결된 폴더는 사용할 수 없습니다. 새 로컬 폴더에서 시작하세요.")
        if create:
            (ENV / ".ready").unlink(missing_ok=True)
        elif not ready():
            raise BuildError(REPAIR)
        yield


def command(*args, hint=GUIDE, program=PYTHON, timeout=600):
    # Use argument vectors and the chosen interpreter, never an activated shell.
    # Raw pip errors and CLI/test output may contain private paths or data.
    try:
        result = subprocess.run(
            [str(program), "-B", "-E", "-s", "-X", "utf8", *args],
            cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except subprocess.TimeoutExpired:
        raise BuildError("제한 시간을 넘겼습니다. " + hint) from None
    except OSError:
        raise BuildError(hint) from None
    if result.returncode:
        raise BuildError(f"종료 코드 {result.returncode} · {hint}")
    return (result.stdout + result.stderr).decode("utf-8", errors="replace").strip()


def verify_cli(output):
    try:
        data = json.loads(output)
        if (data["kasi_verification"]["status"] == "not_requested"
                and data["calculation_rule_version"] == "true_solar_zi23_v1"
                and len(data["daewoon"]["periods"]) == 12):
            return "윤달 합성 입력 · 외부 비교 끔 · 12대운 확인"
    except (ValueError, KeyError, TypeError):
        pass
    raise BuildError("오프라인 계산 결과를 확인할 수 없습니다. " + GUIDE)


def package(exe):
    hint = "실행 중인 설치 파일을 닫고 여유 공간과 dist 폴더 쓰기 권한을 확인하세요."
    output = command("-m", "scripts.windows_build", *(["--exe"] if exe else []), hint=hint)
    if exe:
        match = re.search(rf"^EXE_FOLDER=({APP}(?:-\d+)?)\r?$", output, re.M)
        if match:
            folder = DIST / match[1]
            if (folder / f"{APP}.exe").is_file() and (folder / "_internal").is_dir():
                return f"dist\\{folder.name}\\{APP}.exe  ·  폴더 전체를 함께 보관하세요."
    elif MSI.is_file() and MSI.stat().st_size:
        with MSI.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if f"SHA256 ({MSI.name}) = {digest}" in output.splitlines():
            return f"dist\\{MSI.name}\nSHA-256  {digest}"
    raise BuildError("이번 빌드의 결과 파일을 확인할 수 없습니다. " + hint)


def step(label):
    if label == "환경 준비" and not created():
        command("-I", "-m", "venv", str(ENV), program=sys.executable, hint=REPAIR)
    if label in ("환경 준비", "버전 확인"):
        command("-I", "-c", "import sys,pathlib,tkinter,pip; "
                "p=pathlib.Path('.venv-build'); "
                "sys.exit(sys.prefix==sys.base_prefix or not p.samefile(sys.prefix))", hint=REPAIR)
        if label == "환경 준비":
            return ""
    if label == "패키지 설치":
        command(*PIP, "install", "--require-hashes", "--only-binary=:all:",
                "-r", "requirements-windows-build.txt",
                hint="인터넷 연결과 빌드용 패키지 목록을 확인하세요. 해시 검사를 유지하세요.")
    elif label == "버전 확인":
        command("-c", "from scripts.windows_build import check_environment; check_environment()", hint=REPAIR)
    elif label == "의존성 검사":
        command(*PIP, "check", hint=REPAIR)
    elif label == "단위 테스트":
        summary = command("-m", "unittest", "discover", "-s", "tests", "-v")
        count = re.search(r"^Ran ([1-9]\d*) tests? in ", summary, re.M)
        if not count:
            raise BuildError("실행한 테스트가 없습니다. tests 폴더를 확인하세요.")
        return f"{count[1]}건 실행"
    elif label == "오프라인 계산":
        return verify_cli(command("-m", "mansecalendar", "--calendar", "lunar", "--date", "20230201",
                                  "--leap", "--time", "1440", "--sex", "female",
                                  "--longitude", "127", "--verify", "off"))
    elif label == "화면과 저장 테스트":
        # gui_smoke starts the privacy audit in its own process first.
        command("-m", "tests.gui_smoke")
    elif label == "암호화와 자동 종료":
        command("-m", "tests.windows_privacy_flow")
    elif label == "소스 실행":
        command("-m", "mansecalendar", "--gui", timeout=None)
        return "만세력 창을 닫았습니다."
    elif label in ("MSI 빌드", "EXE 빌드"):
        return package(label == "EXE 빌드")
    else:
        raise ValueError("Unknown build step")
    return ""


def perform(action, report):
    plan = PLANS[action]
    with workspace("환경 준비" in plan):
        for index, label in enumerate(plan):
            report(index, label, None)
            result = step(label)
            if label == "의존성 검사" and "환경 준비" in plan:
                (ENV / ".ready").touch(exist_ok=False)
            report(index + 1, label, result)
