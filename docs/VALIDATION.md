# 초기 검증 기록 (2026-12-27)

- Linux Python 3.12.16, 고정 의존성 설치 후 18개 unittest 통과, pip check 정상.
- KASI [2025 달력자료](https://astro.kasi.re.kr/life/post/calendarData?year=2025)의 12절 분 단위 공개 참고값과 UTC 절입을 비교. 모든 차이 120초 이내, 최대 43.2초. 이 자료는 공식 월력요항 전 참고용이라고 표시되어 있으므로 전체 연도 정확도는 보증하지 않음.
- 2025년 7월25일 윤6월1일, 8월23일 갑자일, 12월20일 계해일을 공개 자료와 비교.
- 합성 날짜로 입춘 경계, 자정/23시, 경도, 1954년 UTC+8:30, 1988년 DST 중복/누락, 음력 윤달, 대운 순역, 주소 중복, JSON/보고서/모의 API 오류 테스트.
- 실제 KASI 요청: 인증키 미제공으로 미실행. 모의 XML만 테스트.
- GitHub Actions Windows 테스트: [run 52071334960](https://github.com/maimomohali/mansecalendar/actions/runs/52071334960) 성공. Windows Python 3.12 의존성 설치, pip check, 18개 unittest 및 Tk GUI를 생성하여 계산 버튼 실행→표시 결과 확인하는 스모크 테스트 통과. 화면 배치의 육안 QA·사용자 PC 직접 실행·실제 Documents 리디렉션은 아직 미검증.
- 다른 만세력 앱(천을귀인 등)과 대운 교차비교, 과거 시간대 전체, 출생 시각 경계의 공식 월력요항 비교는 후속 검증 게이트. 유료 상담 상용 승인 전 통과 필요.
