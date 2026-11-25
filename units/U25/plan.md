# U25 플랜: 공용 로직 정리

## 지금 상태

- 데이터 읽기: `src/store.js`의 `resolveDataPath`·`readData`. 거래 레코드는 검사하지 않는다. 명령마다 `--data ''` 거부 → `resolveDataPath` → `readData` → `Array.isArray(transactions)` 검사를 따로 한다(add·edit·rm·list·summary·category·budget·export).
- 스키마: `migrateVersionOne`(store.js:30)이 결과에 `CURRENT_VERSION`을 붙인다. `version === 1`일 때만 부른다.
- 파싱: `src/input.js`의 `parseDate`·`parseAmount`, `src/transaction.js`의 `parseId`는 null을 돌려준다. `parseTags`는 UsageError를 던진다. 오류 문구(날짜·금액·`--type`·번호)는 명령마다 다시 쓴다. `monthPattern`은 summary.js:10에 있다.
- 업무 로직이 명령 `run()` 안에 있다: 목록 필터·정렬은 list.js `showTransactions`/`loadTransactions`(search·export가 list.js를 import), 월 집계는 summary.js:68-90, 예산 사용은 budget.js:24-34, 분류별 건수는 category.js:17, 거래 만들기·고치기는 add.js·edit.js.
- 구분: `'expense'`/`'income'` 비교와 `지출`/`수입` 표시가 transaction.js:5, list.js:100-109, category.js:15, category.js(src):19, store.js:35, summary.js:71에 흩어져 있다. list 합계는 수입이 아니면 지출로 센다(이체도 지출이 된다).
- 명령 표: `src/cli.js:5-16`에 손으로 적는다. help 테스트(`test/cli.test.js:21`)가 전체 목록 문자열을 하드코딩한다.
- 테스트: 9개 파일에 `binPath`·`spawnSync` 실행·`mkdtempSync` 픽스처가 따로 있다. 기대값에 `version: 2`를 하드코딩한다(add·edit·rm·category·store·budget·summary).

## 재사용과 자리

새 파일: `src/types.js`, `src/report.js`, `src/listing.js`, `src/registry.js`, `test/helpers.js`, `test/report.test.js`.

| 무엇 | 자리 | 비고 |
|---|---|---|
| 구분 상수·표시 이름 | `src/types.js` | `TYPES = ['expense', 'income']`(입력으로 받는 값), `RECORD_TYPES = [...TYPES, 'transfer']`(파일에 있을 수 있는 값), `TYPE_LABELS = { expense: '지출', income: '수입', transfer: '이체' }` |
| 파싱과 그 오류 문구 | `src/input.js` | 모두 UsageError를 던진다(아래 "정한 것" 1). `parseId`(transaction.js), `parseTags`(transaction.js), `parsePeriod`(list.js), `monthPattern`(summary.js)을 여기로 옮긴다 |
| 데이터 읽기 | `src/store.js` | `loadData(options, usage)` → `{ filePath, data }`. `readData`가 `transactions` 배열과 각 레코드를 검사한다. `MIGRATIONS` 사슬 |
| 거래 만들기·고치기·목록 | `src/transaction.js` | `buildTransaction`, `applyChanges`, `filterTransactions`, `describeTransaction`(이미 있음) |
| 월 집계·예산 사용 | `src/report.js` | `summarizeMonth`, `budgetUsage` |
| 분류별 건수 | `src/category.js` | `countCategories`를 category 명령에서 옮긴다. `findCategoryIndex`는 `TYPES`를 쓴다 |
| 명령 표 | `src/registry.js` | `src/commands/*.js`를 읽어 표를 만든다 |
| 출력 | `src/format.js` | `formatWon`·`formatPercent`·`formatTable` 그대로 쓴다 |
| 테스트 도우미 | `test/helpers.js` | `binPath`, `runCli`, `tempData`, `transaction` 등 |

명령 모듈(`src/commands/*.js`)은 `parseOptions` → input.js 파서 → `loadData` → 공용 함수 → `writeData`/출력만 한다. 다른 명령 모듈을 import하지 않는다.

## 요구사항(완료 조건)

1. `loadData(options, usage)`(빈 `--data` 거부, 경로 결정, 읽기)를 두고 모든 명령이 쓴다. `readData`가 거래 레코드를 검사한다: `id` 양의 정수, `date` 있는 날, `type` 아는 값, `amount` 양의 정수, `category`·`account`·`memo` 문자열, `tags` 문자열 배열. 틀리면 `오류: 데이터 파일을 읽을 수 없습니다: <경로> (거래 #<id>: <무엇>)`, 종료 1, 스택 없음.
2. `filterTransactions`, `summarizeMonth`, `buildTransaction`/`applyChanges`를 `src/` 공용 모듈에 두고 값을 돌려준다. 명령 모듈은 인자 해석과 출력만 한다. `search`는 `list` 명령 모듈을 import하지 않는다.
3. 구분 상수와 표시 이름이 한 모듈(`src/types.js`)에 있다. 목록 합계의 "지출"은 `expense`만 센다.
4. 날짜·달·금액·구분·id 해석과 오류 문구가 `src/input.js`에 있고 명령마다 다시 쓰지 않는다. 실패 방식은 UsageError 던지기 하나다. `monthPattern`도 input.js에 있다.
5. 스키마 올리기가 버전 n → n+1 함수를 차례로 적용하는 사슬이다. 테스트는 `CURRENT_VERSION`을 import하고 현재 버전 숫자를 하드코딩하지 않는다.
6. 자식 프로세스 실행·임시 데이터 파일 도우미가 `test/helpers.js`에 있고 테스트 파일들이 쓴다.
7. 명령 표를 `src/commands/` 모듈들에서 만든다(각 모듈이 이름·한 줄 설명·help 순서를 내보낸다). help 테스트는 그 표로 기대값을 만든다. 새 명령을 더할 때 `src/cli.js`, `test/cli.test.js`를 고치지 않아도 된다.
8. 프로젝트 `AGENTS.md`에 "구조" 절: 명령 모듈은 인자 해석과 출력만, 업무 로직은 값을 돌려주는 공용 모듈, 같은 검증·문구·도우미가 두 번째로 필요해지면 공용으로 뺀다, 테스트 도우미는 `test/helpers.js`.
9. 테스트: 거래 레코드 검증(각 필드), 공용 함수 단위 테스트(필터, 월 집계), 이체가 있어도 목록 지출 합계에 들어가지 않음(데이터 파일에 직접 넣어 확인).
10. 위 말고 사용자에게 보이는 동작은 바꾸지 않는다. 기존 테스트는 통과하고, 구조 때문에 고치는 테스트는 확인 내용을 줄이지 않고 옮긴다.

## 커밋

### 1. 테스트 도우미를 test/helpers.js로 모은다

- 파일: `test/helpers.js`(새로), `test/*.test.js` 전부
- helpers.js가 내보내는 것(필요한 만큼만):
  - `binPath`
  - `runCli(args, { env, input } = {})`: `spawnSync(process.execPath, [binPath, ...args], { encoding: 'utf8', env })`, `assert.ifError(result.error)` 후 결과를 돌려준다. export.test처럼 바이트가 필요한 곳은 `encoding` 옵션을 받는다.
  - `tempDir(t, prefix)`: `mkdtempSync` + `t.after(rmSync)`
  - `writeJson(path, value)` / `readJson(path)`
  - `testEnv(directory, overrides)`: `GAGYEBU_DATA`를 임시 폴더로, `GAGYEBU_TODAY`를 지운 env
- 각 테스트 파일의 `fixture`는 남겨도 되지만 안에서 위 도우미를 쓴다. 파일마다 `spawnSync`·`mkdtempSync`·`binPath`를 다시 정의하지 않는다(`grep -n "spawnSync\|mkdtempSync\|bin/gagyebu" test/*.test.js`가 비어야 한다. export.test의 파이프 닫힘 테스트에 쓰는 `spawn`만 예외).
- 기대값의 `version: 2`를 `CURRENT_VERSION`(store.js에서 import)으로 바꾼다. 입력 픽스처의 `version: 1`(옛 파일을 일부러 만드는 것)은 그대로 둔다.
- 테스트 본문의 단언은 바꾸지 않는다.
- 확인: `npm test` 통과, 테스트 수가 커밋 전과 같다.

### 2. 데이터 읽기를 loadData 한 곳으로 모으고 거래 레코드를 검사한다

- 파일: `src/store.js`, `src/commands/*.js`(데이터를 읽는 모든 명령), `test/store.test.js`, 깨지는 픽스처가 있는 테스트 파일들, `test/helpers.js`
- store.js:
  - `MIGRATIONS = { 1: (data) => ({ ...data, categories }) }`처럼 버전 n의 데이터를 받아 n+1 모양을 돌려주는 함수 표. `readData`는 `for (let v = version; v < CURRENT_VERSION; v += 1) data = { ...MIGRATIONS[v](data), version: v + 1 }`. 마이그레이션 함수는 `CURRENT_VERSION`을 쓰지 않는다.
  - `readData`가 `transactions` 배열 검사(문구 `transactions가 올바르지 않습니다`)와 레코드 검사를 한다. 검사 순서: 버전 → 올리기 → categories → budgets → transactions → 각 레코드.
  - 레코드 검사 문구(`<무엇>`): `id가 양의 정수가 아닙니다`, `date가 있는 날이 아닙니다`, `type을 알 수 없습니다: <값>`, `amount가 양의 정수가 아닙니다`, `category가 문자열이 아닙니다`, `account가 문자열이 아닙니다`, `memo가 문자열이 아닙니다`, `tags가 문자열 배열이 아닙니다`. `date`는 input.js의 `isValidDate`, `type`은 `RECORD_TYPES`(커밋 3 전이면 store.js 안의 배열로 두고 커밋 3에서 types.js로 옮긴다).
  - 레코드가 객체가 아니거나 `id`가 틀리면 `#<id>`를 쓸 수 없으므로 `거래 <n>번째: …`(1부터 센 자리)로 쓴다. 예: `(거래 3번째: id가 양의 정수가 아닙니다)`, `(거래 2번째: 객체가 아닙니다)`.
  - `tags`가 없는 레코드(태그 기능 전에 만든 레코드)는 `[]`로 채워 돌려준다(정한 것 3).
  - `loadData(options, usage)`: `options.data === ''`이면 `UsageError('--data 값이 비었습니다', usage)`, 아니면 `filePath = resolveDataPath(options.data)`, `{ filePath, data: readData(filePath) }`를 돌려준다.
- 명령: 모든 `resolveDataPath`+`readData`+`Array.isArray(transactions)` 상용구를 `loadData`로 바꾼다. 명령 안의 `transactions가 올바르지 않습니다` DataError를 지운다. add의 `nextId` 검사는 남긴다(커밋 4에서 `buildTransaction`으로 간다).
  - 빈 `--data` 검사가 다른 인자 검사보다 늦어져 같은 입력에 다른 오류가 먼저 나오면 기존 테스트가 잡는다. 기존 순서를 지키도록 `loadData`를 부르는 자리를 고른다.
- 테스트(store.test.js에 더한다):
  - 레코드 각 필드마다 틀린 값 하나씩(id 0·"1"·1.5, date `2026-02-30`·없음, type `refund`, amount 0·-1·"1000", category·account·memo 숫자, tags `"a"`·`[1]`): 종료 1(명령으로 실행) 또는 DataError(직접 호출), 정확한 문구, stderr에 `at ` 줄 없음.
  - `type: 'transfer'` 레코드는 받는다.
  - `tags` 없는 레코드는 `tags: []`로 읽힌다.
  - 사슬: `MIGRATIONS`에 1부터 `CURRENT_VERSION - 1`까지 빠짐없이 있다. 버전 1 파일을 읽으면 `version`이 `CURRENT_VERSION`이다.
  - `loadData({ data: '' }, usage)`가 UsageError(문구·usage)를 던진다.
- 깨지는 기존 픽스처: 레코드 필드가 빠진 픽스처(summary.test의 `february` 등은 `id`·`account`·`memo`가 없다, store.test의 `{ version: 2, categories }`는 `transactions`가 없다)는 helpers.js의 `transaction(overrides)`(기본값 `account: '현금', memo: '', tags: []`, id는 호출자가 준다)로 채운다. 단언은 그대로 둔다.
- summary.test의 `amount: 0` 레코드: 이제 데이터 오류다. 그 테스트에서 0원 레코드를 빼고, "금액 0원 레코드는 종료 1과 `amount가 양의 정수가 아닙니다`" 단언을 그 자리에 더한다(정한 것 4).
- 확인: `npm test`. `grep -n "resolveDataPath\|transactions가 올바르지" src/commands/` 결과가 비어야 한다.

### 3. 구분과 입력 해석을 한 모듈씩으로 모은다

- 파일: `src/types.js`(새로), `src/input.js`, `src/transaction.js`, `src/category.js`, `src/store.js`, `src/commands/*.js`, `test/input.test.js`, `test/transaction.test.js`
- types.js: `TYPES`, `RECORD_TYPES`, `TYPE_LABELS`. 코드의 `'expense' || 'income'` 비교와 `'지출'`/`'수입'` 표시를 이것으로 바꾼다(`grep -n "'지출'\|'수입'\|!== 'income'\|!== 'expense'" src/`가 types.js만 남긴다).
- input.js: 모든 파서가 `(text, usage)`를 받아 값을 돌려주거나 UsageError를 던진다. 오류 문구는 지금 명령에 있는 것을 그대로 옮긴다.
  - `parseAmount(text, usage)`: `금액은 양의 정수여야 합니다: <text>`
  - `parseDate(text, usage, subject = '날짜는')`: `<subject> YYYY-MM-DD·MM-DD·M/D·오늘·어제·그제 중 하나의 있는 날이어야 합니다: <text>`. list의 `--from은`·`--to는`도 이 함수로 낸다.
  - `parsePeriod(options, usage)`: list.js에서 옮긴다.
  - `parseMonth(text, usage)` + `monthPattern`: `--month는 YYYY-MM 형식의 달이어야 합니다: <text>`
  - `parseType(text, usage)`: `--type은 expense 또는 income이어야 합니다: <text>`
  - `parseId(text, usage)`: `번호는 양의 정수여야 합니다: <text>`
  - `parseTags(values, usage)`: transaction.js에서 옮긴다.
  - `isValidDate`, `today`는 그대로.
- 명령은 위 함수만 부르고 같은 문구를 다시 쓰지 않는다(`grep -n "양의 정수여야\|있는 날이어야\|expense 또는 income\|YYYY-MM 형식" src/commands/`가 비어야 한다. 사용법 문자열 안의 `expense|income`은 제외).
- 테스트: input.test.js·transaction.test.js의 null 기대를 `assert.throws(…, { message, usage })`로 바꾼다. 거부 사례는 하나도 빼지 않는다. `parseType`, `parseMonth`, `parseId`의 받는 값·거부 값 사례를 더한다.
- 확인: `npm test`, 위 grep 둘.

### 4. 거래 목록·월 집계·거래 만들기를 공용 함수로 뺀다

- 파일: `src/transaction.js`, `src/report.js`(새로), `src/category.js`, `src/commands/{add,edit,list,search,export,summary,budget,category}.js`, `test/transaction.test.js`, `test/report.test.js`(새로), `test/list.test.js`
- `filterTransactions(transactions, { from, to, type, category, tags = [], query })` → 날짜·id 순으로 정렬한 새 배열. `query`는 search의 소문자 포함 검사(메모·분류·`#태그`). list·search·export가 이것을 쓴다. search·export는 list.js를 import하지 않는다.
- 목록 출력(표·합계 줄)은 list와 search가 같이 쓰므로 공용으로 뺀다: `listTotals(transactions)` → `{ count, income, expense }`(`expense`는 `type === 'expense'`만)를 transaction.js에 두고, 표 만들기·출력 함수는 `src/format.js` 옆이 아닌 명령 쪽 공용 출력 모듈 하나(`src/commands/` 밖, 예: `src/listing.js`의 `printTransactions(list, { json })`)에 둔다. list.js와 search.js는 인자 해석 뒤 이것을 부른다.
- `summarizeMonth(transactions, budgets, month)` → 지금 summary `--json`이 내는 객체(`{ month, income, expense, net, expenseByCategory, incomeByCategory }`)와 같은 모양. 표·제목은 summary.js에 남는다. 거래가 없는지는 결과(`expenseByCategory`·`incomeByCategory`가 빔)로 판단한다.
- `budgetUsage(transactions, budgets, month)` → 지금 budget list의 `entries`. report.js에 둔다.
- `countCategories(transactions, type)` → src/category.js로 옮긴다.
- `buildTransaction(data, { date, type, amount, category, memo, tags })` → 새 거래(`id = data.nextId`, `account: '현금'`). `nextId` 검사(지금 문구 그대로)와 없는 분류 검사(DataError, 지금 문구 그대로)를 한다. `data`를 바꾸지 않는다. add.js는 돌려받은 거래를 넣고 `nextId`를 올려 쓴다.
- `applyChanges(data, id, changes)` → 바뀐 새 거래. 없는 거래·없는 분류 DataError(지금 문구). `data`를 바꾸지 않는다. edit.js가 자리를 바꿔 쓴다.
- 테스트:
  - transaction.test.js: `filterTransactions`(기간 경계 포함, 구분, 분류, 태그 여럿 모두 포함, query 대소문자, 정렬: 같은 날은 id 순), `buildTransaction`(id·기본 계좌, 없는 분류·틀린 nextId 오류, 입력 data 안 바뀜), `applyChanges`(일부 필드, 구분만 바꿔 분류가 맞지 않을 때 오류, 없는 id, 입력 안 바뀜), `listTotals`(이체는 지출·수입 어디에도 안 들어감).
  - report.test.js: `summarizeMonth`(다른 달 제외, 이체 제외, 분류 정렬, 비율, 예산·초과, 거래 없는 달), `budgetUsage`.
  - list.test.js: 데이터 파일에 `type: 'transfer'` 레코드를 직접 넣고 `list` 합계 줄의 지출이 그 금액을 빼고 나오는지(그리고 수입에도 없는지) 확인한다.
- 확인: `npm test`. `grep -n "from './list.js'\|from \"./list.js\"" src/commands/`가 비어야 한다.

### 5. 명령 표를 commands 폴더에서 만들고 구조 관례를 적는다

- 파일: `src/registry.js`(새로), `src/cli.js`, `src/commands/*.js`, `src/commands/help.js`, `test/cli.test.js`, `AGENTS.md`
- 각 명령 모듈이 `export const name = 'add'`, `summary`(이미 있음), `export const order = 20`을 내보낸다. 순서 값은 지금 help 순서대로 10 간격(help 10, add 20, list 30, search 40, edit 50, rm 60, category 70, summary 80, export 90, budget 100). 병렬 단위가 사이 값을 쓸 수 있다.
- registry.js: `readdirSync(new URL('./commands/', import.meta.url))`의 `.js` 파일을 `await import`하고 `order`로 정렬해 `{ [name]: module }` 표를 내보낸다. 이름이나 순서가 겹치면 시작할 때 Error로 멈춘다(개발자 실수이므로 사용자 문구 아님).
- cli.js는 손으로 적은 표를 지우고 registry를 쓴다. help.js는 받은 표 그대로 쓴다.
- cli.test.js의 help 테스트는 registry를 import해서 기대 문자열(`  ${name.padEnd(width)}  ${summary}`)을 만든다. 첫 줄·빈 줄 형식 단언은 그대로 둔다. 표에 지금 10개 명령이 모두 있는지 확인하는 단언은 두지 않는다(새 명령마다 고치게 되므로). 대신 registry 단언: 이름이 파일명과 같다, 순서가 겹치지 않는다, 모든 모듈이 `run`·`summary`를 가진다.
- AGENTS.md에 "구조" 절(요구사항 8의 네 가지, 그리고 모듈 자리 한 줄씩: 파싱 `src/input.js`, 데이터 `src/store.js`의 `loadData`, 구분 `src/types.js`, 거래 `src/transaction.js`, 집계 `src/report.js`, 새 명령은 `src/commands/<이름>.js`에 `name`·`summary`·`order`·`run`을 내보내면 등록된다).
- 확인: `npm test`. 시험 삼아 `src/commands/zz.js`를 만들어 `gagyebu help`에 나오고 `npm test`가 통과하는지 본 뒤 지운다(커밋하지 않는다).

## 점검 항목

공통
- `npm test` 통과. 기존 테스트의 단언을 지우거나 느슨하게 하지 않았다(옮기거나 정한 것 4처럼 바꾼 것만 있다).
- 사용자에게 보이는 출력·문구·종료 코드가 아래 바뀐 것 말고 같다: 이체가 목록 지출 합계에서 빠짐, 깨진 레코드가 데이터 오류(종료 1)가 됨, add에 `transactions`가 배열이 아닌 파일을 주면 `transactions가 올바르지 않습니다`(정한 것 2), 이체 레코드의 구분 표시가 `이체`(정한 것 5).
- `src/commands/*.js`가 다른 명령 모듈을 import하지 않는다.
- `src/commands/*.js`에 `resolveDataPath`, `readData`, `transactions가 올바르지`, `양의 정수여야`, `있는 날이어야`, `expense 또는 income`(사용법 제외), `monthPattern`, `'지출'`, `'수입'`이 없다.
- 공용 함수(`filterTransactions`, `summarizeMonth`, `budgetUsage`, `buildTransaction`, `applyChanges`, `listTotals`, `countCategories`)는 console을 쓰지 않고 입력 객체를 바꾸지 않는다.
- 새 코드에 스택이 보이는 길이 없다: 깨진 데이터는 DataError, 틀린 인자는 UsageError.

데이터 읽기(`readData`/`loadData`)
- 레코드 8개 필드 각각 틀리면 `오류: 데이터 파일을 읽을 수 없습니다: <경로> (거래 #<id>: <무엇>)`, 종료 1, stdout 비어 있음, stderr 한 줄.
- 객체가 아닌 레코드, 틀린 id는 `거래 <n>번째: …`.
- `transfer` 레코드는 받고, `tags` 없는 레코드는 `[]`.
- 빈 `--data` → 종료 2, `오류: --data 값이 비었습니다`와 그 명령 사용법.
- 파일이 없으면 지금처럼 빈 데이터(`version: CURRENT_VERSION`).

스키마
- `MIGRATIONS`는 n → n+1 함수만 갖고 `CURRENT_VERSION`을 쓰지 않는다. 테스트에 현재 버전 숫자 리터럴이 없다(`grep -n "version: 2" test/`가 비어야 한다).

명령
- `add`/`edit`/`rm`/`list`/`search`/`export`/`summary`/`category`/`budget`: 모르는 옵션·남는 인자·빠진 인자·틀린 값 → 종료 2, 문구는 커밋 전과 같다.
- `list`/`search`: 합계 줄 `N건, 수입 X원, 지출 Y원`의 지출은 `expense`만.
- `search`가 list.js를 쓰지 않아도 `list`와 같은 표·합계 형식을 낸다.
- `help`: 출력은 지금과 같다(같은 순서, 같은 칸). 새 명령 파일을 더하면 cli.js·cli.test.js를 고치지 않고 나온다.

## 정한 것

1. 실패 방식은 "UsageError 던지기"로 맞췄다. 모든 호출자가 null을 받자마자 UsageError를 던지고 있어서 던지는 쪽이 복사를 없앤다. 대신 파서가 `usage`를 받는다.
2. `transactions` 배열 검사는 `readData`로 옮겨 문구를 `transactions가 올바르지 않습니다` 하나로 한다. add만 `nextId 또는 transactions가 올바르지 않습니다`를 냈는데, `transactions`가 틀린 경우에는 이제 다른 명령과 같은 문구가 된다. `nextId`가 틀린 경우는 add가 지금 문구 그대로 낸다(nextId는 add만 쓰므로 readData에서 막으면 list 같은 읽기 명령이 새로 실패한다).
3. `tags`가 없는 레코드는 오류가 아니라 `[]`로 채운다. 태그는 스키마 버전을 올리지 않고 더해졌으므로 그 전에 만든 파일에는 `tags`가 없고(search.test의 `income` 픽스처가 그 예), 이를 오류로 하면 실제 사용자 파일을 못 읽게 된다. 다른 필드는 첫 add부터 늘 썼으므로 없으면 오류다.
4. summary.test의 `amount: 0` 레코드는 이제 깨진 데이터다. 0원 분류를 숨기는 단언은 그런 데이터가 들어올 수 없게 되어 뜻이 없어졌으므로, 같은 레코드가 종료 1과 문구를 내는지 확인하는 단언으로 바꾼다. `categoryBreakdown`의 `amount !== 0` 거름도 지운다.
5. 구분 표시 이름에 `transfer: '이체'`를 같이 둔다. 요청은 지출·수입만 말하지만, 이체를 합계에서 빼면서 표에는 `지출`로 보이면 모순이다. 이체 레코드는 손으로 넣은 파일에만 있어 지금 사용자 영향은 없다. 입력(`--type`)은 여전히 expense·income만 받는다(이체 기능은 뒤 단위).
6. 레코드 오류에 `#<id>`를 쓸 수 없는 경우(객체 아님, id 틀림)는 `거래 <n>번째`로 쓴다.
7. 명령 표는 폴더를 읽어 만든다(`readdirSync` + 동적 import). 명령마다 한 줄씩 적는 색인 파일을 두면 병렬 단위가 그 파일에서 다시 부딪힌다.
8. `budgetUsage`, `countCategories`, `listTotals`도 공용으로 뺀다. 요청이 이름을 든 것은 셋이지만 "명령 모듈은 인자 해석과 출력만"을 지키려면 같이 나와야 한다.
9. 감사가 든 다른 문제(`GAGYEBU_TODAY=bad`가 종료 2, `--help은` 조사, `assertUsageError`가 문구를 안 봄, 파일 권한 보존 등 과잉 구현)는 완료 조건에 없어 이 단위에서 다루지 않는다. 문구는 다음 단위.
