# Third-party notices / 출처 및 라이선스

자체 소스코드: MIT. 아래의 데이터 및 외부 라이브러리는 각각 별도 조건을 따릅니다. 소스 코드를 복제하지 않고 공개 라이브러리를 버전 고정 의존성으로 사용했습니다.

| 구성 | 버전/원저작자 | 라이선스 / 근거 |
|---|---|---|
| astronomy-engine | 2.1.19, Don Cross | [MIT](https://github.com/cosinekitty/astronomy/blob/master/LICENSE) |
| korean-lunar-calendar | 0.4.0, Jinil Lee | [MIT, 프로젝트](https://github.com/usingsky/korean_lunar_calendar_py) |
| tzdata | 2026.6, Python tzdata maintainers | Apache-2.0 (배포 패키지 LICENSE), [프로젝트](https://github.com/python/tzdata), IANA TZDB 데이터 별도 public-domain notice |
| Python / Tcl/Tk | 빌드 관리자는 사용자 동의 시 공식 ZIP을 로컬에 준비, 직접 빌드하는 EXE·MSI와 스토어용 MSIX에는 CPython 3.14.11과 Tcl/Tk 포함 | [Python 라이선스](https://docs.python.org/3/license.html), [Tcl/Tk 라이선스](https://www.tcl-lang.org/software/tcltk/license.html) |
| GeoNames | KR.zip, 2026-12-27 snapshot | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), [공식 데이터 제공 및 상업 사용 허용 안내](https://www.geonames.org/export/) |
| KASI 음양력 정보 | data.go.kr 서비스 15012679 | [이용허락범위 제한 없음, 무료](https://www.data.go.kr/data/15012679/openapi.do). 개별 키, 이용 조건·트래픽 준수 |

## GeoNames 데이터 표시
Data sourced from [GeoNames](https://www.geonames.org/), licensed under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). **Not covered by the repository MIT license.** Attribution remains required for redistribution. Source: [South Korea KR.zip](https://download.geonames.org/export/dump/KR.zip), SHA-256 03dcbeb04646f1cdddbba6659d14391b01f96c9ac4aa69828c61407dc1483995. Changes: selected KR ADM1/2/3 records with Korean aliases, simplified names and parent names, coordinates, IDs and source modification date, converted into gzip-compressed CSV (`scripts/build_places.py`). 3,640 records. Not authoritative, may be outdated/incomplete; no affiliation or endorsement.

## 확인 및 한계
- 설치된 휠의 라이선스와 버전을 확인했습니다. 현재 외부 실행 의존성 세 패키지의 라이선스 사본은 `licenses/`에 보관합니다. 소스 트리에 Python 실행 환경을 넣지 않습니다. v0.5.0부터 Windows 설치 파일에는 아래 별도 조건이 적용됩니다.
- KASI 자료의 절입/음양력 사실값 일부만 검증용 숫자로 사용했으며 교재·보고서·영상·상업적 이용이 제한된 원문/이미지 등은 포함하지 않습니다.
- [대한민국 저작권법](https://www.law.go.kr/LSW/lsInfoP.do?lsId=000798), [Codex 리뷰 지침](https://developers.openai.com/blog/custom-code-review-rules-for-codex). 적법성에 대한 최종 법률 보증은 아닙니다.

## v0.2.2 분류와 화면
십성·지장간·12운성은 전통 분류 관계를 직접 구현했습니다. 비교 문헌과 채택한 기준은 [검증 기록](docs/VALIDATION.md#classification)에 표시했습니다. 참고 자료의 문장·표 디자인·코드·이미지 또는 별도 데이터 파일은 포함하지 않습니다. 새 화면 예시는 자체 Tk 프로그램에 합성 입력을 사용해 캡처했으며 글꼴 파일을 배포하지 않습니다. 주소 검색의 GeoNames 표시는 위 고지를 따릅니다.

## v0.3.0 마스코트와 로컬 기록

- `mansecalendar/momo.png`는 이 프로젝트용으로 OpenAI 이미지 생성 도구에 텍스트 설명만 입력해 만든 가상의 꼬마 도사입니다. 실물 사진, 외부 그림·로고, 사용자의 개인정보를 제공하지 않았습니다. 생성된 PNG를 배포 크기로 축소했으며 Tk가 같은 자산으로 창 아이콘을 만듭니다. 프로젝트가 허락할 수 있는 권리 범위에서 기존 MIT 조건으로 사용·수정·재배포할 수 있습니다. 생성물의 독점권이나 제3자 권리 부재를 보증하지 않습니다.
- SQLite는 설치된 Python의 표준 `sqlite3` 모듈로 사용합니다. 이 버전의 소스판은 추가 런타임이나 바이너리를 배포하지 않습니다. 예시 화면은 임시 DB에 합성 명식만 넣어 캡처했습니다.
- v0.3.0의 `local_data` 평문 기록과 별도 키 파일은 공개 배포물이나 MIT 라이선스 대상에 포함되지 않습니다. GitHub에 공유하지 마세요. 앱 종료 후 저장 폴더 전체를 보호된 곳에 백업·복구하고, 목록에서 한 건씩 확인 후 삭제하세요. 외부 복사본은 별도 삭제가 필요합니다. [보관 및 복구 안내](README.md#내-pc에-저장하고-다시-열기)

## v0.3.2 개인정보 처리 범위

앱은 주소 검색, 원국·대운 산출, 중복 확인, 명식 저장·검색·조회·삭제 시 명식을 외부로 전송하지 않습니다. 이름·별명 검색은 현재 목록에서 처리하며 검색어와 펼침 상태를 기록에 저장하지 않습니다. 생년월일·시각 가리기는 목록의 화면 노출을 줄입니다. 이름과 저장 일시는 표시되며 선택한 명식의 상세 조회에서는 출생 정보를 확인할 수 있습니다. v0.3.2에서 직접 저장한 기록은 앱 폴더의 `local_data/saju_records.sqlite3`에 평문으로 남습니다. 공용 PC에서는 저장을 피하고 접근 권한을 확인하세요.

GUI에서 KASI 비교를 선택한 경우 공공데이터포털 API에 인증키와 비교 대상 양력 날짜(최대 두 날짜)를 보냅니다. 이름·별명, 출생시각, 주소·좌표, 성별 및 명식 결과는 보내지 않습니다. CLI는 기본 `auto`에서 키가 있으면 비교하며 `--verify off`로 끌 수 있습니다.

목록에서 선택 후 삭제를 확인하면 해당 한 건만 지웁니다. 별도 백업과 파일 흔적까지 지우지는 않습니다. 백업·복구는 앱을 종료하고 보호된 곳에서 저장 폴더 전체 단위로 진행하세요. DB·보조 파일·백업·인증키를 GitHub 등에 공유하지 마세요. OneDrive 등 폴더 동기화, 클립보드 공유, 별도 백업과 사용자의 파일 전송은 앱의 통제 범위 밖입니다. [실행 검증과 한계](docs/VALIDATION.md#privacy-audit)

## v0.4.0 저장 기록의 기간 비교

대운 선택과 세운·절운 비교는 기존 계산 엔진과 분류 함수, Python 표준 라이브러리 및 Tk로 자체 구현했습니다. 다른 앱의 코드·문구·화면·표·데이터를 수록하지 않았습니다. [연동 화면 예시](docs/gui-linked-periods.png)는 합성 명식과 고정한 기준 시각으로 실행한 이 앱의 Windows/Tk 화면입니다. 글꼴 파일과 실행 파일은 포함하지 않습니다. 기존 MIT 고지와 GeoNames 지명 데이터의 별도 CC BY 4.0 고지를 유지합니다.

새 외부 의존성이나 서비스 호출은 없습니다. 세운·절운과 선택 상태는 조회 중에만 사용하며 DB에는 쓰지 않습니다. 표 복사는 사용자가 누를 때만 운영체제 클립보드에 기록합니다. [대한민국헌법](https://www.law.go.kr/법령/대한민국헌법), [저작권법](https://www.law.go.kr/법령/저작권법), [개인정보 보호법](https://www.law.go.kr/법령/개인정보보호법), [GitHub 이용약관](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service)을 검토 대상으로 삼았습니다. 개별 사용이나 재배포의 적법성을 보증하지 않습니다.

## v0.4.1 표 표시와 화면 예시

[네 표를 함께 보는 화면](docs/gui-fhd-charts.png)은 이 프로젝트의 Windows/Tk 창에 합성 명식과 고정한 조회 시각을 사용해 캡처했습니다. 외부 화면이나 글꼴 파일을 포함하지 않습니다. 기존 실행 의존성, 자체 코드의 MIT 조건과 GeoNames 지명 데이터의 CC BY 4.0 고지를 유지합니다.

## v0.5.0 Windows 11 x64 설치판

- [Windows 구성품과 권리 고지](https://github.com/maimomohali/mansecalendar/blob/main/docs/WINDOWS_NOTICES.md)는 설치 폴더의 `WINDOWS_NOTICES.md`에서도 읽을 수 있습니다. `LICENSE`, 이 문서 및 `licenses/`의 원문 사본을 함께 유지하세요.
- 첫 화면의 동자 PNG를 그대로 사용해 16~256픽셀의 아이콘을 만들었습니다. 앱과 설치 프로그램의 아이콘에 같은 그림을 씁니다. 새 글꼴이나 외부 아이콘을 포함하지 않습니다.
- Python 배포본 안의 Microsoft 구성 요소는 Windows용 별도 사용 조건을 따릅니다. 설치 전에 조건을 확인하세요. 앱 코드의 MIT 및 GeoNames의 CC BY 4.0을 다른 구성품에 일괄 적용하지 않습니다.
- 당시 설치판은 게시자 코드 서명이 없었으며 v0.5.0 MSI는 GitHub에서 제거했습니다. 개인 기록이나 인증키를 설치 파일에 넣지 않습니다.

## v0.5.1 Windows 계정별 기록 보호

GitHub에서는 [소스 코드와 배치 파일](https://github.com/maimomohali/mansecalendar/tree/main), [Python 실행 환경 안내](https://github.com/maimomohali/mansecalendar/blob/main/docs/PYTHON_SETUP.md), [직접 빌드하는 방법](https://github.com/maimomohali/mansecalendar/blob/main/docs/WINDOWS_BUILD.md)을 제공합니다. 완성된 EXE·MSI·MSIX 파일은 GitHub에서 배포하지 않습니다.

- Windows용 MSI·MSIX와 소스판 GUI는 Microsoft의 [Windows 데이터 보호 API(DPAPI)](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata)를 호출합니다. 운영체제가 제공하는 기능이며 앱에 별도 암호화 라이브러리를 추가하지 않습니다. 명식 계산 엔진과 명령줄 도구는 이 기록 보호 기능을 사용하지 않습니다.
- 이름과 저장 일시 등 각 명식의 내용을 현재 Windows 사용자 계정으로 암호화합니다. 내부 식별자와 손상 확인용 값 등 일부 관리 정보는 평문으로 남습니다. v0.5.0 MSI와 이전 소스판의 평문 기록은 사용자가 **기존 기록 암호화**에 동의하기 전까지 읽기 전용입니다. 변환해도 외부 사본은 원래 상태로 남습니다.
- 암호화 여부와 관계없이 실제 명식, 기록 DB·보조 파일, 백업과 인증키는 공개 배포물에 포함하지 않습니다. [개인정보 처리방침](https://github.com/maimomohali/mansecalendar/blob/main/docs/PRIVACY.md)과 [Windows 구성품 고지](https://github.com/maimomohali/mansecalendar/blob/main/docs/WINDOWS_NOTICES.md)를 참조하세요.

## Windows 빌드 관리자

빌드 관리자와 화면 안내는 자체 제작했습니다. [공식 CPython 3.14.11 x64](https://www.python.org/downloads/release/python-31411/)와 기존 패키지 목록을 그대로 사용합니다. 동자 이미지는 앱과 같은 원본을 사용했습니다. 실행 폴더를 만들 때도 MSI와 동일한 구성품 고지와 라이선스 원문을 포함합니다. 빌드용 Python 환경과 테스트 결과는 GitHub에 배포하지 않습니다.

## v0.5.2 Windows 런타임 보안 업데이트

[CPython 3.14.11 Windows x64 공식 릴리스 매니페스트](https://www.python.org/ftp/python/3.14.11/windows-3.14.11.json)에 고정된 ZIP SHA-256을 확인해 사용합니다. TLS·XML 관련 [CPython 보안 수정](https://www.python.org/downloads/release/python-31318/)이 포함된 후속 유지보수 계열로 옮기며 OpenSSL 3.5.10, Expat 2.11.0, Tcl/Tk 9.0.5 및 새 구성품별 고지 원문을 확인합니다. 앱 자체의 MIT 및 지명 데이터 CC BY 4.0 조건은 유지합니다. [Windows 구성품 고지](docs/WINDOWS_NOTICES.md) 참조. Pillow 13.0.0은 빌드 전용이며 PNG만 처리하고 ImageMath를 사용하지 않습니다. 사용자 환경이나 개인정보 처리 경로, 계산 엔진은 바꾸지 않습니다.

## v0.5.2 macOS 로컬 빌드 / Local macOS builds

[빌드 안내 / Build guide](https://github.com/maimomohali/mansecalendar/blob/main/docs/MACOS_BUILD.md) · [고정 버전 / Build lock](https://github.com/maimomohali/mansecalendar/blob/main/packaging/macos/requirements.txt)

이 Mac용 빌드는 소스에서 직접 생성합니다. 앱 안의 `Contents/Resources/Notices`에 있는 `LICENSE`, `NOTICE.md`, `licenses/`를 함께 보관하세요. 자체 코드의 MIT, GeoNames 자료의 CC BY 4.0 및 공통 실행 의존성 세 가지의 별도 조건은 위와 같습니다. 같은 프로젝트의 `momo.png`로 여러 크기의 Mac 아이콘을 만듭니다. 시스템 글꼴·키체인·CommonCrypto는 macOS가 제공하며 복제하지 않습니다. [키체인](https://developer.apple.com/documentation/technotes/tn3137-on-mac-keychains)의 기록 보호 키와 선택한 KASI 비교용 인증키는 서로 다른 용도이며 둘 다 빌드에서 제외합니다. Mac에서 KASI는 GUI와 CLI 모두 기본 해제입니다.

| 구성 / Component | 출처·이용 조건 / Origin and terms |
|---|---|
| [CPython 3.14.11 macOS universal2](https://www.python.org/downloads/release/python-31411/) · Python Software Foundation | [macOS 빌드 구성](https://github.com/python/cpython/blob/v3.14.11/Mac/BuildScript/build-installer.py)의 해당 CPU 실행 환경. PSF 및 구성품별 고지 `Python-LICENSE.txt`, `CPython-NOTICES.rst`. 수정 시 변경 요약과 원문 유지. |
| [Tcl/Tk 9.0.5](https://www.tcl-lang.org/software/tcltk/license.html) · Tcl/Tk 기여자 | 사용·수정·상업적 재배포 시 `Tcl-license.terms`와 `Tk-license.terms` 등 구성품별 조건과 고지 유지. |
| [OpenSSL 3.5.10](https://github.com/openssl/openssl/tree/openssl-3.5.10), [Expat 2.11.0](https://github.com/libexpat/libexpat/tree/R_2_11_0), [HACL*](https://github.com/python/cpython/tree/v3.14.11/Modules/_hacl) | OpenSSL 프로젝트와 기여자 Apache-2.0, Expat 기여자 및 HACL* 연구진 MIT. 원문과 표시 유지. |
| [libmpdec 4.0.1](https://www.bytereef.org/mpdecimal/) · Stefan Krah, [Zstandard 1.6.0](https://github.com/facebook/zstd/tree/v1.6.0) · Meta 및 기여자 | 각각 BSD 2조항·3조항. 고지·면책 문구 유지, 보증으로 오인될 저작자 명칭 사용 금지. Mac용 `libmpdec-COPYRIGHT.txt`는 `packaging/macos/`에서 가져옵니다. |
| [SQLite 3.50.4](https://sqlite.org/copyright.html) · D. Richard Hipp 및 기여자, [XZ 5.2.3의 liblzma](https://github.com/tukaani-project/xz/blob/v5.2.3/COPYING) · Lasse Collin 및 기여자 | 공개 영역으로 제공하는 라이브러리 부분만 사용. XZ 명령줄 도구는 포함하지 않습니다. |
| [PyInstaller 6.22.3](https://pyinstaller.org/en/stable/license.html) · PyInstaller Development Team, [hooks-contrib 2026.11](https://pypi.org/project/pyinstaller-hooks-contrib/2026.11/) · 커뮤니티 | 빌드 도구는 GPL-2.0-or-later. 부트로더 예외에 따라 상업용 앱을 포함해 패키징 가능. 런타임 훅은 Apache-2.0. `PyInstaller-COPYING.txt` 및 부트로더 zlib 고지 보존. 도구 자체를 수정·배포하는 경우 GPL 소스 제공 의무 확인. |
| 빌드 전용 도구 / Build only | [macholib 1.16.4](https://github.com/ronaldoussoren/macholib/blob/v1.16.4/LICENSE) · Bob Ippolito, Ronald Oussoren, [altgraph 0.17.5](https://pypi.org/project/altgraph/0.17.5/) · Istvan Albert 등, [setuptools 84.2.1](https://pypi.org/project/setuptools/84.2.1/) · PyPA 및 기여자 MIT. [packaging 26.4](https://pypi.org/project/packaging/26.4/) · Donald Stufft 및 기여자 Apache-2.0 또는 BSD 2조항. 빌드 환경 자체는 배포하지 않습니다. |

각 허용 라이선스의 범위 안에서 상업적 사용·수정·재배포 시 원문과 저작자·면책 표시를 보존하고 Apache-2.0 구성품의 변경 및 해당 고지 의무를 따르세요. [Windows 고지](https://github.com/maimomohali/mansecalendar/blob/main/docs/WINDOWS_NOTICES.md)의 Microsoft 추가 조건은 Windows 구성품에 한정됩니다. 직접 만든 앱의 재배포 전에는 실제 포함된 파일과 각 약관을 다시 확인하세요. 적법성을 보증하지 않습니다.

Keep the bundled notices under `Contents/Resources/Notices` with the app. The MIT license covers the project's code. The modified GeoNames data requires separate CC BY 4.0 attribution. Review the component licenses and any changes before redistribution. The project publishes source and build instructions for Mac. It does not publish a signed and notarized installer.
