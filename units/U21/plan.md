# U21 플랜: 웹 보고서 화면

## 지금 상태

- `src/server.js`: `routes` Map(`/api/transactions`·`/api/summary`·`/api/report`)이 값을 돌려주고 `sendJson`으로 보낸다. 쿼리는 `queryOptions(params, names)`로 받으며 모르는 매개변수는 `UsageError`. 오류: `UsageError`→400, `DataError`→500, 그 밖→500 `서버 내부 오류입니다`. 지금 `/`는 404 JSON이다(`test/server.test.js:122`가 이를 확인한다).
- `src/report.js` `summarizeMonth(transactions, budgets, month)` → `{ month, income, expense, net, expenseByCategory[{category, amount, ratio, count, budget, over}], incomeByCategory }`.
- `src/account.js` `accountBalances(data, date)` → `{ date, accounts[{name, opening, balance}], total }`.
- `src/transaction.js` `filterTransactions(transactions, { from, to })`(날짜·id순 정렬), `categoryText(t)`(이체는 `A→B`).
- `src/format.js` `formatWon`, `formatPercent(amount, total)`, `formatMonthName`. `src/input.js` `parseMonth`, `currentMonth`, `monthPattern`, `isValidDate`. `src/types.js` `TYPE_LABELS`.
- `src/commands/summary.js:61`: 제목 `${month.slice(0, 4)}년 ${formatMonthName(month)}`를 손으로 만든다.

## 재사용과 자리

- 써야 할 것: `summarizeMonth`(합계·분류·예산·초과), `accountBalances`(말일 기준 잔액), `filterTransactions`(그 달 거래), `categoryText`, `TYPE_LABELS`, `formatWon`, `formatPercent`, `parseMonth`·`currentMonth`, `loadData`, server.js의 `queryOptions`. 테스트는 `test/server.test.js`의 `fixture`(임시 데이터 + 서버)와 `test/helpers.js`의 `transaction`·`currentData`·`writeJson`.
- 새로 둘 자리:
  - 달 계산 `shiftMonth(month, delta)`(→ `YYYY-MM`), `monthEnd(month)`(→ `YYYY-MM-DD`)는 `src/input.js`(날짜·달 해석이 있는 곳).
  - 제목 `formatYearMonth(month)` → `2026년 2월`은 `src/format.js`에 두고 `summary`도 이것을 쓴다(두 번째 쓰임이 생기므로 첫 커밋에서 뺀다).
  - HTML 생성은 새 모듈 `src/web.js`: `escapeHtml(text)`, `renderReportPage({ summary, transactions, balances })`, `renderErrorPage(status, message)`. 값을 받아 문자열을 돌려주는 순수 함수다. 데이터 읽기·집계는 server.js 라우트에서 공용 함수로 하고, web.js는 그리기만 한다.
- 새 함수에 업무 계산(합계, 예산 초과, 잔액)을 다시 쓰지 않는다. 모두 위 함수의 값을 그린다.

## 요구사항

- `GET /?month=YYYY-MM`, `month`가 없거나 비면 이번 달(`currentMonth()`, `GAGYEBU_TODAY` 따름). 서버에서 그린 HTML 한 장, `content-type: text/html; charset=utf-8`.
- 외부 파일·CDN·자바스크립트 없음(`<script>`, `<link>` 태그 없음). CSS는 `<style>` 하나.
- 문서: `<!doctype html>`, `<html lang="ko">`, `<meta charset="utf-8">`, `<meta name="viewport" content="width=device-width, initial-scale=1">`, `<title>`과 `<h1>`은 `<YYYY>년 <M>월 가계부`.
- 이전·다음 달 링크: `<a href="/?month=YYYY-MM">`. 12월→다음 해 1월, 1월→전해 12월.
- 수입·지출·차액(`formatWon`, 차액이 음수면 `-12,300원` 그대로).
- 지출 분류별 표: 분류, 금액, 비율(`formatPercent(amount, expense)`), 예산(`formatWon` 또는 빈 칸), 사용률(`formatPercent(amount, budget)`), 초과 표시. 초과 행은 글자(`초과 12,300원`)와 색(클래스, 예: `.over { color: #b00020; font-weight: bold }`) 둘 다.
- 그 달 거래 표: 날짜, 구분(`TYPE_LABELS`), 금액, 분류(`categoryText`, 이체는 `현금→카드`), 계좌, 메모, 태그(`#a #b`). 이체도 포함한다(`filterTransactions`의 정렬 그대로).
- 계좌별 잔액: `accountBalances(data, monthEnd(month))`의 계좌와 합계. 기준일을 화면에 적는다(`2026-02-28 기준`).
- 비었을 때: 분류 표·거래 표 자리에 `거래가 없습니다.` 문단(표 대신). 계좌 표는 늘 보인다.
- 모든 사용자 입력 값(메모, 분류, 계좌, 태그, 계좌 이름)과 오류 문구는 `escapeHtml`을 거친다. `escapeHtml`은 `& < > " '` 다섯 글자를 바꾼다.
- 표: 머리 칸 `<th scope="col">`, 합계 행 머리 `<th scope="row">`. 각 표를 `<div class="table-wrap">`(`overflow-x: auto`)로 감싸 360px에서 표만 가로 스크롤, 본문은 넘치지 않는다.
- 잘못된 `month`(`2026-2`, `2026-13`), 모르는 매개변수 → 400 HTML 오류 화면(`renderErrorPage`): 같은 문서 골격, `<h1>` 오류, 문구는 `UsageError` 메시지(예: `--month는 YYYY-MM 형식의 달이어야 합니다: 2026-2`), 이번 달 보고서로 가는 링크 `/`.
- 데이터 파일 오류(`DataError`)는 `/`에서 500 HTML 오류 화면. `/api/*`의 JSON 동작은 그대로.
- `/`에 GET 외 메서드는 405, `allow: GET`(지금 API와 같게; 본문은 HTML 오류 화면).

## 커밋

1. **달 계산과 연월 제목 함수를 공용으로 둔다**
   - 파일: `src/input.js`(`shiftMonth`, `monthEnd`), `src/format.js`(`formatYearMonth`), `src/commands/summary.js`(제목을 `formatYearMonth`로).
   - 테스트: `test/input.test.js`에 `shiftMonth('2026-12', 1) === '2027-01'`, `shiftMonth('2026-01', -1) === '2025-12'`, `monthEnd('2026-02') === '2026-02-28'`, `monthEnd('2028-02') === '2028-02-29'`, `monthEnd('2026-12') === '2026-12-31'`. `test/format.test.js`에 `formatYearMonth('2026-02') === '2026년 2월'`.
   - 확인: `npm test`(summary 기존 테스트가 출력이 그대로임을 확인).
2. **HTML 이스케이프와 보고서 화면 그리기를 더한다**
   - 파일: 새 `src/web.js`(`escapeHtml`, `renderReportPage`, `renderErrorPage`).
   - 테스트: 새 `test/web.test.js`. `escapeHtml('<a href="x">&\'</a>')` → `&lt;a href=&quot;x&quot;&gt;&amp;&#39;&lt;/a&gt;`, 빈 문자열, 숫자 아닌 문자열 그대로. `renderReportPage`에 손으로 만든 값을 넣어 초과 행에 `초과`와 `over` 클래스가 함께 있는지, 빈 달에 `거래가 없습니다.`가 나오는지, `<script`가 없는지.
   - 확인: `npm test`.
3. **serve의 `/`에서 월 보고서 HTML을 보인다**
   - 파일: `src/server.js`(HTML 라우트 `/` 추가: `queryOptions(params, ['month'])` → `parseMonth(month ?? currentMonth())` → `loadData` 한 번 → `summarizeMonth`, `filterTransactions({from: `${month}-01`, to: monthEnd(month)})`, `accountBalances(data, monthEnd(month))` → `renderReportPage`. 오류 처리는 경로가 HTML 라우트면 `renderErrorPage`, 아니면 지금 JSON), `src/commands/serve.js`(summary 문구를 `JSON API와 보고서 화면 웹 서버를 띄웁니다.`로), `README.md`에 `/` 한 줄.
   - 테스트: `test/server.test.js`에 더한다. 기존 404 목록에서 `'/'`를 뺀다(`'//'`는 남긴다). 새 테스트:
     - `fetch('/?month=2026-02')` 200, `text/html; charset=utf-8`, `<html lang="ko">`, `<meta charset="utf-8">`, `2026년 2월 가계부`, 수입·지출·차액 금액, 분류 `식비`, 거래 메모, 계좌 잔액과 `2026-02-28 기준`, `<script`·`<link` 없음, `<th scope=`.
     - `/`(month 없음)는 `GAGYEBU_TODAY` 달(2026-02)을 보인다. `/?month=`도 같다.
     - 메모가 `<script>alert(1)</script>`, 분류·계좌·태그에 `<`·`&`가 든 거래 → 본문에 원문 `<script>` 없음, `&lt;script&gt;` 있음.
     - `?month=2026-12` → `href="/?month=2026-11"`, `href="/?month=2027-01"`. `?month=2026-01` → `2025-12`.
     - 예산 초과 분류 행에 `초과`와 색 클래스.
     - `?month=2026-2`, `?month=2026-13`, `?x=1` → 400, `text/html`, 오류 문구가 이스케이프되어 들어 있음. 깨진 데이터 파일 → `/` 500 HTML. `POST /` → 405, `allow: GET`.
   - 확인: `npm test`. 손으로 `node bin/gagyebu.js serve --port 0 --data <임시>`를 띄워 `curl`로 HTML을 한 번 본다.

## 점검 항목

- `GET /`: `month` 없음·빈 값 → 이번 달, `YYYY-MM` 아닌 값·모르는 매개변수 → 400 HTML(`text/html; charset=utf-8`), 문구는 CLI `summary --month`와 같은 `UsageError` 메시지.
- `GET /`: 응답에 `<script`, `<link`, `http://`·`https://` 외부 참조가 없다. CSS는 `<style>` 한 곳.
- `GET /`: `<html lang="ko">`, `<meta charset="utf-8">`, viewport meta, 모든 표 머리에 `<th scope="col|row">`, 모든 표가 `overflow-x: auto` 감싸개 안.
- `GET /`: 금액은 모두 `formatWon`, 비율·사용률은 `formatPercent`. 숫자를 따로 형식화하는 코드가 없다.
- `GET /`: 예산 초과는 글자 `초과 <금액>`과 색 클래스 둘 다.
- `GET /`: 메모·분류·계좌·태그·계좌 이름·오류 문구가 모두 `escapeHtml`을 거친다(템플릿에 사용자 값이 날로 들어가는 곳이 없다).
- `GET /`: 12월 다음은 다음 해 1월, 1월 이전은 전해 12월. 잔액 기준일은 그 달 말일(윤년 2월 29일).
- `src/web.js`는 데이터 파일을 읽지 않고 값만 받아 문자열을 돌려준다. 합계·예산·잔액 계산은 `summarizeMonth`·`accountBalances`에서만 한다.
- `/api/*`의 JSON 응답·상태·오류 형식은 바뀌지 않는다(기존 테스트 그대로 통과, `'/'` 404 항목만 빠짐).
- `summary` CLI 출력은 그대로다(`formatYearMonth`로 바꾼 뒤에도).
- 테스트는 임시 폴더 데이터만 쓴다. `npm test` 통과.

## 정한 것

- HTML 그리기는 새 `src/web.js`: server.js는 라우팅·오류, report.js는 값 계산이라 문자열 생성을 섞지 않는다.
- `/`의 오류도 HTML(500 포함): 브라우저 화면이므로. `/api/*`는 JSON 유지.
- 거래 표에 이체 포함, 분류 칸은 `categoryText`(CLI 목록과 같음). 수입 분류 표는 요청에 없어 넣지 않는다.
- 사용률이 예산 0일 수는 없다(예산은 양의 정수). 예산 없는 분류는 예산·사용률 칸을 비운다.
- 405 본문도 HTML 오류 화면. HEAD는 기존 API처럼 405.
- 색은 초과 하나만(빨강 + 굵게). 디자인 꾸밈은 최소.
