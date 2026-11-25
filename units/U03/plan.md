# U03 거래 추가 — 구현 플랜

프로젝트: `/Users/watson/dev-workspace/gagyebu` (main, 기준 커밋 `9b0284b`)

## 지금 상태

- `src/cli.js`: `commands = { help }`. `run`은 `commands[name].run(args, { commands })`의 반환값을 종료 코드로 쓰고, 던진 `UsageError`(종료 2, stderr `오류: …` + 사용법 한 줄)·`DataError`(종료 1, 한 줄)는 `reportError`가 처리한다. 명령은 출력·종료 코드만 신경 쓰고 오류는 던지면 된다.
- `src/options.js` `parseOptions(argv, { values, flags })` → `{ args, options, error }`. `-5`처럼 `--`로 시작하지 않는 토큰은 위치 인자로 들어간다.
- `src/store.js`: `resolveDataPath(dataOption, env, home)`, `readData(path)`(없으면 `{ version: 1, nextId: 1, transactions: [] }`, 깨지면 `DataError`), `writeData(path, data)`(임시 파일 + rename, 실패하면 `DataError`).
- `src/commands/help.js`: 명령마다 `export const summary`를 읽어 목록을 찍는다(삽입 순서, 이름 폭에 맞춰 padEnd). 사용법 오류 패턴은 `parseOptions` → `error ?? \`예상하지 않은 인자 ${args[0]}\``.
- 테스트: `test/cli.test.js`의 `runCli(...args)`는 `spawnSync`로 bin을 돌린다(환경 변수는 부모 것 그대로). help 출력 기대값이 문자열 하나로 박혀 있다.

## 요구사항 (request.md 완료 조건)

1. 사용법: `gagyebu add <금액> [--type expense|income] [--category <분류>] [--date YYYY-MM-DD] [--memo <글>] [--data <경로>]`
2. 기본값: `type` `expense`, `category` `기타`, `date` 오늘(로컬 시간), `memo` `''`, `tags` `[]`, `account` `현금`.
3. 금액: 숫자만으로 된 양의 정수(쉼표·단위 없음). 0, 음수, 소수, 숫자 아닌 값 → 사용법 오류(종료 2).
4. 날짜: `YYYY-MM-DD`이고 실제로 있는 날(`2026-02-30` 거부). 틀리면 사용법 오류.
5. 모르는 옵션, 빠진 금액 → 사용법 오류.
6. `id`는 데이터의 `nextId`, 저장 뒤 `nextId`는 1 오른다.
7. 성공: stdout `추가했습니다: #<id> <날짜> <지출|수입> <금액 쉼표>원 <분류> <메모>` 한 줄, 종료 0.
8. `help` 명령 목록에 `add`가 보인다.
9. 테스트: CLI를 임시 데이터 파일로 돌려 저장 내용·출력·id 증가·각 오류의 종료 코드 확인. 금액 쉼표 형식 함수는 따로 단위 테스트.

범위 밖: `오늘`·`1만2천` 같은 입력 편의, 분류 검증, 계좌 관리, `transfer` 타입, `--tags`·`--account` 옵션.

## 커밋

### 1. 금액을 천 단위 쉼표와 원으로 형식화하는 함수를 더한다

- 파일: `src/format.js`(새), `test/format.test.js`(새)
- `export function formatWon(amount)` → `'12,300원'`. 구현은 `` `${amount.toLocaleString('en-US')}원` `` 한 줄(Node 24는 full ICU).
- 테스트: `0`→`0원`, `999`→`999원`, `1000`→`1,000원`, `12300`→`12,300원`, `1234567`→`1,234,567원`, `Number.MAX_SAFE_INTEGER`→`9,007,199,254,740,991원`.
- 확인: `npm test`

### 2. add 명령으로 거래 하나를 데이터 파일에 더한다

- 파일: `src/commands/add.js`(새), `src/cli.js`, `test/cli.test.js`, `test/add.test.js`(새)
- `src/commands/add.js`:
  - `export const summary = '거래 하나를 더한다.'`
  - `const USAGE = '사용법: gagyebu add <금액> [--type expense|income] [--category <분류>] [--date YYYY-MM-DD] [--memo <글>] [--data <경로>]'`
  - `run(argv)`:
    1. `parseOptions(argv, { values: ['type', 'category', 'date', 'memo', 'data'], flags: ['help'] })`. `error`가 있으면 `throw new UsageError(error, USAGE)`.
    2. `options.help`이면 `console.log(USAGE)`, `return 0`(SPEC의 `<명령> --help`; 다른 인자 검사보다 먼저).
    3. `args.length === 0` → `UsageError('금액이 없다', USAGE)`. `args.length > 1` → `UsageError(\`예상하지 않은 인자 ${args[1]}\`, USAGE)`.
    4. 금액: `/^[0-9]+$/`에 맞고 `Number(x)`가 `Number.isSafeInteger`이고 `> 0`이어야 한다. 아니면 `UsageError(\`금액은 양의 정수여야 한다: ${x}\`, USAGE)`.
    5. type: 기본 `expense`. `expense`·`income`이 아니면 `UsageError(\`--type은 expense 또는 income이어야 한다: ${v}\`, USAGE)`.
    6. category: 기본 `기타`. 빈 문자열(`--category=`)이면 `UsageError('--category 값이 비었다', USAGE)`.
    7. date: 주면 `/^\d{4}-\d{2}-\d{2}$/` + 실제 날짜 확인(`new Date(Date.UTC(y, m - 1, d))`의 UTC 연·월·일이 입력과 같은지; 연도 0~99가 1900년대로 바뀌는 것은 `setUTCFullYear(y)`로 막거나 regex의 4자리로 충분한지 테스트로 확인). 틀리면 `UsageError(\`날짜는 YYYY-MM-DD 형식의 있는 날이어야 한다: ${v}\`, USAGE)`. 안 주면 로컬 시간의 오늘(`getFullYear`/`getMonth()+1`/`getDate`, 두 자리 0 채움).
    8. memo: 기본 `''`.
    9. 여기까지 사용법 검사가 끝난 뒤에만 데이터를 연다: `const filePath = resolveDataPath(options.data)`, `const data = readData(filePath)`.
    10. `data.nextId`가 1 이상의 safe integer가 아니거나 `data.transactions`가 배열이 아니면 `DataError(\`데이터 파일을 읽을 수 없습니다: ${filePath} (nextId 또는 transactions가 올바르지 않습니다)\`)`(store의 읽기 오류 문구와 맞춘다).
    11. 거래 `{ id: data.nextId, date, type, amount, category, account: '현금', memo, tags: [] }`(SPEC의 필드 순서)를 `transactions`에 push, `nextId += 1`, `writeData(filePath, data)`.
    12. `console.log` 한 줄 후 `return 0`. 형식: `추가했습니다: #${id} ${date} ${type === 'income' ? '수입' : '지출'} ${formatWon(amount)} ${category}` 다음, memo가 있으면 `' ' + memo`(memo가 비면 끝 공백 없음).
- `src/cli.js`: `commands`에 `add: await import('./commands/add.js')`를 `help` 뒤에 더한다.
- `test/cli.test.js`: help 기대 출력을 `'  help  사용법과 명령 목록을 보여 준다.\n  add   거래 하나를 더한다.\n'`로 고친다.
- `test/add.test.js`(CLI를 `spawnSync`로 돌림; 매 테스트 `mkdtempSync` 임시 폴더, `t.after`로 삭제; `env: { ...process.env, GAGYEBU_DATA: <임시 폴더의 다른 경로> }`로 실제 홈 파일을 절대 건드리지 않게 하고, 데이터 경로는 `--data`로 준다):
  - 모든 옵션을 준 추가: `add 12300 --type income --category 월급 --date 2026-02-28 --memo 11월분 --data <p>` → 종료 0, stderr 빈 글, stdout `추가했습니다: #1 2026-02-28 수입 12,300원 월급 11월분\n`, 파일 내용 `{ version: 1, nextId: 2, transactions: [{ id: 1, date: '2026-02-28', type: 'income', amount: 12300, category: '월급', account: '현금', memo: '11월분', tags: [] }] }`.
  - 기본값: `add 5000 --data <p>` → `type: 'expense'`, `category: '기타'`, `memo: ''`, `tags: []`, `account: '현금'`, date는 실행 전후에 테스트가 계산한 로컬 오늘 중 하나. stdout은 `추가했습니다: #1 <오늘> 지출 5,000원 기타\n`(끝 공백 없음).
  - id 증가: 같은 파일에 두 번 더하면 두 번째 출력이 `#2`, `transactions` 길이 2, ids `[1, 2]`, `nextId: 3`. 또 `nextId: 10`인 파일을 미리 쓰고 더하면 `#10`, `nextId: 11`.
  - `GAGYEBU_DATA`만 주고 `--data` 없이 더하면 그 파일에 저장된다.
  - 사용법 오류(종료 2, stdout 빈 글, stderr 둘째 줄이 USAGE와 정확히 같음, 데이터 파일이 생기지 않음): 금액 없음(`add --data p`), `0`, `-5`, `1.5`, `abc`, `1,000`, `9007199254740993`, 남는 인자(`add 1 2`), 모르는 옵션(`--nope`), `--type transfer`, `--date 2026-02-30`, `--date 2026-13-01`, `--date 2026-2-3`, `--date 오늘`, `--category=`, 값 없는 `--memo`.
  - 사용법 오류 시 이미 있는 데이터 파일 내용이 바뀌지 않음(한 경우면 충분).
  - `add --help` → 종료 0, stdout `USAGE\n`.
  - 처리 오류: 깨진 JSON 파일에 더하기 → 종료 1, stderr 한 줄 `오류: 데이터 파일을 읽을 수 없습니다: …`, 파일 내용 그대로. `transactions`가 배열이 아닌 파일 → 종료 1.
  - `2024-02-29`는 받고 `2026-02-29`는 거부(윤년).
- 확인: `npm test`, 그리고 `git status` 깨끗, 실제 `~/.gagyebu`가 새로 생기거나 바뀌지 않음.

## 점검 항목

- `formatWon`: 정수를 천 단위 쉼표 + `원`으로 바꾼다(`0원`, `1,000원`, `1,234,567원`). 별도 단위 테스트가 있다.
- `add`: 모르는 옵션·남는 인자·빠진 금액 → 종료 2, stdout 비어 있음, stderr 정확히 두 줄 `오류: …`와 add 사용법 한 줄.
- `add`: 금액이 `^[0-9]+$`가 아니거나 0이거나 safe integer를 넘으면 종료 2. `-5`·`1.5`·`abc`·`1,000` 모두 거부.
- `add`: `--type`이 `expense`·`income` 밖이면 종료 2. `--date`가 `YYYY-MM-DD`가 아니거나 없는 날(`2026-02-30`, `2026-02-29`, `2026-13-01`)이면 종료 2.
- `add`: 사용법 오류에서는 데이터 파일을 읽지도 쓰지도 않는다(새 파일이 생기지 않고, 있던 파일은 바이트 그대로).
- `add`: 데이터 경로는 `resolveDataPath(options.data)`로만 정한다(`--data` > `GAGYEBU_DATA` > 기본값). 쓰기는 `writeData`만 쓴다(직접 `writeFileSync` 없음).
- `add`: 깨진 데이터 파일, `nextId`·`transactions` 형식 오류 → 종료 1, stderr 한 줄 `오류: 데이터 파일을 읽을 수 없습니다: <경로> (…)`, 파일은 그대로.
- `add`: 저장된 거래는 `{ id, date, type, amount, category, account, memo, tags }`이고 기본값은 `expense`·`기타`·로컬 오늘·`''`·`[]`·`현금`. `amount`는 숫자(문자열 아님).
- `add`: `id`는 읽은 `nextId`, 저장 뒤 `nextId`는 +1. 이미 있는 거래는 그대로 남는다.
- `add`: 성공 출력은 stdout 정확히 한 줄 `추가했습니다: #<id> <날짜> <지출|수입> <금액>원 <분류>[ <메모>]`, 메모가 비면 끝 공백 없음. 종료 0, stderr 비어 있음.
- `add --help` → stdout 사용법 한 줄, 종료 0.
- `help`: 목록에 `add  거래 하나를 더한다.`가 보이고 칸이 맞는다.
- 테스트는 임시 폴더만 쓰고, 자식 프로세스에 `GAGYEBU_DATA`를 임시 경로로 넘겨 실제 홈 데이터에 닿지 않는다.
- 사용자에게 보이는 문구·커밋 메시지는 한국어, 주석은 이유와 제약만.

## 정한 것

- 메모가 비면 출력 끝의 공백을 뺀다. 요청 형식 그대로면 줄 끝에 공백이 남아 테스트·복사에 거슬린다.
- `add --help`를 지원한다. SPEC 관례(`gagyebu <명령> --help`)이고 `help` 명령과 같은 방식이다.
- 남는 위치 인자는 사용법 오류(`예상하지 않은 인자 X`). help와 같은 문구.
- 금액이 `Number.MAX_SAFE_INTEGER`를 넘으면 사용법 오류. JSON에 정확히 저장할 수 없다. 앞자리 0(`012`)은 숫자만으로 된 양의 정수라 받아 `12`로 저장한다.
- 빈 `--category=`는 사용법 오류. 분류 목록 검증(범위 밖)과 달리 출력이 깨지는 값이라 막는다. 빈 `--memo=`는 기본값과 같아 받는다.
- `nextId`·`transactions` 형식이 틀린 파일은 처리 오류(종료 1). 막지 않으면 `NaN` id로 데이터가 망가진다. 거래 하나하나의 형식 검사는 하지 않는다.
- `formatWon`은 `src/format.js`에 둔다. 목록·요약 단위가 다시 쓴다.
- `add`는 help 뒤에 등록한다(help 목록 순서 = 등록 순서).
