[한국어](README.md) · English

# 모모의 만세력 (Momo’s Korean Four Pillars Calendar)

**Windows 11 x64 · macOS · v0.5.2 · Free**

[Build and install on Windows](#get-the-source) · [Build and install on a Mac](#build-and-install-on-a-mac) · [Validation scope](docs/VALIDATION.md#desktop)

Both platforms use the same engine and Korean time-zone data. Locally built installers include Python. Windows 10 installation and operation require separate verification.

v0.5.2 updates the bundled Windows runtime to security-patched CPython 3.14.11 x64 without changing the calculation rules or Windows chart database format. Build Manager prepares a new isolated environment and preserves the previous one.

See the [version history](Versionhistory.md) for major changes, upgrade notes and links to the commits behind each version.

Momo’s calendar calculates the Four Pillars (사주팔자) and ten-year cycles (대운) for births in Korea. Open a saved chart to explore its annual and solar-term periods. **The day pillar changes at 23:00 apparent solar time, and the hour pillar is also determined from the corrected time.** It provides calculations and tables only, with no readings, consultations, bookings, payments or email services.

**Example: a birth in Seoul on January 1, 2026.** The app uses 127°E as Seoul’s administrative representative longitude, 8° west of the Korean Standard Time (KST) meridian of 135°E. This subtracts 32 minutes from clock time. Including that evening’s equation of time (about −3 minutes 37 seconds), apparent solar time is about 35 minutes 37 seconds behind KST. The **Hai (亥) to Zi (子) hour boundary is 23:00 apparent solar time, or approximately 23:35:37 KST**.

| Birth time on the clock (KST) | Apparent solar time (approx.) | Hour pillar | Day pillar |
|---|---|---|---|
| 2026-01-01 23:00 | 22:24:24 | 丁亥 (정해) · Hai hour | 乙亥 (을해) · Jan 1 |
| 2026-01-01 23:35 | 22:59:23 | 丁亥 (정해) · Hai hour | 乙亥 (을해) · Jan 1 |
| 2026-01-01 23:36 | 23:00:23 | 戊子 (무자) · Zi hour | 丙子 (병자) · Jan 2 |

Enter **the actual local clock time at birth** without applying your own correction. The boundary varies with the date and birth longitude; this example is not a fixed cutoff for Seoul. Other traditions may give different results.

**Build Manager supports English and Korean.** The calendar app and CLI messages are in Korean. This guide pairs Korean app labels with English instructions. The Mac build guide is bilingual. Several detailed Windows guides are in Korean.

[Calculate a chart](#calculate-a-chart) · [Read the tables](#read-the-tables) · [Saved records](#save-find-and-delete-charts) · [KASI](#optional-kasi-comparison) · [CLI](#command-line) · [Calculation rules](#calculation-rules-and-limits)

## Choose how to use the app

| Goal | Where to start |
|---|---|
| Install on Windows in South Korea | [Microsoft Store](https://apps.microsoft.com/detail/9PBRNSV54F3S) |
| Run or edit the Python source | [Windows](#run-the-python-source) · [Mac](docs/MACOS_BUILD.md#source-en) |
| Build an app and DMG on a Mac | [Set up the Mac](#build-and-install-on-a-mac) → `bash packaging/macos/build.command` → open the DMG and copy the app to **Applications** |
| Run tests, build an EXE folder or make a single MSI installer on Windows | [Open Build Manager](#build-manager) |

The **Microsoft Store listing** is available in South Korea. The first release (MSIX 1.0.0.0) predates the navy and gold tip described below. The tip is intended for update 1.0.1.0. Open the link above or search the Store for **모모의 만세력**, select **설치** (Install), then open the app from Start. You do not need Python or developer tools on the target PC.

**GitHub provides source files, build scripts and instructions.** There are no official EXE, MSI, MSIX, Mac app or DMG releases on GitHub. GitHub Actions tests Mac builds on the runner without uploading the binaries. The previous v0.5.0 MSI was removed from GitHub. Existing installations and saved charts remain on your PC.

Already using an earlier Windows version? Read [Protect older records](#protect-older-records) before upgrading. Version 0.5.1 encrypts new charts using your Windows account. Older plaintext records remain read-only until you approve conversion.

## Platforms and source layout

| Platform and target | Features and local protection | Build, install and distribution |
|---|---|---|
| Windows 11 x64 | GUI, source CLI and saved charts with [DPAPI](https://learn.microsoft.com/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) | Source → [Build Manager](Build_Manager.bat) → [local MSI](#check-and-install-your-msi). Separate [MSIX build](docs/STORE_BUILD.md) → Microsoft Store review and publication |
| macOS 27 on Apple silicon, 26 on Apple silicon or Intel | Shared calculations and chart management, [Keychain](https://developer.apple.com/documentation/technotes/tn3137-on-mac-keychains) and per-record authentication | Source → [local Mac build](packaging/macos/build.command) → DMG → copy .app into Applications → launch in Finder. No Mac App Store submission or public binaries |
| Android · on hold, OS versions undecided | Planned checks against the same rules and source data with synthetic examples. [Android Keystore](https://developer.android.com/privacy-and-security/keystore) is planned | Separate source → [APK for device testing, AAB for Google Play](https://developer.android.com/build/building-cmdline) planned. Android code, builds and packages are outside this public repository |

```text
mansecalendar/
  engine.py  classification.py  periods.py
  places.py  places.csv.gz  verification.py
  gui.py  __main__.py  records.py  idle.py
  windows_protection.py
  macos/
    paths.py  ui.py  keychain.py  protection.py
Build_Manager.bat
scripts/
  windows_build.py  windows_msi.py  store_build.py
packaging/macos/
  build.command  build.py  launcher.py  requirements.txt
tests/
.github/workflows/
  test.yml  windows-msi.yml  macos.yml
```

Windows and macOS share the [calculation engine](mansecalendar/engine.py), place and time-zone data, [KASI comparison](mansecalendar/verification.py) and [record checks](mansecalendar/records.py) in one repository. Each OS handles its own encryption and storage. Records never migrate automatically. **Keep real charts, databases, backups, API keys and signing keys out of source, tests, logs and packages.** Read the [project guidelines](AGENTS.md) and use synthetic examples.

**The planned release process** starts by selecting a candidate version and commit for shared calculation, security or feature changes. Test all supported platforms, review security and privacy, then verify package identity, version, signing and hashes. Check pending reviews and duplicates before submitting approved Windows MSIX and Android AAB builds to their respective stores and tracking review and publication notifications. The repository’s current [automated checks](.github/workflows/) have no store API integration for automatic submission, publication or notifications.

## Build and install on a Mac

1. Choose **Apple menu → About This Mac**. The primary target is macOS 27 on Apple silicon (`arm64`). The macOS 26 targets are Apple silicon and Intel (`x86_64`). Build on a matching Mac.
2. On the build Mac, install the [official Python 3.14.11 macOS installer](https://www.python.org/downloads/release/python-31411/) once with its default settings. If you have neither Xcode nor its Command Line Tools, run [`xcode-select --install`](https://developer.apple.com/documentation/xcode/installing-the-command-line-tools) in Terminal and complete the installation.
3. On [GitHub main](https://github.com/maimomohali/mansecalendar/tree/main), choose **Code → Download ZIP** and double-click the downloaded file to extract it. In Terminal, type `cd` followed by one space, drag the extracted folder into the window and press Return. To use Git instead of the ZIP, run these two lines.

   ```bash
   git clone --branch main https://github.com/maimomohali/mansecalendar.git
   cd mansecalendar
   ```

4. From the folder containing `README.md` and `packaging`, run the command below. The script downloads and verifies the pinned packages in `.venv-macos` and builds the app and disk image. It needs internet access.

   ```bash
   bash packaging/macos/build.command
   ```

5. After a successful build, use Finder to open **`MomoManseCalendar-0.5.2-macOS-arm64.dmg`** in `dist` (on Intel, the name ends in `x86_64.dmg`). Drag **MomoManseCalendar.app** into **Applications**, eject the disk image and double-click the app in Finder’s **Applications** folder. The installed app includes Python.

Local builds use ad hoc signing only. There is no Apple Developer ID signature, notarization or Mac App Store release. If macOS blocks the extracted script or app, stop. Keep [Gatekeeper protections](https://support.apple.com/en-us/102445) enabled and do not bypass the alert. See the [Mac build and troubleshooting guide](docs/MACOS_BUILD.md#english).

## Get the source

For Windows, start here. Open [`maimomohali/mansecalendar` on `main`](https://github.com/maimomohali/mansecalendar/tree/main). Select **Code → Download ZIP** and extract the entire archive into a new private folder. Alternatively, clone it from PowerShell.

```powershell
git clone --branch main https://github.com/maimomohali/mansecalendar.git
cd mansecalendar
```

Start in the folder containing `mansecalendar`, `requirements.txt` and the batch files. Avoid synced folders and keep this copy separate from personal records and API keys. Initial setup needs internet access to download missing components. Basic calculations and place searches work offline.

## Build Manager

Double-click [`Build_Manager.bat`](Build_Manager.bat). Build Manager opens in Korean if Korean is the Windows display language for your account. It uses English for every other language or if it cannot detect the setting. This also applies to the initial Python setup prompt and error messages.

If you change the display language, reopen Build Manager once Windows has applied the change. Buttons in standard Windows dialogs follow the system language. The calendar windows opened during tests remain in Korean.

1. The launcher looks for **CPython 3.14.11 x64 with Tcl/Tk**. If it cannot find a compatible runtime, it asks for permission to download a ZIP from python.org. It verifies the SHA-256 hash and prepares the runtime inside the project’s `.venv-runtime-31411` folder. This step does not install Python system-wide.
2. Select **Build MSI in one step** to prepare the build environment, run the test suite and build the installer in that order.
3. When the build finishes, select **Open output folder**. Review [installation and security checks](#check-and-install-your-msi) before opening the MSI.

The image below shows the previous v0.5.1; the runtime version and environment name now differ.

![Build Manager showing the single-step build and the six individual controls](docs/build-manager-en.png)

For a hands-on walkthrough, start with **Set up environment** and use the individual controls. Run one task at a time. When testing the source app, close the calendar window to return to Build Manager.

| Button | What it does |
|---|---|
| **Set up environment** | Creates the `.venv-build-31411` virtual environment and installs the [pinned build dependencies](requirements-windows-build.txt) with hash verification. |
| **Run Python source** | Runs the app from the working copy so you can try a change before packaging it. |
| **Run all tests** | Checks dependencies, unit tests, offline calculations, the GUI, encrypted storage and idle timeout. Let the test windows close automatically. |
| **Build EXE** | Runs the tests, then creates a Windows executable and its supporting files. |
| **Build MSI** | Runs the tests, then creates a single Windows Installer package. |
| **Open output folder** | Opens the output folder so you can inspect the results. |

### Build outputs

- **EXE folder** — Run `dist\MomoManseCalendar\MomoManseCalendar.exe`. Keep the entire folder together, including `_internal`. If the output folder already exists, the next build uses a suffix such as `-2`. The EXE requires its supporting files. If you save a chart while testing, the folder may also contain personal data. Never share it.
- **MSI installer** — Copy just `dist\MomoManseCalendar-Setup-0.5.2.msi` to the target PC. Build Manager asks before replacing an existing MSI of the same name. Save any earlier installer you need before rebuilding.

Building does not increment the application version or update an installed copy. Windows Installer may treat a rebuilt MSI of the same version as the same product. Test repeated builds in a clean Windows environment.

If setup fails, check your connection, the extracted files and folder permissions. If a test fails, fix the source and rerun the tests. Files left in `dist` may belong to an earlier build. Keep any existing data intact and retry in a fresh local folder. Do not disable hash checks. See the [Windows build guide](docs/WINDOWS_BUILD.md) for the packaging steps. [MSIX for Microsoft Store submission](docs/STORE_BUILD.md) is a separate workflow. Do not install an unsigned test MSIX on a personal PC.

## Run the Python source

On macOS, follow the [Mac source guide](docs/MACOS_BUILD.md#source-en). On Windows, install [Python 3.12 or later for Windows](https://www.python.org/downloads/windows/) with pip and Tcl/Tk. Verify that `py -3 -m tkinter` opens a small test window. Then close it.

1. Double-click [`install_python_env.bat`](install_python_env.bat) once. It prepares `.venv`, installs the runtime dependencies and checks them. The older `install_windows.bat` calls the same setup.
2. Double-click [`run_gui.bat`](run_gui.bat) whenever you want to open the calendar. The command window may remain open while the app runs.
3. To try an edit in a practice copy, change the button text `새 명식 입력` in [`mansecalendar/gui.py`](mansecalendar/gui.py) to `새 명식 연습`. Save as UTF-8, close the app and reopen it to see the change.

You can also use PowerShell from the source folder with a compatible Python installation.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m mansecalendar --gui
```

These commands use `.venv`. If you prepared only the Build Manager environment, use `.venv-build-31411\Scripts\python.exe` for the CLI and test commands below. See [Python setup and troubleshooting](docs/PYTHON_SETUP.md).

## Check and install your MSI

Locally built MSI and EXE files have **no publisher code signature**. [Microsoft Defender SmartScreen](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation) may warn about an unfamiliar file. If Windows, your browser, your antivirus or an organization policy warns or blocks you, stop. Review the source and scan results. Do not bypass warnings, turn off protection or add exclusions. On a managed PC, contact the administrator.

1. In File Explorer, right-click the MSI and choose **Show more options → Scan with Microsoft Defender**, or scan it with your installed antivirus.
2. If you copied the installer, open PowerShell in the destination folder and compare the following result with the SHA-256 value from the original build.

   ```powershell
   (Get-FileHash -LiteralPath '.\MomoManseCalendar-Setup-0.5.2.msi' -Algorithm SHA256).Hash
   ```

3. Stop if the values differ. A match checks the copy only. It cannot establish the publisher’s identity or prove that a file is safe. Separate builds of the same source can yield different hashes.
4. Review the [Windows component notices](docs/WINDOWS_NOTICES.md) and Microsoft redistribution terms. If you accept them and no security warnings remain, double-click the MSI. It installs for the current Windows user and creates desktop and Start menu shortcuts.

To update, close the app, review [backup limits](#where-records-live), then build and install the newer version under the same account and in the same location. To uninstall, open **Settings → Apps → Installed apps → 모모의 만세력 → … → Uninstall**. The MSI leaves saved charts on your PC. To delete charts, remove them individually in the app before uninstalling.

## Calculate a chart

![Home screen with Korean controls](docs/gui-home.png)

1. Select **새 명식 입력** (New chart). Leave the name blank for an anonymous calculation. To save a chart later, enter a name or nickname of up to 40 characters.
2. Enter a birth date in `YYYYMMDD` or `YYYY-MM-DD` format. Choose **양력** (Gregorian) or **음력** (Korean lunar). Enter the local clock time recorded at birth as four digits, such as `0505` for 5:05 am or `1440` for 2:40 pm. Choose **다음 Next →**.
3. Choose **남성** (male) or **여성** (female) for the traditional cycle direction. Use **주소 입력** (Search by place) and **검색** (Search), then select the correct administrative area. Alternatively, choose **경도 직접 입력** (Enter longitude), enter degrees east and optionally supply latitude.
4. Leave **KASI 음양력·일진 비교** (KASI comparison) unchecked for a fully local calculation. Select **만세력 계산** (Calculate). Review the corrected time, warnings and charts.

[Date and time](docs/gui-input.png) · [Birthplace and key settings](docs/gui-keys.png) · [Results before saving](docs/gui-save.png)

On a Mac, press **⌘S** to invoke **만세력 저장** on the result screen and **⌘F** to jump to search in the record list. Use **⌘W** to close the window and **⌘Q** to quit. Use the horizontal scrollbar or Shift and the mouse wheel to scroll a table sideways.

The screenshots use synthetic data from v0.4.1. Privacy notices and migration controls have changed since then. The screenshots predate the navy and gold tip below the ten-year cycle table on Windows and Mac. Layout varies with fonts and display scaling. Use the scrollbars or Tab to reach controls in a small window.

### Calendar and clock checks

- The app checks Gregorian leap days. In a lunar month with both regular and leap dates, select **평달** (regular month) or **윤달** (leap month). For example, lunar `20230201` allows either, `20230230` permits only the regular month and `19550330` only the leap month. Changing the date or calendar clears your selection. Use **← Back 이전** to correct an entry.
- Enter the clock time as recorded. The app handles historical Korean standard time and daylight saving. If the clock repeated an hour, choose **첫째 시각** (first occurrence) or **둘째 시각** (second occurrence) only when you know which applies. A skipped clock time is invalid.
- Place search uses 3,640 [GeoNames](NOTICE.md) administrative records. Names may be outdated, missing or duplicated. Coordinates represent an area and can differ from the birthplace. Confirm ambiguous results or enter known coordinates. Latitude alone cannot determine solar time.

### Compare two builds with a synthetic example

Use a clean Windows 11 x64 test environment and matching app versions. Compare the Python source app with a local MSI, or use the Store edition. The calculation needs no account sign-in inside the app, developer account, API key or saved chart.

| Field | Value |
|---|---|
| Name | Leave blank |
| Calendar and date | **음력** (lunar), `20230201`, **윤달** (leap month) |
| Clock time and sex | `1440`, **여성** (female) |
| Location | **경도 직접 입력**, longitude `127`, latitude blank |
| KASI comparison | Off |

The Gregorian date should be **2023-03-22**. Compare apparent solar time, the four pillars, cycle direction and first cycle start date. Close each app without saving. Never copy real chart databases or key files between test environments.

## Read the tables

![A synthetic record with the four linked tables](docs/gui-fhd-charts.png)

**원국 (原局)** is the birth chart. The four pillars appear from left to right as **시주 (時柱, hour)**, **일주 (日柱, day)**, **월주 (月柱, month)** and **연주 (年柱, year)**. Each column places a **천간 (天干, heavenly stem)** above a **지지 (地支, earthly branch)**. The birth chart includes Korean readings and elements. The cycle tables use Chinese characters and element colors. Wood is green, fire red, earth yellow, metal silver and water dark blue.

- **십성 (十星)** classifies [ten relationships](#how-to-read-the-ten-relationships) relative to **일간 (日干)**, the day stem. For an earthly branch, use the principal stem among its **지장간 (地藏干)**, the stems hidden in that branch. The three rows show **여기 (餘氣, residual)**, **중기 (中氣, middle)** and **정기 (正氣, principal)**. A dash means there is no middle stem.
- **12운성 (十二運星, twelve stages)** shows the value relative to the birth day stem first, followed by the value relative to the column’s own stem in parentheses. Both are shown even when identical. Yang stems progress forward and yin stems backward. The two earth stems follow the fire stems, 戊 following 丙 and 己 following 丁. See [classification conventions](docs/VALIDATION.md#classification).
- **대운 (大運)** shows 12 ten-year cycles, earliest first. The heading gives the direction and approximate first start date. Each column shows age rounded down to completed years and the approximate calendar year. The CLI retains fractional ages.
- **표 복사** (Copy table) puts the entire selected table on the system clipboard as tab-separated text. In Word, choose tabs as the separator when converting text to a table. Clipboard history, other apps or device sync may retain the copy.

### How to read the ten relationships

The app uses **십성 (十星)**, also called **십신 (十神)**. English sources use several names, including “Ten Stars” and “Ten Gods”. This guide keeps the Korean labels and Chinese characters so you can match them to the chart. The descriptions explain how the app assigns each label. [Research on English terminology in Myeongri](https://www.kci.go.kr/kciportal/landing/article.kci?arti_id=ART003165855) discusses the range of translations.

Find **일간(나)**, the stem at the top of the day pillar. Use its element and yin or yang polarity as your reference. Pick a row by comparing the other stem’s element with the day stem’s element. Then select the column for the same or opposite polarity.

| How the two elements relate | Same polarity | Opposite polarity |
|---|---|---|
| Both stems have the same element | 비견 (比肩) | 겁재 (劫財) |
| The day stem’s element produces the other element | 식신 (食神) | 상관 (傷官) |
| The day stem’s element controls the other element | 편재 (偏財) | 정재 (正財) |
| The other element controls the day stem’s element | 편관 (偏官) | 정관 (正官) |
| The other element produces the day stem’s element | 편인 (偏印) | 정인 (正印) |

For example, if the day stem is **갑 (甲, yang wood)**, wood produces fire. Another stem of **병 (丙, yang fire)** has the same polarity, so the chart shows **식신 (食神)**. A stem of **정 (丁, yin fire)** has the opposite polarity, so it shows **상관 (傷官)**. You can follow this comparison in [`ten_star`](mansecalendar/classification.py).

### Explore a saved chart

On Windows and Mac, a navy banner with a double gold border and an exclamation mark inside a gold circle appears directly below the ten-year cycle table after a calculation. The gold text **저장된 만세력 조회** (Browse saved charts) names a button on the home screen. The banner itself is read-only.

Choose **만세력 저장** (Save chart), then **홈** (Home) → **저장된 만세력 조회** → select a row → **선택한 명식 조회** (View selected chart). The banner disappears when you reopen the chart, and you can select a cycle to compare annual and solar-term periods. You can open existing charts without saving them again.

If you built the Mac app earlier, [rebuild from the latest source](#build-and-install-on-a-mac) and [replace the app in Applications](docs/MACOS_BUILD.md#records-en) to see the new tip.

**원국부터 보기 ↓** scrolls to the birth chart. Enlarge the window vertically to see more tables at once. Each wide table scrolls horizontally.

1. The app reads the system clock once when the record opens. A blue outline and ● mark the current periods. Outside the span of the 12 cycles, choose a cycle manually.
2. Select **대운** (ten-year cycle) to see overlapping **세운 (歲運, annual periods)**. A year may overlap two cycles. An asterisk marks a partial overlap.
3. Select an annual period to see its 12 **절운 (節運, solar-term periods)**, beginning with the Start of Spring and ending with the period beginning at Minor Cold the following January. **범위 밖** indicates no overlap. Select a period for its start, end and overlap in Korean time.
4. When you change periods, the app selects the current interval when possible, otherwise the first overlap. **현재로 돌아가기** (Return to the present) refreshes the clock. Selection and comparison tables are temporary.

Press Tab to focus a table, then use the arrow keys, Home or End. Annual and solar-term boundaries use the actual transition instants. Ten-year cycles use the stored approximate dates. See [period calculations](docs/VALIDATION.md#linked-periods).

## Save, find and delete charts

**Saving is optional.** The app creates the chart database on the first explicit save. It does not save when you calculate, browse, return home or exit. On a shared computer, use separate user accounts, leave the name blank and avoid saving. Lock the screen with **Windows + L** or [Control + Command + Q on a Mac](https://support.apple.com/en-us/102650) when stepping away.

- Enter a name or nickname, calculate the chart, then select **만세력 저장** (Save chart). If you calculated anonymously, go back, add a nickname and recalculate. Changing input or key settings invalidates the previous result.
- **On the first save**, check [where this edition keeps your records](#where-records-live) and when they are deleted. A backup may be unreadable on a different computer or user account. Select **저장하기** (Save) to confirm. For backup and recovery steps, select **백업 안내** (Backup guide), then **돌아가기** (Back). Reading the guide, choosing **취소** (Cancel), pressing Esc or closing the dialog saves nothing.
- **저장 완료** (Saved) prevents a repeated click. The notice stays dismissed while the same database exists, even after restarting or deleting the last chart.
- A possible duplicate shows the previous name and save time. **별도로 저장** (Save separately) adds a new record. **취소** (Cancel) leaves the original unchanged. Matching uses the converted birth date and time, UTC offset, sex, longitude, optional latitude, calculation rules, pillars and cycles. An omitted latitude differs from a supplied one. Matching charts can belong to different people.
- **저장된 만세력 조회** opens the newest records first. Filter by part of a name in **이름·별명 검색**. The search ignores surrounding spaces and English letter case. Press Esc or **검색 지우기** to clear it.
- Birth dates and times are hidden in the list. **생년월일·시각 보기** reveals one row. Select **생년월일·시각 가리기**, change the selection or change the search to hide it again. Names and save times stay visible.
- **선택한 명식 조회** restores the original inputs, corrections, tables and KASI status without recalculating the chart or contacting the service. Returning to the list retains the search and hides the details. Returning home clears the search.
- **선택 삭제** (Delete selected) asks for confirmation and deletes only that record. You cannot undo deletion in the app. Manage any other copies separately.

[Saved chart](docs/gui-saved.png) · [Duplicate prompt](docs/gui-duplicate.png) · [Search](docs/gui-search.png) · [Read-only view](docs/gui-recall.png)

### Automatic exit

After nine minutes without activity in the app, a warning appears. Choose **계속 사용** (Continue) to keep working. At ten minutes, the app exits and **unsaved inputs and results are lost**. Saved records remain. Activity in other programs does not reset the timer. A system file picker or confirmation dialog can delay exit until it closes. Exiting the app does not lock the PC or sign you out.

In the Python GUI, Windows MSI and Mac app, **이번 실행 동안 자동 종료 안 함** (Disable automatic exit for this session) suspends the warning and exit for the current window. Unchecking it starts a fresh ten-minute countdown. It starts unchecked each time. Keep automatic exit enabled on shared computers. The Store edition has no override.

### Where records live

Each GUI stores charts in `local_data/saju_records.sqlite3` under the base folder below. The Mac source and packaged app share one location. There is no automatic migration between locations.

| Edition | Base folder | What happens on removal |
|---|---|---|
| Windows Python source | The source folder | Deleting that folder deletes records inside it. |
| Local MSI | Usually `%LOCALAPPDATA%\Programs\MomoManseCalendar` | Uninstalling leaves records in place. |
| Store MSIX | The app’s per-user `LocalState` folder | Uninstalling or resetting the app deletes its records. |
| Mac app and Mac Python source | `~/Library/Application Support/MomoManseCalendar` | Removing the app or source leaves the records and Keychain item in place. |

On a Mac, the app encrypts each record and authenticates its contents using a key in the current user’s default Keychain. If access or encryption fails it cannot save in plaintext. **A database backup is unreadable without the original key.** The Mac app cannot open or convert Windows databases. Read the [Mac recovery limits](docs/MACOS_BUILD.md#records-en).

Since version 0.5.1, the Windows app has used [Windows Data Protection (DPAPI)](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) to encrypt the contents of each chart for the current user. Both platforms protect names, birth details, place information, corrections, results, tables, comparison status, versions and save time. Database structure, internal record identifiers and integrity values remain readable. A failed encryption attempt does not save a new chart in plaintext. **Anyone using the same signed-in account can open the app and view records.**

For a backup, close all instances and copy the entire `local_data` folder to protected private storage. Windows recovery generally requires the original Windows account and PC. Reinstalling Windows, losing the user profile or changing PCs can make even a backup unreadable. Before a restore, preserve the current folder separately, then restore the whole compatible backup to its original location. If you see a corruption or version error, keep the original intact. Never reset it as if it were empty.

### Protect older records

Charts saved by the Windows v0.5.0 MSI or older Windows source versions may still be in plaintext. Updating alone does not encrypt them. You can read them and run new calculations, but saving to or deleting from that database requires conversion.

1. Close other instances and confirm you are using the PC and Windows account you intend to keep. **Older versions cannot open the converted database.**
2. On the home screen, select **기존 기록 암호화** (Encrypt existing records). Review the prompt. Approval converts all charts in the current database together. Canceling leaves them unchanged.
3. Reopen the list to verify the records. Corruption or a conversion failure cancels the whole operation. The app does not automatically create a plaintext backup.

Existing backups and synchronized copies stay in their original form. Conversion or deletion may leave traces on storage devices. Protect and remove extra copies yourself. Keep personal records, databases and side files, backups, screenshots, API keys and key paths out of public repositories, issues, emails, logs and shared archives. Review the [privacy policy](docs/PRIVACY.md) and manage your account access, backups, sync and clipboard settings. For workplace use, check your organization’s rules and permissions.

## Optional KASI comparison

Place searches, chart calculations, duplicate checks, saves, reads and deletions run locally. It does not collect analytics or upload charts. The GUI leaves external comparison off by default. **The Windows CLI defaults to `--verify auto`** and tries a comparison when a key is available. **The Mac CLI defaults to `--verify off`** and only tries comparison if you specify `auto` or `required`. Use `--verify off` to avoid reading a key or making a request.

When enabled, the app compares Gregorian and lunar dates, leap-month status and the day’s sexagenary designation with the Korea Astronomy and Space Science Institute (KASI) service. It sends the **API key and Gregorian date** over HTTPS. If the birth date and the date used for the day pillar differ, it requests each date once, at most twice in total. It does not send the name, birth time, sex, address, coordinates or chart results. A match does not validate the other pillars, cycle dates or the app’s full calculation rules.

- Obtain your own key from the [Korean Public Data Portal](https://www.data.go.kr/data/15012679/openapi.do). For the default file, put the key on one UTF-8 line in `saju_dataportal_api_key.txt` in the actual Windows Documents folder (which may be redirected to OneDrive) or `~/Documents` on a Mac. Check your folder sync settings.
- In the GUI, select **KASI 음양력·일진 비교**. To use a different file, also select **별도 인증키 파일 사용** (Use a separate key file), then **인증키 파일 선택…** (Choose a key file). Cancellation, a missing file or invalid content does not trigger a fallback to the default key.
- The selected path is for this session only. On a Mac, the app displays only the selection status. **기본값으로 복원** (Restore defaults) clears it. The CLI only uses the default file. Keep keys outside the project and out of arguments and logs. The app excludes keys, selected key paths and request URLs from stored charts and JSON output.
- Turn comparison off before the next calculation to stop requests. Reading saved records never uses a key or calls the service. Only [official error code 31](https://www.data.go.kr/tcs/dss/selectErrCodePopupView.do) indicates expiry. Network failures and HTTP 401 or 403 alone do not establish expiry. The GUI displays an expiry warning. Renew access through the portal and update the key file as needed.

## Command line

Run the CLI from a source environment. The packaged apps are graphical. For macOS, replace `.\.venv\Scripts\python.exe` with `.venv-macos/bin/python`. These synthetic examples use local data only.

```powershell
.\.venv\Scripts\python.exe -m mansecalendar --search-place "경기도 화성시 향남읍"
.\.venv\Scripts\python.exe -m mansecalendar --date 2000-01-01 --time 12:00 --sex male --place "경기도 화성시 향남읍" --verify off
.\.venv\Scripts\python.exe -m mansecalendar --calendar lunar --date 20230201 --leap --time 1440 --sex female --longitude 127 --verify off
```

| Option | Meaning |
|---|---|
| `--date`, `--time` | `YYYYMMDD` or `YYYY-MM-DD`, then local clock time as `HHMM` or `HH:MM[:SS]`. |
| `--calendar lunar`, `--leap` | Select the lunar calendar. Add `--leap` for its leap month. Gregorian is the default. |
| `--sex male` or `--sex female` | Select the traditional cycle direction rule. |
| `--place`, `--place-id` | Search by administrative name. If ambiguous, use `--search-place`, then supply the confirmed ID with `--place`. Street and lot numbers are unsupported. |
| `--longitude`, `--latitude` | Use WGS84 longitude east instead of a place name. Latitude is optional with direct longitude. |
| `--fold 0` or `--fold 1` | First or second occurrence of a repeated local time. |
| `--count` | Number of ten-year cycles, 1–20. Default 12. |
| `--verify` | `off` stays local, `auto` uses an available key, `required` requires a successful comparison. |

The CLI emits UTF-8 JSON on standard output. Calculation results use `schema_version=1.0` and `calculation_rule_version=true_solar_zi23_v1`. The compatible legacy options are `--solar-time true` and `--day-boundary 23`. The CLI rejects other time or day-boundary rules. It never accesses the GUI database. Redirected output files are outside the app’s chart encryption.

| Exit code | Meaning |
|---|---|
| 0 | Calculation succeeded. Check `kasi_verification.status` separately, especially in automatic mode. |
| 2 | Invalid input or calculation error. |
| 3 | Date comparison mismatch or another required verification failure. |
| 4 | Expired API access in automatic or required mode. Look for `status=expired`, `error_code=31` and a Korean message on standard error. |

See the [CLI guide](docs/CLI.md) for the output fields and comparison statuses.

## Calculation rules and limits

- **Dates** — The input range is 1908–2050. Some dates near the endpoints can fail because of lunar conversion or adjacent dates. Independent validation does not cover every date.
- **Time** — The engine uses historical Korean offsets and daylight saving from `Asia/Seoul`, converts to UTC, then accounts for longitude and the equation of time. At 127°E, longitude alone shifts modern Korean standard time by about −32 minutes relative to 135°E. The actual changeover varies by date and place.
- **Pillars** — The year changes at the Start of Spring (입춘). The month changes at the exact UTC instant of each of 12 solar terms spaced 30° apart in solar longitude. The day advances at **23:00 apparent solar time**, when the two-hour Rat period begins. It does not advance again at midnight. The hour pillar uses the same corrected time and the new day stem.
- **Cycles** — Male births in yang years and female births in yin years progress forward to the next solar term. The other combinations count backward to the previous one. Three elapsed days correspond to one year of starting age. Calendar dates use an approximation of 365.2425 days per year, so they can differ from whole-year or traditional Korean age conventions.
- **Warnings** — Check inputs within ten minutes of a solar term, within five minutes of a day or hour boundary, and before 1970. Confirm the historical offset, birthplace coordinates and published calendar data. In the documented comparison with KASI’s preliminary 2025 calendar, the largest difference across the 12 solar terms was 43.2 seconds. This is a comparison for one year only.

## Development and validation

Use synthetic inputs, temporary databases and mock API calls. See the [Mac test commands](docs/MACOS_BUILD.md#source-en). From a prepared Windows source environment, run the following checks and the offline CLI example above.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m tests.gui_smoke
.\.venv\Scripts\python.exe -m tests.privacy_audit
.\.venv\Scripts\python.exe -m tests.windows_privacy_flow
```

Read the [validation history and limits](docs/VALIDATION.md), [Windows and Mac CI results](https://github.com/maimomohali/mansecalendar/actions) and [contribution guidelines](AGENTS.md). Automated checks cover specific scenarios. Test the actual user interface, installation, updates and removal separately on each target platform.

## License and attribution

The project’s own code uses the [MIT license](LICENSE). The derived Korean place data from [GeoNames](https://www.geonames.org/export/) uses [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retain attribution and document changes. Third-party libraries and bundled platform components have their own terms. Preserve [NOTICE.md](NOTICE.md), the [license files](licenses/) and the [Windows notices](docs/WINDOWS_NOTICES.md) when redistributing. Review applicable laws and service terms before sharing a modified build. Repository access permissions govern changes to the upstream project.
