# 소스판 CLI 사용 가이드

CLI는 Windows와 macOS의 **v0.5.2 소스판**에서 사용합니다. Windows에서는 [Python 환경 설치 안내](PYTHON_SETUP.md)에 따라 [`install_python_env.bat`](../install_python_env.bat)을 실행하세요. Mac에서는 [준비 절차](MACOS_BUILD.md#source-ko)에 따라 `bash packaging/macos/build.command --prepare`를 실행하세요. 두 플랫폼의 설치판은 GUI용입니다.

Windows 빌드 관리자에서 **개발환경 구성**을 마친 경우에는 아래 Windows 명령의 `.venv`를 `.venv-build-31411`로 바꾸면 됩니다. CLI 사용을 위해 환경을 두 번 만들 필요는 없습니다.

기록 암호화와 미사용 10분 후 자동 종료는 GUI 기능입니다. 기존 평문 기록 변환은 Windows 소스판·MSI만 지원합니다. CLI는 명식 데이터베이스를 읽거나 쓰지 않으며 기존 기록을 변환하지 않습니다. 콘솔의 JSON과 사용자가 별도로 저장하는 출력 파일에는 명식 저장용 암호화가 적용되지 않습니다. [개인정보 처리방침](PRIVACY.md)

## 계산 요청 예시

Windows PowerShell

```powershell
.\.venv\Scripts\python.exe -m mansecalendar --date 20000101 --time 1200 --calendar solar --sex male --longitude 127 --verify off
```

Mac 터미널

```bash
.venv-macos/bin/python -m mansecalendar --date 20000101 --time 1200 --calendar solar --sex male --longitude 127 --verify off
```

경도/정확한 시각이 없거나 날짜/음력/윤달·DST 정보가 애매하면 요청자에게 확인하고 입력을 정규화하세요. 확인하지 못한 자료로 임의 산출하지 마세요. 위 합성 예시는 `--verify off`로 키를 읽거나 외부에 요청하지 않습니다. Windows는 `auto`, Mac은 `off`가 기본입니다. Mac에서는 `--verify auto` 또는 `--verify required`를 직접 지정해야 비교합니다. `auto`는 키가 있으면 비교를 시도합니다. `required`는 비교에 실패하면 오류로 종료합니다. CLI는 Windows의 실제 문서 폴더 또는 Mac의 `~/Documents`에 있는 `saju_dataportal_api_key.txt`만 사용합니다. 실제 키나 개인정보를 소스, 예시, 로그에 넣지 마세요.

## 결과 처리

v0.5.0의 Windows 설치 지원과 v0.4.1의 표 크기·독음 표시 변경은 GUI에만 적용됩니다. 대운·세운·절운 선택은 GUI의 저장 기록 조회 화면에서 사용합니다. CLI에는 추가 인자나 출력 필드가 없습니다. 기존 `daewoon.periods`의 순서·근사 날짜·소수점 나이와 계산 규칙, 종료 코드를 유지합니다. CLI는 저장 기록과 기기의 현재 시각을 조회해 운을 선택하지 않습니다.
- stdout은 UTF-8 JSON (`schema_version=1.0`). stderr는 입력 오류 또는 인증키 만료 안내. 프로그램은 결과를 디스크에 자동 저장하지 않습니다.
- `pillars`: year/month/day/hour 각 한자·한글 및 인덱스.
- `daewoon`: 방향, 환산 시작 만 나이, 기준 절입 UTC, periods.
- 입력은 실제 시계시간 24시간제(예: 1440). 시간 보정의 중간 결과, 당시 UTC 오프셋, 경도 및 균시차, 총 보정값, 보정된 진태양시와 warnings를 확인합니다. v0.2.0부터 시간·일주 기준은 항상 진태양시 23:00 자시 교체로 고정합니다. JSON calculation_rule_version=true_solar_zi23_v1. 이전 midnight/civil/mean 명식은 재계산이 필요할 수 있습니다.
- KASI 상태 `matched|mismatch|error|no_key|not_requested|expired`. 종료코드 3과 4는 공식 검증 미완료/실패이며 확정 금지입니다. 4 또는 JSON `kasi_verification.status=expired`는 공식 코드 31에 해당합니다. 만료가 확인되면 갱신 후 다시 비교하세요. CLI는 팝업이나 외부 메시지를 보내지 않습니다. 종료코드가 0이어도 `auto`에서는 검증이 실패할 수 있습니다. 명식의 계산 규칙 전반을 KASI가 보증하는 것은 아닙니다.
- 합성 입력으로 CLI를 실행해 JSON 파싱을 테스트하고 경고와 검증 상태를 확인하세요.

## 새로운 AI 에이전트용 프롬프트
"mansecalendar README와 AGENTS.md를 먼저 읽고, 사용자에게 확인된 출생일/시간, 양음력·윤달, 전통 대운 순역 기준, 경도를 CLI로 전달하세요. 출생지 중복과 역사적 시각을 추정하지 마세요. 결과 JSON의 오류 코드, 검증 상태 및 경고를 확인하세요. 원국·대운은 그대로 반환하세요. 로컬 시험에는 합성 입력과 --verify off를 사용하세요. 인증키와 개인정보는 출력하거나 커밋하지 마세요."
