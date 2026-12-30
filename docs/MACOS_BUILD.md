# macOS 빌드와 설치 · Build and install on macOS

[한국어](#korean) · [English](#english) · [Windows MSI](WINDOWS_BUILD.md) · [Windows MSIX](STORE_BUILD.md) · [검증 범위 / Validation](VALIDATION.md#desktop)

<a id="korean"></a>
## 내 Mac에서 앱 만들기

[처음부터 따라 하기](../README.md#mac에서-빌드하고-설치하기)에서 소스 다운로드와 터미널 사용법을 볼 수 있습니다. 앱을 만들 때만 [공식 CPython 3.14.11 macOS installer](https://www.python.org/downloads/release/python-31411/)와 [Xcode 명령줄 도구](https://developer.apple.com/documentation/xcode/installing-the-command-line-tools)가 필요합니다. 기본 설치 경로의 일반 Python을 사용하세요. 빌드 시 필요한 패키지는 스크립트가 준비합니다.

1. [공식 main](https://github.com/maimomohali/mansecalendar/tree/main)을 새 로컬 폴더에 받으세요. **소스판을 직접 실행하면 같은 Mac 계정의 설치판과 명식 저장 위치를 공유합니다.** 개인 기록과 분리하여 실습하려면 개인 자료와 인증키가 없는 별도 테스트 계정을 사용하세요.
2. 터미널에서 소스 최상위 폴더로 이동하세요. 경로에 공백이 있을 때는 `cd`와 공백 하나를 입력한 다음 Finder에서 폴더를 끌어다 놓고 Return을 누르세요. 아래 두 명령으로 운영체제와 CPU를 확인합니다.

   ```bash
   sw_vers
   uname -m
   ```

   macOS 27은 Apple Silicon(`arm64`)이 우선 대상입니다. 26에서는 Apple Silicon(`arm64`)과 Intel(`x86_64`)을 대상으로 합니다. Apple Silicon에서 `x86_64`가 나오면 기본 ARM 터미널 환경인지 확인하세요. 빌드 결과는 CPU별로 다릅니다.

3. 기존에 직접 만든 같은 이름의 DMG를 보관하려면 먼저 다른 폴더에 복사하세요. 성공하면 같은 이름의 결과를 교체합니다. 아래 명령은 인터넷에서 [고정 패키지](../packaging/macos/requirements.txt)를 받아 해시를 검사하고, `.venv-macos`에 설치한 뒤 [앱과 디스크 이미지](../packaging/macos/build.py)를 만듭니다. 검사 중 뜨는 앱 창은 자동으로 닫힙니다.

   ```bash
   bash packaging/macos/build.command
   ```

4. 성공 메시지와 SHA-256을 확인한 뒤 `dist`에서 해당 DMG를 더블클릭하세요. Apple Silicon용은 `MomoManseCalendar-0.5.2-macOS-arm64.dmg`, Intel용은 `MomoManseCalendar-0.5.2-macOS-x86_64.dmg`입니다. **MomoManseCalendar.app**을 **응용 프로그램**으로 끌어 복사하고 디스크 이미지를 추출하세요. Finder의 **응용 프로그램**에서 앱을 더블클릭하면 별도 Python 없이 실행합니다.
5. **새 명식 입력**에서 이름을 비우고 음력 `20230201`, 윤달, 시각 `1440`, 여성, 경도 직접 입력 `127`, 위도 미입력, KASI 비교 해제로 계산합니다. 양력 환산일 `2023-03-22`, 시주·일주·월주·연주, 첫 대운을 같은 버전의 소스판 또는 Windows와 비교하세요.

**보안 경고가 뜨면 중지하세요.** 앱은 임시 서명(ad hoc)만 사용합니다. Apple Developer ID 서명·공증과 Mac App Store 공개는 하지 않습니다. [Gatekeeper](https://support.apple.com/ko-kr/102445)가 다운로드한 파일을 차단할 수 있습니다. 경고를 우회하거나 보호 설정을 해제하지 마세요. SHA-256은 같은 파일의 복사 전후 비교용입니다. 게시자 신원이나 파일 안전성을 보증하지 않습니다. GitHub Actions는 임시 Mac에서 시험하고 앱이나 DMG를 업로드하지 않습니다. [구성품별 고지](../NOTICE.md)를 확인하세요.

<a id="source-ko"></a>
### 소스판과 검증 명령

앱을 만들지 않고 실행하려면 아래 두 줄을 쓰세요. `--prepare`는 빌드 환경만 준비합니다. 개발자가 바꾼 코드는 소스판을 다시 열면 반영됩니다. 설치판에 반영하려면 다시 빌드해야 합니다.

```bash
bash packaging/macos/build.command --prepare
.venv-macos/bin/python -m mansecalendar --gui
```

창을 닫고 다음 명령으로 검사하세요. 단위·GUI 검사는 합성 자료와 별도 임시 키체인을 사용합니다. 설치판은 GUI 전용입니다. [CLI](CLI.md)는 Mac에서 기본적으로 KASI 비교를 끕니다.

```bash
.venv-macos/bin/python -m pip check
.venv-macos/bin/python -m unittest discover -s tests -v
.venv-macos/bin/python -m mansecalendar --calendar lunar --date 20230201 --leap --time 1440 --sex female --longitude 127 --verify off
.venv-macos/bin/python -m tests.gui_smoke
```

<a id="records-ko"></a>
### 기록과 업데이트

- **만세력 저장 → 저장하기**로 첫 저장을 확인합니다. 앱과 Mac 소스판이 `~/Library/Application Support/MomoManseCalendar/local_data/saju_records.sqlite3`를 공유합니다. Finder에서 **Shift + Command + G**로 폴더 경로를 열 수 있습니다.
- 키는 현재 사용자의 기본 파일 키체인에 보관합니다. 앱은 iCloud 동기화를 요청하지 않습니다. 재빌드하거나 소스판과 설치판을 오갈 때 macOS가 접근 권한을 다시 물을 수 있습니다. 요청한 앱을 확인하고 신뢰할 수 없다면 거절하세요. 암호화에 실패하면 저장하지 않습니다.
- 업데이트 전에는 앱을 모두 닫고 `local_data` 폴더 전체를 비공개 저장소에 복사하세요. Mac이나 계정이 바뀌면 백업을 복구하지 못할 수 있습니다. 원래 키가 없으면 복구할 수 없습니다. [Apple의 파일 키체인 복구 제약](https://developer.apple.com/documentation/technotes/tn3137-on-mac-keychains)도 확인하세요. Windows DB와 교환할 수 없습니다.
- 새 소스로 다시 빌드하고 **응용 프로그램**의 앱을 교체하세요. 제거하려면 앱을 닫은 뒤 [응용 프로그램에서 휴지통으로 이동](https://support.apple.com/guide/mac-help/install-and-uninstall-other-apps-mh35835/mac)합니다. 앱만 지워도 DB와 키체인 항목은 남습니다. 기록 삭제는 제거 전에 저장 목록에서 한 건씩 확인하세요. 백업이나 동기화 사본은 별도로 관리하세요.

환경 준비나 빌드가 실패하면 Python 버전, 기기 종류, 네트워크, 빈 공간과 쓰기 권한을 확인하세요. `.venv-macos`가 다른 프로젝트의 폴더라면 새 폴더에 소스를 받으세요. 해시 확인을 끄거나 `dist`에 남은 예전 파일을 새 결과로 사용하지 마세요. 기록 오류가 나면 로그인 계정과 키체인 접근을 확인하고 원본을 덮어쓰거나 초기화하지 마세요.

<a id="english"></a>
## Build the app on your Mac

Follow the [beginner instructions](../README.en.md#build-and-install-on-a-mac) for downloading and opening the source. Developers need the standard [CPython 3.14.11 macOS installer](https://www.python.org/downloads/release/python-31411/) from python.org at its default location and [Command Line Tools for Xcode](https://developer.apple.com/documentation/xcode/installing-the-command-line-tools). The build script installs the Python packages.

1. Get [main](https://github.com/maimomohali/mansecalendar/tree/main) in a fresh local folder. **Running the source GUI under the same Mac account shares the installed app’s records.** To practice separately, use a test account without personal data or keys.
2. In Terminal, enter `cd` followed by one space, drag the source folder into Terminal and press Return. This handles paths with spaces. Check the OS and CPU.

   ```bash
   sw_vers
   uname -m
   ```

   The primary target is macOS 27 on Apple silicon (`arm64`). macOS 26 targets Apple silicon (`arm64`) and Intel (`x86_64`). If an Apple silicon Mac reports `x86_64`, check that Terminal is running natively. Each build targets one CPU.

3. A successful build replaces the previous DMG with the same name. Copy any prior build you want to keep elsewhere first. The script needs internet access to download and verify [pinned packages](../packaging/macos/requirements.txt) in `.venv-macos`. It then [builds and checks the app and disk image](../packaging/macos/build.py). Let the test window close automatically.

   ```bash
   bash packaging/macos/build.command
   ```

4. Check the success message and SHA-256. In `dist`, open `MomoManseCalendar-0.5.2-macOS-arm64.dmg` on Apple silicon or `MomoManseCalendar-0.5.2-macOS-x86_64.dmg` on Intel. Drag **MomoManseCalendar.app** into **Applications**. Eject the disk image. Double-click the app in Finder’s **Applications** folder. You can run it without a separate Python installation.
5. Select **새 명식 입력** (New chart). Leave the name blank. Choose the lunar date `20230201`, leap month, time `1440`, female and longitude `127`. Leave latitude empty and KASI comparison off. Verify the Gregorian date is `2023-03-22`. Compare the four pillars and first ten-year cycle with the same version on Windows or from source.

**Stop on security warnings.** The app uses ad hoc signing only. It has no Apple Developer ID signature, notarization or Mac App Store listing. [Gatekeeper](https://support.apple.com/en-us/102445) can block downloaded files. Do not bypass a warning or disable protection. SHA-256 lets you compare a copy with its original. It cannot verify identity or safety. GitHub Actions tests on temporary Macs and does not upload the app or DMG. Review the [component notices](../NOTICE.md).

<a id="source-en"></a>
### Run from source and test

To prepare the environment without packaging and open the GUI, run the two lines below. Restarting the source app picks up edits. Rebuild to apply them to the installed app.

```bash
bash packaging/macos/build.command --prepare
.venv-macos/bin/python -m mansecalendar --gui
```

Close the window, then run these commands. Unit and GUI tests use synthetic inputs and a temporary Keychain. The installed app is graphical. The [source CLI](../README.en.md#command-line) defaults to KASI comparison off on Mac.

```bash
.venv-macos/bin/python -m pip check
.venv-macos/bin/python -m unittest discover -s tests -v
.venv-macos/bin/python -m mansecalendar --calendar lunar --date 20230201 --leap --time 1440 --sex female --longitude 127 --verify off
.venv-macos/bin/python -m tests.gui_smoke
```

<a id="records-en"></a>
### Records and updates

- Confirm the first save with **만세력 저장 → 저장하기** (Save chart → Save). The app and Mac source GUI share `~/Library/Application Support/MomoManseCalendar/local_data/saju_records.sqlite3`. Press **Shift + Command + G** in Finder to open a folder by path.
- The key lives in the user’s default file-based Keychain. The app does not request iCloud sync. macOS may request access again after rebuilding or switching between source and packaged apps. Verify the requester. Deny untrusted requests. If encryption fails, saving stops.
- Before upgrading, close all instances and copy the whole `local_data` folder to protected private storage. Recovery requires the original key. Changing Macs or accounts or losing the key can leave a backup unreadable. See [Apple’s file-based Keychain backup limits](https://developer.apple.com/documentation/technotes/tn3137-on-mac-keychains). Windows databases are incompatible.
- Rebuild from the updated source and replace the app in **Applications**. To uninstall, quit and [move the app to the Trash](https://support.apple.com/guide/mac-help/install-and-uninstall-other-apps-mh35835/mac). Removing the app leaves the database and Keychain item in place. If you want to delete records, confirm them individually in the app before removing it. Manage any backups or synced copies separately.

If setup or packaging fails, check your Python version, CPU, network access, free space and write permissions. Use a fresh source folder if another project already owns `.venv-macos`. Keep hash checking enabled. A previous build may remain in `dist`. If records fail to open, check the account and Keychain access. Preserve the original database.
