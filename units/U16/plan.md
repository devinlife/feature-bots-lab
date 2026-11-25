# U16 연간 보고 — 구현 플랜

## 지금 상태

- `src/report.js`: `summarizeMonth(transactions, budgets, month)`가 한 달의 `income`·`expense`·`net`과 `expenseByCategory`(금액 내림차순, 동률은 분류 이름순)를 돌려준다. 이체는 `TYPES`(수입·지출)만 세므로 이미 빠진다.
- `src/commands/summary.js`(order 80): `parseOptions` → `parseMonth` → `loadData` → `summarizeMonth` → 표 또는 `--json`. 사용법 오류는 `UsageError(msg, USAGE)`.
- `src/input.js`: `parseMonth`, `today()`(`GAGYEBU_TODAY`로 고정 가능). 연도 파서는 없다.
- `src/format.js`: `formatWon`, `formatTable(rows, { right })`(한글 두 칸).
- 테스트: `test/report.test.js`(공용 집계 단위 테스트), `test/summary.test.js`(CLI, `fixture`·`runCli`·`testEnv`·`transaction` 사용), `test/input.test.js`.

## 재사용과 자리

- 집계: `summarizeMonth`를 그대로 12번 부른다(`budgets`는 `{}`). 달별 수입·지출·차액과 1위 분류는 이 결과에서만 꺼낸다. `monthlyTotals`를 새로 돌리거나 거래를 따로 더하지 않는다 → summary와 숫자가 어긋날 수 없다.
- 새 업무 로직 `summarizeYear(transactions, year)`는 `src/report.js`에 둔다(값을 돌려주는 공용 함수). 합계·평균·1위 분류 계산도 여기서 한다.
- 연도 파싱 `parseYear(text, usage)`는 `src/input.js`에 `parseMonth` 옆에 둔다.
- 데이터 읽기 `loadData(options, USAGE)`, 옵션 `parseOptions`, 출력 `formatWon`·`formatTable`, 구분 이름 `TYPE_LABELS`를 쓴다.
- 명령 `src/commands/report.js`는 인자 해석과 출력만 한다.
- 테스트는 `test/helpers.js`의 `runCli`·`tempDir`·`testEnv`·`writeJson`·`transaction`을 쓴다. 다른 명령에서 빼낼 복사 코드는 없다.

## 요구사항

- 사용법: `gagyebu report [--year YYYY] [--json] [--data <경로>]`. `--year` 없으면 올해(`today()` 기준).
- 표: 1월~12월 12줄, 줄마다 수입·지출·차액·지출 1위 분류(금액). 거래 없는 달도 0으로 보인다. 맨 아래 합계 줄, 그 아래 `월평균 지출 <금액>원`.
- 월평균 지출 = 연간 지출 합 / 거래가 있는 달 수, 원 미만 반올림(`Math.round`). 거래가 있는 달이 없으면 0.
- 이체는 넣지 않는다.
- `--json`: `{ year, months: [{ month: "YYYY-MM", income, expense, net, topCategory }], total: { income, expense, net }, averageExpense }`.
- 월 요약과 같은 집계 함수(`summarizeMonth`)를 쓰고, 같은 달 숫자가 `summary`와 같음을 테스트로 대조한다.
- 테스트: 빈 해, 일부 달만 있는 해, 1위 분류 동률(이름순), 평균 반올림, summary와 대조.

## 커밋

### 1. 한 해의 달별 수입·지출을 집계하는 공용 함수를 더한다

- `src/report.js`: `summarizeYear(transactions, year)` 추가. 01~12월 각각 `summarizeMonth(transactions, {}, `${year}-${mm}`)`를 불러 `{ month, income, expense, net, topCategory }`를 만든다. `topCategory`는 `expenseByCategory[0]`의 `{ category, amount }`, 지출이 없으면 `null`. `total`은 months 합, `averageExpense`는 수입 또는 지출이 있는 달 수로 나눠 `Math.round`(0달이면 0). 반환 `{ year, months, total, averageExpense }`(`year`는 문자열 `"2026"`이 아니라 숫자 2026).
- `src/input.js`: `parseYear(text, usage)` — `/^\d{4}$/`가 아니면 `UsageError('--year는 YYYY 형식의 연도여야 합니다: <값>', usage)`, 맞으면 숫자로 돌려준다.
- 테스트 `test/report.test.js`:
  - 빈 거래 → 12달 모두 0·`topCategory: null`, total 0, averageExpense 0.
  - 일부 달(예: 2월·5월)만 있는 해 → 그 달만 값, 나머지 0. 다른 해 거래와 이체는 빠진다.
  - 1위 동률: 같은 달 `식비`·`교통` 같은 금액 → `교통`.
  - 평균 반올림: 지출 있는 달 3개 합 10,000 → 3,333(내림 쪽), 지출 있는 달 2개 합 3 → 2(.5 올림).
  - 수입만 있는 달도 "거래가 있는 달"로 센다.
- 테스트 `test/input.test.js`: `parseYear('2026')` → 2026, `'26'`·`'2026-01'`·`'abcd'` → UsageError.
- 확인: `npm test`.

### 2. 연간 보고 명령 report를 더한다

- `src/commands/report.js`: `name='report'`, `order=85`, `summary='한 해의 달별 수입·지출을 보여 줍니다.'`, `USAGE='사용법: gagyebu report [--year YYYY] [--json] [--data <경로>]'`. summary 명령과 같은 흐름: `parseOptions({ values: ['year','data'], flags: ['json','help'] })` → 남는 인자 오류 → `parseYear(options.year ?? today().slice(0, 4), USAGE)` → `loadData` → `summarizeYear`.
  - `--json`: 결과를 `JSON.stringify(result, null, 2)`.
  - 표: 첫 줄 `<YYYY>년`, 그 아래 `formatTable` 머리 `['월', '수입', '지출', '차액', '지출 1위']`, 줄 `['1월', 수입, 지출, 차액, '식비 40,000원' 또는 '-']`, 마지막 `['합계', …, '']`. 금액 칸 1~3 오른쪽 맞춤. 표 아래 `월평균 지출 3,333원`. 빈 해도 같은 표(0원)를 보인다.
- 테스트 `test/report-command.test.js`(summary.test.js의 fixture 꼴):
  - `--year 2026 --json` 전체 결과 deepEqual(일부 달, 이체·다른 해 섞임).
  - 표 출력 전체 문자열 대조(칸 맞춤, `-`, 합계 줄, 월평균 줄).
  - 빈 해 표: 12달 0원, `월평균 지출 0원`.
  - 기본 연도: `GAGYEBU_TODAY=2025-06-01`이면 `year: 2025`.
  - summary 대조: 같은 데이터로 거래가 있는 각 달마다 `summary --month YYYY-MM --json`의 `income`·`expense`·`net`·`expenseByCategory[0]`(category·amount)가 `report --json`의 그 달과 같다.
  - 사용법 오류: `--year 26`, `--month 2026-01`(모르는 옵션), 남는 인자 → 종료 2, stderr `오류: …` + 사용법 한 줄, stdout 빈 문자열.
  - `--help` → 사용법 한 줄, 종료 0.
- `test/cli.test.js`의 help 목록 테스트가 명령 표에서 만들어지므로 따로 고칠 일은 없을 것이다. 깨지면 기대값만 맞춘다.
- 확인: `npm test`, 임시 데이터로 `node bin/gagyebu.js report --year 2026 --data <tmp>` 눈으로 확인.

## 점검 항목

- `summarizeYear`: 달별 값은 `summarizeMonth` 결과에서만 꺼낸다(거래 배열을 직접 더하는 코드가 없다).
- `summarizeYear`: 이체·다른 해 거래가 어떤 숫자에도 들어가지 않는다.
- `summarizeYear`: `months`는 늘 12개, `month`는 `YYYY-MM`, 거래 없는 달은 `income/expense/net 0`, `topCategory null`.
- `summarizeYear`: `topCategory` 동률은 분류 이름순(`summarizeMonth`의 정렬을 그대로 따름).
- `summarizeYear`: `averageExpense = Math.round(total.expense / 거래 있는 달 수)`, 거래 있는 달 0개면 0. 거래 있는 달 = 수입 또는 지출이 0이 아닌 달.
- `report`: 모르는 옵션·남는 인자·잘못된 `--year` → 종료 2, stderr `오류: …`와 `사용법: gagyebu report [--year YYYY] [--json] [--data <경로>]` 한 줄, stdout 없음.
- `report`: 데이터 파일 오류 → 종료 1(`loadData`가 처리).
- `report`: 금액은 `formatWon`(쉼표 + `원`), 표는 `formatTable`로 칸을 맞춘다. 문구는 합니다체.
- `report`: `--year` 없으면 `today()`의 연도.
- `report --json`: 키가 `{ year, months, total, averageExpense }` 정확히 그것.
- `report`: `--help`가 사용법을 보이고 `gagyebu help` 목록에 나온다.
- 테스트는 임시 폴더 데이터만 쓴다.

## 정한 것

- `topCategory` 모양: `{ category, amount }` 또는 `null`. 요청이 "지출 1위 분류(금액)"라 둘 다 담고, 없는 달은 null이 JSON에서 가장 분명하다.
- `year`는 JSON에서 숫자. `--year`가 연도 하나라 숫자가 자연스럽고, `month`는 요청대로 문자열.
- "거래가 있는 달": 수입이나 지출이 있는 달(이체만 있는 달은 아님). 이체를 넣지 않는다는 조건과 맞춘다.
- 빈 해도 안내문 대신 0으로 채운 표를 보인다. 요청이 "거래가 없는 달도 0으로 보인다"고 한다.
- 1위 칸이 빈 달은 `-`. 텍스트 표에서 빈 칸보다 읽기 쉽다.
- 명령 순서 `order=85`(summary 80과 export 90 사이, 보고 명령끼리 모은다).
- 명령 테스트 파일 이름은 `test/report-command.test.js`. `test/report.test.js`는 이미 공용 모듈 테스트다.
