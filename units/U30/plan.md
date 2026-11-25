# U30 플랜: 명령 상용구 정리

사용자에게 보이는 동작(stdout, stderr, 종료 코드, 오류 순서)은 하나도 바꾸지 않는다. 기존 테스트는 고치지 않고 통과해야 한다. 예외는 커밋 5의 테스트 도우미 정리뿐이다.

## 지금 상태

- `src/options.js`: `parseOptions`(토큰 해석), `parseSubcommand`(하위 명령용; `--help`면 안에서 `console.log` 후 `null`을 돌려준다), `validateListJson`.
- 단일 명령 14개(`add backup balance edit export import report restore rm serve stats summary transfer undo`)가 같은 블록을 복사한다: `parseOptions` → `if (error) throw new UsageError(error, USAGE)` → `if (options.help) { console.log(USAGE); return 0; }` → (인자 없는 명령은) `if (args.length > 0) throw unexpectedArgument(args[0], USAGE)`. `src/listing.js`의 `parseListingArgs`(list·search)도 같은 블록을 갖는다.
- 여러 건 추가: `commands/import.js`는 `data.transactions.concat(added)`·`data.nextId += added.length`를, `commands/recurring.js`의 `apply`는 `{ ...data, transactions: [...], nextId: data.nextId + added.length }`를 직접 쓴다. 한 건은 `transaction.js`의 `appendTransaction(data, t)`(push, `nextId += 1`).
- 기본 날짜·달: `options.date === undefined ? today() : parseDate(...)`가 `balance`·`transfer`·`transaction.js:58`(`parseTransactionFields`)에, `x === undefined ? currentMonth() : parseMonth(...)`가 `recurring`(add `--start`, apply `--month`)에, `parseMonth(x ?? currentMonth())`가 `summary`·`server.js:32`에 있다.
- `validateDataOption` 바로 뒤 `loadData`(이미 `dataPath`가 `validateDataOption`을 부른다): `add.js:28`, `balance.js:31`, `transfer.js:35`.
- 하드코딩 조사: `input.js:88` `` `--${option}는` ``, `parseDate`의 `subject` 인자에 조사를 붙여 넘김(`'날짜는'`, `'--from은'`, `'--to는'`, `transaction.js:94` `'date는'`), `store.js` `writeJsonFile`의 `` `${label}을` `` 3곳.
- 이름 해석 `parseName(args, usage, label = '분류')`가 `src/category.js`에 있고 `commands/account.js`가 `'계좌'`로 빌려 쓴다(`commands/budget.js`, `commands/category.js`도 쓴다).
- 테스트: `test/helpers.js`에 `output`, `assertUsageError`가 있다. `output` 복사가 `budget·recurring·search·summary.test.js`에, `assertError(result, status, text)` 복사가 `budget·category.test.js`에 있다. `category.test.js:61`은 `line.replace(/ +/g, ' ')`로 공백을 줄여 칸 맞춤을 확인하지 않는다.

## 재사용과 자리

- 쓸 기존 함수: `parseOptions`, `unexpectedArgument`·`UsageError`(`errors.js`), `requireAmountArgument`·`parseAmountArgument`·`parseIdArgument`(`input.js`, 위치 인자 하나 검사), `today`·`currentMonth`·`parseDate`·`parseMonth`(`input.js`), `withParticle`(`format.js`), `loadData`(`store.js`), `appendTransaction`(`transaction.js`), 테스트는 `runCli`·`output`·`assertUsageError`·`tempDir`·`testEnv`(`test/helpers.js`).
- 새 함수와 자리:
  - `parseCommand(argv, { values = [], flags = [], repeatable = [], positional = false }, usage)` → `src/options.js`. `data` 값과 `help` 깃발을 스스로 더한다(`parseSubcommand`와 같다).
  - `appendTransactions(data, transactions)` → `src/transaction.js`. `appendTransaction`은 이것을 부르는 한 줄이 된다.
  - `parseDateOrToday(text, usage)`, `parseMonthOrCurrent(text, usage, option = 'month')` → `src/input.js`.
  - `parseName(args, usage, label)` → `src/input.js`로 옮긴다(입력 파싱 자리, AGENTS.md). `category.js`에서는 지운다.
- 명령 모듈은 받은 값으로 출력만 한다. 공용 함수 안에 `console.log`를 두지 않는다.

## 요구사항

1. `parseCommand(argv, spec, usage)`를 두고 14개 명령 파일의 "옵션 해석 → 오류면 UsageError → `--help`면 사용법 출력 → 남는 인자 검사" 블록을 바꾼다. `parseSubcommand`와 같은 약속을 쓰고, 공용 함수 안에서 `console.log`를 하지 않는다.
2. `appendTransactions`를 두어 `import`와 `recurring apply`가 쓴다(한 건 `appendTransaction`과 같은 규칙).
3. 기본 날짜(오늘)·기본 달(이번 달)을 정하는 함수 하나씩을 두고 모든 자리가 쓴다.
4. 바로 뒤에 `loadData`를 부르면서 먼저 `validateDataOption`을 부르는 곳을 없앤다.
5. 조사를 직접 적은 문구를 `withParticle`로 바꾼다.
6. 이름 해석을 공용 자리로 옮겨 계좌 이름 해석이 `category.js`의 `parseName`을 빌려 쓰지 않게 한다.
7. 테스트 `output`·`assertError` 복사를 `test/helpers.js`로 모으고, `category.test.js`가 공백을 줄이지 않고 표 칸 맞춤을 확인한다.
8. `grep`으로 상용구가 명령 파일에 남지 않았는지 확인하고 결과를 `/Users/watson/dev-workspace/feature-bots-lab/units/U30/result.md`에 적는다.

## 커밋

### 1. 명령 옵션 해석을 parseCommand로 모은다

- 파일: `src/options.js`, `src/listing.js`, `src/commands/{add,backup,balance,edit,export,import,report,restore,rm,serve,stats,summary,transfer,undo}.js`, `src/commands/{list,search}.js`, `src/commands/{account,budget,category,recurring}.js`, `test/options.test.js`
- 약속(둘 다 같은 모양):
  - `--help`면 `{ help: <사용법 글> }`을 돌려준다. `parseSubcommand`는 하위 명령 없는 `--help`이면 `Object.values(usages).join('\n')`, 하위 명령 `--help`면 그 사용법. 안에서 `console.log`를 하지 않는다.
  - 아니면 `parseCommand`는 `{ args, options }`, `parseSubcommand`는 지금처럼 `{ command, usage, args, options }`.
  - 명령 쪽: `const parsed = parseCommand(argv, {...}, USAGE); if (parsed.help) { console.log(parsed.help); return 0; } const { args, options } = parsed;`
- `parseCommand` 순서: `parseOptions(argv, { values: ['data', ...values], flags: ['help', ...flags], repeatable })` → 오류면 `UsageError(error, usage)` → `help`면 돌려줌 → `positional`이 거짓이고 `args.length > 0`이면 `unexpectedArgument(args[0], usage)`.
- `positional: true`: 위치 인자를 받는 `add edit rm transfer import restore`. 이들은 지금 쓰는 인자 검사(`requireAmountArgument`, `parseIdArgument`, `parseAmountArgument`, import·restore의 자체 검사)를 그대로 둔다. 순서와 문구가 바뀌지 않게 하려는 것이다.
- `parseListingArgs`는 안에서 `parseCommand(..., { positional: true })`를 쓰고 `help`면 `{ help }`를 그대로 돌려준다. `list`·`search`는 `parsed.help`로 출력한다.
- 옵션 목록에서 `data`·`help`는 빼고 넘긴다(공용 함수가 더한다). 그 밖의 값·깃발 목록은 각 명령의 지금 목록과 같게.
- `help.js`, `cli.js`의 `--version`은 `--data`를 받지 않으므로 바꾸지 않는다.
- 테스트(`test/options.test.js`):
  - `parseCommand`: 모르는 옵션 → `UsageError`(message, usage 확인); `--help` → `{ help: usage }`이고 stdout에 아무것도 쓰지 않음(`console.log`를 `t.mock.method`로 감싸 호출 0회 확인); `positional` 없이 인자 → `예상하지 않은 인자입니다: x`; `positional: true`면 인자를 `args`로 돌려줌; `--data`를 따로 적지 않아도 받음.
  - `parseSubcommand`: `['--help']` → `{ help: '추가 사용법\n목록 사용법' }`, `['add', '--help']` → `{ help: '추가 사용법' }`, 둘 다 `console.log` 0회.
- 확인: `npm test` 통과. `grep -n "console.log" src/options.js src/listing.js`에서 `parseCommand`·`parseSubcommand`·`parseListingArgs` 안에 없음.

### 2. 여러 건 거래 추가를 appendTransactions로 모은다

- 파일: `src/transaction.js`, `src/commands/import.js`, `src/commands/recurring.js`, `test/transaction.test.js`
- `appendTransactions(data, transactions)`: `data.transactions.push(...transactions)`, `data.nextId += transactions.length`. `appendTransaction(data, t)`는 `appendTransactions(data, [t])`.
- `import`: `if (added.length > 0) { appendTransactions(data, added); writeData(filePath, data); }`. 0건이면 지금처럼 쓰지 않는다.
- `recurring apply`: `if (!dryRun && added.length > 0) { appendTransactions(data, added); writeData(filePath, data); }`. dry-run이면 `data`를 바꾸지 않는다.
- 테스트: `appendTransactions`가 거래를 순서대로 붙이고 `nextId`를 건수만큼 올림, 빈 배열이면 둘 다 그대로.
- 확인: `npm test`(import·recurring 테스트가 파일 내용과 `nextId`를 확인한다).

### 3. 기본 날짜와 기본 달 해석을 공용 함수로 모은다

- 파일: `src/input.js`, `src/transaction.js`, `src/server.js`, `src/commands/{balance,transfer,recurring,summary,add}.js`, `test/input.test.js`
- `parseDateOrToday(text, usage)`: `text === undefined ? today() : parseDate(text, usage)`.
- `parseMonthOrCurrent(text, usage, option = 'month')`: `text === undefined ? currentMonth() : parseMonth(text, usage, option)`.
- 바꿀 자리: `balance`(`--date`), `transfer`(`--date`), `transaction.js:58` → `withField('date', UsageError, () => parseDateOrToday(date, usage))`(`withField`는 `UsageError`에만 field를 달아 `today()`의 `DataError`는 그대로 지나간다), `recurring add`(`--start`, option `'start'`), `recurring apply`(`--month`), `summary`(`--month`), `server.js:32`.
- 같은 커밋에서 `add.js:28`, `balance.js:31`, `transfer.js:35`의 `validateDataOption` 호출과 쓰지 않게 된 import를 지운다. 바로 뒤 `loadData`가 같은 검사를 같은 순서로 한다.
- 다른 `validateDataOption`은 그대로 둔다: `edit`·`export`·`import`·`budget`·`recurring`·`serve`·`listing.js`는 그 사이에 다른 검사나 파일 읽기가 있거나 `loadData`를 부르지 않아 지우면 오류 순서가 바뀐다.
- 테스트(`test/input.test.js`): `GAGYEBU_TODAY`가 없는 기본 env 대신 `process.env.GAGYEBU_TODAY`를 테스트 안에서 잠깐 설정하고 되돌려(`t.after`) `parseDateOrToday(undefined)` → 그 날, `parseDateOrToday('어제')` → 전날, `parseMonthOrCurrent(undefined)` → 그 달, `parseMonthOrCurrent('2026-13', 'u', 'start')` → `--start는 YYYY-MM 형식의 달이어야 합니다: 2026-13`.
- 확인: `npm test`. `grep -nE "=== undefined \? (today|currentMonth)\(\)|\?\? currentMonth\(\)" src -r` 결과 없음.

### 4. 이름 해석과 조사 문구를 입력 모듈로 모은다

- 파일: `src/input.js`, `src/category.js`, `src/store.js`, `src/transaction.js`, `src/commands/{account,budget,category}.js`, `test/input.test.js`(필요하면 `test/category.test.js`의 `parseName` import 경로)
- `parseName(args, usage, label)`을 `input.js`로 옮기고 `label`을 필수로 한다. `category`·`budget`은 `'분류'`, `account`는 `'계좌'`를 넘긴다. `category.js`에서 지우고 쓰지 않게 된 import를 정리한다.
- 조사:
  - `parseMonth`: `` `${withParticle(`--${option}`, '은/는')} YYYY-MM …` `` (`--month`·`--start`·`--end` 모두 `는`으로 같다).
  - `parseDate(text, usage, subject = '날짜', env)`: 문구는 `` `${withParticle(subject, '은/는')} YYYY-MM-DD·…` ``. 부르는 쪽은 조사 없이 `'--from'`(은), `'--to'`(는), `transaction.js:94` `'date'`(는)를 넘긴다.
  - `store.js` `writeJsonFile`: `` `${withParticle(label, '을/를')} 쓸 수 없습니다` `` 3곳(`데이터 파일`·`이력 파일` 모두 `을`).
- 바꾸지 않는 것: `store.js:130` `` `거래 #${id}가` ``. `withParticle`을 쓰면 `#1이`처럼 출력이 바뀐다(범위 밖, 정한 것 참고). 고정 낱말에 적힌 조사(`'--year는'`, `'--day가'` 등)는 낱말이 바뀌지 않으므로 그대로 둔다.
- 테스트(`test/input.test.js`): `parseName`: 빈 인자 → `계좌 이름이 없습니다`, 둘 → `예상하지 않은 인자입니다: b`, `'  '` → `계좌 이름은 앞뒤 공백을 뺀 1~20자여야 합니다:   `, `' 식비 '` → `'식비'`. `parseDate('x', u, '--from')` 메시지가 `--from은 …`로 시작, `parseDate('x', u)`가 `날짜는 …`로 시작.
- 확인: `npm test`. `grep -n "from '../category.js'" src/commands/account.js` 결과 없음, `grep -n "parseName" src/category.js` 결과 없음.

### 5. 테스트 도우미 복사를 helpers.js로 모은다

- 파일: `test/helpers.js`, `test/{budget,category,recurring,search,summary}.test.js`
- `helpers.js`에 `assertError({ status, stdout, stderr }, expectedStatus, expectedText)`(지금 `budget·category.test.js`의 것과 같은 본문)을 더한다. 다섯 파일의 `output`·`assertError` 로컬 정의를 지우고 `helpers.js`에서 가져온다. `category.test.js`의 `assertOutput`, `recurring.test.js`의 `assertDataError`는 요청 밖이라 그대로 둔다.
- `category.test.js:61` 테스트: `replace(/ +/g, ' ')`를 없애고 실제 출력 줄을 그대로 비교한다. 기대값은 `DEFAULT_CATEGORIES`로 만들되 칸 너비는 손으로 적은 리터럴 줄(머리줄 포함)로 두어, 칸이 어긋나면(예: `formatTable`의 너비 계산을 망가뜨리면) 실패하게 한다. `거래` 칸이 오른쪽 맞춤인 것도 그 리터럴로 확인한다. 만든 뒤 `formatTable`의 `displayWidth`를 잠깐 `text.length`로 바꿔 이 테스트가 실패하는지 한 번 확인하고 되돌린다.
- 확인: `npm test`. `grep -nE "^function (output|assertError)\b" test/*.test.js` 결과 없음.
- 커밋 뒤 `result.md`를 쓴다(리포 밖 단위 폴더, 커밋하지 않음). 아래 점검 grep 명령과 출력, `npm test` 요약 줄을 적는다.

## 점검 항목

- 단일 명령 14개(`add backup balance edit export import report restore rm serve stats summary transfer undo`): `parseOptions`를 직접 부르지 않고 `parseCommand`를 쓴다. `grep -lE "parseOptions\(|options\.help|console\.log\(USAGE\)" src/commands/*.js` → 결과 없음(`help.js`는 `parseOptions`를 남겨도 된다; 결과에 `help.js`만 남으면 result.md에 이유를 적는다).
- `parseCommand`·`parseSubcommand`·`parseListingArgs`: 안에서 `console.log`가 없다. `--help`면 `{ help }`를 돌려주고 명령이 출력한다. 모든 명령의 `--help` 출력·종료 코드 0이 바뀌지 않는다(기존 테스트).
- 각 명령의 오류 문구와 순서가 그대로다: 모르는 옵션·값 없는 옵션 → 종료 2, stderr `오류: …`와 그 명령 사용법 한 줄; 인자 없는 명령에 남는 인자 → `예상하지 않은 인자입니다: <첫 인자>`; 위치 인자 명령은 지금 검사 그대로.
- `import`·`recurring apply`: `appendTransactions`를 쓰고 직접 `nextId`를 더하지 않는다. `grep -n "nextId" src/commands/*.js` → 결과 없음. 0건·dry-run이면 파일을 쓰지 않는다.
- 기본 날짜·달: `grep -rnE "=== undefined \? (today|currentMonth)\(\)|\?\? currentMonth\(\)" src` → 결과 없음. `budget list`의 `currentMonth()`(옵션 없음)와 `web.js` 폼 기본값 `today()`는 해석이 아니라 그대로 둔다.
- `validateDataOption`: `add`·`balance`·`transfer`에 없다. 남은 자리는 `edit export import budget recurring serve listing.js`뿐이다.
- 조사: `grep -nE '\}(은|는|이|가|을|를)[ ,]' src/*.js src/commands/*.js | grep -v withParticle` → `store.js`의 `거래 #${id}가` 한 줄만 남는다. `parseDate`·`parseMonth`·`writeJsonFile` 문구가 바뀌기 전과 글자 하나까지 같다.
- 이름 해석: `parseName`은 `src/input.js`에만 있고 `commands/account.js`는 `category.js`를 import하지 않는다.
- 테스트: `test/*.test.js`에 `output`·`assertError` 로컬 정의가 없다. `category.test.js`가 공백을 줄이지 않는다(`grep -n "replace(/ +/g" test/category.test.js` 결과 없음).
- 기존 테스트 기대값을 바꾸지 않는다(커밋 5의 도우미 import와 category 표 비교는 예외). 사용자에게 보이는 출력이 바뀌면 실패다.
- `npm test` 통과, 커밋 메시지는 한국어 한 줄 "무엇을 한다" 꼴.

## 정한 것

- `parseSubcommand`도 `console.log`를 하지 않고 `{ help }`를 돌려주게 바꾼다. "같은 약속"과 "공용 함수 안에서 출력하지 않는다"를 함께 만족하는 길이 이것뿐이고, 고칠 곳은 하위 명령 4개뿐이다.
- 남는 인자 검사는 `positional` 깃발 하나로 정했다. 위치 인자를 받는 6개 명령은 지금 쓰는 검사 함수를 그대로 둔다. `maxArgs` 같은 개수 검사를 공용으로 하면 `restore ''  x`처럼 "없음"보다 "남음"을 먼저 내는 경우가 생겨 오류 순서가 바뀐다.
- `help.js`와 `cli.js --version`은 `--data`·`--help`를 받지 않아 `parseCommand`에 맞지 않으므로 그대로 둔다(14개에 들지 않는다).
- `validateDataOption`은 바로 뒤가 `loadData`인 세 곳(`add`, `balance`, `transfer`)만 지운다. 나머지는 지우면 오류 순서가 바뀐다.
- 기본 연도(`report`, `server.js`의 `currentYear()`)는 요청에 없어 그대로 둔다.
- `store.js`의 `거래 #${id}가`는 `withParticle`로 바꾸면 숫자에 따라 `이`가 되어 출력이 바뀐다. 요청의 "동작 변화 없음"을 우선해 남기고 result.md에 남은 이유를 적는다.
- `recurring.test.js`의 `assertDataError`, `category.test.js`의 `assertOutput`은 요청이 이름 댄 `output`·`assertError`가 아니어서 그대로 둔다.
