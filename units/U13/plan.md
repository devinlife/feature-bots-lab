# U13 계좌 — 구현 플랜

## 지금 상태

- `src/store.js`: `CURRENT_VERSION = 2`, `MIGRATIONS = { 1: migrateVersionOne }`, `readData`가 `for (v = version; v < CURRENT_VERSION)`로 단계 사슬을 돈 뒤 `categories`·`budgets`·`transactions`를 검증한다. 새 파일 초기값도 `readData` 안에 있다.
- 거래에는 이미 `account` 문자열 필드가 있다(`validateTransaction`이 문자열인지 검사). `src/transaction.js`의 `buildTransaction`이 `account: '현금'`을 박아 넣는다. `applyChanges`는 분류만 검사한다.
- `src/category.js`: `parseName`(분류 이름 1~20자, 문구에 "분류 이름" 고정), `countCategories`, `listCategories`, `addCategory`, `removeCategory`. `src/commands/category.js`가 list/add/rm 하위 명령 틀이다.
- `src/listing.js`: `parseListingArgs`(list·search 공용 옵션 해석), `printTransactions`(표 `번호 날짜 구분 금액 분류 메모`). `filterTransactions`(transaction.js)가 필터.
- 테스트 픽스처는 파일마다 `{ version: CURRENT_VERSION, categories: DEFAULT_CATEGORIES, ... }`를 손으로 만든다(edit, summary, category, stats, report-command, store).

## 재사용과 자리

- 이름 해석: `category.js`의 `parseName`을 `parseName(args, usage, label = '분류')`로 넓혀 계좌도 쓴다("계좌 이름이 없습니다", "계좌 이름은 앞뒤 공백을 뺀 1~20자여야 합니다: …"). 복사하지 않는다.
- 금액: `input.js`의 `parseAmount`. 시작 잔액은 `input.js`에 `parseOpening(text, usage)`를 새로 두고 그 안에서 `parseAmount`를 부른다.
- 데이터: `loadData`/`writeData`. 업무 로직은 새 공용 모듈 `src/account.js`(값을 돌려준다): `DEFAULT_ACCOUNT = '현금'`, `requireAccount(accounts, name)`, `listAccounts(data)`, `addAccount(accounts, name, opening)`, `removeAccount(data, name)`.
- 명령: `src/commands/account.js`는 `src/commands/category.js`와 같은 틀(하위 명령 해석, 표/JSON 출력, 저장)만. 출력은 `formatTable`, `formatWon`.
- 필터: `filterTransactions`에 `account` 조건 추가, 옵션은 `parseListingArgs`에 추가. `--account` 빈 값 검사는 `parseCategory`와 같은 꼴이 두 번째로 필요해지므로 `input.js`에 `parseNonEmpty(text, option, usage)`(문구 `--<option> 값이 비었습니다`)로 공용화하고 `parseCategory`도 그것을 쓰게 한다.
- 테스트 도우미: `test/helpers.js`에 `currentData(overrides)`(현재 버전의 빈 데이터: `version: CURRENT_VERSION, nextId: 1, categories: DEFAULT_CATEGORIES, budgets: {}, accounts: [{ name: '현금', opening: 0 }], transactions: []`에 덮어쓰기)를 더하고, 이번에 깨지는 픽스처는 그것으로 바꾼다.

## 요구사항

- 데이터에 `accounts: [{ "name": "현금", "opening": 0 }]` 꼴. `opening`은 정수(음수 가능). 스키마 버전 2→3. 단계 사슬에 `2: migrateVersionTwo`만 더한다: `현금` + 거래가 쓰는 계좌 이름들(처음 나온 순서, 중복 없음)을 시작 잔액 0으로. 버전 1 파일도 1→2→3으로 올라간다(테스트).
- `account add <이름> [--opening <금액>]`: 이름 규칙은 분류와 같음(1~20자). `--opening`은 금액 해석 + 앞 `-`로 음수. 이미 있으면 종료 1.
- `account list [--json]`: 이름, 시작 잔액, 거래 수.
- `account rm <이름>`: 거래가 쓰는 계좌, 마지막 남은 계좌는 거부(종료 1).
- `add`·`edit`에 `--account <이름>`. 없는 계좌는 `오류: 없는 계좌입니다: <이름> (gagyebu account add로 더하세요)`(종료 1). `add` 기본은 `현금`.
- `list` 표에 계좌 칸, `list --account <이름>` 필터.
- 테스트: 스키마 올리기, 하위 명령, 거래 명령의 계좌 검사, 음수 시작 잔액, 삭제 거부.
- 범위 밖: 이체, 잔액.

## 커밋

### 1. 데이터에 계좌 목록을 두고 스키마를 버전 3으로 올린다
- `src/store.js`: `CURRENT_VERSION = 3`; `migrateVersionTwo(data)` → `accounts` = `['현금', ...거래의 account 중 문자열·비어 있지 않은 것, 처음 나온 순서]`를 `{ name, opening: 0 }`로; `MIGRATIONS = { 1: …, 2: migrateVersionTwo }`. 새 파일 초기값에 `accounts: [{ name: '현금', opening: 0 }]`. 검증: `accounts`가 배열이고 각 항목이 `name` 비지 않은 문자열·`opening` `Number.isSafeInteger`(음수 허용)·이름 중복 없음, 아니면 `readError(filePath, 'accounts가 올바르지 않습니다')`. 마이그레이션 함수는 거래 검증 전에 돌므로 `account`가 문자열이 아닐 수 있음을 막는다(`migrateVersionOne`과 같은 꼴).
- `test/helpers.js`: `currentData(overrides)` 추가. `version: CURRENT_VERSION`인데 `accounts`가 없어 깨지는 픽스처(store, edit, summary, category, stats, report-command 등)를 `currentData`로 바꾸거나, 그 테스트가 "버전 2 파일"을 뜻하면 `version: 2` 리터럴로 고친다(store.test.js 89·100·112행의 "버전 2" 테스트).
- `test/store.test.js`: (a) 버전 2 파일(거래 계좌 `카드`, `현금`, `통장`, `카드`)→ `accounts`가 `현금, 카드, 통장` 순서, 시작 잔액 0, 거래·분류·예산 보존, 파일은 그대로; (b) 버전 1 파일 → 버전 3, 분류(1→2)와 계좌(2→3)가 모두 채워짐; (c) 거래가 없는 버전 2 → `[{현금,0}]`; (d) 버전 3의 `accounts` 깨짐(없음, 배열 아님, name 빈 문자열/숫자, opening 1.5/문자열, 이름 중복) → 종료 1 `accounts가 올바르지 않습니다`; (e) 새 파일 초기값에 `accounts`; 음수 opening은 그대로 읽힘.
- 확인: `npm test`.

### 2. 계좌 이름 해석을 분류와 공용으로 하고 계좌 공용 모듈을 더한다
- `src/category.js`: `parseName(args, usage, label = '분류')`로 문구의 "분류"를 `label`로. 기존 호출(category, budget)은 그대로.
- `src/input.js`: `parseOpening(text, usage)`: `'0'`이면 0; `-`로 시작하면 나머지를 `parseAmount`로 해석해 음수; 아니면 `parseAmount`. 실패는 `UsageError('--opening은 금액이거나 앞에 -를 붙인 금액이어야 합니다: <text>')`로 바꿔 던진다(parseAmount의 "양의 정수" 문구를 그대로 내보내지 않는다).
- `src/account.js`: `DEFAULT_ACCOUNT`, `accountHint = ' (gagyebu account add로 더하세요)'`, `requireAccount(accounts, name)`(없으면 `DataError('없는 계좌입니다: <이름> (gagyebu account add로 더하세요)')`), `countAccounts(transactions)`, `listAccounts({ accounts, transactions })` → `[{ name, opening, count }]`, `addAccount(accounts, name, opening)`(있으면 `DataError('이미 있는 계좌입니다: <이름>')`), `removeAccount({ accounts, transactions }, name)`(없으면 없는 계좌 오류(안내 없이 `없는 계좌입니다: <이름>`), 거래가 쓰면 `<n>건의 거래가 쓰는 계좌입니다: <이름>`, 하나 남으면 `마지막 남은 계좌는 지울 수 없습니다: <이름>`).
- 테스트: `test/input.test.js`에 `parseOpening`(`0`, `5000`, `-5000`, `-1만2천`, `-0`·`--`·`-`·`abc`·`1.5`·`- 100` 거부); `test/account.test.js`에 `account.js` 함수 단위 테스트(추가·중복·삭제 거부 두 가지·목록 거래 수). budget/category 기존 문구 테스트 그대로 통과.
- 확인: `npm test`.

### 3. account 명령을 더한다
- `src/commands/account.js`: `name = 'account'`, `order`는 category(70) 근처의 빈 값(예: 75), `summary = '계좌 목록을 보고 계좌를 더하거나 지웁니다.'`. USAGES:
  - list: `사용법: gagyebu account list [--json] [--data <경로>]`
  - add: `사용법: gagyebu account add <이름> [--opening <금액>] [--data <경로>]`
  - rm: `사용법: gagyebu account rm <이름> [--data <경로>]`
  `category` 명령과 같은 흐름(`--help`, 하위 명령 없음/모름은 종료 2). `--opening`은 add에서만 받는다. 표: `계좌  시작 잔액  거래`(시작 잔액 `formatWon`, 음수는 `-50,000원` — `formatWon`이 음수를 어떻게 내는지 확인하고 필요하면 그대로 씀), JSON은 `[{ name, opening, count }]`. 확인 줄: `계좌를 더했습니다: <이름> (시작 잔액 <금액>)`, `계좌를 지웠습니다: <이름>`.
- 테스트 `test/account-command.test.js`(또는 `test/account.test.js`에 이어서): list 표·JSON(거래 수 포함, 버전 1 파일에서도), add 기본 0 / `--opening -50000`·`--opening=-5만`이 파일에 음수로 저장, 이름 공백 정리, 중복 add 종료 1, rm 성공, rm 거래가 쓰는 계좌·마지막 계좌·없는 계좌 종료 1이고 파일 그대로, 사용법 오류(하위 명령 없음, 모름, 이름 없음, 남는 인자, list에 `--opening`, 21자 이름, 잘못된 `--opening`) 종료 2. `help` 목록에 account가 나오는지(cli.test.js가 명령 목록을 고정 비교하면 고친다).
- 확인: `npm test`, `node bin/gagyebu.js account add 신용카드 --opening -30만 --data <임시>` 후 `account list`.

### 4. 거래에 계좌를 정하고 목록에 계좌 칸과 필터를 더한다
- `src/input.js`: `parseNonEmpty(text, option, usage)` 추가, `parseCategory`는 그것을 쓰게(문구 그대로 `--category 값이 비었습니다`).
- `src/transaction.js`: `buildTransaction`이 `account`를 받아 `requireAccount`로 검사(기본값은 명령에서 `DEFAULT_ACCOUNT`). `applyChanges`는 `changes.account !== undefined`이면 `requireAccount`. `filterTransactions`에 `account` 조건.
- `src/commands/add.js`·`edit.js`: `--account <이름>` 옵션과 사용법에 `[--account <이름>]`(`--category` 뒤). 빈 값은 종료 2 `--account 값이 비었습니다`. 검사 순서는 기존처럼 인자 검사 → 데이터 읽기 → 계좌·분류 검사.
- `src/listing.js`: `parseListingArgs`에 `account` 값 옵션(search에도 같이 생긴다 — search 사용법에도 `[--account <이름>]`을 더해 사용법과 실제가 맞게 한다). `printTransactions` 표를 `번호 날짜 구분 금액 분류 계좌 메모`로. JSON은 이미 거래 전체라 그대로. list 사용법에 `[--account <이름>]`.
- 테스트: add `--account 카드`(계좌를 먼저 더한 데이터) 저장 확인, 기본 `현금`, 없는 계좌 → 종료 1 stderr `오류: 없는 계좌입니다: 없는통장 (gagyebu account add로 더하세요)`이고 파일 그대로(nextId도 그대로); edit `--account` 바꾸기·없는 계좌 종료 1·`--account`만 줘도 "바꿀 값"으로 인정; `--account ''` 종료 2; list 표 헤더·행에 계좌 칸(list.test.js 103행 기대 문자열 고침), `list --account 카드` 필터, 없는 계좌 이름 필터는 빈 목록(`거래가 없습니다.`, 존재 검사 안 함), search `--account`도 필터됨.
- 확인: `npm test`.

## 점검 항목

- 스키마: `CURRENT_VERSION === 3`, `MIGRATIONS`에 `2` 한 단계만 추가, `migrateVersionOne`은 그대로. 버전 1·2 파일을 읽으면 `accounts`가 생기고 읽기만 하는 명령(list 등)은 파일을 다시 쓰지 않는다.
- 2→3: `현금`이 늘 첫 번째, 거래 계좌는 처음 나온 순서로 중복 없이, 모두 `opening: 0`. 문자열 아닌/빈 account는 건너뛴다(그 거래는 이어지는 거래 검증이 보고한다).
- 버전 3 `accounts` 잘못(없음, 배열 아님, 항목 모양, opening 비정수, 이름 중복) → 종료 1 `오류: 데이터 파일을 읽을 수 없습니다: <경로> (accounts가 올바르지 않습니다)`.
- `account add`: 이름 없음·남는 인자·공백뿐·21자 → 종료 2, stderr `오류: …`와 add 사용법 한 줄. `--opening` 해석: `0`, 양수, `-` 붙은 금액(`-1만2천` 포함) 허용; `-`만·`-0`·`--5`·소수·빈 값 → 종료 2. 이미 있는 이름 → 종료 1 `오류: 이미 있는 계좌입니다: <이름>`, 파일 그대로.
- `account list`: 인자 받으면 종료 2. 표 칸 맞춤(`formatTable`), 금액 `formatWon`, 거래 수 `N건`. `--json`은 `[{ name, opening, count }]`.
- `account rm`: 없는 계좌, 거래가 쓰는 계좌(`<n>건의 거래가 쓰는 계좌입니다`), 마지막 남은 계좌 → 종료 1, 파일 그대로.
- `add`·`edit` `--account`: 없는 계좌 → 종료 1, stderr 정확히 `오류: 없는 계좌입니다: <이름> (gagyebu account add로 더하세요)`, 파일 그대로. `add` 기본 `현금`. 빈 값 → 종료 2.
- `list`·`search`: 표에 계좌 칸(분류 다음), `--account` 필터, 사용법 문자열에 `--account`.
- 모든 사용자 문구는 합니다체, 모르는 옵션·남는 인자는 종료 2와 해당 사용법 한 줄.
- 이름 해석은 `parseName` 하나, 금액 해석은 `parseAmount` 하나를 쓴다(복사 없음). 명령 모듈에는 업무 판단(중복·삭제 거부·마이그레이션)이 없다.
- 이체·잔액 계산은 넣지 않는다.

## 정한 것

- `--opening 0`은 받는다(기본값이 0이므로). `parseAmount`가 0을 거부해 `parseOpening`에서 따로 처리한다. `-0`은 거부.
- `--opening` 오류 문구는 parseAmount의 "양의 정수" 문구 대신 `--opening은 금액이거나 앞에 -를 붙인 금액이어야 합니다: <값>`(음수를 받는다는 사실과 맞지 않으므로).
- 계좌 이름은 분류와 같은 `parseName`(앞뒤 공백 정리, 1~20자)을 라벨만 바꿔 쓴다. `--account` 옵션 값은 분류의 `--category`처럼 정리 없이 그대로 찾는다.
- `list --account <없는 이름>`은 오류가 아니라 빈 목록(`--category`와 같은 동작).
- `parseListingArgs`가 공용이라 `search`에도 `--account`가 생긴다. 사용법과 맞추려고 search 사용법에도 적는다(요청 밖 기능이 아니라 공용 해석의 결과).
- 버전 3 파일에 `accounts`가 없으면 오류로 본다(`categories`와 같은 엄격함). 그래서 현재 버전 픽스처를 만드는 `currentData` 도우미를 먼저 둔다.
- 거래의 계좌가 `accounts`에 있는지는 읽을 때 검사하지 않는다(요청에 없고, 마이그레이션 뒤에는 늘 맞다).
