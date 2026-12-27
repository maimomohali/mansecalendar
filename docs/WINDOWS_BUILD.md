# 소스를 고쳐 Windows 11 x64 설치 파일 만들기

v0.5.0 소스에서 홈 화면 문구를 바꾸고, 변경한 앱을 설치할 수 있는 `MomoManseCalendar-Setup-0.5.0.msi` 한 개를 만듭니다. 앱을 사용하기만 한다면 [공식 설치 파일](../README.md#windows-설치-및-실행)을 받으세요.

## 1. 연습용 소스와 Python 준비하기

1. 실제 명식이나 인증키가 없는 별도의 Windows 11 x64 환경에서 연습하세요. 설치 전 상태로 되돌릴 수 있는 가상 머신을 권합니다. [GitHub의 v0.5.0 릴리스](https://github.com/maimomohali/mansecalendar/releases/tag/v0.5.0)에서 **Source code (zip)** 을 받아 새 폴더에 풉니다. 다른 버전을 실습할 때는 해당 버전의 빌드 안내를 따르세요.
2. [공식 Python 3.13.17](https://www.python.org/downloads/release/python-31317/)에서 **Windows installer (64-bit)** 를 받아 설치합니다. `pip`, `tcl/tk and IDLE`, Python 실행기(`py`)를 포함하세요. 소스를 실행할 때보다 설치 파일을 만들 때 Python 버전 조건이 더 엄격합니다.
3. 파일 탐색기에서 `requirements-windows-build.txt`와 `mansecalendar`가 함께 보이는 소스 폴더를 엽니다. 주소 표시줄에 `cmd`를 입력하고 Enter를 누릅니다. 아래 명령은 모두 이 **명령 프롬프트**에서 한 줄씩 실행하세요. 오류가 나면 다음 단계로 넘어가지 마세요.

```bat
py -3.13 -m venv .venv
.venv\Scripts\activate.bat
python -c "import sys, tkinter; print(sys.version, 'Tk', tkinter.TkVersion, 'venv', sys.prefix != sys.base_prefix)"
```

출력에서 `3.13.17`, `64 bit (AMD64)`, Tk 버전과 `venv True`를 확인합니다. 명령 창을 다시 열었다면 같은 폴더에서 활성화 명령만 다시 실행하세요.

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
```

두 번째 명령은 가상의 윤달 입력입니다. JSON에 `schema_version`이 `1.0`, `kasi_verification.status`가 `not_requested`로 표시되는지 확인하세요. 마지막 검사는 임시 DB와 모의 인증키를 사용해 실제 Tk 창을 자동으로 열고 닫습니다. [검증 항목](VALIDATION.md)도 참고하세요.

## 3. MSI 만들기

다시 빌드하면 `dist`의 같은 이름 파일이 교체됩니다. 이전 결과를 보관하려면 먼저 별도 폴더에 복사하세요.

```bat
python -m scripts.windows_build
```

빌드가 끝나면 명령 프롬프트에 새 파일의 SHA-256 확인값이 표시됩니다. `dist\MomoManseCalendar-Setup-0.5.0.msi` 한 개로 설치할 수 있습니다. 설치할 PC에는 Python이나 빌드 도구가 필요하지 않습니다.

| 살펴볼 파일 | 하는 일 |
| --- | --- |
| [scripts/windows_gui.py](../scripts/windows_gui.py) | 바탕화면에서 실행한 앱이 명령줄 입력 없이 홈 화면을 엽니다. |
| [scripts/windows_build.py](../scripts/windows_build.py) | Pillow 13.0.0으로 [첫 화면의 동자](../mansecalendar/momo.png)를 아이콘 크기에 맞춥니다. PyInstaller 6.22.3의 `onedir` 방식으로 실행 파일, Python, Tk, 지명·시간대 자료를 임시 폴더에 묶고 필요한 파일이 있는지 검사합니다. |
| [scripts/windows_msi.py](../scripts/windows_msi.py) | python-msilib 0.7.4로 Windows Installer 패키지를 구성합니다. 앱 파일과 바탕화면·시작 메뉴 바로가기를 등록합니다. |

## 4. 바뀐 설치판 확인하기

실제 앱을 쓰는 계정과 분리한 깨끗한 테스트 환경에서 MSI를 설치합니다. 바탕화면의 **모모의 만세력**을 더블클릭해 **새 명식 연습**이 보이는지 확인하세요. 소스를 다시 고쳐도 이미 설치한 앱은 바뀌지 않습니다.

- 같은 버전의 MSI를 다시 만들어 기존 설치판 위에 실행하면 Windows Installer가 같은 제품으로 인식해 수정한 파일을 반영하지 않을 수 있습니다. 새 실습은 깨끗한 가상 머신 상태에서 시작하세요. [Windows Installer의 제품 코드와 패키지 코드](https://learn.microsoft.com/en-us/windows/win32/msi/package-codes)
- 소스판은 소스 폴더, 설치판은 실행 파일이 있는 폴더의 `local_data`에 직접 저장한 명식을 평문으로 보관합니다. 제거해도 기록이 남습니다. 실습에는 합성 입력만 쓰고 KASI 비교를 꺼 두세요. 실제 기록과 인증키를 실습 폴더에 복사하지 마세요. [설치·제거 자동 검사](../tests/windows_install.ps1)는 일회용 GitHub 호스팅 Windows 환경 전용입니다.
- 이 빌드에는 게시자 코드 서명이 없습니다. 코드를 수정하면 파일 내용이 달라지고, 같은 소스로도 MSI 패키지 식별자 등 생성 정보가 달라져 SHA-256이 달라질 수 있습니다. 공식 확인값은 같은 릴리스에서 내려받은 **공식 MSI**와 대조하세요. 경고 또는 차단이 발생하면 [보안 안내](../README.md#파일-확인과-보안-경고)를 따르세요.
- 수정본을 공유할 때는 공식 릴리스와 구분하고 [LICENSE](../LICENSE), [NOTICE.md](../NOTICE.md), [Windows 배포 고지](WINDOWS_NOTICES.md), [구성품별 고지](../licenses/)를 유지하세요. 바꾼 코드와 추가한 자료의 재배포 조건도 확인하고 DB·백업·키·가상환경을 제외하세요.
