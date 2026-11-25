# U06 거래 수정과 삭제 — 구현 플랜

프로젝트: `/Users/watson/dev-workspace/gagyebu` (main, 기준 커밋 `15a853c`)

## 지금 상태

- `src/cli.js`: `commands` 객체(`help`, `add`, `list`)에 등록된 순서가 곧 `help` 목록 순서다. 각 명령 모듈은 `summary`와 `run(argv)`를 export한다. `UsageError(message, usage)` → 종료 2와 두 줄, `DataError(message)` → 종료 1과 한 줄(`reportError`).
- `src/commands/add.js`: 옵션 검사(`--type` expense|income, 빈 `--category`, `parseDate`, 빈 `--data`)를 모두 `readData` 앞에 한다. 확인 줄은 모듈 안에서 직접 만든다: `` `추가했습니다: #${id} ${date} ${label} ${formatWon(amount)} ${description}` ``(`label` 수입/지출, `description`은 메모가 있으면 `분류 메모`, 없으면 `분류`). `nextId`·`transactions`가 올바르지 않으면 `DataError(데이터 파일을 읽을 수 없습니다: <경로> (nextId 또는 transactions가 올바르지 않습니다))`.
- `src/input.js`: `parseAmount(text)` → 양의 정수 또는 `null`, `parseDate(text)` → `YYYY-MM-DD` 또는 `null`. `src/options.js` `parseOptions(argv, { values, flags })` → `{ args, options, error }`(`-1`처럼 `--`로 시작하지 않는 글은 인자).
- `src/store.js`: `resolveDataPath`, `readData`(파일 없으면 `{ version: 1, nextId: 1, transactions: [] }`), `writeData`(임시 파일 + rename).
- 테스트: `test/add.test.js`의 `fixture(t, envOverrides)` 꼴(임시 폴더, `GAGYEBU_DATA`를 임시 경로로, bin을 `spawnSync`)과 `assertUsageError`. `test/cli.test.js:21`이 `help` 출력 전체를 문자열로 비교한다.

## 요구사항 (request.md 완료 조건)

1. `edit <id> [--amount <금액>] [--type expense|income] [--category <분류>] [--date <날짜>] [--memo <글>] [--data <경로>]`: 준 값만 바꾼다. 금액·날짜는 `add`와 같은 해석(`parseAmount`·`parseDate`)과 검증. 바꿀 값이 하나도 없으면 사용법 오류.
2. `edit` 성공 시 `수정했습니다: #<id> …` 한 줄(`add`의 확인 줄과 같은 꼴, 바뀐 뒤 값).
3. `rm <id> [--data <경로>]`: 지우고 `삭제했습니다: #<id> …` 한 줄. `nextId`는 그대로(지운 id 재사용 없음).
4. id가 양의 정수가 아니면 사용법 오류(종료 2), 없는 id면 `오류: 거래 #<id>가 없습니다`(종료 1).
5. `help`에 두 명령이 보인다.
6. 테스트: 일부 값만 바뀌는지, 다른 거래가 그대로인지, 지운 뒤 `add`의 id가 이어지는지, 각 오류의 종료 코드.

범위 밖: 여러 거래 한꺼번에 지우기, 되돌리기.

## 커밋

### 1. 거래 확인 줄과 번호 해석을 공용으로 뺀다

- 파일: `src/transaction.js`(새), `src/commands/add.js`, `test/transaction.test.js`(새)
- `src/transaction.js` (모두 `export`):
  - `describeTransaction({ id, date, type, amount, category, memo })` → `` `#${id} ${date} ${수입|지출} ${formatWon(amount)} ${분류[ 메모]}` ``. `add.js`의 `label`·`description` 계산을 그대로 옮긴다.
  - `parseId(text)` → `/^[1-9][0-9]*$/`이고 `Number.isSafeInteger`면 숫자, 아니면 `null`.
- `add.js`: 확인 줄을 `` `추가했습니다: ${describeTransaction(transaction)}` ``로. 출력은 바이트 단위로 같아야 한다(기존 `add.test.js`가 그대로 통과).
- `test/transaction.test.js`: `describeTransaction` 메모 있음/없음, 수입/지출 각 한 사례. `parseId` 성공 `1`, `42`, `9007199254740991`; 실패 `0`, `-1`, `01`, `1.5`, `1e3`, `abc`, `''`, ` 1`, `+1`, `9007199254740992`.
- 확인: `npm test`.

### 2. edit 명령으로 거래 값 일부를 바꾼다

- 파일: `src/commands/edit.js`(새), `src/cli.js`(`commands`에 `edit` 추가, `list` 뒤), `test/edit.test.js`(새), `test/cli.test.js`(help 기대 문자열)
- `USAGE = '사용법: gagyebu edit <번호> [--amount <금액>] [--type expense|income] [--category <분류>] [--date YYYY-MM-DD] [--memo <글>] [--data <경로>]'`, `summary = '거래의 값 일부를 바꿉니다.'`
- 흐름(사용법 검사는 모두 `readData` 앞):
  1. `parseOptions(argv, { values: ['amount', 'type', 'category', 'date', 'memo', 'data'], flags: ['help'] })`; `error` → `UsageError(error, USAGE)`; `--help` → 사용법 출력, 0.
  2. 인자 0개 → `UsageError('번호가 없습니다', USAGE)`; 2개 이상 → `` `예상하지 않은 인자 ${args[1]}` ``.
  3. `parseId(args[0])`가 `null` → `` `번호는 양의 정수여야 합니다: ${args[0]}` ``.
  4. 바꿀 값 모으기(`changes` 객체): `--amount` → `parseAmount`, `null`이면 `` `금액은 양의 정수여야 합니다: ${입력}` ``; `--type` → `add`와 같은 검사·문구; `--category` → 빈 글이면 `--category 값이 비었습니다`; `--date` → `parseDate`, `null`이면 `add`와 같은 문구; `--memo` → 그대로(빈 글 허용 = 메모 지우기). `--data` 빈 글 → `--data 값이 비었습니다`.
  5. `changes`가 비었으면 `UsageError('바꿀 값이 없습니다', USAGE)`(`--data`만 준 경우 포함).
  6. `readData` → `transactions`가 배열이 아니면 `add`와 같은 꼴의 `DataError`(`transactions가 올바르지 않습니다`). `transactions.find((t) => t.id === id)`가 없으면 `` DataError(`거래 #${id}가 없습니다`) ``.
  7. `Object.assign(transaction, changes)` → `writeData` → `` `수정했습니다: ${describeTransaction(transaction)}` ``.
- `test/edit.test.js` (`add.test.js`의 fixture 꼴, `GAGYEBU_TODAY: '2026-03-01'` 고정, 시작 데이터는 파일에 직접 써서 거래 2~3개와 `nextId`):
  - `edit 2 --amount 1만2천 --memo 점심` → 종료 0, stdout `수정했습니다: #2 <원래 날짜> 지출 12,000원 <원래 분류> 점심\n`; 파일에서 #2의 `amount`·`memo`만 바뀌고 `date`·`type`·`category`·`account`·`tags`는 그대로, 다른 거래와 `nextId`·`version`은 `deepEqual`로 그대로.
  - 모든 옵션 한꺼번에(`--type income --category 월급 --date 어제 --amount 5000원 --memo ''`): 저장값 `type income`, `date 2026-02-28`, `amount 5000`, `memo ''`; 확인 줄은 메모 없는 꼴(`… 수입 5,000원 월급`).
  - 사용법 오류(종료 2, stdout 빈 글, stderr 둘째 줄이 edit USAGE, 파일 바이트 그대로): 인자 없음, `edit 0 --memo x`, `edit -1 --memo x`, `edit abc --memo x`, `edit 1.5 --memo x`, `edit 1 2 --memo x`, `edit 1`(바꿀 값 없음), `edit 1 --data <경로>`(바꿀 값 없음), `--amount 0`, `--amount 1.5만`, `--type transfer`, `--category ''`, `--date 02-30`, `--nope x`.
  - 없는 id: `edit 99 --memo x` → 종료 1, stderr 정확히 `오류: 거래 #99가 없습니다\n`, 파일 그대로. 데이터 파일이 없을 때도 같은 오류이고 파일을 만들지 않는다.
  - `edit --help` → 종료 0, stdout USAGE 한 줄.
- `test/cli.test.js`: help 기대 문자열에 `  edit  거래의 값 일부를 바꿉니다.` 줄 추가(칸 맞춤은 `padEnd`가 한다).
- 확인: `npm test`; 손으로 임시 파일에 `add` 두 번 → `edit 1 --amount 3만` → `list`.

### 3. rm 명령으로 거래를 지운다

- 파일: `src/commands/rm.js`(새), `src/cli.js`(`edit` 뒤에 `rm`), `test/rm.test.js`(새), `test/cli.test.js`(help 기대 문자열)
- `USAGE = '사용법: gagyebu rm <번호> [--data <경로>]'`, `summary = '거래 하나를 지웁니다.'`
- 흐름: `parseOptions(argv, { values: ['data'], flags: ['help'] })` → `edit`과 같은 인자 0개/2개 이상/`parseId`/빈 `--data` 검사 → `readData` → 배열 검사 → `findIndex`, 없으면 `` DataError(`거래 #${id}가 없습니다`) `` → `splice` → `writeData`(`nextId`는 손대지 않는다) → `` `삭제했습니다: ${describeTransaction(removed)}` ``.
- `test/rm.test.js`:
  - 거래 3개 중 `rm 2` → 종료 0, stdout `삭제했습니다: #2 …\n`(지운 거래 값), 파일에 #1·#3이 그대로, `nextId` 그대로.
  - 가장 큰 id를 지운 뒤 `add` → 새 거래 id가 지우기 전 `nextId`(지운 id를 다시 쓰지 않는다). 예: #1·#2 있고 `nextId: 3`에서 `rm 2` → `add 1000` → `추가했습니다: #3 …`, `nextId: 4`.
  - 같은 id를 두 번 지우면 두 번째는 종료 1, `오류: 거래 #2가 없습니다\n`.
  - 사용법 오류(종료 2, 둘째 줄 rm USAGE, 파일 그대로): 인자 없음, `0`, `-1`, `abc`, `1 2`, `--memo x`(모르는 옵션), `--data ''`.
  - `rm --help` → 종료 0, USAGE 한 줄.
- `test/cli.test.js`: help 기대 문자열에 `  rm    거래 하나를 지웁니다.` 줄 추가.
- 확인: `npm test`; 손으로 `rm` 뒤 `add`의 번호 확인.

## 점검 항목

- 공용: 확인 줄 꼴은 `describeTransaction` 한 곳에서만 만든다. `add`·`edit`·`rm` 확인 줄은 `<동사>했습니다: #<id> <YYYY-MM-DD> <수입|지출> <n,nnn원> <분류>[ <메모>]` 한 줄이고, `add` 출력은 이전과 같다.
- `edit`·`rm`의 `<id>`: `^[1-9][0-9]*$`이고 안전한 정수만. 빠짐·`0`·음수·소수·앞 0·문자·남는 인자 → 종료 2, stdout 빈 글, stderr `오류: …` 한 줄과 그 명령의 사용법 한 줄. 데이터 파일은 읽지도 쓰지도 않는다.
- `edit`: 모르는 옵션, 값 없는 옵션, `--amount`·`--date` 해석 실패(`add`와 같은 문구), `--type`이 expense|income 밖, 빈 `--category`, 빈 `--data`, 바꿀 값 없음(`--data`만 준 경우 포함) → 종료 2와 사용법 줄. 준 필드만 바뀌고 `id`·`account`·`tags`와 다른 거래·`nextId`·`version`은 그대로. `--memo ''`는 메모를 지운다. 확인 줄은 바뀐 뒤 값.
- `rm`: 모르는 옵션·빈 `--data` → 종료 2. 지운 거래만 빠지고 나머지 순서·값과 `nextId`는 그대로. 확인 줄은 지운 거래의 값.
- 없는 id(`edit`·`rm`, 데이터 파일이 없을 때 포함) → 종료 1, stderr 정확히 `오류: 거래 #<id>가 없습니다`, 사용법 줄 없음, 파일을 만들거나 바꾸지 않는다. `transactions`가 배열이 아니면 종료 1 `오류: 데이터 파일을 읽을 수 없습니다: …`.
- 쓰기는 `writeData`로만(임시 파일 + rename). 문구는 합니다체.
- `help` 목록: `help`, `add`, `list`, `edit`, `rm` 순서로 각 summary가 보인다. `edit --help`·`rm --help`는 사용법 한 줄, 종료 0.
- 테스트는 임시 폴더의 데이터 파일만 쓴다(`GAGYEBU_DATA`를 임시 경로로). `npm test` 통과.

## 정한 것

- 번호 인자 이름은 사용법에 `<번호>`로 적는다(`list` 표 머리 `번호`와 맞춤). 오류 문구 `번호가 없습니다`, `번호는 양의 정수여야 합니다: <입력>`.
- `01`·`+1`처럼 앞에 0이나 부호가 붙은 글은 받지 않는다: "양의 정수"를 저장 id와 똑같이 쓰는 글로 좁혀 모호함을 없앤다.
- `--data`는 바꿀 값으로 세지 않는다(데이터 위치일 뿐).
- `--memo ''`는 허용해 메모를 지울 수 있게 한다. `--category ''`는 `add`처럼 거부한다.
- 바꾼 값이 원래와 같아도 오류 없이 저장하고 확인 줄을 낸다(단순함).
- `--type`은 `add`처럼 expense|income만 받는다. 이체(transfer)는 뒤 단위.
- 확인 줄·번호 해석을 `src/transaction.js`로 모아 세 명령이 같은 꼴을 쓰게 한다(요구사항 2 "같은 꼴"을 코드로 보장).
- `edit` 옵션 검증 함수는 `add`와 공유하지 않고 각 명령에 둔다: `add`의 기본값(`expense`·`기타`·오늘)과 `edit`의 "준 것만" 의미가 달라 공유하면 분기가 늘어난다. 문구는 같게 맞춘다.
