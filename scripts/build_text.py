"""Text for the Windows developer UI. Each message has a Korean and English form."""
import ctypes


def windows_language():
    """Use the signed-in user's UI language, independent of keyboard and regional formats."""
    try:
        get_language = ctypes.WinDLL("kernel32").GetUserDefaultUILanguage
        get_language.argtypes = ()
        get_language.restype = ctypes.c_ushort
        # PRIMARYLANGID is the low 10 bits of a LANGID. LANG_KOREAN = 0x12.
        return "ko" if get_language() & 0x3FF == 0x12 else "en"
    except (AttributeError, OSError):
        return "en"


LANGUAGE = windows_language()
# Stable identifiers keep build decisions independent of translated labels.
TEXT = {
    "font": ("맑은 고딕", "Segoe UI"),
    "title": ("모모의 만세력  |  빌드 관리자", "Momo Manse Calendar | Build Manager"),
    "heading": ("모모의 만세력   빌드 관리자", "Momo Manse Calendar   Build Manager"),
    "quick": ("Windows 설치 파일 만들기", "Create a Windows installer"),
    "sequence": ("개발환경 구성  →  전체 테스트  →  MSI 빌드", "Set up environment  →  Run all tests  →  Build MSI"),
    "tools": ("단계별 작업", "Individual tasks"),
    "idle": ("작업 대기 중", "Ready"),
    "ready": ("전용 환경 있음  ·  .venv-build-31411", "Environment found  ·  .venv-build-31411"),
    "missing": ("먼저 개발환경을 구성하세요", "Set up the environment first"),
    "all": ("한 번에 MSI 만들기", "Build MSI in one step"),
    "setup": ("개발환경 구성", "Set up environment"),
    "run": ("Python 소스 실행", "Run Python source"),
    "test": ("전체 테스트", "Run all tests"),
    "exe": ("EXE 빌드", "Build EXE"),
    "msi": ("MSI 빌드", "Build MSI"),
    "open": ("결과 폴더 열기", "Open output folder"),
    "welcome": ("처음이라면 ‘한 번에 MSI 만들기’를 누르세요. 패키지 설치에는 인터넷 연결이 필요합니다.",
                "Start with “Build MSI in one step”. Installing packages requires internet access."),
    "preview_tip": ("소스를 고쳤다면 ‘Python 소스 실행’으로 확인하세요. EXE와 MSI는 테스트 통과 후 만듭니다.",
                    "Use “Run Python source” to try your changes. Both builds run the tests first."),
    "open_error": ("프로젝트의 dist 폴더를 열지 못했습니다.", "Could not open the project’s dist folder."),
    "replace_title": ("기존 설치 파일 교체", "Replace existing installer"),
    "replace": ("빌드에 성공하면 기존 MSI가 교체됩니다. 계속할까요?",
                "A successful build will replace this MSI. Continue?"),
    "start": ("준비", "Preparation"),
    "starting": ("준비 중", "Preparing…"),
    "run_tip": ("만세력 창을 닫으면 빌드 관리자로 돌아옵니다. 실습에는 가상 자료만 사용하세요.",
                "Use sample data only. Close the Korean calendar window to return to Build Manager."),
    "test_tip": ("테스트 창은 자동으로 열리고 닫힙니다. 완료될 때까지 기다려 주세요.",
                 "Test windows open and close automatically. Please wait for the tests to finish."),
    "running": ("{stage} 진행 중", "{stage}…"),
    "done": ("완료   {stage}", "Done   {stage}"),
    "success": ("{action} 완료", "Completed · {action}"),
    "output_tip": ("‘결과 폴더 열기’에서 새 파일을 확인하세요. 자동으로 설치하지 않습니다.",
                   "Select “Open output folder” to see the new files. Installation is a separate step."),
    "failed": ("{stage} 실패", "Failed · {stage}"),
    "stopped": ("중단   {stage} · {reason}", "Stopped   {stage} · {reason}"),
    "close": ("만세력 창을 닫거나 진행 중인 작업이 끝난 뒤 종료하세요.",
              "Close the calendar window or wait for the current task to finish before quitting."),
    "unexpected": ("작업을 완료하지 못했습니다. 폴더 쓰기 권한과 빌드 안내서를 확인하세요.",
                   "Could not complete the task. Check write permissions and the build guide."),
    "venv": ("환경 준비", "Prepare environment"),
    "install": ("패키지 설치", "Install packages"),
    "versions": ("버전 확인", "Check versions"),
    "deps": ("의존성 검사", "Check dependencies"),
    "unit": ("단위 테스트", "Run unit tests"),
    "cli": ("오프라인 계산", "Check offline calculation"),
    "gui": ("화면과 저장 테스트", "Test interface and storage"),
    "privacy": ("암호화와 자동 종료", "Test encryption and idle timeout"),
    "preview": ("소스 실행", "Run from source"),
    "pack_exe": ("EXE 빌드", "Build EXE"),
    "pack_msi": ("MSI 빌드", "Build MSI"),
    "repair": ("개발환경 구성을 다시 실행하세요. 기존 폴더에 문제가 있으면 새 폴더에서 시작하세요.",
               "Run “Set up environment” again. If the folder is damaged, start with a fresh copy."),
    "guide": ("수정한 소스와 docs/WINDOWS_BUILD.md의 같은 단계 명령을 확인하세요.",
              "Check the edited source and the corresponding command in docs/WINDOWS_BUILD.md."),
    "locked": ("같은 폴더에서 다른 작업이 진행 중입니다. 끝난 뒤 다시 시도하세요.",
               "Another task is using this folder. Wait for it to finish and try again."),
    "link": ("연결된 폴더는 사용할 수 없습니다. 새 로컬 폴더에서 시작하세요.",
             "Linked folders are not supported. Start in a new local folder."),
    "timeout": ("제한 시간을 넘겼습니다. {hint}", "The operation timed out. {hint}"),
    "exit": ("종료 코드 {code} · {hint}", "Exit code {code} · {hint}"),
    "cli_ok": ("윤달 합성 입력 · 외부 비교 끔 · 12대운 확인",
               "Sample leap month · External comparison off · 12 ten-year cycles verified"),
    "cli_error": ("오프라인 계산 결과를 확인할 수 없습니다. {hint}",
                  "Could not verify the offline calculation. {hint}"),
    "dist_hint": ("실행 중인 설치 파일을 닫고 여유 공간과 dist 폴더 쓰기 권한을 확인하세요.",
                  "Close any running installer. Check disk space and write access to dist."),
    "keep": ("폴더 전체를 함께 보관하세요.", "Keep the entire folder together."),
    "output_error": ("이번 빌드의 결과 파일을 확인할 수 없습니다. {hint}",
                     "Could not verify the output of this build. {hint}"),
    "network": ("인터넷 연결과 빌드용 패키지 목록을 확인하세요. 해시 검사를 유지하세요.",
                "Check the internet connection and package list. Keep hash verification enabled."),
    "empty": ("실행한 테스트가 없습니다. tests 폴더를 확인하세요.", "No tests ran. Check the tests folder."),
    "count": ("{count}건 실행", "Tests run · {count}"),
    "closed": ("만세력 창을 닫았습니다.", "Calendar window closed."),
}


def tr(key, **values):
    template = TEXT[key][0 if LANGUAGE == "ko" else 1]
    return template.format(**values)
