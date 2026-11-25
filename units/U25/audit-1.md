# 외부 감사 1 (U01–U08, U10 병합본, Opus 서브에이전트, 읽기 전용)

## 구조
- 데이터 읽기 상용구 6벌: `--data ''` 거부 → resolveDataPath → readData → transactions 배열 검사가 add.js:49-59, edit.js:72-83, rm.js:33-41, list.js:54-63, summary.js:48-56, category.js:100-108에 복사.
- 파싱 오류 문구 복사: 날짜(add.js:47, edit.js:60, list.js:39/43), --type(add.js:40, edit.js:47, list.js:49, category.js:98), 금액(add.js:35, edit.js:42), "예상하지 않은 인자" 11곳.
- 파서 계약 불일치: parseDate/parseAmount/parseId는 null을 돌려주고 parseTags(transaction.js:11)는 UsageError를 던진다. monthPattern이 summary.js:10에 따로 있다.
- search.js:2가 list.js의 showTransactions(필터+출력 혼합)를 가져다 쓴다.
- 구분 이분법이 transaction.js:5, list.js:101, category.js:15 등에 흩어져 있다.

## SPEC 관례
- 지킴: 종료 코드 0/1/2, `오류:` 한 줄 + 해당 명령 사용법, 원자적 쓰기(읽기 전용 폴더에서 EACCES 종료 1, 원본 보존), --json.
- 위반: transfer가 list 합계에서 지출로 셈해짐(list.js:92-96, transaction.js:5). 깨진 거래 레코드에 스택 추적(summary.js:61 TypeError, list `text is not iterable`, search toLowerCase) — readData가 레코드를 검사하지 않음. `GAGYEBU_TODAY=bad`가 종료 2에 일반 안내(input.js:24-27). 조사 오류 `--help은`, `--clear-tags은`(options.js:34, U01 r3 minor를 고치지 않고 테스트가 굳힘: cli.test.js:52, edit.test.js:220). 명사구 오류("알 수 없는 옵션 --x").

## 테스트 품질
- add.test.js:36-41 assertUsageError가 메시지를 보지 않아 :166-176의 25개 거부 사례가 다른 이유로 종료 2여도 통과.
- category.test.js:65가 공백을 하나로 줄여 칸 맞춤을 확인하지 못함.
- version 2와 파일 전체 deepEqual 하드코딩 6곳(스키마를 올리면 깨짐).
- 자식 프로세스·픽스처 도우미가 9개 파일에 따로.

## 과잉 구현
- store.js:87-121 파일 권한 보존(U02 리뷰 minor에서 시작), cli.js:18 CR/LF 이스케이프, 기원 0·96년 처리, `--data ~`.

## 남은 단위에 해가 큰 순서
1. 업무 로직이 명령 run() 안에 갇혀 console.log로 출력(summary.js:58-75, list.js:36-77, add.js:32-63, edit.js:37-95) → 리팩터링 단위.
2. 구분 이분법 흩어짐, 이체가 지출로 셈 → 리팩터링에 포함, U14 요청서에 명시.
3. 데이터 읽기 6벌과 레코드 검증 부재 → loadData와 레코드 검증.
4. 스키마 올리기가 단계 사슬이 아님(store.js:41이 결과에 CURRENT_VERSION을 붙임) → 단계 사슬, 테스트는 CURRENT_VERSION import.
5. 복사를 막는 규칙 부재 → bot 규칙(구현자: 두 번째 복사는 공용으로, test/helpers.js; 리뷰어: 같은 코드 grep, 범위 밖은 major).
