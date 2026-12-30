# 모모의 만세력 v0.5.2 Windows 설치판의 출처와 이용 조건

Windows 11 x64에서 [직접 빌드하는 EXE 폴더·MSI](https://github.com/maimomohali/mansecalendar/blob/main/docs/WINDOWS_BUILD.md)와 Microsoft Store용 MSIX의 앱 구성품에 적용하는 고지입니다. GitHub에서는 소스와 빌드 방법을 제공하며 완성된 실행 파일이나 설치 파일은 배포하지 않습니다. 설치 폴더의 `LICENSE`, `NOTICE.md`, `licenses` 폴더를 함께 보관하세요. 아래 설명은 원문을 읽기 위한 안내입니다. 재배포할 때는 사용한 버전의 원문과 저작권 표시를 유지하고 변경한 부분과 적용 조건을 밝히세요. 개별 이용이나 재배포의 적법성을 보증하지 않습니다.

## 사용자와 재배포자가 확인할 사항

- **자체 코드** 모든 배포 형태는 [mansecalendar 기여자](https://github.com/maimomohali/mansecalendar)의 MIT 조건을 따릅니다. 상업적 이용, 수정, 판매와 재배포가 가능하며 복제본이나 상당 부분에 저작권 및 허락 문구를 포함해야 합니다. 앱 폴더의 `LICENSE`에 원문이 있습니다.
- **그림과 아이콘** 프로젝트에서 텍스트 설명으로 만든 `momo.png`의 출처와 권리 범위는 `NOTICE.md`에 있습니다. Windows 아이콘은 이 파일을 16~256픽셀의 여러 크기로 변환해 만들었습니다. 프로젝트가 허락할 수 있는 범위에서 MIT 조건을 적용합니다. 글꼴 파일을 추가로 배포하지 않습니다.
- **지명 데이터** [GeoNames](https://www.geonames.org/export/)의 대한민국 자료(KR.zip, 2026-12-27 기준)를 가공한 `places.csv.gz`에는 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)이 적용됩니다. 상업적 이용, 수정 및 재배포가 가능합니다. 원출처, 라이선스 링크와 변경 내역을 유지하고 추가 변경도 표시하세요. 행정구역 3,640건을 선별하고 한글 별칭·상위 지명·좌표 등을 정리해 압축 CSV로 바꾸었습니다. 상세 내역과 원본 확인값은 `NOTICE.md`에 있습니다.
- **Windows 구성 요소** Microsoft Corporation의 배포 가능 코드는 아래 Windows 추가 조건을 따릅니다. 이 조건을 수락하는 경우에만 설치·사용·재배포하세요.
- 개인 명식, 기록 DB, 인증키와 백업은 설치 파일에 포함하지 않습니다. 선택 기능인 [한국천문연구원 음양력 정보 API](https://www.data.go.kr/data/15012679/openapi.do)의 이용 조건은 공공데이터포털에서 별도로 확인하세요.

## Windows 계정별 기록 보호

v0.5.1은 Microsoft Windows의 [데이터 보호 API(DPAPI)](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata)를 호출해 현재 사용자의 명식 내용을 암호화합니다. 이 기능은 Windows에서 제공하며 설치 파일에 별도의 암호화 라이브러리를 추가하지 않습니다. 개인 기록과 인증키는 앱의 배포 대상에서 제외합니다. 이전 평문 기록 변환과 복구 제한은 [개인정보 처리방침](https://github.com/maimomohali/mansecalendar/blob/main/docs/PRIVACY.md)을 확인하세요.

## Windows 추가 조건

[CPython 3.14.11 Windows x64 공식 배포본](https://www.python.org/downloads/release/python-31411/)의 `licenses/Python-LICENSE.txt` 중 **Additional Conditions for this Windows binary build**를 확인하세요. 이 조건은 Microsoft Corporation의 배포 가능 코드에 적용됩니다. 설치판에는 CPython과 함께 제공된 `VCRUNTIME140.dll`, `VCRUNTIME140_1.dll`(14.51.36247.0)과 실행 파일·라이브러리 안에 연결된 Microsoft 코드가 있습니다.

1. Microsoft의 저작권·상표·특허 표시를 변경하지 마세요.
2. 프로그램 이름에 Microsoft 상표를 사용하거나 Microsoft가 제작·보증한 것처럼 표시하지 마세요.
3. Microsoft 운영체제, 런타임 기술 또는 응용 프로그램 플랫폼에서 실행하는 용도로만 배포하세요.
4. 악성·기만적이거나 불법적인 프로그램에 포함하지 마세요.
5. 다시 배포할 때도 다른 배포자와 외부 최종 사용자가 Microsoft 요구사항과 동등하거나 더 강한 보호 조건에 동의하도록 하세요.

이 앱은 위 두 런타임 DLL을 원형 그대로 포함합니다. Microsoft 코드에 대한 임의 수정이나 독립 판매를 허락하지 않습니다. Visual Studio에서 별도로 취득한 구성 요소를 넣을 경우 [Microsoft 재배포 목록과 해당 라이선스](https://learn.microsoft.com/visualstudio/releases/2026/redistribution)를 별도로 확인해야 합니다.

## 실행에 사용하는 라이브러리와 데이터

아래의 MIT, BSD, Apache-2.0 및 PSF 조건은 각각의 고지 의무를 지키는 범위에서 상업적 이용·수정·재배포를 허용합니다. MIT는 저작권과 허락 문구를, BSD는 저작권·조건·면책 고지를 유지합니다. BSD 3조항은 무단 보증·홍보를 금지합니다. Apache-2.0은 라이선스 사본과 해당 고지를 포함하고 수정한 파일에 변경 사실을 표시합니다. 원본에 NOTICE가 있으면 해당 표시를 유지합니다.

| 구성품과 원저작자 | 적용 범위와 보관한 고지 |
|---|---|
| [astronomy-engine 2.1.19](https://pypi.org/project/astronomy-engine/2.1.19/) · Don Cross | 천체 계산. MIT, `astronomy-engine-LICENSE` |
| [korean-lunar-calendar 0.4.0](https://pypi.org/project/korean-lunar-calendar/0.4.0/) · Jinil Lee | 양력·음력 변환. MIT, `korean-lunar-calendar-LICENSE` |
| [tzdata 2026.6](https://pypi.org/project/tzdata/2026.6/) · Paul Ganssle, Stan Ulbrych, Python tzdata 기여자 | Python 패키지는 Apache-2.0, `tzdata-LICENSE` 및 `tzdata-LICENSE_APACHE`. [IANA](https://www.iana.org/time-zones) 시간대 자료 2026f는 [공개 영역으로 제공되는 데이터](https://github.com/eggert/tz/blob/2026f/LICENSE)입니다. 예외로 열거된 BSD 소스 세 파일은 포함하지 않습니다. |
| [CPython 3.14.11](https://docs.python.org/3.14/license.html) · Guido van Rossum, Python Software Foundation 및 기여자 | PSF License v2 및 이전 권리자의 조건. 저작권·라이선스와 변경 요약을 보존합니다. 인터프리터, 필요한 표준 라이브러리와 확장 모듈을 선별해 실행 파일과 함께 묶었습니다. Python 원본 구현은 수정하지 않았습니다. `Python-LICENSE.txt`와 `CPython-NOTICES.rst`를 참조하세요. |
| [Tcl/Tk 9.0.5](https://www.tcl-lang.org/software/tcltk/license.html) · University of California Regents, Sun Microsystems, Scriptics, ActiveState, Apple 등 | 화면 표시와 Tk 기본 리소스. 상업적 이용·복제·수정·재배포가 가능합니다. DLL 안에 Tcl/Tk 라이브러리 자료를 내장합니다. 기존 저작권과 양쪽 고지 원문을 `Python-LICENSE.txt`에 보존합니다. 별도 수정 조건은 해당 파일 첫 부분에 표시합니다. |
| [SQLite 3.50.4](https://www.sqlite.org/copyright.html) · D. Richard Hipp 및 SQLite 기여자 | 저장 기록에 사용하는 SQLite 라이브러리. 저작자가 공개 영역으로 제공해 상업적 이용·수정·재배포를 허용합니다. |
| [OpenSSL 3.5.10](https://github.com/openssl/openssl/blob/openssl-3.5.10/AUTHORS.md) · OpenSSL 프로젝트와 기여자 | HTTPS 및 해시 처리. Apache-2.0, `OpenSSL-LICENSE.txt` |
| [libffi 3.4.4](https://github.com/libffi/libffi/tree/v3.4.4) · Anthony Green, Red Hat 등 | ctypes 연동. MIT, `Python-LICENSE.txt` |
| [Expat 2.11.0](https://github.com/python/cpython/blob/v3.14.11/Modules/expat/COPYING) · Thai Open Source Software Center, Clark Cooper, Expat 기여자 | XML 처리. MIT, `Expat-COPYING` |
| [libmpdec 4.0.0](https://github.com/python/cpython-source-deps/blob/mpdecimal-4.0.0/COPYRIGHT.txt) · Stefan Krah | 십진수 연산. BSD 2조항, `libmpdec-COPYRIGHT.txt` |
| [bzip2 1.0.8](https://sourceware.org/bzip2/) · Julian Seward | 상업적 이용·수정·재배포 허용. 출처를 오인시키지 않고 수정 소스를 표시하며 원문 고지와 면책을 유지합니다. 무단 보증·홍보를 금지합니다. `Python-LICENSE.txt` |
| [zlib-ng 2.2.5](https://github.com/zlib-ng/zlib-ng/blob/2.2.5/LICENSE.md), [Tcl의 zlib 1.4](https://github.com/python/cpython-source-deps/blob/tcl-9.0.5.0/compat/zlib/LICENSE), [PyInstaller 부트로더 zlib](https://github.com/pyinstaller/pyinstaller/blob/v6.22.3/bootloader/zlib/LICENSE) · Jean-loup Gailly, Mark Adler | zlib 라이선스. 출처 오인 금지, 수정 소스 표시 및 원문 보존. `zlib-ng-LICENSE.md`, `tcl-zlib-LICENSE`, `PyInstaller-zlib-LICENSE`에 각각의 원문을 보존합니다. 기존 `zlib-LICENSE`는 이전 버전의 고지 사본입니다. |
| [LibTomMath (Tcl 9.0.5)](https://github.com/python/cpython-source-deps/blob/tcl-9.0.5.0/libtommath/LICENSE) · LibTomMath 기여자 | Tcl 정수 계산 라이브러리. 공개 영역 제공(Unlicense), `libtommath-LICENSE`. |
| [Zstandard 1.6.0](https://github.com/facebook/zstd/blob/v1.6.0/LICENSE) · Meta Platforms, Inc. 및 기여자 | BSD 3조항, `zstd-LICENSE`와 `Python-LICENSE.txt`. CPython의 pyzstd 바인딩 고지는 `CPython-NOTICES.rst`. |
| [HACL*](https://github.com/python/cpython/blob/v3.14.11/Modules/_hacl/Hacl_HMAC.c) · INRIA, CMU, Microsoft Corporation 및 HACL* 기여자 | CPython 내장 해시/HMAC 구현, MIT. `HACL-LICENSE.txt`(CPython 소스의 라이선스 머리말). |
| [XZ Utils 5.2.5의 liblzma](https://github.com/python/cpython-source-deps/blob/xz-5.2.5/COPYING) · Lasse Collin 및 기여자 | 공개 영역으로 제공되는 압축 라이브러리 부분입니다. 상업적 이용·수정·재배포가 가능합니다. `xz-COPYING`의 다른 명령줄 도구·스크립트는 포함하지 않습니다. |
| [Unicode Character Database 16.0.0](https://www.unicode.org/versions/Unicode16.0.0/) · Unicode, Inc. | CPython이 변환한 문자 데이터. Unicode License v3은 상업적 이용·수정·재배포를 허용하며 저작권과 허락 문구를 보존합니다. `CPython-NOTICES.rst`를 참조하세요. |

`licenses`에 있는 [CPython-NOTICES.rst](https://github.com/python/cpython/blob/v3.14.11/Doc/license.rst)는 해당 버전의 문서 원문입니다. 표준 라이브러리 및 내부 알고리즘에 관한 추가 저작권·조건·면책 고지와 이 설치판에서 쓰지 않는 구성품의 고지가 함께 들어 있습니다. 일부 라이브러리는 버전별 최신 저작권 문구를 별도 원문으로도 제공합니다. [Windows용 CPython의 외부 구성 목록](https://github.com/python/cpython/blob/v3.14.11/PCbuild/get_externals.bat)과 함께 참조하세요.

## Windows 실행 파일과 설치 파일을 만드는 도구

[빌드 목록](https://github.com/maimomohali/mansecalendar/blob/main/requirements-windows-build.txt)은 12개 wheel의 버전과 SHA-256을 고정합니다. 위의 실행용 3개와 아래의 도구 9개입니다. 설치된 앱에는 PyInstaller의 부트로더·로더와 실행 시 필요한 훅이 들어갑니다. 빌드 도구의 개발 환경과 wheel 파일은 배포하지 않습니다.

| 도구와 원저작자 | 이용 범위와 조건 |
|---|---|
| [PyInstaller 6.22.3](https://pyinstaller.org/en/stable/license.html) · PyInstaller Development Team, Giovanni Bajo, McMillan Enterprises | GPL-2.0-or-later와 부트로더 예외. 상업용 앱과 결합한 부트로더·로더를 앱의 조건으로 배포할 수 있습니다. 도구 자체를 수정·재배포할 때는 해당 GPL 조건과 소스 제공 의무를 확인하세요. 런타임 훅은 Apache-2.0입니다. 설치판에 `PyInstaller-COPYING.txt`를 보존합니다. |
| [pyinstaller-hooks-contrib 2026.11](https://pypi.org/project/pyinstaller-hooks-contrib/2026.11/) · PyInstaller 커뮤니티 | 표준 훅은 GPL-2.0-or-later로 빌드에 사용합니다. 도구의 상업적 이용과 수정이 가능하며 재배포 시 GPL 고지·소스 제공 조건을 지킵니다. 런타임 훅은 Apache-2.0입니다. |
| [python-msilib 0.7.4](https://pypi.org/project/python-msilib/0.7.4/) · Martin v. Löwis, Marcelo Duarte 및 기여자 | PSF-2.0. MSI 빌드에서 Windows Installer용 데이터베이스를 만듭니다. 라이브러리를 별도 재배포할 때는 저작권·허락 문구와 변경 요약을 유지하세요. |
| [Pillow 13.0.0](https://pypi.org/project/pillow/13.0.0/) · Jeffrey A. Clark, Fredrik Lundh, Secret Labs AB 및 기여자 | MIT-CMU. 상업적 이용·수정·재배포가 가능합니다. 사본에 저작권을, 문서에 허락 문구를 유지하며 저작자 이름을 무단 홍보에 쓰지 않습니다. 앱에는 변환한 아이콘만 넣습니다. 알려진 [ImageMath 보안 공지(GHSA-rr9w-vmjp-9cg9)](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9)의 해당 연산은 사용하지 않습니다. 입력은 저장소에 포함된 PNG만 허용하며 Pillow는 실행 파일에서 제외합니다. 수정 버전 정식 배포 후 별도 재검증합니다. |
| [altgraph 0.17.5](https://pypi.org/project/altgraph/0.17.5/) · Istvan Albert, Bob Ippolito, Ronald Oussoren 등 | 의존성 분석. MIT |
| [packaging 26.4](https://pypi.org/project/packaging/26.4/) · Donald Stufft 및 기여자 | 버전·패키지 처리. Apache-2.0 또는 BSD 2조항 |
| [pefile 2024.8.26](https://pypi.org/project/pefile/2024.8.26/) · Ero Carrera | Windows 실행 파일 처리. MIT |
| [pywin32-ctypes 0.2.3](https://pypi.org/project/pywin32-ctypes/0.2.3/) · Enthought, Inc. | Windows API 연동. BSD 3조항 |
| [setuptools 84.2.1](https://pypi.org/project/setuptools/84.2.1/) · Python Packaging Authority 및 기여자 | 패키지 빌드 지원. MIT |

Pillow와 setuptools의 wheel에는 별도 라이선스를 가진 하위 구성품이 들어 있습니다. 이 앱은 그 wheel이나 하위 구성품을 사용자에게 배포하지 않습니다. 빌드 환경 자체를 재배포할 경우 Pillow의 `dist-info/licenses/LICENSE`에 있는 코덱별 고지와 setuptools의 `_vendor` 아래 각 패키지의 고지를 포함해 다시 검토하세요.
