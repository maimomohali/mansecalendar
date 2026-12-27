# Third-party notices / 출처 및 라이선스

자체 소스코드: MIT. 아래의 데이터 및 외부 라이브러리는 각각 별도 조건을 따릅니다. 소스 코드를 복제하지 않고 공개 라이브러리를 버전 고정 의존성으로 사용했습니다.

| 구성 | 버전/원저작자 | 라이선스 / 근거 |
|---|---|---|
| astronomy-engine | 2.1.19, Don Cross | [MIT](https://github.com/cosinekitty/astronomy/blob/master/LICENSE) |
| korean-lunar-calendar | 0.4.0, Jinil Lee | [MIT, 프로젝트](https://github.com/usingsky/korean_lunar_calendar_py) |
| tzdata | 2026.6, Python tzdata maintainers | Apache-2.0 (배포 패키지 LICENSE), [프로젝트](https://github.com/python/tzdata), IANA TZDB 데이터 별도 public-domain notice |
| Python / Tcl/Tk | 사용자 설치 런타임, 본 저장소에 미포함 | [Python 라이선스](https://docs.python.org/3/license.html), [Tcl/Tk 라이선스](https://www.tcl-lang.org/software/tcltk/license.html) |
| GeoNames | KR.zip, 2026-12-27 snapshot | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), [공식 데이터 제공 및 상업 사용 허용 안내](https://www.geonames.org/export/) |
| KASI 음양력 정보 | data.go.kr 서비스 15012679 | [이용허락범위 제한 없음, 무료](https://www.data.go.kr/data/15012679/openapi.do). 개별 키, 이용 조건·트래픽 준수 |

## GeoNames 데이터 표시
Data sourced from [GeoNames](https://www.geonames.org/), licensed under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). **Not covered by the repository MIT license.** Attribution remains required for redistribution. Source: [South Korea KR.zip](https://download.geonames.org/export/dump/KR.zip), SHA-256 03dcbeb04646f1cdddbba6659d14391b01f96c9ac4aa69828c61407dc1483995. Changes: selected KR ADM1/2/3 records with Korean aliases, simplified names and parent names, coordinates, IDs and source modification date, converted into gzip-compressed CSV (`scripts/build_places.py`). 3,640 records. Not authoritative, may be outdated/incomplete; no affiliation or endorsement.

## 확인 및 한계
- 설치된 휠의 라이선스와 버전을 확인했습니다. 현재 외부 실행 의존성 세 패키지의 라이선스 사본은 `licenses/`에 보관합니다. Python/Tk 자체 또는 실행 바이너리는 배포하지 않습니다. 향후 EXE·설치 프로그램은 별도 라이선스/보안 검토가 필요합니다.
- KASI 자료의 절입/음양력 사실값 일부만 검증용 숫자로 사용했으며 교재·보고서·영상·상업적 이용이 제한된 원문/이미지 등은 포함하지 않습니다.
- [대한민국 저작권법](https://www.law.go.kr/LSW/lsInfoP.do?lsId=000798), [Codex 리뷰 지침](https://developers.openai.com/blog/custom-code-review-rules-for-codex). 적법성에 대한 최종 법률 보증은 아닙니다.
