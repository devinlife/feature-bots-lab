# U14 플랜: 이체와 잔액

## 지금 상태

- 구분: `src/types.js`에 `TYPES`(입력용 expense·income), `RECORD_TYPES`(+transfer), `TYPE_LABELS`(transfer: '이체' 이미 있음). `parseType`(input.js)은 `TYPES`만 받는다.
- 읽기 검사: `src/store.js` `validateTransaction`은 transfer를 받아 주지만 `toAccount`는 보지 않는다.
- 거래: `src/transaction.js`의 `buildTransaction`, `applyChanges(data, id, changes)`, `describeTransaction`(분류 자리에 `category`), `filterTransactions`(account는 `transaction.account`만 비교), `listTotals`(income·expense만 셈, 이체는 이미 빠짐).
- 목록 출력: `src/listing.js` `printTransactions`가 표와 `N건, 수입 X원, 지출 Y원` 줄을 낸다. list·search가 함께 쓴다.
- 계좌: `src/account.js`의 `requireAccount`, `listAccounts`, `removeAccount`가 `countTransactionsBy(transactions, 'account')`로 건수를 센다(받는 쪽은 안 셈).
- 집계: `src/report.js` `summarizeMonth`·`budgetUsage`는 `TYPES`/`EXPENSE`만 보므로 이체는 이미 빠진다. 바꿀 코드 없음, 테스트만 더한다.
- 명령 등록: `src/commands/<이름>.js`가 `name`·`summary`·`order`·`run`을 내보내면 된다. 쓰인 order: 10 20 30 40 50 60 70 75 80 82 85 90 95 100 110.

## 재사용과 자리

| 무엇 | 자리 | 쓰는 것 |
|---|---|---|
| 이체 거래 만들기 | `src/transaction.js` 새 `buildTransfer(data, { date, amount, from, to, memo }, filePath, usage)` | `requireAccount`, `readError`(nextId 검사는 `buildTransaction`과 같은 문구 — 검사 부분을 작은 내부 함수로 빼서 둘이 함께 쓴다) |
| 같은 계좌 검사 | `src/transaction.js` 새 `requireDistinctAccounts(from, to, usage)` | transfer 명령과 `applyChanges`가 함께 쓴다 |
| 분류 칸 글 | `src/transaction.js` 새 `categoryText(transaction)`: 이체면 `<account>→<toAccount>`, 아니면 `category` | `describeTransaction`과 `printTransactions`가 함께 쓴다 |
| 구분 표시 | `TYPE_LABELS`(types.js) 그대로 | list·edit 확인 줄 |
| 계좌가 쓰인 건수 | `src/account.js` 새 `countAccountUse(transactions)`: account와 toAccount를 다 센 Map | `listAccounts`·`removeAccount`가 `countTransactionsBy(…,'account')` 대신 쓴다 |
| 잔액 계산 | `src/account.js` 새 `accountBalances({ accounts, transactions }, date)` → `{ date, accounts: [{ name, opening, balance }], total }` | `INCOME`·`EXPENSE`(types.js) |
| 파싱 | `src/input.js`의 `parseAmount`, `parseDate`, `parseNonemptyOption`, `today` | 새 파서 없음 |
| 데이터·출력 | `loadData`·`writeData`·`validateDataOption`(store.js), `formatWon`·`formatTable`(format.js), `parseOptions`(options.js) | |
| 테스트 | `test/helpers.js`의 `runCli`, `testEnv`, `tempDir`, `currentData`, `transaction`, `writeJson`, `readJson`, `assertUsageError` | 이체 픽스처는 `transaction({ type: 'transfer', category: '', account: '현금', toAccount: '통장' })` |

명령 모듈(`transfer.js`, `balance.js`, `edit.js`)은 인자 해석·`loadData`·공용 함수 호출·`writeData`/출력만 한다. 업무 규칙(같은 계좌, 구분 변경 금지, 잔액 공식)은 공용 모듈에 둔다.

## 요구사항(완료 조건)

1. `transfer <금액> --from <계좌> --to <계좌> [--date <날짜>] [--memo <글>]`이 `type: "transfer"` 거래 하나를 저장한다: `account`=보내는 계좌, `toAccount`=받는 계좌, `category: ''`, `tags: []`, `memo` 기본 `''`, `date` 기본 오늘. `nextId` 1 증가.
2. 같은 계좌끼리는 사용법 오류(종료 2), 없는 계좌는 종료 1. 확인 줄 `이체했습니다: #<id> <날짜> <보내는>→<받는> <금액>원`.
3. `summary`·`budget`의 합계에 이체가 들어가지 않는다(테스트로 확인).
4. `list`: 이체 행은 구분 `이체`, 분류 칸 `<보내는>→<받는>`. 합계 줄의 수입·지출에 넣지 않고 이체 건수·금액은 `이체 <N>건 <합>원`으로 따로. 구분 표시는 `TYPE_LABELS`를 쓴다.
5. `edit` 확인 줄이 이체를 `이체`로 보인다.
6. `list --account X`는 보내거나 받는 쪽이 X인 이체도 보인다(search·API도 같은 `filterTransactions`라 함께 따른다).
7. `edit`은 이체의 금액·날짜·메모·두 계좌를 바꾼다. 이체 → 다른 구분, 다른 구분 → 이체는 사용법 오류.
8. `account rm`은 이체(보내는 쪽이든 받는 쪽이든)가 쓰는 계좌를 거부한다.
9. `balance [--date <날짜>] [--json]`: 계좌마다 시작 잔액 + 수입 − 지출 − 보낸 이체 + 받은 이체(날짜 ≤ 기준일, 기본 오늘)와 합계. 음수는 `-` 붙여 보인다.
10. 테스트: 이체 저장, 잔액 계산(날짜 경계 포함), 요약에서 빠짐, list 표시와 필터, edit 제약, 계좌 삭제 거부.

## 커밋

### 1. 이체를 기록하는 transfer 명령을 더한다

- `src/store.js` `validateTransaction`: `type === 'transfer'`이면 `toAccount`가 빈 글 아닌 문자열이어야 한다. 아니면 `거래 #<id>: toAccount가 문자열이 아닙니다`(기존 문구 꼴).
- `src/transaction.js`: `requireDistinctAccounts`, `buildTransfer`, `categoryText`; `describeTransaction`이 `categoryText`를 쓴다.
- `src/commands/transfer.js`(order 25): 옵션 `from`·`to`·`date`·`memo`·`data`, 플래그 `help`. 사용법 `사용법: gagyebu transfer <금액> --from <계좌> --to <계좌> [--date YYYY-MM-DD] [--memo <글>] [--data <경로>]`. 검사 순서: 옵션 오류 → help → 금액 없음/남는 인자 → `parseAmount` → `--from`/`--to` 없음(`--from이 없습니다`·`--to가 없습니다`)과 빈 값(`parseNonemptyOption`) → 같은 계좌 → `parseDate` → `validateDataOption` → `loadData` → `buildTransfer`(없는 계좌 DataError) → 저장.
- 테스트 `test/transfer.test.js`: 저장된 레코드 전체(deepEqual), 확인 줄, `--date 어제`·`--memo`, 사용법 오류(금액 없음, 남는 인자, `--from`/`--to` 없음·빈 값, 같은 계좌, 잘못된 날짜, 모르는 옵션)는 `assertUsageError`와 파일 안 바뀜, 없는 계좌는 종료 1·`오류: 없는 계좌입니다: <이름> (gagyebu account add로 더하세요)`·파일 안 바뀜, `--help`. `test/store.test.js`: toAccount 없는 이체 레코드 → 읽기 오류.
- `test/summary.test.js`·`test/budget.test.js`: 이체가 섞인 데이터에서 `summary --json`의 income·expense와 `budget list --json`의 spent가 이체 없는 값과 같다.
- 확인: `npm test`, `node bin/gagyebu.js transfer 1만 --from 현금 --to 현금`이 종료 2.

### 2. 목록과 계좌 삭제에서 이체를 다룬다

- `src/transaction.js` `filterTransactions`: account 조건을 `account === t.account || account === t.toAccount`로. `listTotals`에 `transferCount`·`transfer`(금액 합) 더함.
- `src/listing.js` `printTransactions`: 분류 칸에 `categoryText`, 합계 줄 끝에 이체가 1건 이상일 때만 `, 이체 <N>건 <합>원`(없으면 지금 줄 그대로).
- `src/account.js`: `countAccountUse`; `listAccounts`·`removeAccount`가 그것을 쓴다.
- 테스트 `test/list.test.js`: 이체 행의 구분·분류 칸, 합계 줄 `3건, 수입 …, 지출 …, 이체 1건 10,000원`, `--account 통장`이 받는 쪽 이체를 보임, `--account 현금`이 보내는 쪽 이체를 보임, `--json`에 `toAccount`. `test/account-command.test.js`: 받는 쪽으로만 쓰인 계좌 rm → 종료 1 `오류: 1건의 거래가 쓰는 계좌입니다: 통장`, 파일 안 바뀜; `account list` 건수에 받은 이체 포함. `test/transaction.test.js`: `listTotals` 이체 필드.
- 확인: `npm test`.

### 3. edit으로 이체의 값과 두 계좌를 고친다

- `src/commands/edit.js`: 값 옵션 `to` 더함(빈 값은 `parseNonemptyOption`), `changes.toAccount`. 사용법 줄에 `[--to <계좌>]`를 `--account` 뒤에. `applyChanges(data, id, changes, USAGE)`.
- `src/transaction.js` `applyChanges(data, id, changes, usage)`:
  - 원래 이체인데 `type`이 바뀜 → UsageError `이체의 구분은 바꿀 수 없습니다`; `category`가 바뀜 → `이체에는 분류가 없습니다`.
  - 원래 이체가 아닌데 `toAccount`가 바뀜 → `--to는 이체에만 쓸 수 있습니다`.
  - 이체면 바뀐 `account`·`toAccount`를 `requireAccount`, 결과에 `requireDistinctAccounts`.
  - `--type transfer`는 `parseType`이 이미 사용법 오류로 막는다(바꾸지 않음).
- 테스트 `test/edit.test.js`: 이체의 금액·날짜·메모·`--account`·`--to` 변경과 확인 줄 `수정했습니다: #1 2026-02-10 이체 10,000원 현금→통장 메모`; `--type expense`·`--category 식비`를 이체에 → 종료 2; 지출에 `--to` → 종료 2; 지출에 `--type transfer` → 종료 2; 바꾼 결과 같은 계좌 → 종료 2; 없는 계좌 → 종료 1. 모두 파일 안 바뀜.
- 확인: `npm test`.

### 4. 계좌별 잔액을 보이는 balance 명령을 더한다

- `src/account.js` `accountBalances(data, date)`: 등록된 계좌 순서대로 `opening + 수입 − 지출 − 보낸 이체 + 받은 이체`(`t.date <= date`), `total`은 balance 합.
- `src/commands/balance.js`(order 77): 옵션 `date`·`data`, 플래그 `json`·`help`. 사용법 `사용법: gagyebu balance [--date YYYY-MM-DD] [--json] [--data <경로>]`. 남는 인자·모르는 옵션·잘못된 날짜 → 종료 2. 표: 머리 `계좌  잔액`, 계좌 행, 마지막 `합계` 행, 금액 칸 오른쪽 맞춤, `formatWon`(음수는 `-5,000원`). 첫 줄에 `<날짜> 기준`. `--json`은 `accountBalances` 결과 그대로.
- 테스트 `test/balance.test.js`: 시작 잔액·수입·지출·보낸/받은 이체가 섞인 데이터의 계좌별 값과 합계(이체는 합계를 바꾸지 않음), 기준일 당일 거래는 포함·다음 날 거래는 제외(`--date`, 그리고 `GAGYEBU_TODAY`로 기본값), 음수 잔액 표시, `--json` 모양, 사용법 오류. `test/account.test.js`에 `accountBalances` 단위 테스트 하나.
- 확인: `npm test`, `GAGYEBU_DATA=<임시> node bin/gagyebu.js balance`.

## 점검 항목

- `transfer`: 금액 없음·남는 인자·모르는 옵션·`--from`/`--to` 빠짐 또는 빈 값·같은 계좌·잘못된 날짜 → 종료 2, stdout 비고, stderr `오류: …` 한 줄 + transfer 사용법 한 줄, 파일 안 바뀜.
- `transfer`: 없는 계좌 → 종료 1, stderr `오류: 없는 계좌입니다: <이름> (gagyebu account add로 더하세요)` 한 줄, 파일 안 바뀜.
- `transfer`: 성공 시 stdout 정확히 `이체했습니다: #<id> <날짜> <보내는>→<받는> <금액>원`, 레코드 필드 `id,date,type,amount,category(''),account,toAccount,memo,tags([])`.
- 데이터 읽기: transfer 레코드에 `toAccount` 문자열이 없으면 종료 1 읽기 오류.
- `summary`·`budget`·`report`·`stats`: 이체가 있어도 숫자가 그대로(코드 변경 없음).
- `list`·`search`: 구분 `이체`는 `TYPE_LABELS`에서, 분류 칸은 `categoryText`에서. 합계 줄은 이체가 없으면 지금과 글자 하나 다르지 않다. 이체가 있으면 수입·지출에 안 들고 `, 이체 <N>건 <합>원`이 붙는다.
- `list --account`: 보내는 쪽·받는 쪽 둘 다 걸린다.
- `edit`: 이체 → `--type`·`--category` 종료 2; 비이체 → `--to` 종료 2; `--type transfer` 종료 2; 결과 같은 계좌 종료 2; 없는 계좌 종료 1; 실패 시 파일 안 바뀜. 확인 줄은 `describeTransaction`(이체는 `이체`와 `A→B`).
- `account rm`: 보내는 쪽·받는 쪽 어느 쪽으로든 쓰인 계좌는 종료 1 `오류: <N>건의 거래가 쓰는 계좌입니다: <이름>`.
- `balance`: 기준일 포함(`<=`), 기본 `today()`(`GAGYEBU_TODAY` 존중), 음수 `-` 표시, `--json` 제공, 남는 인자·모르는 옵션·잘못된 날짜 종료 2 + 사용법 줄.
- 공통: 문구 합니다체, 금액 `formatWon`, 표 `formatTable`, 새 명령 모듈은 업무 로직 없음, 도움말 목록은 registry가 알아서(cli.js·cli.test.js 안 고침), order 25·77 중복 없음.

## 정한 것

1. `edit`에서 보내는 계좌는 기존 `--account`, 받는 계좌는 새 `--to`. `--from` 별칭은 두지 않는다 — 레코드 필드(`account`)와 맞고 옵션 하나만 늘린다.
2. `edit --tag`/`--clear-tags`는 이체에도 허용한다. 요청이 막으라 하지 않았고 막는 코드가 더 든다.
3. `list --type transfer`는 더하지 않는다. 요청 밖이다(`parseType`은 그대로 expense|income).
4. 합계 줄의 `, 이체 <N>건 <합>원`은 이체가 있을 때만 붙인다. 기존 출력과 테스트를 그대로 둔다. `N건`은 지금처럼 이체를 포함한 전체 건수.
5. `account list`의 건수도 받는 쪽 이체를 센다. `rm`과 같은 `countAccountUse`를 써서 "0건인데 못 지움"이 생기지 않게 한다.
6. `balance`는 등록된 계좌만 보인다(마이그레이션이 거래의 계좌를 모두 등록한다). 표 첫 줄에 기준일을 보여 `--date` 결과를 헷갈리지 않게 한다.
7. CSV 내보내기·가져오기에서 이체(`toAccount` 칸)는 다루지 않는다. 요청 밖이며, 지금 export는 이체를 `toAccount` 없이 낸다 — 뒤 단위 몫.
