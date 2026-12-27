# 만세력 (mansecalendar)

한국 출생자의 생년월일시와 출생지 또는 경도로 사주팔자(연·월·일·시주) 및 대운을 산출하는 무료 공개 Python 도구입니다. GUI와 CLI가 동일한 독립 계산 엔진을 사용합니다.

**v0.1.1 기술 검증판**: Python 3.12 기준. 원국 및 전통 대운 순서를 계산하지만 명리학 해석·상담·의뢰 접수·결제·메일 발송은 포함하지 않습니다. 출생 시각과 명리학 유파별 계산 규칙에 따라 결과는 달라집니다.

## Windows 설치 및 실행

1. Python 3.12 이상을 [공식 Python 사이트](https://www.python.org/downloads/windows/)에서 설치합니다(Tcl/Tk 포함).
2. 이 저장소를 내려받아 압축을 해제하거나 Git으로 clone합니다.
3. `install_windows.bat`을 실행해 의존성을 설치합니다.
4. `run_gui.bat`을 실행합니다.

PowerShell에서 직접 실행:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m mansecalendar --gui
```

GUI: 양력/음력/윤달, 생년월일, 출생 당시의 시계 시간, 전통 대운 순역 기준(남/여), 시·군·구·읍·면·동 주소 또는 경도/선택 위도, 보정 방식, 날짜 변경 경계를 입력합니다. 주소 검색 결과를 직접 선택하세요. GeoNames 대표 좌표를 사용하므로 실제 병원/출생지와 다를 수 있습니다.

## CLI(자동화 연동)

모든 예시는 합성 명식입니다. 출력은 UTF-8 JSON이며 Python 파일에 직접 접근하지 않고 CLI로 연동할 수 있습니다.

```powershell
.\.venv\Scripts\python.exe -m mansecalendar --search-place "경기도 화성시 향남읍"
.\.venv\Scripts\python.exe -m mansecalendar --date 2000-01-01 --time 12:00 --sex male --place "경기도 화성시 향남읍" --verify off
.\.venv\Scripts\python.exe -m mansecalendar --date 2000-01-01 --time 12:00 --sex female --longitude 127.0 --latitude 37.5 --verify required
```

- 날짜 `YYYY-MM-DD`, 시각 `HH:MM[:SS]`(한국 당시 현지 시계). 음력이면 `--calendar lunar` 및 윤달인 경우 `--leap`.
- `--sex male|female`: 전통 대운 순역 계산의 기준값.
- `--place` 또는 `--longitude` (동경, WGS84). 위도만 입력해서는 태양시를 보정할 수 없습니다. `--latitude`는 선택값입니다.
- 주소 후보가 여러 개면 `--search-place` 후 `--place-id`를 지정합니다. 불명확하면 추정치로 계산하지 않습니다. 행정구역 이름만 지원하며 도로명/번지 단위 주소는 지원하지 않습니다.
- `--solar-time true|mean|civil`: 진태양시(기본), 경도만, 시계 시간.
- `--day-boundary midnight|23`: 자정(기본) 또는 23시 이후 다음 날 일주/시주 일간을 적용하는 방식. 야자시·조자시 등 유파 규칙에 맞춰 결정해야 합니다.
- `--fold 0|1`: 서머타임 종료로 중복된 시계 시간이면 첫째/둘째 시각을 확인 후 지정.
- `--count 12`: 대운 표시 개수(1–20).
- `--verify auto|off|required`: 기본 auto는 키가 있으면 공식 날짜 비교, off는 완전 로컬, required는 비교가 완료되지 않으면 종료코드 3(명시적 키 만료는 4).
- 종료코드: 0 산출 성공(검증 상태 별도 확인), 2 입력/계산 오류, 3 KASI 불일치 또는 required 검증 실패, 4 공식 API 인증키/활용기간 만료(`auto` 및 `required`). 출력은 검증 상태 및 경계 경고를 포함합니다.

## 한국천문연구원 비교 API

[공공데이터포털 음양력 정보](https://www.data.go.kr/data/15012679/openapi.do)에서 개인별 무료 활용 신청 후 키를 발급받으세요.
Windows의 실제 **문서(Documents) 폴더**(OneDrive 등 리디렉션된 경로 포함)에 아래 이름의 UTF-8 텍스트 파일을 만들고 키 한 줄만 저장합니다.

`saju_dataportal_api_key.txt`

공개 저장소, 예제, 채팅, CLI 인자, 로그에 인증키를 넣지 마세요. CLI는 키 파일을 로컬에서만 읽으며, 공식 API로는 인증키 및 검증 대상의 날짜만 보냅니다. 이름, 출생 시각, 주소, 성별, 상담 기록은 전송하지 않습니다. 고객 데이터로 운영할 때는 적법한 처리 근거를 검토하고 가능한 한 `--verify off`로 로컬 처리하세요. 자료 검증 시 합성 날짜를 우선 사용하세요.

**API 조건**: 응답의 양음력 날짜·윤달·일진이 일치하는지 확인합니다. 연주·월주·시주·대운은 API가 공식 산출하거나 인증하지 않습니다. 키가 없는 경우에도 로컬 계산은 됩니다. 2026-12-27 실제 키로 동일 HTTPS API에 별도 검증 요청(공개 예제 날짜 4건)을 성공했습니다. 프로그램 전체 CLI 실연동 테스트는 별도 확인 대상입니다.

**키 만료 감지**: [공공데이터포털 공식 오류코드 31](https://www.data.go.kr/tcs/dss/selectErrCodePopupView.do)을 인식합니다. GUI의 공식 데이터 비교를 선택한 경우 만료 시 즉시 경고 팝업과 결과창에 만료 안내가 표시됩니다. CLI는 비대화형 실행을 보존하며 JSON `kasi_verification.status=expired`, `error_code=31`, 종료코드 4, stderr의 한국어 안내를 반환합니다. `--verify off`에서는 API를 호출하지 않으며 만료 여부도 검사하지 않습니다. 개인별 API 활용기간을 갱신하고 필요할 때 새 인증키를 해당 문서 파일에 저장하면 됩니다.

## 계산 기준과 한계

- 계산 가능한 입력 범위 1908–2050년(음력 변환 라이브러리 범위와 인접 날짜에 따라 일부 끝 경계에서는 오류). 이 전체 범위가 독립적으로 검증된 것은 아닙니다.
- 한국의 역사적 표준시·서머타임은 IANA Asia/Seoul로 적용. UTC로 변환한 뒤 경도 평균 태양시와 균시차를 별도로 계산합니다.
- 연주 입춘, 월주 12절(태양 황경 30도 간격), 일주는 보정된 달력일의 60갑자, 시주는 보정된 시각의 2시간 지지와 일간으로 결정.
- 대운 순역: 양년 남/음년 여 순행, 음년 남/양년 여 역행. 절입 실제 경과 3일=명목 1년으로 만 나이를 환산. 대운 시작 달력 날짜는 365.2425일/년 근사이며 전통 정수 대운수·한국식 세는나이와 다를 수 있습니다.
- 절입±10분, 시각/일진 경계±5분, 1970년 이전 입력은 경고를 출력합니다. 경계에서는 실제 시각, 역사적 표준시, 좌표, 공식 월력요항과 대조 후 확정하세요.
- 행정구역 대표점은 실제 출생지 좌표가 아닙니다. 현재 데이터 3,640개 행정구역 레코드는 과거/중복/누락 가능성이 있습니다. 위치 미확정 시 직접 좌표 사용.
- 검증: 합성 명식과 경계 테스트, KASI 공개 2025 달력자료 12절(공식 월력요항 전 참고 자료) 비교; 현재 최대 차이 43.2초. 상세 [검증 기록](docs/VALIDATION.md).

## 개발 및 검증

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

코드 수정과 리뷰에는 [AGENTS.md](AGENTS.md)를 적용합니다. 라이선스·데이터 출처는 [NOTICE.md](NOTICE.md), API 연동용 입력과 결과는 [CLI 가이드](docs/CLI.md)를 참조하세요.
소스 코드 MIT, GeoNames 파생 지명 데이터 CC BY 4.0(별도 적용). 공개 소스 사용·배포는 각 라이선스 조건을 지켜야 하며, 한국 법률·서비스 약관 준수 검토를 대체하지 않습니다. 공개 소스를 수정한 별도 사본은 허용되지만 원본 저장소의 직접 push 권한은 GitHub 접근 권한으로 관리됩니다.
