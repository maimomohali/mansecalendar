# Windows에서 모모의 만세력 소스판 실행하기

설치 파일을 만들거나 소스 실행과 테스트를 한 창에서 하려면 [빌드 관리자](../README.md#windows-설치-및-실행)를 사용하세요. 빌드 관리자가 준비하는 `.venv-build-31411`와 아래 소스 실행용 `.venv`는 별개의 환경입니다.

처음 한 번은 Python과 앱 전용 환경을 준비합니다. 그다음부터는 **`run_gui.bat`만 더블클릭**하세요. 이 안내는 GitHub의 Python 소스판을 대상으로 합니다.

## 1. Python 3.12 이상 준비하기

1. Windows에서 **시작 → 명령 프롬프트**를 열고 `py -3 --version`을 입력합니다. `py`가 없다면 `python --version`으로 확인하세요. 이미 Python 3.12 이상과 Tcl/Tk가 설치되어 있다면 사용 가능하지만, 해당 계열의 최신 보안 패치가 적용되어 있는지 확인하세요.
2. 준비되어 있지 않다면 [Python 공식 Windows 다운로드](https://www.python.org/downloads/windows/)에서 설치 방법 하나를 선택하세요. Windows 11 x64에서는 보안 업데이트가 적용된 Python 3.14.11 이상 최신 3.14 계열을 권합니다.
   - **Python install manager**를 설치했다면 새 명령 프롬프트에서 `py install 3.14`을 실행합니다.
   - **Windows installer (64-bit)** 를 이용한다면 현재 사용자용으로 `pip`, `tcl/tk and IDLE`, Python 실행기(`py`)를 포함해 설치하세요. 임베디드 패키지는 이 실습에 필요한 구성품이 빠져 있습니다.
3. 명령 프롬프트를 새로 열고 `py -3 -m tkinter` 또는 `python -m tkinter`를 실행합니다. 작은 Tk 창이 뜨면 닫으세요. [Python 공식 Windows 안내](https://docs.python.org/3/using/windows.html)

## 2. main의 소스 내려받기

[공식 저장소의 `main` 브랜치](https://github.com/maimomohali/mansecalendar/tree/main)에서 **Code → Download ZIP**을 선택하세요.

압축 파일을 마우스 오른쪽 버튼으로 눌러 **모두 추출**을 선택합니다. 본인만 사용하는 새 로컬 폴더를 권장합니다. 폴더 이름에 한글이나 공백이 있어도 됩니다. 동기화·공유 폴더는 피하고, 기존 설치나 기록이 있는 폴더 위에 풀지 마세요.

## 3. 환경 설치 후 실행하기

압축을 푼 폴더 안에서 `requirements.txt`, `mansecalendar` 폴더와 두 배치 파일을 찾으세요. 확장자가 보이지 않으면 파일 탐색기에서 **보기 → 표시 → 파일 확장명**을 켭니다.

1. **`install_python_env.bat`** 를 더블클릭합니다. 첫 설치에는 인터넷 연결이 필요할 수 있습니다. 이 폴더 안에 `.venv`를 만들고 필요한 세 패키지를 설치한 뒤 `pip check`로 의존성을 검사합니다. 마지막에 **Setup complete**가 나타나면 아무 키나 눌러 창을 닫으세요.
2. **`run_gui.bat`** 를 더블클릭합니다. 실행 중 명령 창이 함께 열릴 수 있습니다. 종료할 때는 만세력 창부터 닫으세요.
3. 홈에서 **새 명식 입력**을 누릅니다. 연습할 때는 예를 들어 양력 `20240101`, 시각 `1440`, 성별 여, 경도 `127`을 입력하세요. 이름을 비워 두고 KASI 비교를 끄면 저장이나 외부 비교 없이 계산을 확인할 수 있습니다.

이전 이름인 `install_windows.bat`도 같은 설치 과정을 실행합니다. 두 파일을 모두 실행할 필요는 없습니다. 두 배치 모두 관리자 권한, PowerShell 실행 정책 변경, 가상환경 수동 활성화가 필요하지 않습니다.

## 문제가 생겼을 때

| 증상 | 확인할 내용 |
| --- | --- |
| `Python 3.12 or newer` 안내 | 1단계에서 버전과 Tk 창을 확인합니다. |
| `Source files are missing` | ZIP을 전부 추출하고 같은 폴더에 `requirements.txt`와 앱 폴더가 있는지 확인합니다. |
| `Could not create or verify .venv` | 가상환경이 오래됐거나 폴더를 옮겼을 수 있습니다. 기존 폴더를 지우지 말고 새 폴더에 소스를 풀어 다시 설치합니다. |
| 패키지·해시·의존성 검사 실패 | 공식 브랜치에서 받은 파일인지 확인하고 인터넷 연결을 점검합니다. 검사 옵션을 빼거나 해시를 임의로 수정하지 마세요. |
| Windows 보안 경고 또는 차단 | 실행을 멈추고 출처를 확인합니다. 백신·보안 정책을 해제하거나 예외로 등록하지 마세요. |

## 소스를 수정할 때

연습용 사본의 `mansecalendar/gui.py`에서 `text="새 명식 입력"`을 `text="새 명식 연습"`으로 바꿔 UTF-8로 저장하고 앱을 닫았다가 `run_gui.bat`로 다시 여세요. 문구 변경에는 환경 재설치가 필요하지 않습니다.

실제 저장 기록이나 키 파일을 실습 폴더에 복사하지 마세요. 직접 저장한 명식은 소스 폴더 안의 `local_data`에 남습니다. 기존 평문 기록은 동의 전까지 읽기 전용이며 새 기록은 Windows 계정으로 암호화합니다. 폴더 전체를 다른 사람에게 보내지 마세요. [기록 보관과 백업 안내](../README.md#내-pc에-저장하고-다시-열기)

[환경 설치 배치](../install_python_env.bat)는 [버전과 SHA-256을 고정한 목록](../requirements.txt)을 사용합니다. 새로 받는 패키지의 해시를 확인하고 이미 설치한 동일 버전은 재사용합니다. [pip 공식 설치 검증 안내](https://pip.pypa.io/en/stable/topics/secure-installs/)
