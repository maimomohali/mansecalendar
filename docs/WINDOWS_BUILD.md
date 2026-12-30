# 소스를 고쳐 Windows 11 x64 설치 파일 만들기

[English · Build an MSI](../README.en.md#build-manager) · [Check and install](../README.en.md#check-and-install-your-msi) · [Mac 빌드와 설치 / Mac build and install](MACOS_BUILD.md)

Windows용 빌드 관리자는 MSI와 EXE를 만듭니다. Mac 앱은 macOS에서 별도 스크립트로 만드세요. Windows 자동 검사의 실행 환경과 실제 Windows 10·11 기기 검증은 [검증 범위](VALIDATION.md#desktop)에서 구분합니다.

v0.5.2 소스에서 홈 화면 문구를 바꾸고, 변경한 앱을 설치할 수 있는 `MomoManseCalendar-Setup-0.5.2.msi` 한 개를 만듭니다. GitHub에서는 빌드된 설치 파일을 제공하지 않습니다. 소스판만 실행하려면 [Python 환경 안내](PYTHON_SETUP.md)와 [`install_python_env.bat`](../install_python_env.bat)을 사용하세요.

이 문서는 내 PC에서 MSI를 직접 만드는 절차입니다. [Microsoft Store판 MSIX 빌드 안내](STORE_BUILD.md)는 별도로 제공합니다.

## 화면에서 시작하기

처음에는 [빌드 관리자 사용법](../README.md#windows-설치-및-실행)을 따라 해 보세요. 압축을 푼 폴더에서 [`Build_Manager.bat`](../Build_Manager.bat)을 더블클릭하고 **한 번에 MSI 만들기**를 누르면 됩니다. 설치 대상은 Windows 11 x64입니다. **결과 폴더 열기**로 `dist` 폴더를 확인하세요.

빌드 관리자와 시작 안내는 Windows 사용자 표시 언어가 한국어일 때 한국어로, 나머지 경우에는 영어로 표시됩니다. 영어 화면에서는 **Build MSI in one step → Open output folder**를 사용하세요. [영어판 화면과 사용법](../README.en.md#build-manager)도 볼 수 있습니다. 언어와 관계없이 빌드하는 앱과 테스트 중 열리는 만세력 창은 한국어입니다.

빌드 관리자는 호환되는 Python을 찾지 못하면 사용자의 동의를 받아 [공식 CPython ZIP](https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.zip)을 내려받습니다. [공식 릴리스 매니페스트](https://www.python.org/ftp/python/3.14.11/windows-3.14.11.json)의 Windows x64 SHA-256을 확인한 뒤 이 프로젝트의 `.venv-runtime-31411`에만 풉니다. 다른 라이브러리는 `.venv-build-31411`에 설치합니다. 실행 파일을 만들 때 PyInstaller가 Python과 필요한 자료를 모으고, MSI를 만들 때 python-msilib가 그 결과에 설치 및 바로가기 정보를 더합니다.

| 멈춘 단계 | 해결 방법 |
|---|---|
| 창이 열리기 전 | 전체 압축을 풀었는지 확인하세요. 다운로드가 제한되면 아래의 공식 Python을 직접 설치하세요. 보안 정책은 바꾸지 마세요. |
| 환경 준비·패키지 설치 | 인터넷 연결과 폴더 쓰기 권한을 확인한 뒤 **개발환경 구성**을 다시 누르세요. 폴더를 옮겼거나 버전이 맞지 않으면 짧은 경로에 새로 복제하세요. |
| 테스트 | 아래 2절에서 해당 명령을 따로 실행해 수정한 코드를 확인하세요. 개인정보나 키가 포함된 출력은 공개하지 마세요. |
| EXE·MSI 빌드 | 이전 설치 프로그램 창을 닫고 디스크 여유 공간을 확인하세요. 실패 후에는 예전 파일을 새 결과로 사용하지 마세요. |

v0.5.2에서는 `.venv-runtime-31411`과 `.venv-build-31411`로 새 환경을 준비합니다. 이전 버전의 `.venv-runtime` 및 `.venv-build` 폴더는 자동 삭제하거나 덮어쓰지 않습니다. 이전에 직접 만든 `.venv`를 재사용하는 경우 반드시 해당 Python 버전을 확인하세요.

## 명령 프롬프트로 직접 빌드하기

빌드 관리자에서 이미 **개발환경 구성**에 성공했다면 새 명령 프롬프트에서 `.venv-build-31411\Scripts\activate.bat`을 실행하고 2절부터 시작하세요. 직접 별도 환경을 만드는 경우에만 1절의 `.venv`를 사용하세요.

## 1. 연습용 소스와 Python 준비하기

1. 실제 명식이나 인증키가 없는 별도의 Windows 11 x64 환경에서 연습하세요. 설치 전 상태로 되돌릴 수 있는 가상 머신을 권합니다. [공식 저장소 `main`](https://github.com/maimomohali/mansecalendar/tree/main)에서 **Code → Download ZIP**을 선택하고 새 폴더에 풉니다. [버전 정보](../mansecalendar/__init__.py)에서 `0.5.2`를 확인하세요.
2. [공식 Python 3.14.11](https://www.python.org/downloads/release/python-31411/)에서 **Windows installer (64-bit)** 를 받아 설치합니다. `pip`, `tcl/tk and IDLE`, Python 실행기(`py`)를 포함하세요. 소스를 실행할 때보다 설치 파일을 만들 때 Python 버전 조건이 더 엄격합니다.
3. 파일 탐색기에서 `requirements-windows-build.txt`와 `mansecalendar`가 함께 보이는 소스 폴더를 엽니다. 주소 표시줄에 `cmd`를 입력하고 Enter를 누릅니다. 아래 명령은 모두 이 **명령 프롬프트**에서 한 줄씩 실행하세요. 오류가 나면 다음 단계로 넘어가지 마세요.

```bat
py -3.14 -m venv .venv
.venv\Scripts\activate.bat
python -c "import sys, tkinter; print(sys.version, 'Tk', tkinter.TkVersion, 'venv', sys.prefix != sys.base_prefix)"
```

출력에서 `3.14.11`, `64 bit (AMD64)`, Tk 9.0과 `venv True`를 확인합니다. 명령 창을 다시 열었다면 같은 폴더에서 활성화 명령만 다시 실행하세요.

```bat
python -m pip install --require-hashes --only-binary=:all: -r requirements-windows-build.txt
python -m pip check
```

[버전과 SHA-256을 고정한 목록](../requirements-windows-build.txt)에 실행용과 빌드용 패키지가 모두 들어 있습니다. 내려받을 때 인터넷 연결이 필요합니다. 해시가 다르거나 맞는 패키지가 없다면 검사 옵션을 지우지 말고 소스 버전과 Python 종류부터 확인하세요.

## 2. 홈 화면을 직접 바꿔 보기

```bat
python -m mansecalendar --gui
```

홈의 **새 명식 입력** 버튼을 확인하고 창을 닫습니다. [mansecalendar/gui.py](../mansecalendar/gui.py)의 `build_home`에서 `text="새 명식 입력"`을 `text="새 명식 연습"`으로 바꿔 UTF-8로 저장하세요. 같은 명령을 다시 실행하면 곧바로 바뀐 문구를 볼 수 있습니다. 창을 닫은 뒤 아래 검사를 진행하세요.

```bat
python -m unittest discover -s tests -v
python -m mansecalendar --calendar lunar --date 20230201 --leap --time 1440 --sex female --longitude 127 --verify off
python -m tests.gui_smoke
python -m tests.privacy_audit
python -m tests.windows_privacy_flow
```

두 번째 명령은 가상의 윤달 입력입니다. JSON에 `schema_version`이 `1.0`, `kasi_verification.status`가 `not_requested`로 표시되는지 확인하세요. GUI 검사는 임시 DB와 모의 인증키로 Tk 창을 열고 닫습니다. 개인정보 검사는 명식 처리 중의 파일 접근과 통신 여부를 점검합니다. [검증 항목](VALIDATION.md)도 참고하세요.

## 3. EXE 또는 MSI 만들기

**실행 폴더만 만들려면** `python -m scripts.windows_build --exe`를 실행합니다. `dist\MomoManseCalendar\MomoManseCalendar.exe`를 같은 폴더의 `_internal`과 함께 사용하세요. 기존 폴더는 그대로 두고 새 폴더 이름에 번호를 붙입니다.

**설치 파일 한 개를 만들려면** 아래 명령을 사용하세요. 이 명령은 필요한 EXE를 자체적으로 생성합니다. 명령줄에서는 GUI의 테스트와 교체 확인을 자동으로 실행하지 않습니다.

다시 빌드하면 `dist`의 같은 이름 파일이 교체됩니다. 이전 결과를 보관하려면 먼저 별도 폴더에 복사하세요.

```bat
python -m scripts.windows_build
```

빌드가 끝나면 명령 프롬프트에 새 파일의 SHA-256 확인값이 표시됩니다. `dist\MomoManseCalendar-Setup-0.5.2.msi` 한 개로 설치할 수 있습니다. 설치할 PC에는 Python이나 빌드 도구가 필요하지 않습니다.

| 살펴볼 파일 | 하는 일 |
| --- | --- |
| [scripts/windows_gui.py](../scripts/windows_gui.py) | 바탕화면에서 실행한 앱이 명령줄 입력 없이 홈 화면을 엽니다. |
| [scripts/windows_build.py](../scripts/windows_build.py) | Pillow 13.0.0으로 [첫 화면의 동자](../mansecalendar/momo.png)를 아이콘 크기에 맞춥니다. PyInstaller 6.22.3의 `onedir` 방식으로 실행 파일, Python, Tk, 지명·시간대 자료를 임시 폴더에 묶고 필요한 파일이 있는지 검사합니다. |
| [scripts/windows_msi.py](../scripts/windows_msi.py) | python-msilib 0.7.4로 Windows Installer 패키지를 구성합니다. 앱 파일과 바탕화면·시작 메뉴 바로가기를 등록합니다. |

## 4. 바뀐 설치판 확인하기

설치 전에 [파일 확인과 보안 경고](../README.md#파일-확인과-보안-경고)를 읽고 직접 만든 파일을 검사하세요. 경고나 차단이 없다면 실제 앱을 쓰는 계정과 분리한 깨끗한 테스트 환경에서 MSI를 설치합니다. 바탕화면의 **모모의 만세력**을 더블클릭해 **새 명식 연습**이 보이는지 확인하세요. 소스를 다시 고쳐도 이미 설치한 앱은 바뀌지 않습니다.

- 같은 버전의 MSI를 다시 만들어 기존 설치판 위에 실행하면 Windows Installer가 같은 제품으로 인식해 수정한 파일을 반영하지 않을 수 있습니다. 새 실습은 깨끗한 가상 머신 상태에서 시작하세요. [Windows Installer의 제품 코드와 패키지 코드](https://learn.microsoft.com/en-us/windows/win32/msi/package-codes)
- 소스판은 소스 폴더, MSI는 실행 파일이 있는 폴더 아래의 `local_data`에 저장합니다. v0.5.1에서 새 명식은 현재 Windows 사용자 계정의 DPAPI로 암호화합니다. 같은 계정으로 앱을 다시 열어 합성 기록을 확인하세요. MSI를 제거해도 기록은 남습니다.
- 이전 버전 호환성은 [기존 기록 암호화](../README.md#기존-기록-암호화) 절차를 따릅니다. 임시 폴더에 생성한 합성 평문 기록으로 읽기 전용 조회, 변환 취소, 동의 후 전체 변환, 손상 시 전체 취소를 구분해 확인하세요.
- 실습에는 합성 입력만 쓰고 KASI 비교를 꺼 두세요. 실제 기록과 인증키는 실습 폴더에 복사하지 마세요. [설치·제거 자동 검사](../tests/windows_install.ps1)는 일회용 GitHub 호스팅 Windows 환경 전용입니다.
- 이 빌드에는 게시자 코드 서명이 없습니다. 코드를 수정하면 파일 내용이 달라지고, 같은 소스로도 MSI 패키지 식별자 등 생성 정보가 달라져 SHA-256이 달라질 수 있습니다. 빌드 직후의 SHA-256은 그 파일을 다른 곳에 복사했을 때 내용이 유지됐는지 비교하는 데 사용하세요. 게시자 신원이나 안전성을 보증하지 않습니다. 경고를 무시하거나 보호 기능을 끄지 마세요.
- 수정한 소스를 공유할 때는 변경 사항을 밝히고 [LICENSE](../LICENSE), [NOTICE.md](../NOTICE.md), [Windows 배포 고지](WINDOWS_NOTICES.md), [구성품별 고지](../licenses/)를 유지하세요. 바꾼 코드와 추가한 자료의 재배포 조건도 확인하고 DB·백업·키·가상환경을 제외하세요.
