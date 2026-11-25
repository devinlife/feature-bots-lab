# U23 지출 통계 — 플랜

## 지금 상태

- `src/input.js`: `parseDate`(입력 편의 해석: YYYY-MM-DD·MM-DD·M/D·오늘·어제·그제), `parsePeriod(options, usage)`(--from/--to 해석, 둘 다 있을 때만 순서 검사), `today()`(`GAGYEBU_TODAY` 반영).
- `src/transaction.js`: `filterTransactions(transactions, { from, to, type })` — 기간·구분 필터 후 날짜·id 순 정렬.
- `src/report.js`: `monthlyTotals`(달 한정으로 분류별 Map을 만든다), `categoryBreakdown(categories, total)`(금액 내림차순·분류명 순, `{ category, amount, ratio, count }`), `summarizeMonth`, `summarizeYear`.
- `src/format.js`: `formatWon`, `formatPercent`, `formatTable`. `src/options.js`: `parseOptions`. `src/errors.js`: `UsageError`, `unexpectedArgument`. `src/store.js`: `loadData`.
- 명령 모듈 꼴은 `src/commands/summary.js`·`report.js`를 따른다. 테스트 도우미는 `test/helpers.js`(`runCli`, `assertUsageError`, `tempDir`, `testEnv`, `writeJson`, `transaction`).

## 재사용과 자리

- 기간 해석: `parsePeriod`를 확장해 쓴다(새 파서를 만들지 않는다). 날짜 해석·오류 문구는 `parseDate` 그대로.
- 지출 거르기: `filterTransactions(transactions, { from, to, type: EXPENSE })` — 이체·수입 제외와 날짜·id 정렬을 그대로 얻는다.
- 분류 순위: `categoryBreakdown`을 그대로 쓴다. 분류별 Map을 만드는 부분은 `monthlyTotals` 안에 묻혀 있으므로, 거래 목록을 받아 분류별 Map을 만드는 `groupByCategory(transactions)`를 `src/report.js`에 빼고 `monthlyTotals`가 그것을 쓰게 한다(커밋 1).
- 새 업무 로직 `summarizeSpending(transactions, from, to)`는 `src/report.js`에 둔다. 값만 돌려준다.
- 출력: `formatWon`, `formatPercent`, `formatTable`. 명령 `src/commands/stats.js`는 인자 해석과 출력만 한다.

## 요구사항

- 사용법: `gagyebu stats [--from <날짜>] [--to <날짜>] [--json] [--data <경로>]`. 기본은 이번 달 1일~오늘. 날짜는 입력 편의 해석(`parseDate`).
- 보이는 것: 기간 일수, 지출 건수, 지출 합계, 일평균 지출(합계 ÷ 기간 일수, `Math.round`), 가장 큰 지출 3건(날짜, 금액, 분류, 메모), 요일별 지출 합계와 건수(월~일 7개 모두), 지출이 없던 날 수, 분류 순위 상위 5개(금액, 비율).
- 이체·수입은 넣지 않는다. 지출이 없으면 `<기간> 동안 지출이 없습니다.` 한 줄.
- `--json`: 위 값을 담은 객체.
- 기간 일수와 요일은 `YYYY-MM-DD` 끼리 `Date.UTC`로 계산(로컬 시간대 영향 없음).
- 테스트: 일평균 반올림, 상위 3건 동률(금액 같으면 날짜·id 순), 요일 집계(한 주 전체), 지출 없는 날, 빈 기간, 기간 오류.

## 커밋

### 1. 분류별 묶기를 공용 함수로 뺀다

- `src/report.js`: `groupByCategory(transactions)` → `Map<category, { category, amount, count }>`를 내보내고 `monthlyTotals`가 유형별로 이것을 쓰게 한다. 동작 변화 없음.
- 테스트: 기존 `test/report.test.js`, `test/summary.test.js`가 그대로 통과(새 테스트 없음).
- 확인: `npm test`.

### 2. 기간 기본값과 지출 통계 계산을 더한다

- `src/input.js`: `parsePeriod(options, usage, { closed = false } = {})`. `closed`이면 `to ??= today()`, `from ??= <to의 달> 1일`로 채운 뒤 기존 순서 검사(`--from이 --to보다 늦습니다: …`)를 한다. 기존 호출부는 그대로.
- `src/report.js`: `summarizeSpending(transactions, from, to)`가 돌려주는 값:
  ```
  { from, to, days, count, total, dailyAverage,
    top: [{ id, date, amount, category, memo }] (최대 3),
    weekdays: [{ weekday: '월', amount, count }, … '일'] (항상 7개),
    daysWithoutExpense,
    categories: [{ category, amount, ratio, count }] (최대 5) }
  ```
  - `days` = (UTC(to) − UTC(from)) / 하루 + 1. `dailyAverage` = `Math.round(total / days)`.
  - `top`: 지출을 금액 내림차순, 같으면 날짜·id 오름차순(`filterTransactions` 정렬 뒤 안정 정렬).
  - 요일: `new Date(date + 'T00:00:00Z').getUTCDay()`를 월=0…일=6으로 옮긴다.
  - `daysWithoutExpense` = `days` − 지출이 있는 서로 다른 날짜 수.
  - `categories`: `categoryBreakdown(groupByCategory(지출), total).slice(0, 5)`.
- 테스트 `test/report.test.js`(단위):
  - 일평균 반올림: 합계 10,000 / 3일 → 3333, 합계 5 / 2일 → 3(.5 올림).
  - 상위 3건 동률: 같은 금액 4건(날짜 다름, 같은 날짜에 id 다름) → 날짜·id 순으로 3건.
  - 요일 집계: 2026-11-23(월)~2026-11-29(일) 매일 지출 → 7요일 각각 금액·건수, 월~일 순.
  - 지출 없는 날: 7일 중 3일에 지출(한 날 2건) → 4.
  - 이체·수입·기간 밖 거래 제외, 분류 6개 → 상위 5개와 비율.
  - 빈 기간: count 0, total 0, dailyAverage 0, top [], weekdays 7개 모두 0, daysWithoutExpense = days, categories [].
- 테스트 `test/input.test.js`: `parsePeriod(…, { closed: true })` 기본값(오늘 기준 달 1일~오늘, `--to`만 → 그 달 1일~to, `--from`만 → from~오늘), `--from`이 오늘보다 늦고 `--to` 없음 → `UsageError`.
- 확인: `npm test`.

### 3. stats 명령을 더한다

- `src/commands/stats.js`: `name = 'stats'`, `order = 82`(summary 80과 report 85 사이), `summary = '기간의 지출 통계를 보여 줍니다.'`, `USAGE = '사용법: gagyebu stats [--from <날짜>] [--to <날짜>] [--json] [--data <경로>]'`.
  - `parseOptions(values: from, to, data / flags: json, help)` → `--help` → 남는 인자 `unexpectedArgument` → `parsePeriod(options, USAGE, { closed: true })` → `loadData` → `summarizeSpending`.
  - `--json`: 결과 객체를 `JSON.stringify(result, null, 2)`(지출이 없어도 객체).
  - 지출 없음: `${from} ~ ${to} 동안 지출이 없습니다.` 한 줄.
  - 그 밖의 출력(빈 줄로 구역을 나눈다):
    ```
    2026-11-01 ~ 2026-11-26 (26일)
    지출 12건, 합계 345,000원, 일평균 13,269원
    지출 없는 날 17일

    가장 큰 지출
    <formatTable: 날짜, 금액(오른쪽), 분류, 메모>

    요일별
    <formatTable: 요일, 금액(오른쪽), 건수(오른쪽)> 월~일 7줄

    분류 상위
    <formatTable: 분류, 금액(오른쪽), 비율 formatPercent(오른쪽)>
    ```
- 테스트 `test/stats.test.js`(CLI, `GAGYEBU_TODAY` 고정, 임시 데이터):
  - 기본 기간(이번 달 1일~오늘)과 위 텍스트 출력 전체 비교.
  - `--from 2/3 --to 어제` 입력 편의 해석.
  - `--json` 객체 전체 비교, 빈 기간 `--json`도 객체.
  - 빈 기간(이체만 있는 기간 포함) → `<from> ~ <to> 동안 지출이 없습니다.` 한 줄.
  - 기간 오류: 잘못된 `--from`, `--from` > `--to`, 모르는 옵션, 남는 인자 → `assertUsageError`(종료 2, 메시지와 사용법).
  - `--help` → 사용법 한 줄, 종료 0.
  - `test/cli.test.js`의 명령 목록·순서 검사가 그대로 통과.
- 확인: `npm test`, `GAGYEBU_TODAY=2026-11-26 node bin/gagyebu.js stats --data <임시>`로 눈으로 확인.

## 점검 항목

- `stats`: 모르는 옵션·남는 인자·잘못된 날짜·`--from` > `--to` → 종료 2, stdout 비고 stderr `오류: …`와 사용법 한 줄.
- `stats`: 데이터 읽기 오류 → 종료 1(`loadData` 그대로).
- `stats`: 옵션 없이 → 오늘이 속한 달 1일~오늘. `--to`만 → 그 달 1일~to. `--from`만 → from~오늘.
- `stats`: `type === 'expense'`만 센다. 이체·수입은 건수·합계·요일·분류 어디에도 없다.
- `summarizeSpending`: `days`는 양 끝 포함. 일평균은 `Math.round(total / days)`. 요일과 일수는 UTC 산술로만(로컬 `Date` 생성자에 날짜 문자열을 넘기지 않는다).
- `summarizeSpending`: `top`은 금액 내림차순, 동률이면 날짜·id 오름차순, 최대 3건. `categories`는 `categoryBreakdown` 순서, 최대 5개, `ratio`는 전체 지출 합계 대비.
- `summarizeSpending`: `weekdays`는 지출이 없어도 월~일 7개.
- `stats --json`: 결과 객체 그대로, 지출이 없어도 객체(안내 문구 아님).
- 지출 없음 텍스트는 정확히 `<from> ~ <to> 동안 지출이 없습니다.` 한 줄.
- 업무 계산은 `src/report.js`, 기간 해석은 `src/input.js`에만 있다. `stats.js`에 집계 루프나 날짜 파싱을 새로 쓰지 않는다.
- 분류별 묶기는 `groupByCategory` 한 곳. `monthlyTotals`와 `summarizeSpending`이 같이 쓴다.
- 사용자에게 보이는 문구와 커밋 메시지는 한국어. `npm test` 통과.

## 정한 것

- `--data <경로>`를 받는다: SPEC상 모든 명령의 데이터 경로 관례.
- `--to`만 주면 시작은 그 달 1일: "이번 달 1일"을 그대로 두면 지난 날짜 `--to`가 늘 순서 오류가 된다.
- `--from`만 주면 끝은 오늘. 오늘보다 늦은 `--from`은 순서 오류.
- `<기간>` 표기는 `YYYY-MM-DD ~ YYYY-MM-DD`.
- `--json`은 지출이 없어도 같은 모양의 객체: 기계 판독 출력이 경우마다 모양을 바꾸지 않게.
- 메모가 빈 지출은 메모 칸을 비운다. 태그는 보이지 않는다(요청이 메모만 말함).
- 명령 순서 82: 요약(summary 80)과 연간 보고(report 85) 사이.
