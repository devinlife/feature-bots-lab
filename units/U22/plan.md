# U22 플랜: 웹에서 거래 추가

## 지금 상태

- `src/commands/add.js`: 인자 해석 뒤 `parseAmount`·`parseType`·`parseCategory`·`parseNonemptyOption`·`parseDate`/`today`·`parseTags`(모두 `src/input.js`)를 차례로 부르고, `loadData` → `buildTransaction`(`src/transaction.js`, 없는 분류·계좌면 `DataError`) → `push`, `nextId += 1` → `writeData`.
- `src/store.js`: `writeData(filePath, data)`는 모듈 변수 `commandSummary`(`cli.js`가 `setCommandSummary(describeCommand([명령, ...인자]))`로 넣음)가 있을 때만 이력을 남긴다. `serve` 실행 중에는 그 값이 `serve …`이고, 테스트처럼 `createServer`를 직접 부르면 `undefined`다.
- `src/server.js`: `routes` Map(경로 → GET 처리 함수)과 `createServer`. 처리는 동기이고 GET만 받는다(그 밖은 405). `/`만 HTML, 나머지는 JSON. `queryOptions(params, names)`가 모르는 매개변수를 400으로 거르고 빈 값을 `undefined`로 바꾼다.
- `src/web.js`: `escapeHtml`, `page`, `renderReportPage({ summary, transactions, balances })`, `renderErrorPage`. 폼은 없다.
- 테스트: `test/server.test.js`의 `fixture(t)`(임시 데이터, `createServer`, `request`/`html`/`cli` 도우미), `test/web.test.js`, `test/history.test.js`, `test/add.test.js`.

## 재사용과 자리

- 해석·검증: `parseAmount`, `parseType`, `parseCategory`, `parseNonemptyOption`, `parseDate`, `today`, `parseTags`, `parseMonth`, `parseId`(`src/input.js`). 새로 만들지 않는다.
- 거래 만들기·설명: `buildTransaction`, `describeTransaction`(`src/transaction.js`).
- 데이터: `loadData`, `writeData`, `describeCommand`(`src/store.js`). 이력은 `writeData`가 남기는 기존 경로만 쓴다.
- 화면: `escapeHtml`, `page`, `TYPE_LABELS`(`src/types.js`).
- 쿼리·폼 해석: `server.js`의 `queryOptions`를 폼 본문에도 그대로 쓴다(빈 값 → 기본값, 모르는 칸 → 400).
- **공용으로 빼기(커밋 1)**: `add.js`의 "원본 문자열 → 거래 필드" 해석 순서를 `src/transaction.js`의 `parseTransactionFields(raw, usage)`로 옮기고 CLI `add`와 웹이 같이 쓴다. `src/input.js`가 아니라 `transaction.js`에 두는 까닭: 기본값 `DEFAULT_CATEGORY`·`DEFAULT_ACCOUNT`가 필요한데 `transaction.js`는 이미 둘을 가져온다(`input.js`에 두면 `category.js`와 순환 의존 위험).
- 웹 쓰기 경로는 `server.js` 안의 POST 처리 함수 하나로 둔다(명령 모듈 자리: 해석 → 공용 함수 → 저장). 업무 로직은 새로 만들지 않는다.

## 요구사항(요청의 완료 조건)

1. 보고서 화면 위쪽(요약 `<dl>` 앞)에 거래 추가 폼: 금액, 구분(지출·수입), 분류(그 구분의 등록된 분류 `<select>`), 날짜(`<input type="date">`, 기본 오늘), 계좌(`<select>`), 메모, 태그(쉼표로 구분). 모든 칸에 `<label>`.
2. `POST /transactions`(`application/x-www-form-urlencoded`): CLI `add`와 같은 해석·검증 함수로 저장(금액 입력 편의 포함: `1만2천`, `12,000원` 등). 성공하면 303, `Location: /?month=YYYY-MM&added=<id>`(그 거래 날짜의 달). 그 화면은 `추가했습니다: #<id> …` 알림을 보인다.
3. 검증 오류면 저장하지 않고 400으로 같은 화면을 다시 그리고, 입력한 값을 칸에 남기며 오류 문구를 폼 위에 보인다. 오류 난 칸은 `aria-describedby`로 오류 문구에 잇는다.
4. 웹에서 더한 거래도 되돌리기 이력에 남는다(`command`는 `web add …`).
5. CSRF: 폼에 서버 시작 때(`createServer` 호출 때) 만든 무작위 토큰을 숨은 칸으로 두고 POST에서 확인. 틀리거나 없으면 403. `Origin` 머리가 있고 `http://127.0.0.1:<포트>`가 아니면 403.
6. 본문이 10KB(10240바이트)를 넘으면 413.
7. 테스트: 성공 흐름(303과 저장), 각 검증 오류의 400과 입력값 유지, 토큰·Origin 403, 413, undo 이력.

범위 밖: 수정·삭제 화면, 로그인.

## 커밋

### 1. 거래 입력 해석을 공용 함수로 두고 add가 쓴다

- `src/transaction.js`: `parseTransactionFields({ amount, type, category, account, date, memo, tags }, usage)` 추가. 원본 문자열(빠진 칸은 `undefined`, `tags`는 문자열 배열)을 받아 `{ amount, type, category, account, date, memo, tags }`를 돌려준다.
  - `amount === undefined` → `UsageError('금액이 없습니다', usage)`; 그 밖은 `parseAmount`.
  - `type ?? EXPENSE` → `parseType`, `category ?? DEFAULT_CATEGORY` → `parseCategory`, `account ?? DEFAULT_ACCOUNT` → `parseNonemptyOption(…, 'account', …)`, `date === undefined ? today() : parseDate(…)`, `memo ?? ''`, `parseTags(tags ?? [], usage)`.
  - 각 칸의 `UsageError`에 `field` 속성(`'amount'|'type'|'category'|'account'|'date'|'tags'`)을 붙여 다시 던진다. 문구는 바꾸지 않는다. 검사 순서는 지금 `add.js`와 같게: 금액 → 구분 → 분류 → 계좌 → 날짜 → 태그.
- `buildTransaction`: `requireCategoryIndex`·`requireAccount`가 던진 `DataError`에 `field`(`'category'`/`'account'`)를 붙여 다시 던진다(문구 그대로). `requireNextId` 오류에는 붙이지 않는다.
- `src/commands/add.js`: 해석 부분을 `parseTransactionFields({ amount: input, ...options, tags: options.tag }, USAGE)` 한 번으로 바꾼다. `args.length === 0`의 "금액이 없습니다"와 남는 인자 검사, `validateDataOption`(태그 검사 전 자리 → 이제 `parseTransactionFields` 뒤; 아래 점검 항목 참고)은 명령에 남긴다.
  - 주의: 지금은 `validateDataOption`이 날짜 뒤·태그 앞이다. 순서를 바꾸면 "잘못된 태그 + 빈 --data" 같은 조합의 첫 오류가 바뀔 수 있다. `npm test`가 통과하면 받아들인다(어느 쪽이든 종료 2).
- 테스트 `test/transaction.test.js`에 더한다:
  - 빈 입력 `{ amount: '1만2천' }` → `{ amount: 12000, type: 'expense', category: '기타', account: '현금', date: <GAGYEBU_TODAY>, memo: '', tags: [] }`.
  - 각 칸의 잘못된 값이 `UsageError`이고 `field`가 그 칸이며 문구가 CLI와 같다(금액 없음, 금액 `0`, 구분 `x`, 분류 `''`, 계좌 `''`, 날짜 `2026-02-30`, 태그 `'a b'`).
  - `tags: ['a,#b', 'a']` → `['a', 'b']`.
  - `buildTransaction`의 없는 분류·없는 계좌 오류에 `field`가 붙는다.
- 확인: `npm test`(기존 `add.test.js` 그대로 통과).

### 2. 보고서 화면에 거래 추가 폼과 알림을 그린다

- `src/web.js`: `renderReportPage({ summary, transactions, balances, form, notice })`.
  - `form = { token, month, categories, accounts, values, error }`. `categories`는 `data.categories`(`{ expense: [...], income: [...] }`), `accounts`는 이름 배열, `values`는 칸 이름 → 원본 문자열, `error`는 `{ message, field }` 또는 `undefined`.
  - 폼은 `<nav>` 뒤, 요약 `<dl>` 앞에 `<section aria-labelledby=…><h2>거래 추가</h2>` 안에 둔다. `<form method="post" action="/transactions">`.
  - 칸 이름(폼 본문 이름): `amount`(`<input name="amount" inputmode="text" required>`, 편의 입력을 받으므로 `type="number"` 아님), `type`(`<select>`: `expense`/`지출`, `income`/`수입`), `category`(`<select>`에 `<optgroup label="지출">`·`<optgroup label="수입">`로 구분별 등록 분류), `date`(`<input type="date">`, 값 없으면 `today()`), `account`(`<select>` 계좌), `memo`(`<input>`), `tags`(`<input>`, 자리표시 `쉼표로 구분`), 숨은 칸 `csrf`(토큰), 숨은 칸 `month`(보고 있던 달). 보이는 칸마다 `<label for=…>`과 고유 `id`.
  - `values`가 있으면 각 칸에 그대로 남긴다(`value`는 `escapeHtml`, `<select>`는 일치하는 `<option selected>`; 분류는 `values.type`의 `optgroup` 안에서 일치하는 것).
  - `error`가 있으면 폼 바로 위(폼 안 첫 줄 또는 `<form>` 앞)에 `<p id="form-error" role="alert">${escapeHtml(message)}</p>`, `error.field` 칸에 `aria-describedby="form-error" aria-invalid="true"`.
  - `notice`(문자열)가 있으면 `<nav>` 아래 `<p role="status">${escapeHtml(notice)}</p>`.
- `src/server.js`:
  - `createServer` 안에서 `const token = randomBytes(32).toString('hex')`(`node:crypto`)를 한 번 만든다. 경로 처리 함수에 `{ options, token }`을 넘기도록 바꾼다(지금 `route(params, options)` 꼴을 최소로 고친다).
  - 보고서 화면 데이터 만들기를 함수 `reportPage(month, data, { token, values, error, notice })`로 빼서 GET `/`와 커밋 3의 400 다시 그리기가 같이 쓴다.
  - GET `/`: `queryOptions(params, ['month', 'added'])`. `added`가 있으면 `parseId`로 해석(잘못되면 400 HTML 오류, 기존 경로), 그 id 거래가 있으면 `notice = \`추가했습니다: ${describeTransaction(t)}\``, 없으면 알림 없음.
- 테스트 `test/web.test.js`:
  - 폼에 7개 칸의 `<label for>`와 짝이 되는 `id`가 모두 있고, `type="date"` 기본값이 오늘, 계좌 `<option>`과 구분별 `<optgroup>` 분류가 나온다, 숨은 `csrf`·`month` 값.
  - `values`의 `<`/`"`가 이스케이프되어 남고, `<select>`에서 고른 값이 `selected`다.
  - `error`가 있으면 `id="form-error"` 문구가 폼 앞에 있고 그 칸만 `aria-describedby="form-error"`.
  - `notice`가 `role="status"`로 나온다.
- 테스트 `test/server.test.js`: GET `/`에 폼과 `name="csrf"` 토큰이 있고 두 요청의 토큰이 같다; `/?added=2`에 `추가했습니다: #2 …`; `/?added=0`은 400 HTML.
- 확인: `npm test`.

### 3. POST /transactions로 웹에서 거래를 더한다

- `src/store.js`: `writeData(filePath, data, command = commandSummary)`로 이력 문구를 인자로 받을 수 있게 하고 `if (command !== undefined)`로 쓴다. CLI 경로는 그대로.
- `src/server.js`:
  - `/transactions`는 HTML 경로다(`html` 판정에 넣는다). 메서드가 POST가 아니면 405 `allow: POST`. `/`와 API는 지금처럼 GET만(405 `allow: GET`).
  - POST 처리 순서:
    1. `Origin` 머리가 있고 `http://127.0.0.1:${server.address().port}`와 다르면 403 `요청 출처가 이 서버가 아닙니다: <origin>`.
    2. `content-length`가 10240보다 크면 바로 413. 아니면 본문을 읽으며 누적 바이트가 10240을 넘는 순간 읽기를 멈추고 413(`connection: close`). 상수 `MAX_FORM_BYTES = 10 * 1024`.
    3. `content-type`(매개변수 앞 부분, 소문자)이 `application/x-www-form-urlencoded`가 아니면 415.
    4. `new URLSearchParams(본문)`을 `queryOptions(params, ['amount','type','category','date','account','memo','tags','csrf','month'])`로 해석(모르는 칸 → 400 HTML 오류 화면, 기존 경로).
    5. `csrf`가 `token`과 다르면 403 `폼 토큰이 맞지 않습니다`(검증 오류보다 먼저).
    6. `month`(없으면 이번 달)를 `parseMonth`로 해석; 400 다시 그리기에 쓴다.
    7. `parseTransactionFields({ amount, type, category, account, date, memo, tags: tags === undefined ? [] : [tags] })` → `loadData(options)` → `buildTransaction` → `push`, `nextId += 1` → `writeData(filePath, data, command)`.
    8. 성공: 303, `location: /?month=${transaction.date.slice(0, 7)}&added=${transaction.id}`, 본문 없음.
    9. `field`가 붙은 오류(`UsageError` 또는 `buildTransaction`의 `DataError`): 저장하지 않고 400으로 `reportPage(month, data, { token, values: 원본 폼 값, error: { message, field } })`. 데이터 파일 자체 오류(`field` 없는 `DataError`)는 지금처럼 500.
  - `command`: `describeCommand(['web', 'add', String(amount), '--type', type, '--category', category, '--account', account, '--date', date, ...(memo ? ['--memo', memo] : []), ...(tags.length ? ['--tag', tags.join(',')] : [])])`. 결과는 `web add 12000 --type expense …`로 시작한다.
  - 처리 함수가 본문을 기다리므로 POST 분기만 `async`로 두고, 그 안의 예외도 지금의 `catch`(400/500 분기)로 가게 한다(처리되지 않은 Promise 거부가 없게).
- 테스트 `test/server.test.js`(GET `/`에서 `csrf` 값을 뽑는 작은 도우미, `fetch(…, { method: 'POST', redirect: 'manual', headers, body })`):
  - 성공: `amount=1만2천&type=expense&category=식비&date=2026-01-15&account=카드&memo=점심&tags=a,%23b&csrf=…` → 303, `location`이 `/?month=2026-01&added=8`, 데이터에 `#8`이 `{ amount: 12000, tags: ['a','b'], … }`로 저장, `nextId` 9. 그 `location`을 GET하면 `추가했습니다: #8 2026-01-15 지출 12,000원 식비 점심 #a #b`(실제 `describeTransaction` 결과와 같게).
  - 날짜·분류·계좌·태그·메모를 비운 POST는 오늘 날짜, `기타`, `현금`으로 저장된다.
  - 각 검증 오류마다 400, 데이터 파일 내용이 그대로(`nextId`·거래 수 불변), 오류 문구가 `id="form-error"`로 폼 앞에 있고 그 칸에 `aria-describedby="form-error"`, 입력한 다른 칸 값이 남는다: 금액 없음, 금액 `abc`, 구분 `transfer`, 없는 분류(`수입`에 `식비`), 없는 계좌, 날짜 `2026-02-30`, 태그 `a b`.
  - 토큰 없음·틀린 토큰 → 403, 저장 없음. `Origin: http://evil.example` → 403. `Origin: http://127.0.0.1:<포트>` + 맞는 토큰 → 303.
  - 10241바이트 본문 → 413, 저장 없음. `content-type: application/json` → 415. GET `/transactions` → 405 `allow: POST`.
  - undo 이력: 성공 POST 뒤 `cliJson('undo', '--list')`의 첫 항목 `command`가 `web add 12000 --type expense --category 식비 …`로 시작하고, `cli('undo')` 뒤 데이터에서 `#8`이 사라진다.
- 확인: `npm test`. 손으로: `node bin/gagyebu.js serve --data <임시>` 뒤 브라우저에서 폼으로 하나 더하고 알림·되돌리기를 본다.

## 점검 항목

- `add` CLI: 동작·문구·종료 코드가 이 단위 전과 같다(금액 없음·모르는 옵션·남는 인자 → 종료 2, stderr `오류: …`와 사용법 한 줄; 없는 분류·계좌 → 종료 1). `add.test.js`를 고치지 않고 통과한다.
- `parseTransactionFields`: `add`와 웹이 둘 다 이 함수 하나로 해석한다. `server.js`에 `parseAmount`·`parseType`·`parseTags` 등을 따로 부르는 코드가 없다. 오류 문구는 CLI와 글자까지 같다.
- 폼: 보이는 7칸 모두 `<label for>`↔`id`가 짝이고, 날짜는 `type="date"`(기본 `today()`), 분류는 구분별 `<optgroup>`의 등록 분류만, 계좌는 `data.accounts`만. 폼은 요약보다 위.
- 출력 이스케이프: 폼에 되돌린 값, 오류 문구, 알림, 분류·계좌 이름이 모두 `escapeHtml`을 거친다(`<script>`·`"`가 든 메모·계좌로 확인).
- `POST /transactions`: 성공 303 + `Location: /?month=YYYY-MM&added=<id>`(거래 날짜의 달); 검증 오류 400 + 저장 없음 + 값 유지 + `aria-describedby="form-error"`; 토큰 불일치·없음 403; 다른 `Origin` 403(머리 없으면 통과); 10240바이트 초과 413(저장 없음, 끝까지 읽지 않음); urlencoded 아님 415; POST 아닌 메서드 405 `allow: POST`.
- 검사 순서: Origin → 크기 → content-type → 모르는 칸 → 토큰 → 검증. 토큰이 틀리면 입력이 맞아도 저장하지 않는다.
- 토큰: `createServer` 호출마다 한 번 `crypto.randomBytes`로 만들고, 응답마다 새로 만들지 않는다. 다른 서버 인스턴스의 토큰은 통하지 않는다.
- 이력: 웹 추가 하나가 이력 항목 하나를 남기고 `command`가 `web add `로 시작한다. `gagyebu undo`가 그 거래를 지운다. 실패(400/403/413)는 이력도 데이터도 바꾸지 않는다. `createServer`를 CLI 없이 부를 때도(테스트) 이력이 남는다.
- 기존 GET 경로(`/`, `/api/*`)의 응답·상태·오류는 바뀌지 않는다(`added` 매개변수만 `/`에 더해짐). 기존 `server.test.js`·`web.test.js` 그대로 통과.
- 테스트는 임시 폴더 데이터만 쓴다. 새 의존성 없음. 사용자에게 보이는 문구는 한국어.

## 정한 것

- **공용 함수 자리**: `parseTransactionFields`는 `src/transaction.js`(기본 분류·계좌 상수를 이미 가져오고, AGENTS.md의 "거래 생성" 자리). 칸 구분은 오류 객체의 `field` 속성으로 해서 CLI 문구를 바꾸지 않는다.
- **오류 문구**: CLI와 같은 함수를 쓰라는 요청에 따라 문구도 같게 둔다(`--type은 …`, `--account 값이 비었습니다`, `… (gagyebu category add로 더하세요)` 같은 CLI 흔적이 웹에 보여도 받아들인다). 웹 전용 문구로 바꾸는 일은 이 단위 밖.
- **빈 칸**: 폼의 빈 값은 `queryOptions`가 `undefined`로 바꾸므로 CLI에서 옵션을 안 준 것과 같다(날짜 → 오늘, 분류 → `기타`, 계좌 → `현금`, 금액 → "금액이 없습니다").
- **분류 `<select>`**: JS 없이 "그 구분의 분류"를 보이려고 구분별 `<optgroup>`에 모두 넣고, 서버가 고른 구분에 그 분류가 있는지 검사한다(`buildTransaction`). 구분을 바꿀 때 목록을 거르는 JS는 넣지 않는다.
- **"같은 화면"**: 폼에 숨은 `month` 칸을 두어 400 때 보던 달의 보고서를 다시 그린다. 없거나 비면 이번 달.
- **413 기준**: 10KB = 10240바이트, 본문 바이트 기준. `content-length`로 먼저 거르고 스트리밍 중에도 센다.
- **415**: 요청에 없지만 `application/x-www-form-urlencoded`만 받는다고 했으므로 다른 형식은 415로 거른다(한 줄).
- **`added` 알림**: 잘못된 id 형식은 다른 쿼리처럼 400, 없는 id는 알림 없이 화면만.
- **`web add` 문구**: 해석된 값으로 CLI 꼴 인자를 만들어 `describeCommand`로 잇는다(빈 메모·태그는 생략).
