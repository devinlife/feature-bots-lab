# U27 플랜: CSV 왕복의 이체

## 지금 상태

- `src/csv.js`: `HEADER = 'id,date,type,amount,category,account,memo,tags'`, `toCsv`는 이체의 `toAccount`를 버린다. `readCsvRows`는 `requiredColumns`(date, amount, type)·`textColumns`(category, account, memo)·tags만 읽고, 머리 줄에 없는 글 칸은 `fields`에 넣지 않는다(undefined).
- `src/input.js:172` `parseImportType`: `TYPES`(expense, income)만 받아 transfer·이체 행이 `type은 expense·income·지출·수입 중 하나여야 합니다` 오류가 된다. 호출하는 곳은 `importTransactions` 하나.
- `src/transaction.js`: `importTransactions`가 행마다 `buildTransaction`을 부르고 중복을 날짜·구분·금액·분류·메모로 판정한다. 이체는 `buildTransfer`(계좌 둘 `requireAccount`, `category: ''`, `tags: []`)가 만들고, 두 계좌가 다른지는 `requireDistinctAccounts`를 `src/commands/transfer.js`가 따로 부른다.
- `edit`는 이체에도 `--tag`를 붙일 수 있어 이체에 태그가 있을 수 있다.
- `test/e2e.test.js`: 이체를 2026-03-01에 두고 `export --from 2026-03-02`로 빼서 왕복한다(주석 있음). `README.md:56`에 "`import`는 이체 행이 하나라도 있는 CSV 파일 전체를 거부한다…" 안내가 있다.

## 재사용과 자리

- 이체 검증·생성은 `src/transaction.js`의 `buildTransfer` 하나로 모은다. 두 계좌가 다른지(`requireDistinctAccounts`)까지 `buildTransfer` 안에서 검사하게 옮기고, `transfer` 명령과 `importTransactions`가 둘 다 이것만 부른다(가져오기 전용 계좌 검사 없음).
- 이체에 분류를 줄 때의 문구 `이체에는 분류가 없습니다`는 `applyChanges`에 이미 있다. 가져오기에서 두 번째로 쓰므로 `transaction.js` 안 상수(예: `TRANSFER_HAS_NO_CATEGORY`)로 빼서 두 곳이 같이 쓴다.
- 구분 해석은 `parseImportType`(`src/input.js`)을 `RECORD_TYPES`·`TYPE_LABELS`(`src/types.js`)로 넓힌다. 새 해석 함수를 만들지 않는다.
- CSV 칸 읽기/쓰기는 `src/csv.js`의 `toCsv`·`readCsvRows`·`protectText`/`unprotectText`를 그대로 쓴다. `to_account`는 `textColumns`에 더해 수식 막기를 똑같이 받는다.
- 명령 모듈(`import.js`, `export.js`)은 바꾸지 않는다. 오류 모으기·출력은 지금 `import.js`의 행 오류 출력(`<줄>행: <이유>`)을 그대로 탄다.
- 테스트 도우미는 `test/helpers.js`의 `transaction`, `currentData`, `writeJson`, `readJson`, `runCli`, `testEnv`, `tempDir`.

## 요구사항

1. `export` 머리 줄 끝에 `to_account` 칸을 더한다: `id,date,type,amount,category,account,memo,tags,to_account`. 이체면 받는 계좌, 아니면 빈 값. 앞 칸의 순서와 뜻은 그대로.
2. `import`가 `type`이 `transfer` 또는 `이체`인 행을 받는다.
   - `account`(보내는)·`to_account`(받는)가 둘 다 등록된 계좌이고 서로 달라야 한다.
   - `category`는 비어 있어야 한다.
   - 틀리면 다른 행 오류와 같은 꼴(`<줄>행: <이유>`)로 모으고 아무것도 더하지 않는다.
   - 머리 줄에 `to_account` 칸이 없는 옛 파일의 이체 행: `<줄>행: 이체에는 to_account 칸이 필요합니다`.
3. 이체 중복 판정: 날짜·금액·보내는 계좌·받는 계좌·메모가 같은 기존 이체가 있으면 중복.
4. 가져오기의 이체 생성은 `transfer` 명령과 같은 공용 검증(`buildTransfer`)을 쓴다.
5. U24 끝-끝 시험(`test/e2e.test.js`)이 이체를 export 범위 밖에 두었으므로 이체를 포함해 왕복하도록 넓힌다.
6. 테스트: 이체가 든 데이터의 export → import 왕복이 같은 이체를 만든다, 각 행 오류, 중복, 옛 파일.

## 커밋 목록

### 1. 이체 생성 검증을 buildTransfer 하나로 모은다

- 파일: `src/transaction.js`, `src/commands/transfer.js`
- `buildTransfer(data, { date, amount, from, to, memo, tags = [] }, filePath, usage)`: 맨 앞에서 `requireDistinctAccounts(from, to, usage)`, 다음 `requireAccount` 둘. `tags`를 받아 그대로 넣는다(기본 `[]`).
- `transfer.js`는 자기 `requireDistinctAccounts` 호출을 지우고 `buildTransfer(..., filePath, USAGE)`로 넘긴다.
- `applyChanges`의 `'이체에는 분류가 없습니다'`를 상수로 뺀다(커밋 3에서 가져오기가 씀).
- 테스트: 기존 `test/transfer.test.js`(같은 계좌 → 종료 2, `보내는 계좌와 받는 계좌는 달라야 합니다`와 사용법), `test/edit.test.js`가 그대로 통과. `test/transaction.test.js`에 `buildTransfer`가 같은 계좌면 UsageError를 던지는지 하나 더한다.
- 확인: `npm test`

### 2. CSV에 받는 계좌 칸을 더한다

- 파일: `src/csv.js`, `test/csv.test.js`, `test/export.test.js`(머리 줄 상수)
- `HEADER` 끝에 `,to_account`. `toCsv`는 `toAccount`를 `protectText`로 감싸 마지막 칸에 넣는다(이체가 아니면 빈 값).
- `readCsvRows`: `textColumns`에 `to_account`를 더한다. 칸이 없으면 `fields.to_account`는 undefined(옛 파일 판별에 씀), 있으면 `unprotectText`한 값.
- 테스트: `csv.test.js`에 이체가 마지막 칸에 받는 계좌를, 다른 거래는 빈 값을 내는지, `to_account` 칸이 있을 때와 없을 때 `fields.to_account`가 값/undefined인지. 수식으로 시작하는 받는 계좌(`@은행`)의 막기·풀기.
- 확인: `npm test`

### 3. 가져오기가 이체 행을 받는다

- 파일: `src/input.js`, `src/transaction.js`, `test/import.test.js`, `README.md`
- `parseImportType`: `RECORD_TYPES`에서 찾고 오류 문구를 `type은 expense·income·transfer·지출·수입·이체 중 하나여야 합니다: <값>`로 바꾼다(기존 테스트 기대값도 맞춘다).
- `importTransactions`: 구분이 `TRANSFER`면
  - `fields.to_account === undefined` → `이체에는 to_account 칸이 필요합니다`
  - `fields.category`가 비어 있지 않으면 → 상수 `이체에는 분류가 없습니다`
  - 그 밖의 계좌 검사(빈 값 포함, 등록 여부, 같은 계좌)는 `buildTransfer({...data, nextId: …}, { date, amount, from: fields.account ?? '', to: fields.to_account, memo, tags }, filePath)`에 맡긴다. 빈 계좌는 `requireAccount`의 `없는 계좌입니다: ` 오류가 된다(정한 것 참고).
  - 중복: 기존 거래 중 `type === TRANSFER`이고 date·amount·account·toAccount·memo가 같은 것이 있으면 중복.
  - 수입·지출 행의 처리와 중복 판정은 그대로.
- `README.md:56`의 이체 거부 안내를 "이체 행은 `to_account` 칸의 받는 계좌로 가져온다. 가져오기 전에 대상 가계부에 CSV의 계좌와 분류를 등록한다." 취지로 고친다(`test/readme.test.js` 통과 확인).
- 테스트(`test/import.test.js`):
  - 왕복: 이체(태그 있는 것 하나, 받는 계좌가 `@은행`인 것 포함)와 수입·지출이 섞인 데이터 → `export --out` → 계좌 등록된 새 데이터에 `import` → 저장된 거래가 id만 다르고 `type`, `account`, `toAccount`, `category: ''`, `memo`, `tags`까지 같다. 다시 가져오면 모두 중복.
  - 행 오류(한 파일에 모아 줄 번호와 함께, 종료 1, 데이터 파일 그대로): 없는 보내는 계좌, 없는 받는 계좌, 빈 받는 계좌, 같은 계좌, 분류가 있는 이체, `이체` 한글 구분은 정상으로 받힘.
  - 중복: 날짜·금액·두 계좌·메모가 같은 기존 이체 → 중복 1건. 받는 계좌만 다른 이체는 새로 더함.
  - 옛 파일: `id,date,type,amount,category,account,memo,tags` 머리 줄의 이체 행 → `<줄>행: 이체에는 to_account 칸이 필요합니다`, 종료 1. 같은 옛 파일의 수입·지출 행만 있으면 지금처럼 가져온다.
- 확인: `npm test`

### 4. 끝-끝 시험이 이체를 포함해 왕복한다

- 파일: `test/e2e.test.js`
- 주석 "가져오기는 이체 행을 거부하므로…"를 지우고 `export --out`을 기간 없이(또는 이체 날짜를 포함하는 범위로) 돌려 이체까지 내보낸다(건수 기대값 갱신).
- 가져올 가계부에는 `통장`(그리고 기본 계좌가 아니라면 `현금`)을 등록한다.
- 가져온 뒤 `summary --json`이 원본과 같고, `list --json`에 원본과 같은 이체(date, amount, account, toAccount, memo)가 있는지 확인한다. 나머지 흐름(undo, backup, restore)은 그대로.
- 확인: `npm test`

## 점검 항목

- `export`: 머리 줄이 정확히 `id,date,type,amount,category,account,memo,tags,to_account`. 이체 행의 마지막 칸은 받는 계좌, 수입·지출 행은 빈 값. 앞 8칸의 값과 순서는 바뀌지 않았다(기존 export 테스트는 머리 줄과 행 끝 빈 칸만 바뀜).
- `export`: `to_account` 값도 다른 글 칸처럼 수식 막기(`'`)와 CSV 따옴표 처리를 받는다. `import`는 이를 되돌린다.
- `import`: `type`이 `transfer`·`이체`인 행을 받는다. 나머지 값 오류 문구는 `type은 expense·income·transfer·지출·수입·이체 중 하나여야 합니다: <값>`.
- `import` 이체 행: 등록 안 된 보내는/받는 계좌, 빈 계좌, 같은 계좌, 분류 있음 → 각각 `<줄>행: <이유>`로 모이고 종료 1, 데이터 파일 바이트가 그대로.
- `import`: `to_account` 칸이 없는 파일의 이체 행 → `<줄>행: 이체에는 to_account 칸이 필요합니다`. 같은 파일의 수입·지출 행 처리는 전과 같다.
- `import` 이체 중복: 날짜·금액·보내는 계좌·받는 계좌·메모 다섯 값이 같은 기존 이체만 중복. 수입·지출 중복 판정은 바뀌지 않았다.
- `import`가 만든 이체는 `transfer`가 만드는 것과 같은 모양(`type: 'transfer'`, `category: ''`, `account`, `toAccount`)이고 CSV의 태그를 보존한다. 번호는 `nextId`부터 이어진다.
- 공용 검증: 이체를 만드는 길(`transfer` 명령, `importTransactions`)은 모두 `buildTransfer`를 거치고, 가져오기에만 있는 계좌 검사가 없다. `이체에는 분류가 없습니다` 문구는 한 상수를 `edit`과 `import`가 같이 쓴다.
- `transfer`: `--from`과 `--to`가 같으면 여전히 종료 2, stderr `오류: 보내는 계좌와 받는 계좌는 달라야 합니다`와 사용법 한 줄.
- 명령 모듈 `import.js`·`export.js`에는 업무 로직을 더하지 않았다.
- `test/e2e.test.js`: 이체가 export 범위 안에 있고 가져온 가계부에 같은 이체가 생긴다. 이체를 범위 밖에 두던 주석과 날짜 우회가 없다.
- `README.md`에 이체 행을 거부한다는 옛 안내가 남아 있지 않다.
- 테스트는 임시 폴더 데이터만 쓴다. `npm test` 통과.

## 정한 것

- **두 계좌가 다른지 검사를 `buildTransfer` 안으로 옮김**: "같은 공용 검증"을 함수 하나로 보장하려고. 그 결과 `transfer`에서 같은 계좌 오류는 데이터 파일을 읽은 뒤에 난다(데이터 파일이 깨져 있으면 그 오류가 먼저 보인다). 종료 코드와 문구는 같다.
- **빈 `account`/`to_account`의 이체 행**: 수입·지출처럼 기본 계좌로 채우지 않고 `buildTransfer`의 `requireAccount`가 내는 `없는 계좌입니다: ` 오류로 둔다. `transfer` 명령도 계좌를 반드시 받으며, 별도 문구를 만들면 가져오기 전용 검사가 된다.
- **이체 행의 태그**: 보존한다. `edit --tag`로 이체에도 태그가 붙을 수 있어 버리면 왕복에서 잃는다.
- **이체 행의 `category`**: 비어 있지 않으면 오류(요청). 기본 분류(`DEFAULT_CATEGORY`)로 채우는 수입·지출 규칙은 이체에 적용하지 않는다.
- **중복 판정은 지금처럼 기존 데이터와만 비교**한다(같은 파일 안 두 행끼리는 비교하지 않는다). 수입·지출과 같은 규칙.
- **수입·지출 행의 `to_account` 값**: 요청에 없으므로 검사하지 않고 무시한다.
