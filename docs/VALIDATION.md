# 초기 검증 기록 (2026-12-27)

- Linux Python 3.12.16, 고정 의존성 설치 후 18개 unittest 통과, pip check 정상.
- KASI [2025 달력자료](https://astro.kasi.re.kr/life/post/calendarData?year=2025)의 12절 분 단위 공개 참고값과 UTC 절입을 비교. 모든 차이 120초 이내, 최대 43.2초. 이 자료는 공식 월력요항 전 참고용이라고 표시되어 있으므로 전체 연도 정확도는 보증하지 않음.
- 2025년 7월25일 윤6월1일, 8월23일 갑자일, 12월20일 계해일을 공개 자료와 비교.
- 합성 날짜로 입춘 경계, 자정/23시, 경도, 1954년 UTC+8:30, 1988년 DST 중복/누락, 음력 윤달, 대운 순역, 주소 중복, JSON/보고서/모의 API 오류 테스트.
- 실제 KASI HTTPS 연결 확인(2026-12-27, 별도 로컬 검증 요청): serviceKey 파라미터로 2015-01-01, 2024-01-01, 2025-07-25, 2025-08-23 조회. 모두 HTTP 200 / resultCode 00. 음력/일진 응답은 공개 예제·참고값과 일치. 키는 로그 및 저장소에 포함하지 않음. 공개 CLI의 실제 인증키 결합 실행은 후속 검증 사항.
- GitHub Actions Windows 테스트: [run 52071334960](https://github.com/maimomohali/mansecalendar/actions/runs/52071334960) 성공. Windows Python 3.12 의존성 설치, pip check, 18개 unittest 및 Tk GUI를 생성하여 계산 버튼 실행→표시 결과 확인하는 스모크 테스트 통과. 화면 배치의 육안 QA·사용자 PC 직접 실행·실제 Documents 리디렉션은 아직 미검증.
- 다른 만세력 앱(천을귀인 등)과 대운 교차비교, 과거 시간대 전체, 출생 시각 경계의 공식 월력요항 비교는 후속 검증 게이트. 유료 상담 상용 승인 전 통과 필요.


## v0.1.1 인증키 만료 감지 (2026-12-27)
- [Windows CI](https://github.com/maimomohali/mansecalendar/actions/runs/52072572965) 성공. 단위·CLI 검증 20개와 GUI 스모크 테스트(정상 계산/만료 경고 호출) 통과.
- 모의 HTTP 200/403 오류 XML의 공식 코드 31을 감지하고 일반 403/코드 30은 만료로 판단하지 않음. CLI 종료코드 4, JSON status expired, stderr 안내 검증. GUI 팝업 호출과 결과 문구 검증.
- 실제 키를 만료시키지 않았으며, 향후 별도 상담 자동화의 운영자 메시지 전달은 이 공개 프로그램에 포함하지 않음.


## v0.2.0 입력 단계와 고정 진태양시 기준 (2026-12-27)
- [Windows CI](https://github.com/maimomohali/mansecalendar/actions/runs/52075253958) 성공: 단위/CLI 테스트 22개 및 GUI 스모크 테스트 통과.
- 1단계 날짜·24시간제 4자리 HHMM 검증(2460 거부), Next→2단계, Back 입력 유지, 주소 검색과 경도 선택 활성/비활성, 보정된 진태양시 표시 확인. GUI 인증키 만료 경고 회귀 테스트 통과.
- 동경 127°E 및 합성 균시차로 보정 후 22:59:59 해시/전일주, 23:00:00 자시/다음 일주를 검증. 실제 2024-01-01 시계 23:30/23:40과 다음 날 00:40의 원국 경계를 비교. 진태양시와 23시 기준만 GUI 및 CLI에서 허용.
- Windows CI에서 Tk 입력·상태·결과 확인 완료, 사용자 화면 배치 육안 확인은 별도입니다.


## v0.2.1 GUI 디자인 및 윤달 선택 개선 (2026-12-27)
- Codex Cloud에서 두 페이지 레이아웃/글꼴/컴팩트 입력 폭과 음력 평달·윤달 선택 로직 개선. 계산 엔진 자체의 변경 없음.
- [Windows CI](https://github.com/maimomohali/mansecalendar/actions/runs/52077484925) 성공: 단위·회귀 테스트 26개, GUI 실행 및 페이지 전환, 윤달 유효성/선택 초기화, KASI 모의 만료 팝업 통과.
- [1단계 미리보기](gui-date.png), [2단계 미리보기](gui-result.png). 합성 날짜만 사용한 실제 Linux Tk 창 화면을 검토; Windows 실물 PC의 배치는 미검증.
