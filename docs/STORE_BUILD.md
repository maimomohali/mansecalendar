# Microsoft Store용 Windows 11 x64 앱 만들기

GitHub에서는 소스와 [직접 MSI를 만드는 방법](WINDOWS_BUILD.md)을 제공합니다. [Microsoft Store 페이지](https://apps.microsoft.com/detail/9PBRNSV54F3S)는 인증과 한국 시장 공개 후 사용할 수 있습니다. 이 문서의 MSIX는 Microsoft Store 제출용이며, 연습용 파일이나 서명되지 않은 패키지를 사용자의 PC에 설치하지 마세요.

## 연습용 패키지

1. [Windows 빌드 가이드](WINDOWS_BUILD.md)에 따라 별도의 연습용 폴더에서 CPython 3.14.11 x64 가상환경을 준비하고 고정된 의존성을 설치한 뒤 테스트를 실행합니다. 실제 명식과 인증키를 사용하지 마세요.
2. [Windows SDK](https://developer.microsoft.com/windows/downloads/windows-sdk/)의 x64 [MakeAppx.exe](https://learn.microsoft.com/windows/msix/package/create-app-package-with-makeappx-tool)를 준비합니다. SDK 도구는 설치 파일에 넣지 않습니다. CI의 SDK 패키지 버전 및 검증값은 [워크플로](../.github/workflows/windows-msi.yml)에 있습니다.
3. 저장소 루트의 PowerShell에서 다음을 실행합니다. 여러 SDK가 있으면 사용할 버전의 실제 경로를 지정해도 됩니다.

```powershell
$sdk = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\*\x64\makeappx.exe" |
    Sort-Object FullName -Descending | Select-Object -First 1
if (-not $sdk) { throw 'Windows SDK MakeAppx.exe missing' }
.\.venv\Scripts\python.exe -m tests.windows_privacy_flow
if ($LASTEXITCODE) { throw 'GUI validation failed' }
.\.venv\Scripts\python.exe -m scripts.store_build --test --makeappx $sdk.FullName
```

성공하면 `dist/TEST-ONLY-MomoManseCalendar-Store-1.0.1.0-x64.msix`와 SHA-256 값이 생깁니다. 임시 게시자와 제품 이름을 사용하는 파일이므로 제출할 수 없습니다. 압축을 풀어서 실행하면 Windows 패키지 ID가 없는 독립 실행 환경이 됩니다. 이 실행 결과로 Store 설치·업데이트·제거를 검증할 수 없습니다.

## 본인의 제품으로 제출하는 경우

- 게시 권한과 [구성품 이용 조건](WINDOWS_NOTICES.md)을 확인하고 Partner Center에 본인의 고유한 제품 이름을 예약합니다. 별도 제품을 만들 때는 표시명·아이콘·지원 주소·개인정보 처리방침을 준비하고 원본과 혼동되지 않도록 수정하세요.
- Partner Center 제품 ID 페이지의 **Package/Identity/Name**, **Package/Identity/Publisher**, **Package/Properties/PublisherDisplayName**을 순서대로 현재 빌드 프로세스의 `MOMO_STORE_IDENTITY`, `MOMO_STORE_PUBLISHER`, `MOMO_STORE_PUBLISHER_DISPLAY_NAME`에 설정합니다. 패키지에 들어가는 공개 식별값입니다. 계정 비밀번호, 인증 토큰, API 키 또는 인증서 개인 키를 입력하지 마세요. 사용자별 값은 저장소와 로그에 남기지 않습니다.
- 위 연습 명령에서 `--test`만 빼고 빌드합니다. [패키지 요구 사항](https://learn.microsoft.com/windows/apps/publish/publish-your-app/msix/app-package-requirements)에 따라 앱 내부 버전 0.5.2와 별도로 이전 제출용 MSIX 1.0.0.0에 이어 1.0.1.0을 사용하며 마지막 숫자는 0입니다. 다음 제출에서는 이전 패키지보다 높은 버전을 사용하세요.
- [빌드 스크립트](../scripts/store_build.py)는 검증한 Python·Tk 데스크톱 앱, 라이선스, [개인정보 처리방침](PRIVACY.md), 로고와 매니페스트를 패키징합니다. 기존 Win32 GUI 실행에는 `runFullTrust`가 필요합니다. 관리자 권한을 요청하거나 시작 프로그램·서비스를 설치하지 않습니다. 앱은 시작 메뉴에서 열 수 있습니다.
- 제출 전 Windows 11 환경에서 합성 입력으로 계산, 저장, 다시 열기, 삭제, 비활동 종료를 확인하세요. 등록된 패키지에서는 사용자별 LocalState 아래에 별도의 기록을 저장하며 기존 소스판·MSI의 기록을 가져오지 않습니다. 실제 사용자 데이터로 제거 테스트를 하지 마세요.
- Partner Center에는 제출용 MSIX와 해당 제품의 정확한 스크린샷, 연락처, 개인정보 처리방침, 연령 등급, 기능 선언 및 검토 절차를 제출합니다. 서명 검사를 우회하거나 PC의 보안 설정을 해제하지 마세요.
