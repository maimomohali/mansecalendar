# AI/자동화 연동 가이드

별도 비공개 상담 시스템의 프로그램에서 이 공개 CLI를 subprocess로 호출할 수 있습니다. 소스에 개인 데이터·상담 지침·키를 추가하지 마세요. 고객 대상 운영 전에 별도 적법성·개인정보 보호·상담 품질 검증이 필요합니다.

## 계산 요청 예시
```powershell
.\.venv\Scripts\python.exe -m mansecalendar --date 20000101 --time 1200 --calendar solar --sex male --longitude 127 --verify required
```
경도/정확한 시각이 없거나 날짜/음력/윤달·DST 정보가 애매하면 요청자에게 확인하고 입력을 정규화하세요. 확인하지 못한 자료로 임의 산출하지 마세요. 실제 고객 정보에는 가능하면 `--verify off`를 사용하고 공공 API 검증은 합성 표본으로 수행하세요.

## 결과 처리

v0.4.0의 대운·세운·절운 선택은 GUI의 저장 기록 조회 화면에서 사용합니다. CLI에는 추가 인자나 출력 필드가 없습니다. 기존 `daewoon.periods`의 순서·근사 날짜·소수점 나이와 계산 규칙, 종료 코드를 유지합니다. CLI는 저장 기록과 Windows 현재 시각을 조회해 운을 선택하지 않습니다.
- stdout은 UTF-8 JSON (`schema_version=1.0`). stderr는 입력 오류 또는 인증키 만료 안내. 프로그램은 결과를 디스크에 자동 저장하지 않습니다.
- `pillars`: year/month/day/hour 각 한자·한글 및 인덱스.
- `daewoon`: 방향, 환산 시작 만 나이, 기준 절입 UTC, periods.
- 입력은 실제 시계시간 24시간제(예: 1440). 시간 보정의 중간 결과, 당시 UTC 오프셋, 경도 및 균시차, 총 보정값, 보정된 진태양시와 warnings를 확인합니다. v0.2.0부터 시간·일주 기준은 항상 진태양시 23:00 자시 교체로 고정합니다. JSON calculation_rule_version=true_solar_zi23_v1. 이전 midnight/civil/mean 명식은 재계산이 필요할 수 있습니다.
- KASI 상태 `matched|mismatch|error|no_key|not_requested|expired`. 종료코드 3과 4는 공식 검증 미완료/실패이며 확정 금지입니다. 4 또는 JSON `kasi_verification.status=expired`는 공식 코드 31에 해당합니다. 비공개 상담 자동화는 이 상태를 감지하면 운영자에게 만료 알림(동일 장애 중복 알림 방지)을 보내고 갱신을 기다리세요. 이 공개 프로그램은 Windows 팝업이나 외부 메시지를 CLI에서 보내지 않습니다. 0이어도 `auto` 에서는 검증 실패 가능. 명식의 계산 규칙 전반을 KASI가 보증하는 것은 아닙니다.
- 개인정보 없는 입력으로 실제 CLI를 실행해 JSON 파싱을 테스트한 후 활용하세요. 확인되지 않은 결과는 명리 통변에 넘기지 말고 사람이 확인하도록 처리하세요.

## 새로운 AI 에이전트용 프롬프트
"mansecalendar README와 AGENTS.md를 먼저 읽고, 사용자에게 확인된 출생일/시간, 양음력·윤달, 전통 대운 순역 기준, 경도를 CLI로 전달하세요. 출생지 중복과 역사적 시각을 추정하지 마세요. 결과 JSON의 오류 코드, 검증 상태 및 경고를 확인하세요. 원국·대운은 그대로 반환하고 해석·외부 연락·고객 기록 저장은 별도 명시된 업무에서만 수행하세요. 인증키는 지정된 Documents 파일 경로를 프로그램이 읽게 하고 절대 키 값이나 상담 기록을 출력 또는 커밋하지 마세요."
