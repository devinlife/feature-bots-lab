# U20 플랜: 웹 서버와 JSON API

## 지금 상태

- `src/commands/list.js`: `parseListingArgs(argv, USAGE, …)`(src/listing.js)로 옵션을 해석해 `filters`를 만들고, `loadData` → `filterTransactions` → `printTransactions`(`--json`이면 `JSON.stringify(list, null, 2)`).
- `src/listing.js` `parseListingArgs`: `parseOptions` 뒤 `parsePeriod`·`parseType`·`parseCategory`·`parseTags`·`validateDataOption`로 검증한다. argv에 묶여 있어 쿼리 문자열에는 그대로 못 쓴다. `search`도 같은 함수를 쓴다.
- `src/transaction.js` `filterTransactions(transactions, { from, to, type, category, tags, query })`: 필터와 정렬(날짜, 같으면 id). **account 필터가 없다**, CLI에도 `--account`가 없다.
- `summary --json` = `summarizeMonth(transactions, budgets, month)`, `report --json` = `summarizeYear(transactions, year)`(src/report.js). 기본 달·해는 `today()`(src/input.js, `GAGYEBU_TODAY`로 고정 가능).
- 오류: `UsageError`(종료 2, 사용법 줄), `DataError`(종료 1)(src/errors.js). `cli.run`은 명령의 `run`을 `await`하고 그 값이 종료 코드다(bin이 `process.exitCode`로 쓴다).
- 명령 등록: `src/commands/<이름>.js`에서 `name`·`summary`·`order`·`run`. 쓰인 order: 10,20,30,40,50,60,70,80,82,85,90,95,100.

## 재사용과 자리

- 검증: `parsePeriod`, `parseType`, `parseCategory`, `parseTags`, `parseMonth`, `parseYear`, `today`(src/input.js). 새 함수 `parsePort`도 src/input.js에 둔다.
- 데이터: `loadData(options, usage)`(src/store.js). 요청마다 이것을 부른다(캐시하지 않는다).
- 결과: `filterTransactions`, `summarizeMonth`, `summarizeYear`. 서버는 이 함수들의 반환값을 그대로 JSON으로 보낸다. 집계·필터를 서버에 다시 쓰지 않는다.
- 첫 커밋에서 `parseListingArgs`의 검증 부분을 `parseListingFilters(options, usage)`(src/listing.js)로 빼서 CLI(list·search)와 서버가 함께 쓴다. 쿼리 → 옵션 객체 변환만 서버에 둔다.
- 서버 로직(경로 분기, 쿼리 해석, 상태 코드, JSON 응답)은 새 공용 모듈 `src/server.js`의 `createServer(options)`(http.Server를 돌려준다, listen은 하지 않는다)에 둔다. `src/commands/serve.js`는 인자 해석, listen, 시작 문구, 신호 처리만 한다.
- 테스트 도우미: `tempDir`, `writeJson`, `testEnv`, `transaction`, `runCli`, `binPath`, `assertUsageError`(test/helpers.js). 자식 프로세스를 띄워 첫 줄을 기다리는 도우미가 둘째로 필요해지면 helpers.js에 둔다(이 단위에서는 테스트 하나뿐이라 그 파일 안에 둔다).

## 요구사항

1. `serve [--port <번호>] [--data <경로>]`: `node:http`로 `127.0.0.1`에만 연다. 기본 포트 4780, `--port 0`은 빈 포트.
2. 뜨면 stdout에 `http://127.0.0.1:<실제 포트> 에서 듣고 있습니다 (Ctrl+C로 끝냅니다)` 한 줄.
3. 포트를 쓸 수 없으면(EADDRINUSE·EACCES) stderr `오류: 포트 <N>을 쓸 수 없습니다`, 종료 1.
4. SIGINT·SIGTERM에 서버를 닫고 종료 0.
5. 요청마다 데이터 파일을 새로 읽는다.
6. `GET /api/transactions?from=&to=&type=&category=&account=&tag=`: `list --json`과 같은 필터·정렬·결과. 잘못된 값은 400 `{ "error": "<오류 문구>" }`.
7. `GET /api/summary?month=YYYY-MM`: `summary --json`과 같은 결과, 기본 이번 달.
8. `GET /api/report?year=YYYY`: `report --json`과 같은 결과(기본 올해, CLI와 같다).
9. 그 밖의 경로 404, GET이 아닌 메서드 405, 모두 JSON 오류 본문. 데이터 파일 오류 500과 오류 문구.
10. 모든 응답 `content-type: application/json; charset=utf-8`.
11. CLI 명령과 같은 함수로 결과를 만든다.
12. 테스트: `--port 0`으로 띄워 `fetch`로 각 경로·필터·오류 코드 확인, CLI `--json` 출력과 대조. 자식 프로세스 테스트 하나로 시작 문구와 SIGTERM 종료 확인.

## 커밋

### 1. 거래 필터 검증을 옵션 객체로 빼고 계좌 필터를 더한다

- 파일: `src/listing.js`, `src/transaction.js`, `src/commands/list.js`, `src/commands/search.js`, `test/list.test.js`, `test/search.test.js`(사용법 문자열), 필요하면 `test/transaction.test.js`
- `parseListingFilters(options, usage)`: `parseListingArgs`에서 `parsePeriod`~`parseTags` 부분을 옮긴 것. `{ from, to, type, category, account, tags }`를 돌려준다. `parseListingArgs`는 `parseOptions` → `parseQuery(args)` → `parseListingFilters`로 짧아진다.
- `account`: 값 옵션 `--account <계좌>`를 공용 파서에 더한다(list·search 모두 받는다). 빈 값은 `--account 값이 비었습니다`(종료 2), `parseCategory`와 같은 꼴(`parseAccount`를 input.js에 두거나 `parseCategory`를 일반화한다. 둘째 사용처이므로 공용 하나로).
- `filterTransactions`에 `account === undefined || account === transaction.account` 조건.
- list·search USAGE에 `[--account <계좌>]`를 `--category` 뒤에 넣는다.
- 테스트: `list --account 카드 --json`이 그 계좌 거래만 날짜·id 순으로 낸다. `--account ''` → 종료 2와 사용법. 기존 list·search 테스트 통과(사용법 문자열만 바꾼다).
- 확인: `npm test`

### 2. 거래·요약·보고 JSON API 서버 모듈을 더한다

- 파일: `src/server.js`(새), `test/server.test.js`(새)
- `createServer(options)`: `options`는 `{ data }`(CLI `--data` 값, 없으면 undefined). `http.createServer`로 만든 서버를 돌려준다.
  - 요청마다 `new URL(req.url, 'http://127.0.0.1')`로 경로와 쿼리를 읽는다.
  - 경로가 셋 중 하나가 아니면 404 `{ "error": "없는 경로입니다: <경로>" }`. 경로가 맞고 메서드가 GET이 아니면 405 `{ "error": "GET만 받습니다: <메서드>" }`와 `allow: GET` 헤더. (모르는 경로는 메서드와 관계없이 404.)
  - `/api/transactions`: 쿼리를 옵션 객체로 바꿔 `parseListingFilters(options, undefined)` → `loadData` → `filterTransactions` 결과.
  - `/api/summary`: `parseMonth(month ?? today().slice(0, 7))` → `summarizeMonth(transactions, budgets, month)`.
  - `/api/report`: `parseYear(year ?? today().slice(0, 4))` → `summarizeYear(transactions, year)`.
  - 오류 대응: `UsageError` → 400, `DataError` → 500, 본문 `{ "error": error.message }`. 그 밖의 예외 → 500 `{ "error": "서버 내부 오류입니다" }`이고 stderr에 예외를 남긴다(서버는 계속 산다).
  - 응답: `content-type: application/json; charset=utf-8`, 본문 `JSON.stringify(value)`.
- 테스트(`server.listen(0, '127.0.0.1')`, `t.after`로 close, 임시 데이터 파일):
  - transactions: 필터 없음, from/to, type, category, account, tag 두 번(`tag=a&tag=b`) 각각 CLI `list --json` 동등 옵션의 stdout을 `JSON.parse`한 것과 `deepEqual`. account는 커밋 1의 `list --account`와 대조.
  - summary: `month=2026-02`, 기본 달(`GAGYEBU_TODAY`는 서버 프로세스 env라 이 테스트에서는 `process.env.GAGYEBU_TODAY`를 잠시 두고 `t.after`로 지운다), CLI `summary --json`과 대조. 예산이 있는 데이터로.
  - report: `year=2026`, CLI `report --json`과 대조.
  - 400: `from=2026-13-01`, `type=x`, `from`>`to`, `category=`(빈 값은 아래 '정한 것' 참고), `month=2026-2`, `year=26`, 모르는 쿼리 → 본문 `error`가 CLI 같은 입력의 stderr 문구(`오류: ` 뒤)와 같다.
  - 404(`/`, `/api/nope`), 405(`POST /api/transactions`), 500(데이터 파일에 깨진 JSON) 각각 상태와 `error` 키.
  - 모든 응답의 content-type.
  - 요청마다 새로 읽기: 첫 요청 뒤 데이터 파일에 거래를 더 쓰고 두 번째 요청에 보인다.
- 확인: `npm test`

### 3. serve 명령을 더한다

- 파일: `src/commands/serve.js`(새, order 110), `src/input.js`(`parsePort`), `test/serve.test.js`(새), `test/input.test.js`
- `USAGE = '사용법: gagyebu serve [--port <번호>] [--data <경로>]'`, 옵션 `values: ['port','data']`, `flags: ['help']`. 모르는 옵션·남는 인자 → 종료 2. `validateDataOption`으로 빈 `--data` 거절.
- `parsePort(text, usage)`: `/^[0-9]+$/`이고 0~65535 → 숫자, 아니면 `--port는 0에서 65535 사이의 정수여야 합니다: <값>`(UsageError).
- `run`은 Promise를 돌려준다: `createServer(options).listen(port, '127.0.0.1')`. `listening`에 `server.address().port`로 시작 문구. `error`(listen 전)에 EADDRINUSE·EACCES면 `DataError(\`포트 ${withParticle(String(port), '을/를')} 쓸 수 없습니다\`)`로 reject(cli가 종료 1로 바꾼다), 그 밖은 그대로 reject.
- `process.once('SIGINT'|'SIGTERM')`에 `server.close()`, 열린 연결도 닫고(`server.closeAllConnections()`), 닫히면 0으로 resolve.
- summary: `'JSON API 웹 서버를 띄웁니다.'`
- 테스트:
  - 자식 프로세스 하나: `spawn(process.execPath, [binPath, 'serve', '--port', '0', '--data', <임시>])`, stdout 첫 줄이 `^http://127\.0\.0\.1:(\d+) 에서 듣고 있습니다 \(Ctrl\+C로 끝냅니다\)$`, 그 포트로 `fetch('/api/transactions')` 200, `kill('SIGTERM')` 후 종료 코드 0·신호 null·stderr 빈 것.
  - 포트 사용 중: 테스트에서 `127.0.0.1:0`으로 서버 하나를 열고 그 포트로 `runCli(['serve','--port',N,...])`(바로 끝나므로 spawnSync로 충분) → 종료 1, stderr `오류: 포트 N을/를 쓸 수 없습니다\n`.
  - `--port abc`, `--port 70000`, `--port -1`, 남는 인자, 모르는 옵션 → `assertUsageError`.
  - `serve --help` → 사용법, 종료 0.
- 확인: `npm test`, 손으로 `node bin/gagyebu.js serve --port 0` → curl 몇 번 → Ctrl+C.

## 점검 항목

- `serve`: 모르는 옵션·남는 인자·잘못된 `--port`·빈 `--data` → 종료 2, stderr `오류: …`와 사용법 한 줄, 서버를 열지 않는다.
- `serve`: 주소는 `127.0.0.1`만(`0.0.0.0`·`::`·생략 아님). 기본 포트 4780(코드 상수), `--port 0`이면 시작 문구에 실제 포트.
- `serve`: 시작 문구는 정확히 요청의 한 줄, stdout. 그 밖에 stdout에 쓰지 않는다.
- `serve`: 포트를 못 쓰면 stderr 한 줄 `오류: 포트 <N>…쓸 수 없습니다`, 종료 1, 스택 없음.
- `serve`: SIGINT·SIGTERM 모두 종료 0으로 끝난다. 열린 keep-alive 연결이 있어도 멈추지 않는다.
- 서버: 데이터를 요청마다 `loadData`로 읽는다. 모듈 수준 캐시가 없다.
- 서버: 필터·집계·기본 달/해 계산을 다시 구현하지 않는다(`parseListingFilters`·`filterTransactions`·`summarizeMonth`·`summarizeYear`·`parseMonth`·`parseYear`·`today`만 부른다).
- 서버: 모든 응답(200·400·404·405·500) content-type `application/json; charset=utf-8`, 오류 본문은 `{ "error": string }` 하나.
- 서버: 400 문구가 같은 입력의 CLI 오류 문구와 같다(`오류: ` 접두어 없이).
- 서버: 처리 못 한 예외에도 프로세스가 죽지 않고 500.
- `list`·`search`: `--account` 추가 외 출력·오류가 바뀌지 않는다(기존 테스트가 사용법 문자열 말고는 그대로 통과).
- `filterTransactions`: account 없으면 이전과 같은 결과.
- 공용 문구·검증이 두 곳에 복사되지 않는다(빈 값 검사는 하나의 함수).
- 테스트는 임시 폴더 데이터만 쓰고, 연 서버와 자식 프로세스를 모두 닫는다. `npm test` 통과.
- 범위 밖(HTML, 쓰기 API, 인증)을 넣지 않는다.

## 정한 것

- **account 필터**: `list`에 `--account`가 없어 "list --json과 같은"을 맞출 수 없다. 공용 필터에 account를 더하고 CLI(list·search 공용 파서)에도 `--account`를 넣어 API와 CLI가 같은 함수·같은 결과가 되게 한다. SPEC의 계좌 기능 방향과도 맞는다.
- **빈 쿼리 값**(`from=` 등): 없는 것으로 친다. 다음 단위의 HTML 폼이 빈 칸을 그대로 보내기 때문이다. CLI의 빈 값 거절(`--category ''`)은 그대로 둔다.
- **모르는 쿼리 이름**: 400 `알 수 없는 매개변수입니다: <이름>`. CLI가 모르는 옵션을 거절하는 것과 맞춘다.
- **같은 이름이 여러 번**: `tag`만 모두 모은다(CLI `--tag` 반복과 같다). 나머지는 마지막 값을 쓴다(CLI `parseOptions`와 같다).
- **404와 405의 순서**: 모르는 경로는 메서드와 관계없이 404, 아는 경로에 GET이 아닌 메서드는 405와 `allow: GET`. HEAD도 405.
- **400의 사용법 줄**: API 본문에는 넣지 않는다(`error`만). `parse*`에 usage로 undefined를 넘긴다.
- **`/api/report` 기본**: 요청에 적혀 있지 않지만 CLI처럼 올해.
- **포트 문구 조사**: `withParticle`로 `을/를`을 고른다(4780을, 4782를). 요청의 `<N>을`은 예시로 본다.
- **응답 본문**: 들여쓰기 없는 `JSON.stringify`. 테스트는 파싱한 값을 대조한다.
- **serve order**: 110(맨 뒤).
