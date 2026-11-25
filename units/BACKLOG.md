# 작업 단위 목록

owner가 한 단위씩 `units/<단위>/request.md`를 쓰고 `tools/send-unit.sh <단위>`로 Planner에게 넘긴다. 앞 단위의 결과를 보고 다음 요청을 고칠 수 있다.

| 단위 | 제목 | 요지 |
| --- | --- | --- |
| U01 | CLI 골격 | `bin/gagyebu.js`, 명령 분배, `help`, `--version`, 모르는 명령은 종료 2 |
| U02 | 데이터 저장소 | 경로 결정(`--data`·`GAGYEBU_DATA`·기본), 원자적 쓰기, 빈 파일 초기값, 손상 파일 오류 |
| U03 | 거래 추가 | `add <금액>` 구분·분류·날짜·메모, 검증 |
| U04 | 거래 목록 | 표 출력, 기간 필터, 날짜순, `--json` |
| U05 | 입력 편의 | 날짜 `오늘`·`어제`·`MM-DD`, 금액 `12,000`·`1만2천` |
| U06 | 수정·삭제 | `edit <id>`, `rm <id>` |
| U07 | 분류 관리 | `category add/list/rm`, 기본 분류, 미등록 분류 거부, 쓰는 분류 삭제 거부 |
| U08 | 월 요약 | `summary --month` 수입·지출·차액, 분류별 합계 |
| U09 | 예산 | `budget set/list/rm`, 요약에 사용률과 초과 표시 |
| U10 | 검색과 태그 | `search <글>`, `--tag`, 태그 필터 |
| U11 | CSV 내보내기 | `export --csv`, 기간 필터, 따옴표 규칙 |
| U12 | CSV 가져오기 | `import <파일>`, 검증, 중복 감지, `--dry-run` |
| U13 | 계좌 | `account add/list/rm`, 거래의 계좌, 스키마 버전 올리기 |
| U14 | 이체와 잔액 | `transfer`, `balance` |
| U15 | 반복 거래 | `recurring add/list/rm/apply`, 중복 없이 생성 |
| U16 | 연간 보고 | `report --year` 월별 표 |
| U17 | 막대 차트 | `summary --chart` 분류별 지출 막대 |
| U18 | 되돌리기 | `undo`, 최근 변경 이력 |
| U19 | 백업·복원 | `backup`, `restore <파일>` |
| U20 | 웹 서버와 API | `serve --port`, `/api/transactions`, `/api/summary` |
| U21 | 웹 보고서 | 월 선택, 요약과 거래 표 페이지 |
| U22 | 웹 거래 추가 | 폼과 POST, 검증 오류 표시 |
| U23 | 통계 | `stats` 일평균·최대 지출·분류 순위 |
| U24 | 사용 설명서와 끝-끝 시험 | README 사용법, 시나리오 테스트 |
