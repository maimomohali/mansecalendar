# 모모의 만세력 변경 이력 · Version history

[한국어 사용법](README.md) · [English guide](README.en.md) · [검증 기록 / Validation](docs/VALIDATION.md) · [GitHub 커밋 / Commits](https://github.com/maimomohali/mansecalendar/commits/main/)

[v0.5 설치와 보안](#v05) · [v0.4 연동 표](#v04) · [v0.3 저장과 검색](#v03) · [v0.2 입력과 계산](#v02) · [v0.1 첫 계산기](#v01)

**현재 앱과 소스 버전은 [v0.5.2](mansecalendar/__init__.py)입니다.** 버전별로 사용자가 체감할 변화와 업데이트 전에 알아둘 점을 정리했습니다. 날짜는 한국 시각(KST) 기준으로, `main`에 반영한 날을 사용합니다. 별도 배포한 v0.5.0은 태그 기준입니다. 같은 버전에서 도구와 문서만 바뀐 경우도 해당 버전 아래에 기록합니다.

**Current app and source · v0.5.2**

Dates use Korea Standard Time. Entries include updates to developer tools and documentation that kept the same app version. A version here does not necessarily have a GitHub release or a Store listing.

<a id="v05"></a>

## v0.5.2 · 2026-12-30

**macOS 대운표 아래 안내 / Mac chart tip · 2027-01-02 KST**

Mac에서도 새로 계산한 명식의 대운표 아래에 [Windows와 같은 안내](https://github.com/maimomohali/mansecalendar/pull/11)가 표시됩니다. 남색 바탕에 금색으로 강조한 **저장된 만세력 조회**는 홈의 버튼 이름입니다. 저장한 명식을 열면 안내가 사라지고 세운·절운을 비교할 수 있습니다. 이전에 설치한 Mac 앱은 [최신 소스로 다시 빌드해 교체](docs/MACOS_BUILD.md#records-ko)하세요. 앱 버전은 0.5.2이며 기존 기록을 변환할 필요가 없습니다.

Mac now shows the same navy and gold tip as Windows below the ten-year cycle table after a calculation. The highlighted **저장된 만세력 조회** names the button on the home screen. Opening a saved chart hides the tip and lets you compare annual and solar-term periods. [Rebuild and replace an earlier Mac app](docs/MACOS_BUILD.md#records-en) to see the change. The app remains at 0.5.2. Existing records need no conversion.

[Mac 적용 / Mac implementation](https://github.com/maimomohali/mansecalendar/commit/4df68085f6107f4eb7d8571ee6aeec43cb92b655) · [검증 기준 / Validation criteria](docs/VALIDATION.md#chart-tip)

**Windows 대운표 아래 안내 / Windows chart tip · 2027-01-02 KST**

Windows에서 새로 계산한 명식의 대운표 아래 안내를 짙은 남색 바탕과 금색 이중 테두리로 강조했습니다. 금색으로 표시한 **저장된 만세력 조회**는 홈에 있는 버튼 이름입니다. 계산과 저장 방식은 그대로이며 이 디자인 변경에 따른 기록 변환은 필요하지 않습니다.

On Windows, a navy banner with a double gold border below the ten-year cycle table highlights **저장된 만세력 조회** (Browse saved charts), the button to use on the home screen. Calculation and storage are unchanged. This visual update requires no data conversion.

대한민국 스토어 최초 공개판은 1.0.0.0입니다. 이 안내는 후속 MSIX 1.0.1.0을 위한 변경입니다. / The first Korean Store release is 1.0.0.0. The new tip targets MSIX 1.0.1.0.

[구현 / Implementation](https://github.com/maimomohali/mansecalendar/commit/a9170fe54407a752a7c223a5d38708bdfc646a92) · [검증 기준 / Validation criteria](docs/VALIDATION.md#windows-chart-tip)

**macOS 앱과 플랫폼별 설치 안내 / Mac app and platform installation guides · 2026-12-30**

- 같은 계산 엔진과 고정된 한국 시간대 자료로 Mac 앱과 Windows판을 빌드합니다. 계산 규칙과 Windows DPAPI 저장 형식은 유지합니다. [Mac에서 빌드한 DMG](docs/MACOS_BUILD.md)를 열고 앱을 응용 프로그램에 복사하면 Python을 별도로 설치하지 않아도 됩니다.
- Mac 소스판과 앱은 사용자별 Application Support 폴더를 공유합니다. 키체인의 원래 키가 없으면 백업한 명식을 열 수 없습니다. Windows DB는 Mac으로 옮기지 마세요. Mac의 KASI 비교는 GUI·CLI 모두 기본 해제이며 Windows CLI는 기존 `auto`를 유지합니다.
- 앱 버전은 0.5.2를 유지합니다. Mac은 로컬 시험 빌드만 지원합니다. 이 변경은 스토어 제출이나 공개에 해당하지 않습니다. Android는 계획 단계입니다.

Build a local [Mac disk image](docs/MACOS_BUILD.md#english) from the same engine and pinned Korean time-zone data as Windows. The installed app includes Python. Mac source and packaged GUIs share the per-user Application Support folder. Recovery requires the original Keychain secret. Keep Windows databases on Windows. The Windows DPAPI format and calculation rules are unchanged. Mac GUI and CLI comparison defaults are off, while the Windows CLI retains `auto`. App version 0.5.2 is unchanged. This update does not submit or publish a store package. Android remains on hold.

[공통 엔진과 Mac 보호 / Shared engine and Mac protection](https://github.com/maimomohali/mansecalendar/commit/8c1887122309c682d15064b188d66d8734f2a5e1) · [앱과 DMG / App and DMG](https://github.com/maimomohali/mansecalendar/commit/3f1bbbb494cbb0144d2f9b47f6fb7962e2b22d23)

**Windows 보안 런타임 갱신 / Windows security runtime update**

- Python 3.13.17에서 공식 CPython 3.14.11 x64로 갱신합니다. OpenSSL 3.5.10, Expat 2.11.0, Tcl/Tk 9.0.5와 새 구성품 고지를 확인하고, 빌드용 패키지의 Python 3.14 wheel 해시를 고정합니다.
- 빌드 관리자는 `.venv-runtime-31411` 및 `.venv-build-31411`을 사용합니다. 기존 환경과 DB는 건드리지 않으며, 앱 버전은 0.5.2, 다음 제출용 MSIX 버전은 1.0.1.0입니다. Store 인증·게시가 실제로 완료됐다는 의미는 아닙니다.
- Pillow는 실행판에서 제외하고 신뢰하는 프로젝트 PNG만 빌드에 사용합니다. 계산 규칙·DB 형식·DPAPI 암호화는 변경하지 않습니다. [출처 및 라이선스](NOTICE.md) · [Windows 구성품](docs/WINDOWS_NOTICES.md).

Updated the bundled Windows runtime to CPython 3.14.11 x64, including newer TLS and XML libraries and Tcl/Tk 9.0.5. Build Manager uses new isolated environments and retains previous ones. App version 0.5.2; Store submission package 1.0.1.0, not a publication claim. The database format and calculation rules remain unchanged.

[`5d7beca`](https://github.com/maimomohali/mansecalendar/commit/5d7beca6bdcd4533c8236d29bc2f2aa53e839e5b)

### 첫 명식 저장 안내 / First save · 2026-12-30 KST

`v0.5.2` · [`fbcb91b`](https://github.com/maimomohali/mansecalendar/commit/fbcb91b8400ee8b8a32d812bcf46bf94fb93d247)

저장 DB가 없을 때 **만세력 저장**을 누르면 현재 실행판의 저장 위치와 삭제·복구 조건을 먼저 보여 줍니다. **백업 안내**를 읽거나 취소하면 기록이 생기지 않습니다. **저장하기**를 눌러야 새 기록을 만듭니다. 기존 저장 형식은 그대로이며 기록을 자동으로 변환하거나 다른 설치판으로 옮기지 않습니다.

Before the first save, the app explains where this edition keeps charts, when they are deleted and why a backup may not be recoverable. Only **저장하기** (Save) confirms the first write. Opening the backup guide or canceling saves nothing. The record format is unchanged. Existing data is never converted or transferred automatically.

## v0.5.1 · 2026-12-28

### 저장 기록 보호와 자동 종료 / Privacy and idle timeout

- 새 명식은 이름과 출생 정보, 계산 결과, 저장 일시까지 현재 Windows 계정으로 암호화합니다. 암호화에 실패하면 저장을 중단합니다. 같은 계정에서 조회하면 자동으로 복호화합니다.
- **이전 버전에서 넘어온다면** 홈의 [기존 기록 암호화](README.md#기존-기록-암호화)를 확인하세요. 동의하기 전까지 기존 평문 기록은 읽기 전용입니다. 변환한 기록은 구버전에서 열 수 없으며 기존 백업은 그대로 남습니다.
- 공용 PC 안내를 추가했습니다. 9분 동안 앱을 사용하지 않으면 안내하고 10분이 되면 종료합니다. Python 소스판과 MSI에서는 이번 실행에 한해 자동 종료를 해제할 수 있습니다.
- Python 환경 설치 배치와 Microsoft Store 제출용 MSIX 빌드 절차를 추가했습니다. GitHub의 완성된 MSI 배포를 종료하고 소스와 직접 빌드하는 방법을 제공합니다.

New charts are encrypted for the current Windows user. Older plaintext records stay read-only until you approve conversion. Existing backups stay unchanged. The app warns after nine idle minutes and closes after ten. The Python and MSI editions can pause this for the current session. GitHub provides source and build instructions. Store packaging uses MSIX.

[`d0539c7`](https://github.com/maimomohali/mansecalendar/commit/d0539c78c831bdb487a5acaab80a9b811ca0c511) [`00955da`](https://github.com/maimomohali/mansecalendar/commit/00955da22ba755b58da09b7e1e3d6a2601b91109) → [`3a87143`](https://github.com/maimomohali/mansecalendar/commit/3a871437e36ca169b4fdfaeb7ebfff65415de6b7) · [PR #3](https://github.com/maimomohali/mansecalendar/pull/3)

### 같은 버전의 도구와 문서 / Tools and documentation

- **Windows 빌드 관리자**를 추가했습니다. [Build_Manager.bat](Build_Manager.bat)에서 전용 환경을 준비하고 소스 실행, 전체 테스트, EXE 폴더 또는 MSI 한 개 생성을 선택할 수 있습니다. 한글·영문 README에 소스 수정 실습을 넣었습니다. [`a970562`](https://github.com/maimomohali/mansecalendar/commit/a970562421f2d6550900d55bfab959492dae41af) → [`4cbf00c`](https://github.com/maimomohali/mansecalendar/commit/4cbf00ccb6b89c80ffa242b5f85f26e92fdc791e) · [PR #4](https://github.com/maimomohali/mansecalendar/pull/4)
- **표시 언어 자동 선택**을 추가했습니다. Windows 사용자 표시 언어가 한국어이면 빌드 관리자와 시작 안내가 한국어로 열리고, 그 외에는 영어로 열립니다. 만세력 본체는 한국어를 유지합니다. [영문 십신 대조표](README.en.md#how-to-read-the-ten-relationships)는 열 가지 관계를 한글과 한자로 병기합니다. [`29ac251`](https://github.com/maimomohali/mansecalendar/commit/29ac25118b15058ef2ddf60e650b29a718a8d0d5) → [`882b23b`](https://github.com/maimomohali/mansecalendar/commit/882b23b33bffb33fcb2a38287cababb68fa5d603) · [PR #5](https://github.com/maimomohali/mansecalendar/pull/5)
- **버전 이력**을 별도 문서로 정리하고 한국어·영어 README에서 연결했습니다. [개발 지침](AGENTS.md)에 사용자에게 영향을 주는 변경 시 세 문서를 함께 갱신하는 기준을 추가했습니다.

Build Manager can prepare an isolated environment, run the source and tests, and create an EXE folder or one MSI. It uses Korean for a Korean Windows display language and English otherwise. The calendar itself remains in Korean. Both READMEs include a hands-on walkthrough and link to this history. The [contribution guidelines](AGENTS.md) call for updating all three documents together when user-facing behavior changes.

- **2026-12-30 · 진태양시 경계 예시**: 서울특별시 대표 경도(127°E)에서 2026-01-01의 해시·자시 및 일주 경계를 시계 시각과 실제 계산값으로 비교하도록 한·영 README를 보강했습니다. 계산 엔진과 앱 버전은 변경하지 않았습니다. / Added a worked Seoul example of the apparent-solar-time hour and day boundary to both READMEs; the engine and app version are unchanged. [`0cce18e`](https://github.com/maimomohali/mansecalendar/commit/0cce18e9dabbd5dc7c2a28d0cfe09cf0da818673)

## v0.5.0 · 2026-12-27

**Windows 단일 설치 파일 / First Windows installer**

- Python과 실행에 필요한 자료를 MSI 한 개로 묶었습니다. 설치 후 동자 아이콘이 있는 바탕화면 또는 시작 메뉴 바로가기로 실행할 수 있게 됐습니다. [`6d355b8`](https://github.com/maimomohali/mansecalendar/commit/6d355b87b303b01c6334ecd230826ef7fc7ff4b8)
- 빌드 검사를 보완하고 한글 바로가기의 실제 실행, 제거와 재설치를 확인했습니다. [`a0e8397`](https://github.com/maimomohali/mansecalendar/commit/a0e8397f4cd0afcf642161e57cc15ce5e1f5c396) [`307455b`](https://github.com/maimomohali/mansecalendar/commit/307455be2c07f2443b7e1b4e27adbdd31bb57f14) [`bd6c489`](https://github.com/maimomohali/mansecalendar/commit/bd6c48950c6ea515477c89fa6e8a1237e824ea04)
- 당시 검증한 설치 파일과 해당 소스를 함께 공개했습니다. 지금은 [v0.5.0 태그의 이전 소스](https://github.com/maimomohali/mansecalendar/tree/v0.5.0)만 남아 있습니다. **이 버전의 명식은 평문입니다.** [`6af4b8e`](https://github.com/maimomohali/mansecalendar/commit/6af4b8eefbe85b566bf69f31967b1610a8ce88a0) [`31a67e8`](https://github.com/maimomohali/mansecalendar/commit/31a67e8d6399438c536047603d6b51e1a7fda7de)

The first MSI bundled Python and created desktop and Start menu shortcuts. Only the historical source remains on GitHub. This version stored charts in plaintext.

<a id="v04"></a>

## v0.4.1 · 2026-12-27

**표 가독성 / Chart readability**

FHD에서 원국과 대운·세운·절운을 한 화면에 보기 쉽도록 배치를 조정했습니다. 원국 폭을 유지하고 네 표의 십신 이름을 굵게 표시합니다.

The four tables fit more easily on a Full HD display. The birth chart retains its width and relationship labels appear in bold.

[`d5ea498`](https://github.com/maimomohali/mansecalendar/commit/d5ea49835f82f6e4155be630b931ea34669ee199) [`f870792`](https://github.com/maimomohali/mansecalendar/commit/f870792c696747fcbaabf23b577af5c3e5175794) → [`64605dd`](https://github.com/maimomohali/mansecalendar/commit/64605dd9b21d562e71461026c19677dad93fa4d8) · [PR #2](https://github.com/maimomohali/mansecalendar/pull/2)

## v0.4.0 · 2026-12-27

**대운·세운·절운 연동 / Linked periods**

저장한 명식에서 대운을 고르면 겹치는 세운을, 세운을 고르면 절운을 볼 수 있게 됐습니다. 현재 구간을 표시하고 다른 기간을 살펴본 뒤 현재 시각으로 돌아올 수 있습니다.

Open a saved chart to explore ten-year cycles, years and solar-term periods. The current period is highlighted.

[`1fba46b`](https://github.com/maimomohali/mansecalendar/commit/1fba46be2d22c0d8d3415955218c7aeb2f353fa7) → [`e3e7f14`](https://github.com/maimomohali/mansecalendar/commit/e3e7f14d16a0f4ea22149d1dea20ccc99e3c7162) · [PR #1](https://github.com/maimomohali/mansecalendar/pull/1)

<a id="v03"></a>

## v0.3.2 · 2026-12-27

**저장 목록 검색과 가리기 / Search and masking**

이름이나 별명의 일부로 저장 목록을 검색할 수 있습니다. 생년월일과 시각은 기본으로 가리고 선택한 한 건만 펼칠 수 있습니다. 이 시기의 가리기는 화면 표시 기능이며, 저장 내용 암호화는 v0.5.1부터 적용됩니다.

Search by part of a name or nickname and reveal one record at a time. On-disk encryption arrived in v0.5.1.

검색과 Windows 검증 / Search and Windows checks · [`2b3c04a`](https://github.com/maimomohali/mansecalendar/commit/2b3c04a44116f1fe334dfc76a2adab3815afb8a4) [`e322515`](https://github.com/maimomohali/mansecalendar/commit/e3225150e115f94c5dd3c144ce902975bf8f4aaa)

개발 기준과 개인 클론 분리 / Repository workflow · [`8ba35d7`](https://github.com/maimomohali/mansecalendar/commit/8ba35d7f257617468cba06a4e74b8a9d3f713e36)

## v0.3.1 · 2026-12-27

**중복 저장 확인 / Duplicate checks**

같은 계산 결과를 발견하면 기존 이름과 저장 시각을 보여 줍니다. **별도로 저장**하거나 **취소**할 수 있으며 기존 기록은 덮어쓰지 않습니다. 화면에서 내부 식별자를 숨기고 외부 비교 시 전송 범위를 안내했습니다.

Matching charts trigger a choice to save a separate record or cancel. The interface hides internal IDs and explains what an external comparison sends.

[`71b6617`](https://github.com/maimomohali/mansecalendar/commit/71b6617f49cc679565d35bf01d96a18fbb313696)

## v0.3.0 · 2026-12-27

**홈 화면과 로컬 저장 / Home and local records**

‘모모의 만세력’ 홈 화면을 추가했습니다. 이름 없이 계산할 수 있으며 저장 버튼을 눌렀을 때만 기록합니다. 저장 당시 결과를 다시 계산하거나 외부에 연결하지 않고 조회합니다. KASI 비교용 키 파일을 실행 중에 선택할 수 있게 됐습니다.

The new home screen supports anonymous calculations, explicit local saves, offline recall and a session-only choice of KASI key file.

[`fabf1e5`](https://github.com/maimomohali/mansecalendar/commit/fabf1e5e00bf979f2c7658c28b1f63e0e1682ac2)

<a id="v02"></a>

## v0.2.2 · 2026-12-27

**원국과 12대운 / Birth chart and ten-year cycles**

원국과 12대운을 오행 색상의 가로 표로 구성하고 스크롤을 개선했습니다. 지장간 세 행에 십성을 붙이고 12운성에 출생 일간 기준과 각 기둥의 천간 기준을 함께 표시합니다.

Color-coded tables show the birth chart and 12 ten-year cycles. Hidden stems include relationship labels, and each twelve-stage value shows both reference stems.

[`79c654f`](https://github.com/maimomohali/mansecalendar/commit/79c654fdfd2411de8433276d42dd87c7975e6231) [`c41c82e`](https://github.com/maimomohali/mansecalendar/commit/c41c82ec4012bb80493250067fcead9eb7ad4b02) [`4e2d201`](https://github.com/maimomohali/mansecalendar/commit/4e2d201006712a01fdefe041781669bf10102733)

## v0.2.1 · 2026-12-27

**평달·윤달 선택 / Lunar month selection**

음력 날짜가 평달과 윤달에 모두 존재하면 직접 선택하게 했습니다. 달력이나 날짜를 바꾸면 선택을 초기화하고 보정 시각과 계산 결과를 읽기 쉽게 정리했습니다.

Choose the regular or leap month when both dates exist. Editing the date or calendar clears the previous choice.

[`a7f4032`](https://github.com/maimomohali/mansecalendar/commit/a7f403262f0df195ff2c754fb4708e29684772d7) [`024197b`](https://github.com/maimomohali/mansecalendar/commit/024197bfbd1f470546179592d94c72548114f9e6)

## v0.2.0 · 2026-12-27

**일주 전환 기준 통일 / Day boundary**

입력 과정을 두 단계로 나눴습니다. 이전 버전에서는 일주 전환 시각의 기본값이 자정이었고 23시도 선택할 수 있었습니다. 이 버전부터 GUI와 CLI에서 **진태양시 23시**부터 다음 일주를 사용하며 자정에는 다시 바꾸지 않습니다. 이전 CLI에서 다른 시간 기준을 지정했다면 [현재 명령 형식](docs/CLI.md)을 확인하세요.

The two-step wizard and CLI now share a fixed day boundary at 23:00 apparent solar time. Midnight does not advance the day again. Older alternative time settings are no longer supported.

[`d68a738`](https://github.com/maimomohali/mansecalendar/commit/d68a7385b06d48668f26c3233b2813dd4e6ca9d3) [`3246592`](https://github.com/maimomohali/mansecalendar/commit/3246592a785070e69ca7383a7fe9aacef023933f) [`e03fbea`](https://github.com/maimomohali/mansecalendar/commit/e03fbeafd53d21defad1eae6ac9a8a3cc2e8a158)

<a id="v01"></a>

## v0.1.1 · 2026-12-27

**인증키 만료 구분 / Expired credentials**

KASI가 만료 코드 `31`을 반환하면 화면에 경고를 표시하고 CLI는 종료 코드 `4`를 반환합니다. 통신 장애와 만료를 구분할 수 있게 됐습니다.

KASI expiry code 31 triggers a GUI warning and CLI exit code 4.

[`0484b14`](https://github.com/maimomohali/mansecalendar/commit/0484b14575722b4369e32f42bc063daf892632c6) [`08eecb7`](https://github.com/maimomohali/mansecalendar/commit/08eecb7d4894e2e0ad6789ce1920f3e4ccbe90f8)

## v0.1.0 · 2026-12-27

**첫 계산기 / Initial calculator**

양력·음력 입력, 출생지와 시각 보정, 사주 원국과 대운 계산을 Windows GUI와 JSON CLI로 제공했습니다. 한국천문연구원(KASI) 자료와 비교하는 기능과 초기 검증 기록도 포함했습니다.

The first version offered Gregorian and lunar input, local time corrections, Four Pillars and ten-year cycle calculations, a Windows GUI, a JSON CLI and optional KASI comparison.

- 저장소 초기 문서 / Initial repository documentation · [`2a949b8`](https://github.com/maimomohali/mansecalendar/commit/2a949b8a1bea13595f526e80b075c68e21fbc638)
- 계산기와 Windows 검증 / Calculator and Windows checks · [`2f806ed`](https://github.com/maimomohali/mansecalendar/commit/2f806eda778da119bb3d4a1bd2090b5023086a02) [`b0ba5d8`](https://github.com/maimomohali/mansecalendar/commit/b0ba5d8cb7747e2f82ea55c5977a8366839d8abc)
- 외부 비교 검증과 범위 정리 / KASI checks and scope · [`e8c1d08`](https://github.com/maimomohali/mansecalendar/commit/e8c1d0806df1edc8486a09cc9e1417e2b8cfb85e) [`4502a9a`](https://github.com/maimomohali/mansecalendar/commit/4502a9a01ea766872f964b10b934894d351dff03)

---

## 이력 갱신 방법 · Maintaining this history

- 앱 버전은 [소스의 버전 정보](mansecalendar/__init__.py)를 기준으로 합니다. 새 버전은 맨 위에 추가하고, 같은 버전의 주요 변경은 해당 항목에 덧붙입니다.
- 사용자가 체감할 변화, 계산·저장 호환성, 업데이트에 필요한 조치와 관련 PR 또는 커밋을 함께 기록합니다. 구체적인 시험 절차와 한계는 [검증 기록](docs/VALIDATION.md)에 남깁니다.
- 화살표 왼쪽은 작업 커밋, 오른쪽은 `main` 반영 커밋입니다. v0.5.0은 별도 태그에서 배포했고 관련 작업을 v0.5.1과 함께 [PR #3](https://github.com/maimomohali/mansecalendar/pull/3)에서 반영했습니다.

Use the source version, newest first. Group later changes under the same version, note any migration steps and link the relevant commits or PR. Arrows connect working commits to the corresponding commit on `main`. Version 0.5.0 was tagged separately before its changes reached `main` with v0.5.1.
